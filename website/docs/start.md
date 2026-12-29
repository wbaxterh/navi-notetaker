---
title: Get started
description: Run the Windows source preview, install Whisper and prepare a native development build.
---

## Windows preview

Use Windows 11, Git, Python 3.12, Node.js 24 with npm, and the [WebView2 runtime](https://developer.microsoft.com/microsoft-edge/webview2/). In PowerShell:

```powershell
git clone https://github.com/wbaxterh/navi-notetaker.git
cd navi-notetaker
.\Start.cmd
```

The first launch creates `.venv`, installs Python and JavaScript packages and builds the React interface. The launcher reuses the built interface. After updating the source, refresh it:

```powershell
.\.venv\Scripts\python -m pip install -r requirements.txt
npm ci
npm run build:webview
.\Start.cmd
```

## First recording

In **Settings**, select **Download Whisper small** once while online. Wait for the download to finish. The speech model runs on your computer. Try a short microphone recording, stop it and check **Transcript**. If the model was missing, download it and use **Transcribe locally** on the recording.

You can [import text](./imports.md) without downloading Whisper. Summaries and questions require a [separate model](./models.md).

## Native development

The Tauri shell is under development. Install [Tauri 2 prerequisites](https://v2.tauri.app/start/prerequisites/) for your host, Rust stable, Python 3.12 and Node.js 24. On Ubuntu install `libportaudio2` as well. On macOS and Linux, from the repository root:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt pyinstaller
npm ci
npm run desktop
```

On Windows activate `.venv\Scripts\Activate.ps1` in PowerShell instead. For a release build, run `npm run engine` followed by `npm run package` on the target operating system. The first command freezes the Python engine into the app resources. A successful build still needs a real installation test.

See [verification](./verification.md) before relying on a platform for a call.
