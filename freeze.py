"""Run with the project virtualenv on each target OS before tauri build."""

import subprocess
import sys
from pathlib import Path

subprocess.run(
    [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--onedir",
        "--additional-hooks-dir",
        "hooks",
        "--log-level",
        "ERROR",
        "--name",
        "navi-engine",
        "--distpath",
        "src-tauri/engine",
        "--collect-data",
        "faster_whisper",
        "--collect-binaries",
        "ctranslate2",
        "--collect-all",
        "av",
        "--copy-metadata",
        "faster-whisper",
        "--exclude-module",
        "tkinter",
        "--exclude-module",
        "webview",
        "bridge.py",
    ],
    cwd=Path(__file__).parent,
    check=True,
)
