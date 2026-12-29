"""Windows WebView2 host for the shared React build on PCs without Rust build access."""

import ctypes
import json
import threading
from pathlib import Path

import webview

import engine
from bridge import Desktop


class Host:
    def __init__(self):
        self._engine = Desktop()
        self._lock = threading.Lock()
        self._closing = False
        self._visible = None

    def request(self, payload):
        with self._lock:
            if self._closing:
                return None
            return self._engine.handle(payload)

    def files(self, mode):
        if mode == "export":
            return main.create_file_dialog(
                webview.FileDialog.SAVE, save_filename="Recap.md", file_types=("Markdown (*.md)",)
            )
        notes = mode == "notes"
        types = (
            ("Meeting exports (*.csv;*.md;*.txt;*.docx;*.srt;*.vtt)",)
            if notes
            else ("Recordings (*.wav;*.mp3;*.mp4;*.m4a;*.webm;*.ogg;*.flac;*.mkv;*.mov)",)
        )
        return main.create_file_dialog(webview.FileDialog.OPEN, allow_multiple=notes, file_types=types)

    def confirm(self, text):
        return main.create_confirmation_dialog("Navi", text)

    def companion(self, state):
        if self._visible != state["floating"]:
            self._visible = state["floating"]
            if self._visible:
                sprite.show()
            else:
                sprite.hide()
        if self._visible:
            sprite.run_js(f"window.receive?.({json.dumps(state)})")

    def focus(self, page):
        if page != "sync":
            main.restore()
            main.show()
        main.run_js(f"window.navigate?.({json.dumps(page)})")

    def finish(self):
        if self._closing:
            return
        self._closing = True
        threading.Timer(0.1, self._destroy).start()

    def _destroy(self):
        if sprite in webview.windows:
            try:
                (engine.ROOT / "companion-position.txt").write_text(
                    f"{sprite.x} {sprite.y}", encoding="utf-8"
                )
            except OSError:
                pass
            sprite.destroy()
        main.destroy()

    def _close(self):
        if not self._closing:
            # WinForms dispatches closing on its UI thread. Returning first lets JS flush notes.
            threading.Thread(
                target=main.run_js,
                args=("window.closeNavi ? window.closeNavi() : window.pywebview.api.finish()",),
            ).start()
            return False


if __name__ == "__main__":
    ctypes.windll.user32.SetProcessDpiAwarenessContext(-4)
    page = Path(__file__).resolve().parent / "build/webview/index.html"
    if not page.exists():
        raise SystemExit("Run npm run build:webview first.")
    host = Host()
    webview.settings["ALLOW_FILE_URLS"] = False
    try:
        x, y = map(int, (engine.ROOT / "companion-position.txt").read_text().split())
    except (OSError, ValueError):
        x, y = 60, 90
    scale = ctypes.windll.user32.GetDpiForSystem() / 96
    x = max(0, min(x, int(ctypes.windll.user32.GetSystemMetrics(0) / scale) - 184))
    y = max(0, min(y, int(ctypes.windll.user32.GetSystemMetrics(1) / scale) - 200))
    main = webview.create_window(
        "Navi Notetaker",
        page.as_uri(),
        js_api=host,
        width=1180,
        height=760,
        min_size=(840, 560),
        text_select=True,
    )
    sprite = webview.create_window(
        "Navi",
        page.as_uri() + "#companion",
        js_api=host,
        width=184,
        height=200,
        min_size=(184, 200),
        hidden=True,
        x=x,
        y=y,
        resizable=False,
        frameless=True,
        transparent=True,
        on_top=True,
        shadow=False,
        easy_drag=True,
        focus=False,
    )
    main.events.closing += host._close

    def restrict(window):
        from System import Action

        def navigating(_, args):
            if str(args.Uri).split("#")[0] != page.as_uri():
                args.Cancel = True

        def attach():
            window.native.webview.NavigationStarting += navigating
            window.native.webview.AllowExternalDrop = False

        window.native.Invoke(Action(attach))

    main.events.loaded += restrict
    sprite.events.loaded += restrict
    try:
        webview.start(gui="edgechromium", icon=str(page.parents[2] / "navi.ico"))
    finally:
        host._engine.close()
