const { app, BrowserWindow, Menu } = require('electron');
const path = require('path');
const fs = require('fs');

const HA_URL = 'http://192.168.50.158:8123/meshtastic-ui/radio';
const BOUNDS_FILE = path.join(app.getPath('userData'), 'window-bounds.json');

function loadBounds() {
  try {
    return JSON.parse(fs.readFileSync(BOUNDS_FILE, 'utf8'));
  } catch {
    return { width: 1400, height: 900 };
  }
}

function saveBounds(win) {
  try {
    fs.writeFileSync(BOUNDS_FILE, JSON.stringify(win.getBounds()));
  } catch {}
}

function createSplash() {
  const splash = new BrowserWindow({
    width: 360,
    height: 220,
    frame: false,
    alwaysOnTop: true,
    skipTaskbar: true,
    resizable: false,
    transparent: false,
    backgroundColor: '#111827',
    webPreferences: { contextIsolation: true, nodeIntegration: false },
  });

  splash.loadURL(
    `data:text/html;charset=utf-8,<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
* { margin: 0; padding: 0; box-sizing: border-box; }
html, body {
  height: 100%;
  background: #111827;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  color: #67e8f9;
  user-select: none;
}
h1 {
  font-size: 24px;
  font-weight: 600;
  letter-spacing: 0.05em;
  margin-bottom: 20px;
}
.spinner {
  width: 40px;
  height: 40px;
  border: 3px solid rgba(103,232,249,0.15);
  border-top-color: #67e8f9;
  border-radius: 50%;
  animation: spin 0.75s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }
</style>
</head>
<body>
  <h1>Meshtastic</h1>
  <div class="spinner"></div>
</body>
</html>`
  );

  return splash;
}

app.whenReady().then(() => {
  Menu.setApplicationMenu(null);

  const bounds = loadBounds();

  const win = new BrowserWindow({
    ...bounds,
    minWidth: 800,
    minHeight: 600,
    title: 'Meshtastic',
    autoHideMenuBar: true,
    show: false,
    backgroundColor: '#111827',
    webPreferences: {
      // persist: prefix keeps cookies/session across restarts
      partition: 'persist:meshtastic',
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  const splash = createSplash();

  function onLoaded() {
    if (!splash.isDestroyed()) splash.destroy();
    if (!win.isDestroyed()) win.show();
  }

  win.webContents.once('did-finish-load', onLoaded);
  win.webContents.once('did-fail-load', onLoaded);

  win.loadURL(HA_URL);

  win.on('close', () => saveBounds(win));
});

app.on('window-all-closed', () => app.quit());
