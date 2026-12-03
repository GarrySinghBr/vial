# Vial desktop app

The desktop app is the same server and UI as the `vial` command, opened in a native window with [pywebview](https://pywebview.flowrl.com/) and packaged with [PyInstaller](https://pyinstaller.org/). It uses the operating system's own web engine: Edge WebView2 on Windows and WebKit on macOS.

Both versions store data in the same folder, so you can move between them freely.

## How it works

- `vial_server.desktop` starts the server in a background thread on a free port on `127.0.0.1`, waits for it, and opens a window on it. Closing the window stops the server.
- A lock file in the data folder allows one copy per data folder; a second launch says Vial is already open.
- With no console, output goes to `logs/vial-desktop.log` in the data folder.

## Building

Installers are built by the [Desktop workflow](../.github/workflows/desktop.yml) on every version tag and attached to the GitHub release. To build locally:

```bash
# 1. Build the UI into the Python package
cd frontend && npm ci && npm run build && cd ..

# 2. Install Vial with the desktop extra, and PyInstaller
pip install "./backend[desktop]" "pyinstaller>=6.22"

# 3. Build the app
cd desktop
pyinstaller vial.spec --noconfirm      # dist/Vial/ or dist/Vial.app

# 4. Package it
iscc /DAppVersion=0.3.0 windows/vial.iss      # Windows: dist/Vial-0.3.0-windows-setup.exe (Inno Setup 6)
bash macos/make_dmg.sh 0.3.0                  # macOS: dist/Vial-0.3.0-macos.dmg
```

To run the desktop window without packaging: `pip install -e "./backend[desktop]"`, then `vial-desktop`.

## Files

| Path | |
|---|---|
| `launch.py` | Entry point for the packaged app |
| `vial.spec` | PyInstaller build: bundles the UI, migrations and vial-parser's analyte catalog |
| `windows/vial.iss` | Inno Setup script: per-user install, Start menu entry, optional desktop shortcut |
| `macos/make_dmg.sh` | Disk image with an Applications shortcut |
| `assets/` | App icon, and `make_icons.py` to regenerate it |

## Signing

The builds aren't code-signed yet, so Windows SmartScreen and macOS Gatekeeper warn on first launch:

- **Windows:** "Windows protected your PC" → **More info** → **Run anyway**.
- **macOS:** open **System Settings → Privacy & Security** and choose **Open Anyway** for Vial, or right-click the app and choose **Open**.

The macOS build targets Apple silicon.
