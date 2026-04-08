#!/usr/bin/env python3
"""MeshCore Bot Config Editor
Beginner-friendly web UI for editing config.ini and restarting the bot.
"""
import os
from pathlib import Path

from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

CONFIG_PATH    = Path(os.getenv("CONFIG_PATH",  "/data/config/config.ini"))
BOT_CONTAINER  = os.getenv("BOT_CONTAINER", "meshcore-bot")
COMPOSE_DIR    = Path(os.getenv("COMPOSE_DIR",  "/data/project"))
DOCKER_NETWORK = os.getenv("DOCKER_NETWORK",    "meshcore_default")
CF_CONTAINER   = "cloudflared"
CF_IMAGE       = "cloudflare/cloudflared:latest"

# ── Section display metadata ──────────────────────────────────────────────────
SECTION_META = {
    "Connection": {
        "title": "Radio Connection",
        "desc":  "How the bot connects to your MeshCore radio",
        "icon":  "bi-broadcast",
        "color": "primary",
        "open":  True,
    },
    "Bot": {
        "title": "Bot Behavior",
        "desc":  "Name, location, rate limits, and startup options",
        "icon":  "bi-robot",
        "color": "success",
        "open":  True,
    },
    "Channels": {
        "title": "Channels",
        "desc":  "Which channels to monitor and whether to respond to DMs",
        "icon":  "bi-chat-dots",
        "color": "info",
        "open":  True,
    },
    "Banned_Users": {
        "title": "Banned Users",
        "desc":  "Usernames the bot will completely ignore",
        "icon":  "bi-person-slash",
        "color": "danger",
        "open":  True,
    },
    "Localization": {
        "title": "Localization",
        "desc":  "Language for bot responses",
        "icon":  "bi-translate",
        "color": "secondary",
        "open":  True,
    },
    "Admin_ACL": {
        "title": "Admin Access Control",
        "desc":  "Public keys that can run admin commands",
        "icon":  "bi-shield-lock",
        "color": "warning",
        "open":  True,
    },
    "Plugin_Overrides": {
        "title": "Plugin Overrides",
        "desc":  "Replace built-in plugins with custom alternatives",
        "icon":  "bi-plug",
        "color": "secondary",
        "open":  False,
    },
    "Companion_Purge": {
        "title": "Companion Purge",
        "desc":  "Auto-remove inactive contacts when the contact list is full",
        "icon":  "bi-trash3",
        "color": "danger",
        "open":  False,
    },
}

# ── Per-field rendering hints ─────────────────────────────────────────────────
FIELD_META = {
    "connection_type":      {"type": "select",   "options": ["serial", "tcp", "ble"]},
    "startup_advert":       {"type": "select",   "options": ["false", "zero-hop", "flood"]},
    "auto_manage_contacts": {"type": "select",   "options": ["false", "bot", "device"]},
    "serial_port":          {"placeholder": "/dev/ttyUSB0"},
    "hostname":             {"placeholder": "192.168.1.100  or  serial-bridge"},
    "tcp_port":             {"type": "integer",  "min": 1,       "max": 65535},
    "timeout":              {"type": "integer",  "min": 1},
    "bot_latitude":         {"type": "float",    "step": "0.00001", "min": -90,  "max": 90},
    "bot_longitude":        {"type": "float",    "step": "0.00001", "min": -180, "max": 180},
    "timezone":             {"placeholder": "America/Chicago"},
    "admin_pubkeys":        {"type": "textarea", "rows": 3},
    "monitor_channels":     {"placeholder": "Public,test,emergency,weather"},
    "banned_users":         {"placeholder": "BadUser1,BadUser2"},
    "bot_name":             {"placeholder": "MeshCoreBot"},
    "command_prefix":       {"placeholder": "Leave empty for no prefix  (e.g. !)"},
}

# ── Config parsing ────────────────────────────────────────────────────────────

def parse_config(path: Path):
    """Return (sections_dict, ordered_section_names).
    Each field carries its current value and the inline comment block as help text.
    """
    sections, order, current, pending = {}, [], None, []
    for line in path.read_text(encoding="utf-8").splitlines():
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            current = s[1:-1]
            if current not in sections:
                sections[current] = {}
                order.append(current)
            pending = []
        elif s.startswith("#") and current is not None:
            text = s[1:].strip()
            if text:
                pending.append(text)
        elif "=" in s and not s.startswith("#") and current:
            key, _, value = s.partition("=")
            key, value = key.strip(), value.strip()
            sections[current][key] = {"value": value, "help": " ".join(pending)}
            pending = []
        elif not s:
            pending = []
    return sections, order


def save_config(path: Path, new_values: dict):
    """Rewrite config preserving every comment and blank line; only values change."""
    lines   = path.read_text(encoding="utf-8").splitlines(keepends=True)
    current = None
    result  = []
    for line in lines:
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            current = s[1:-1]
            result.append(line)
        elif "=" in s and not s.startswith("#") and current:
            key = s.split("=")[0].strip()
            if current in new_values and key in new_values[current]:
                result.append(f"{key} = {new_values[current][key]}\n")
            else:
                result.append(line)
        else:
            result.append(line)
    path.write_text("".join(result), encoding="utf-8")


def detect_type(key: str, value: str) -> str:
    if key in FIELD_META and "type" in FIELD_META[key]:
        return FIELD_META[key]["type"]
    v = value.lower().strip()
    if v in ("true", "false"):
        return "boolean"
    if not v:
        return "string"
    try:
        int(value)
        return "integer"
    except ValueError:
        pass
    try:
        float(value)
        return "float"
    except ValueError:
        pass
    return "string"


def humanize(key: str) -> str:
    return key.replace("_", " ").title()


# ── .env helpers ──────────────────────────────────────────────────────────────

def _env_path():
    return COMPOSE_DIR / ".env"


def _read_env() -> dict:
    """Parse .env file, return dict of key→value."""
    p = _env_path()
    result = {}
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, _, v = line.partition("=")
                result[k.strip()] = v.strip()
    return result


def _write_env(updates: dict):
    """Update keys in .env, preserving existing lines and comments."""
    p = _env_path()
    existing = p.read_text(encoding="utf-8").splitlines() if p.exists() else []
    written = set()
    result = []
    for line in existing:
        s = line.strip()
        if s and not s.startswith("#") and "=" in s:
            k = s.split("=", 1)[0].strip()
            if k in updates:
                result.append(f"{k}={updates[k]}")
                written.add(k)
            else:
                result.append(line)
        else:
            result.append(line)
    for k, v in updates.items():
        if k not in written:
            result.append(f"{k}={v}")
    p.write_text("\n".join(result) + "\n", encoding="utf-8")


def _get_compose_network() -> str:
    """Detect the Docker Compose network by inspecting the dashboard container."""
    try:
        import docker as sdk
        c = sdk.from_env().containers.get("dashboard")
        nets = list(c.attrs["NetworkSettings"]["Networks"].keys())
        return nets[0] if nets else DOCKER_NETWORK
    except Exception:
        return DOCKER_NETWORK


# ── Routes: config editor ─────────────────────────────────────────────────────

@app.route("/")
def index():
    sections, order = parse_config(CONFIG_PATH)
    for sec, fields in sections.items():
        for key, field in fields.items():
            field["type"]  = detect_type(key, field["value"])
            field["label"] = humanize(key)
            for k, v in FIELD_META.get(key, {}).items():
                if k not in field:
                    field[k] = v
    return render_template("index.html", sections=sections, order=order,
                           section_meta=SECTION_META, config_path=str(CONFIG_PATH))


@app.route("/save", methods=["POST"])
def save():
    data = request.json
    if not data:
        return jsonify({"ok": False, "error": "No data received"}), 400
    try:
        save_config(CONFIG_PATH, data)
        return jsonify({"ok": True})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/restart", methods=["POST"])
def restart_bot():
    try:
        import docker as sdk
        sdk.from_env().containers.get(BOT_CONTAINER).restart()
        return jsonify({"ok": True})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/status")
def status():
    try:
        import docker as sdk
        c = sdk.from_env().containers.get(BOT_CONTAINER)
        return jsonify({"ok": True, "status": c.status})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)})


# ── Routes: Cloudflare Zero Trust ─────────────────────────────────────────────

@app.route("/cf/status")
def cf_status():
    try:
        import docker as sdk
        client = sdk.from_env()
        env    = _read_env()
        token  = env.get("CF_TUNNEL_TOKEN", "")
        domain = env.get("CF_DOMAIN", "")
        try:
            c = client.containers.get(CF_CONTAINER)
            container_status = c.status   # running | exited | created | …
        except sdk.errors.NotFound:
            container_status = "not_created"
        return jsonify({
            "ok":         True,
            "status":     container_status,
            "token_set":  bool(token),
            "domain":     domain,
        })
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)})


@app.route("/cf/save", methods=["POST"])
def cf_save():
    data   = request.json or {}
    token  = data.get("token",  "").strip()
    domain = data.get("domain", "").strip()
    if not token:
        return jsonify({"ok": False, "error": "Tunnel token is required"}), 400
    try:
        # Remove existing container so it picks up the new token on next start
        try:
            import docker as sdk
            c = sdk.from_env().containers.get(CF_CONTAINER)
            if c.status == "running":
                c.stop(timeout=10)
            c.remove()
        except Exception:
            pass
        updates = {"CF_TUNNEL_TOKEN": token}
        if domain:
            updates["CF_DOMAIN"] = domain
        _write_env(updates)
        return jsonify({"ok": True})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/cf/start", methods=["POST"])
def cf_start():
    try:
        import docker as sdk
        client = sdk.from_env()
        env    = _read_env()
        token  = env.get("CF_TUNNEL_TOKEN", "")
        if not token:
            return jsonify({"ok": False, "error": "No tunnel token saved. Save a token first."}), 400
        try:
            c = client.containers.get(CF_CONTAINER)
            if c.status != "running":
                c.start()
        except sdk.errors.NotFound:
            network = _get_compose_network()
            client.images.pull(CF_IMAGE)
            client.containers.run(
                CF_IMAGE,
                command="tunnel --no-autoupdate run",
                name=CF_CONTAINER,
                environment={"TUNNEL_TOKEN": token},
                network=network,
                detach=True,
                restart_policy={"Name": "unless-stopped"},
            )
        return jsonify({"ok": True})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/cf/stop", methods=["POST"])
def cf_stop():
    try:
        import docker as sdk
        client = sdk.from_env()
        try:
            client.containers.get(CF_CONTAINER).stop(timeout=10)
        except sdk.errors.NotFound:
            pass
        return jsonify({"ok": True})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8090, debug=False)
