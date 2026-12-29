<div align="center">

![Navi Notetaker](website/static/img/navi-print.jpg)

# Navi Notetaker

**Local-first meeting notes by Huber Software.** Record a call or import a transcript, jump back to the moment a decision was made, and keep the follow-up on your to-do list. No meeting bot or AI subscription required.

[![Desktop](https://github.com/wbaxterh/navi-notetaker/actions/workflows/desktop.yml/badge.svg)](https://github.com/wbaxterh/navi-notetaker/actions/workflows/desktop.yml)
[![Docs](https://github.com/wbaxterh/navi-notetaker/actions/workflows/docs.yml/badge.svg)](https://github.com/wbaxterh/navi-notetaker/actions/workflows/docs.yml)
[![Gate](https://github.com/wbaxterh/navi-notetaker/actions/workflows/gate.yml/badge.svg)](https://github.com/wbaxterh/navi-notetaker/actions/workflows/gate.yml)
[![CodeQL](https://github.com/wbaxterh/navi-notetaker/actions/workflows/codeql.yml/badge.svg)](https://github.com/wbaxterh/navi-notetaker/actions/workflows/codeql.yml)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache_2.0-176952)](LICENSE)

[Get started](https://wbaxterh.github.io/navi-notetaker/start) · [Documentation](https://wbaxterh.github.io/navi-notetaker/) · [Roadmap](website/docs/roadmap.md) · [Contribute](CONTRIBUTING.md)

</div>

![Windows preview showing the meeting library, recording controls and model selector](website/static/img/desktop.png)

## Run the Windows preview

Install Git, Python 3.12 on `PATH`, Node.js 24 with npm and [WebView2](https://developer.microsoft.com/microsoft-edge/webview2/). In PowerShell:

```powershell
git clone https://github.com/wbaxterh/navi-notetaker.git
cd navi-notetaker
.\Start.cmd
```

First launch installs dependencies and builds the interface. To try it without a microphone, choose **Import**, select **Transcript** and paste:

```text
[00:12] Jo: We agreed to run the pilot on Friday.
[00:28] Sam: I will send the invitations.
```

Open **Highlights** to check the decision against the transcript. Review Sam's suggested task in **To-dos**. For a recording, download **Whisper small** in Settings first and get permission from the participants.

## What happens to your meeting?

| Step | Where it runs |
|---|---|
| Join | Open a Teams, Google Meet, Zoom or Proton Meet invitation in your browser or meeting app. |
| Capture | Record the microphone and optionally computer playback. Import [Fellow, Granola or Otter exports](website/docs/imports.md) instead of recording. |
| Review | Whisper transcribes locally. Search notes, check timestamps, edit tasks and export a Markdown recap. |
| Ask a question | Use local Ollama or explicitly choose a [cloud provider](website/docs/models.md). Cloud requests send the transcript after confirmation. |

Audio and notes stay in ordinary files under `%LOCALAPPDATA%\MeetingNotesPersonal` on Windows. Navi retains recordings and does not encrypt the library. See [storage, backups and deletion](website/docs/privacy.md).

## Platform roadmap

| Platform | What you can try | Next milestone |
|---|---|---|
| Windows | React preview via WebView2 | [Clean NSIS installation #3](https://github.com/wbaxterh/navi-notetaker/issues/3) |
| macOS | Development target | [Apple Silicon DMG, permissions and loopback #1](https://github.com/wbaxterh/navi-notetaker/issues/1) |
| Linux | Engine exercised on Ubuntu under WSL | [Ubuntu 24.04 package, PipeWire and Wayland #2](https://github.com/wbaxterh/navi-notetaker/issues/2) |

## Develop

The [React workspace](src/main.tsx) talks to the [Python engine](bridge.py) through WebView2 or a Tauri 2 child process. See the [architecture](website/docs/architecture.md), [native build instructions](website/docs/start.md) and [verification matrix](website/docs/verification.md).

```mermaid
flowchart LR
  React --> WebView2 --> Python
  React --> Tauri --> Python
  Python --> Whisper
  Python --> Library[Local files]
  Python --> Ollama
  Python -->|After confirmation| Cloud[Selected cloud provider]
```

After setup, activate `.venv` and run:

```sh
python -m unittest -v test_bridge
npm run build
npm run build:webview
npx playwright install chromium webkit
npm test
```

The second build refreshes the Windows launcher. For the PokeDocs site, run `npm --prefix website ci`, `npm --prefix website run build` and `npm --prefix website run check` from the repository root.

## Community and license

[Open an issue](https://github.com/wbaxterh/navi-notetaker/issues/new/choose) with fictional meeting data. [Report vulnerabilities privately](SECURITY.md). Read the [contributing guide](CONTRIBUTING.md) and [code of conduct](CODE_OF_CONDUCT.md).

Licensed under [Apache 2.0](LICENSE). [Chakra Petch](ChakraPetch-OFL.txt) and [Cinzel Decorative](CinzelDecorative-OFL.txt) retain their SIL Open Font Licenses.
