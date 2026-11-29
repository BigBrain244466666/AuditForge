# AuditForge v4.2 — cross-platform app

This update adds a Progressive Web App (PWA) to the complete v4.2 backend and incorporates the previous mobile layout fixes. Use the same application on Android, Windows, Linux, macOS, iPhone, iPad and other modern browsers. A compatible browser can install it in a standalone window or add it to the home screen. It is not a native APK, EXE, MSI, DEB or app-store package. The prior native iOS companion remains optional.

## Upgrade your existing Windows project

Stop all servers and back up the project and private state. Extract the cross-platform patch directly into the folder containing app.py, replacing its provided files. Preserve .env, .venv, data and private state. Merge custom .gitignore and .dockerignore rules if you changed them; the included versions add exceptions for the four public app icons. No new dependencies or scan processing are needed.

```powershell
cd "$HOME\Desktop\AuditForge_v1.0"
Expand-Archive -LiteralPath "$HOME\Downloads\AuditForge_v4.2_CrossPlatform_Patch.zip" -DestinationPath "." -Force
.\.venv\Scripts\python.exe mobile_judge.py
```

Open http://127.0.0.1:8002/ in Chrome or Edge and click Install AuditForge app. Select a judge role. For the existing private company server, open a clean terminal and run:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Refresh with Ctrl+F5. Both workspaces have installation controls; they remain separate origins. The private workspace requires a password. The public judge preview uses generated synthetic evidence only and is read-only.

## Fresh backend on Linux/macOS/Windows

Extract the complete release. Python 3.12 is recommended (as in the Dockerfile). Linux may require its Python venv package. The synthetic judge demo requires no dataset or API keys.

Linux/macOS:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python mobile_judge.py
```

Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe mobile_judge.py
```

Open http://127.0.0.1:8002/ on that computer. For a company workspace, supply the authorized archive and configuration as described in README.md and DEPLOYMENT.md.

## Test from a phone or another computer

Find your backend computer's private Wi-Fi IPv4 address (ipconfig on Windows; network settings or ip -4 addr on Linux). Stop the existing judge server and start it on that address, for example:

```powershell
.\.venv\Scripts\python.exe mobile_judge.py --host 192.168.1.20 --port 8002
```

Linux/macOS with the virtual environment active:

```sh
python mobile_judge.py --host 192.168.1.20 --port 8002
```

Replace the example with your actual address. Open http://192.168.1.20:8002/ on the other device on the same trusted network. If blocked, check that the network permits peer access and the firewall allows the specific port on that trusted network. Do not disable the firewall or port-forward this plain HTTP demo. Do not use localhost on a physical phone. The private company server stays on loopback by default.

Plain HTTP on a LAN IP normally does not qualify as a secure browser origin for full PWA installation. The responsive web application can still be used directly. For remote access and actual installation on phones, deploy the isolated synthetic preview with HTTPS.

## Install from the deployed HTTPS URL

Use the v4.2 production judge configuration (V42_GUIDE.md and DEPLOYMENT.md). Set AUDITFORGE_JUDGE_MODE=1, AUDITFORGE_JUDGE_WRITE=0, AUDITFORGE_ALLOW_AI=0, AUDITFORGE_PRODUCTION=1, a fresh separate judge state directory, the exact HTTPS origin in AUDITFORGE_PUBLIC_URL, distinct strong role passwords and a stable session secret. Do not attach sponsor files or private company state. The installation assets are served by the same backend; no Node build or separate frontend hosting is required.

| Platform | Installation if supported |
|---|---|
| Windows | Chrome/Edge: Install app in the address bar or browser menu |
| Android | Chrome: Install app / Add to Home screen |
| Linux | Compatible Chromium browser: Install app; otherwise browser shortcut |
| macOS | Chrome/Edge: Install app; compatible Safari: Add to Dock |
| iPhone/iPad | Safari: Share → Add to Home Screen |
| Other devices | Use the responsive website in a supported modern browser |

Browser labels and installation support vary. Installed apps use the server origin from which they were installed. The server must remain available. No offline private evidence, offline editing or background synchronization is provided. The service worker only intercepts root navigation and provides a generic offline screen; API requests, reports and documents bypass it. Already displayed information may remain on screen if the device disconnects, so sign out/close the app before sharing an authenticated device.

## Acceptance checklist

1. Verify the Install button and both judge role buttons.
2. Confirm the private workspace is password protected and existing evidence is preserved.
3. Open the LAN demo from a phone and another computer.
4. Deploy the synthetic judge preview with HTTPS and open the same URL on each device.
5. Install if supported; launch from its app icon and complete the walkthrough.
6. Check PDF and DOCX downloads, role switching, offline notice and reconnection.
7. Confirm remote access from another network before submitting.

Physical-device testing, native package builds, app store publication and live HTTPS deployment are not included. See VALIDATION_CROSS_PLATFORM.md.
