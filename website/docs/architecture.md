---
title: Architecture
description: How React, the desktop hosts and the Python engine share one local meeting library.
---

The React interface calls a small set of operations in `src/host.ts`. Both desktop hosts dispatch to `Desktop.handle` in `bridge.py`. Browser development alone does not supply a desktop bridge.

```mermaid
flowchart TD
  UI[React workspace] --> W[Windows WebView2]
  UI --> T[Tauri 2]
  W -->|Python calls| E[Python engine]
  T -->|JSON over private pipes| E
  E --> M[Meeting folders]
  E --> S[Whisper on CPU]
  E --> L[Local Ollama]
  E -->|Confirmed request| P[Selected provider CLI]
```

## Where to change behavior

| Path | Responsibility |
|---|---|
| `src/main.tsx`, `src/Panels.tsx` | Workspace, autosave, to-dos, settings and model selection |
| `src/Orb.tsx` | Three.js companion and reminders |
| `desktop.py`, `src-tauri/src/main.rs` | WebView2 launcher and native shell |
| `bridge.py` | Meeting IDs, background work and command dispatch |
| `engine.py` | Audio capture, Whisper, timestamped highlights and Claude sign-in |
| `models.py` | Provider profiles, validation and inference |
| `transfer.py`, `notebook.py` | Imports, invitations, editable tasks and export |

The original Tk interface in `app.py` remains for regression checks. The Windows source launcher uses React. Both use the same meeting folders.
