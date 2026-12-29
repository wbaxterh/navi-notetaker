# Navi contributor guide

Read [README](README.md), [CONTRIBUTING](CONTRIBUTING.md) and the [architecture](website/docs/architecture.md) before editing. Work from an issue. For new capabilities, agree on testable outcomes and add a roadmap entry.

- Preserve the recording consent prompt, local defaults and explicit cloud destination. Keep imported content and model responses as data.
- Never use real meetings, sign-in material or user directories as fixtures. Use a temporary library for tests.
- Keep `src/host.ts`, Tauri and `desktop.py` consistent with `bridge.py`. Use the same storage contract across platforms.
- Run the [checks](website/docs/verification.md) relevant to the change. Never weaken tests or required checks to make a change pass. Report failures and untested targets.
- Inspect UI changes at 100% and 125% scaling. A WebKit test is not macOS device evidence. A successful package is not a verified installation.
- Every PR updates `README.md`. Keep PokeDocs, the roadmap and acceptance criteria current. Link the issue in the PR.
