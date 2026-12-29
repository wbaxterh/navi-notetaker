---
title: Verification
description: Separate tested workflows, automated builds and real device results for each operating system.
---

## Preview evidence

| Surface | Evidence | Still needed |
|---|---|---|
| Windows 11 | WebView2 at 125% scaling, new note, autosave, model picker, separate companion window. Python suite: 20 tests including legacy checks. | Clean installer and live-call capture |
| Ubuntu on WSL | Four engine tests, device enumeration and synthetic microphone and playback buffers | Installed desktop, real audio and window behavior |
| macOS | Shared React workflow exercised in Playwright WebKit on Windows | Native installation, permissions, audio and companion |

The Chromium and WebKit tests use a real Python process with a temporary library. They create a note, import a transcript, accept a suggested task and search for the original note. They substitute the desktop transport. WebKit coverage does not certify macOS.

## Reproduce locally

From an activated project virtual environment after [setup](./start.md):

```bash
python -m unittest -v test_bridge
npm run build
npx playwright install chromium webkit
npm test
```

On a Windows desktop with Tk available, also run `python -m unittest -v test_navi` and `npm run build:webview`. For docs, run `npm ci`, `npm run build` and `npm run check` in `website/`.

Use [Actions](https://github.com/wbaxterh/navi-notetaker/actions) to check a specific commit. A generated installer is a candidate, not a tested release.
