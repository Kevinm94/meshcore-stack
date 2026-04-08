# MeshCore Stack

**v1.0.0-beta.1 "Beacon"**

A self-hosted Docker stack that makes running a [MeshCore](https://github.com/meshcore-dev/MeshCore) bot accessible to everyone — from first-time Linux users to seasoned homelab operators. One command brings up a fully featured bot, a live web dashboard, an interactive terminal, a beginner-friendly config editor, and optional Cloudflare Zero Trust remote access.

> **Beta notice:** This release is ready for real-world testing. Please report issues and feedback on the [Issues](../../issues) page.

---

## What's included

| Service | Port | Description |
|---|---|---|
| **Dashboard** | `:80` | Landing page with live bot stats, dark/light theme, and links to all services |
| **Bot Web Viewer** | `:8080` | Full MeshCore bot GUI — contacts, mesh graph, real-time traffic, statistics |
| **RemoteTerm** | `:8000` | Browser-based interactive radio terminal |
| **Config Editor** | `:8090` | Beginner-friendly editor for `config.ini` with field descriptions and bot restart |
| **Serial Bridge** | internal | TCP broadcast multiplexer — shares one USB radio with all services simultaneously |
| **Cloudflare Tunnel** | optional | Secure remote access via Cloudflare Zero Trust (no port forwarding required) |

---

## Prerequisites

### Required

| Requirement | Where to get it |
|---|---|
| **Docker Engine** (v24+) with **Docker Compose v2** | [docs.docker.com/engine/install](https://docs.docker.com/engine/install/) |
| **Git** | [git-scm.com](https://git-scm.com/downloads) |
| **MeshCore-compatible LoRa radio** | See [MeshCore firmware](https://github.com/meshcore-dev/MeshCore) — works with Heltec, LILYGO T-Beam, RAK Wireless, and other ESP32/nRF52 boards |
| **USB-to-serial adapter** or radio with built-in USB | The radio must be accessible as a serial device (e.g. `/dev/ttyUSB0` on Linux) |

> **TrueNAS SCALE users:** Run this stack inside a Debian VM with USB passthrough configured. Stop+Start the VM (not Restart) after enabling passthrough in the TrueNAS UI.

### Optional

| Requirement | Purpose |
|---|---|
| **Cloudflare account** with a domain | Remote access via Zero Trust tunnel — no port forwarding or VPN needed. Free tier works. [dash.cloudflare.com](https://dash.cloudflare.com) |

---

## Quick Start

```bash
# 1. Clone the repo
git clone https://github.com/KevinM94/meshcore-stack.git
cd meshcore-stack

# 2. Copy the example config and edit it
cp bot/data/config.ini.example bot/data/config.ini
nano bot/data/config.ini   # set bot_name, connection_type, and any other settings

# 3. Create the data directories
mkdir -p bot/data remoteterm/data

# 4. Build and start everything
docker compose up -d --build

# 5. Open the dashboard
# http://YOUR-SERVER-IP
```

First startup takes a few minutes while Docker builds the bot image. After that, rebuilds are fast.

---

## Configuration

Edit `bot/data/config.ini` before starting. The most important settings:

```ini
[Connection]
# How the bot connects to your radio
# Use "serial" for USB, "tcp" for network connection, "ble" for Bluetooth
connection_type = serial
serial_port = /dev/ttyUSB0   # adjust to match your device

[Bot]
bot_name = MeshCoreBot        # name shown on the mesh network
```

> **Tip:** The **Config Editor** at `:8090` lets you edit all settings through a web UI with descriptions for every field — no manual file editing required after the first run.

Full config reference: see the **Docs** page in the dashboard, or `bot-src/config.ini.example`.

---

## Accessing the stack

Open a browser and go to `http://YOUR-SERVER-IP` (port 80). From there you can reach all services via the service cards on the dashboard.

| Service | Direct URL |
|---|---|
| Dashboard | `http://YOUR-SERVER-IP` |
| Bot Web Viewer | `http://YOUR-SERVER-IP:8080` |
| RemoteTerm | `http://YOUR-SERVER-IP:8000` |
| Config Editor | `http://YOUR-SERVER-IP:8090` |
| Docs | `http://YOUR-SERVER-IP/docs` |

---

## Remote Access (Cloudflare Zero Trust)

You can access your stack securely from anywhere — no port forwarding, no VPN — using a free Cloudflare tunnel.

1. Open the dashboard and click the **Cloudflare Access** tab
2. Follow the step-by-step instructions on that page
3. Enter your tunnel token and domain, then click **Start Tunnel**

The setup UI will show you exactly what hostnames to configure in Cloudflare and give you live tunnel status.

> To protect your services with a login gate, see the **"Add Login Protection"** section on the Cloudflare Access tab.

---

## Useful commands

```bash
# View logs for a specific service
docker compose logs -f meshcore-bot
docker compose logs -f serial-bridge

# Restart a single service
docker compose restart meshcore-bot

# Stop everything
docker compose down

# Update to the latest images and rebuild
git pull
docker compose up -d --build
```

---

## Troubleshooting

**Bot shows "Disconnected" or "Bot Down?"**
- Check `docker compose logs meshcore-bot` for errors
- Verify your radio is connected: `ls /dev/ttyUSB*`
- Make sure `connection_type` and `serial_port` in `config.ini` match your device

**`/dev/ttyUSB0` not found**
- Try unplugging and replugging the USB radio
- Check `dmesg | tail -20` for device detection messages
- You may need to add your user to the `dialout` group: `sudo usermod -aG dialout $USER`

**Port already in use**
- Check what's using the port: `sudo ss -tlnp | grep :80`
- Change the host port in `docker-compose.yml` (e.g. `"8888:80"` to use port 8888)

**RemoteTerm not connecting**
- The serial bridge may not be ready yet — wait 10–15 seconds after startup and refresh

---

## Credits

This stack integrates several excellent open-source projects:

### MeshCore Bot
**Author:** [agessaman](https://github.com/agessaman) — [github.com/agessaman/meshcore-bot](https://github.com/agessaman/meshcore-bot)
The core bot engine that connects to the MeshCore radio and handles all mesh network communication, commands, and services.
- Some commands adapted from [MeshingAround](https://github.com/K7MHI/MeshingAround) by **K7MHI Kelly Keeton** (2024)
- Packet capture based on [meshcore-packet-capture](https://github.com/agessaman/meshcore-packet-capture) by **agessaman**
- Client-side packet decoding via [meshcore-decoder](https://github.com/michaelhart/meshcore-decoder) by **Michael Hart**

### RemoteTerm for MeshCore
**Author:** [jkingsman (Jack Kingsman)](https://github.com/jkingsman) — [github.com/jkingsman/remoteterm-meshcore](https://github.com/jkingsman/remoteterm-meshcore)
Browser-based interactive terminal for sending and receiving messages directly on the radio.

### MeshCore Protocol & Firmware
**Project:** [meshcore-dev/MeshCore](https://github.com/meshcore-dev/MeshCore)
The underlying LoRa mesh networking protocol and firmware that runs on the radio hardware.

### This Stack
**Author:** [KevinM94](https://github.com/KevinM94)
The Docker packaging, serial bridge multiplexer, landing dashboard, config editor UI, Cloudflare Zero Trust integration, and all glue code were written to make the above projects easy to deploy and use together.

---

## License

The stack packaging (dashboard, config editor, serial bridge, nginx config, and Dockerfile wrappers) is released under the **MIT License**.

Each bundled project retains its own license — see `bot-src/README.md` for the bot's license terms.
