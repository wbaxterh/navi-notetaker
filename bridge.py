"""Private, line-delimited JSON transport for the desktop process."""

import json
import os
import shutil
import subprocess
import sys
import time
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import engine
import models
import notebook
import transfer
from notebook import read


def meeting(key):
    path = engine.LIBRARY / key
    if (
        not key
        or key != path.name
        or path.resolve().parent != engine.LIBRARY.resolve()
        or not path.is_dir()
    ):
        raise ValueError("Unknown meeting.")
    return path


def new(title):
    folder = engine.LIBRARY / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    folder.mkdir()
    engine.save(folder / "title.txt", title)
    return folder


def library(query=""):
    result = []
    for folder in sorted(engine.LIBRARY.iterdir(), reverse=True):
        if not folder.is_dir() or folder.is_symlink():
            continue
        title = read(folder / "title.txt") or folder.name
        if (
            query
            and query.casefold() not in title.casefold()
            and not any(
                query.casefold() in read(folder / name).casefold()
                for name in ("notes.md", "transcript.txt", "summary.md", "questions.md", "actions.json")
            )
        ):
            continue
        rows = notebook.actions(folder)
        result.append(
            {
                "id": folder.name,
                "title": title,
                "tasks": rows,
                "suggestions": list(notebook.suggestions(folder, rows)),
                "date": folder.stat().st_mtime * 1000,
            }
        )
    return result


def monitor_devices():
    if os.name == "nt":
        return []
    import sounddevice as sd

    return [d["name"] for d in sd.query_devices() if d["max_input_channels"]]


def open_external(url):
    if os.name == "nt":
        os.startfile(str(url))
    elif isinstance(url, Path):
        subprocess.Popen(
            ["open" if sys.platform == "darwin" else "xdg-open", str(url)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
        )
    elif not webbrowser.open(url):
        raise RuntimeError("Could not open your browser.")


class Desktop:
    def __init__(self):
        engine.LIBRARY.mkdir(parents=True, exist_ok=True)
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.jobs = []
        self.rec = None
        self.logins = {}
        self.teams = engine.TeamsWatch()
        self.automatic = False
        self.seen = set()
        self.settings = {"mic": os.name != "nt", "monitor": "", "watch": False, "style": "planet"}
        self.settings.update(json.loads(read(engine.ROOT / "desktop.json") or "{}"))
        self.settings.update(
            auto=engine.AUTO_TEAMS.exists() and os.name == "nt",
            floating=not (engine.ROOT / "hide-companion.enabled").exists(),
            tips=not (engine.ROOT / "companion-tips-off.enabled").exists(),
            style=read(engine.ROOT / "companion-style.txt").strip() or self.settings["style"],
        )

    def configure(self, changes):
        self.settings.update({k: v for k, v in changes.items() if k in self.settings})
        for file, enabled in [
            (engine.AUTO_TEAMS, self.settings["auto"]),
            (engine.ROOT / "hide-companion.enabled", not self.settings["floating"]),
            (engine.ROOT / "companion-tips-off.enabled", not self.settings["tips"]),
        ]:
            file.touch() if enabled else file.unlink(missing_ok=True)
        engine.save(engine.ROOT / "desktop.json", json.dumps(self.settings))
        engine.save(engine.ROOT / "companion-style.txt", self.settings["style"])
        if not self.settings["auto"]:
            self.teams = engine.TeamsWatch()
            if self.automatic:
                self.stop()
        return self.settings

    def background(self, label, folder, fn, *args):
        self.jobs.append((label, folder, self.pool.submit(fn, *args)))

    def record(self, platform, automatic=False):
        if self.rec:
            raise ValueError("Already recording.")
        title = (platform + "   " if platform else "") + datetime.now().strftime("%b %d, %Y   %H:%M")
        folder = new(title)
        try:
            recorder = engine.Recorder(folder)
            monitor = None
            if os.name != "nt" and not self.settings["mic"]:
                import sounddevice as sd

                monitor = next(
                    (
                        d["index"]
                        for d in sd.query_devices()
                        if d["name"] == self.settings["monitor"] and d["max_input_channels"]
                    ),
                    None,
                )
            recorder.start(False if automatic else self.settings["mic"], monitor)
        except Exception:
            shutil.rmtree(folder, ignore_errors=True)
            raise
        self.rec = recorder
        self.automatic = automatic
        return folder.name

    def stop(self):
        recorder = self.rec
        if not recorder:
            return
        recorder.stop()
        self.rec = None
        self.automatic = False
        self.background("Transcribing locally", recorder.folder, engine.transcribe, recorder.folder)
        if recorder.error:
            raise RuntimeError(recorder.error)

    def status(self):
        result = {"busy": "", "recording": None}
        if self.jobs and self.jobs[0][2].done():
            label, folder, future = self.jobs.pop(0)
            try:
                value = future.result()
                result["finished"] = {"label": label, "id": folder.name if folder else "", "value": value}
            except Exception as exc:  # noqa: BLE001 - return worker failures to the desktop
                result["failure"] = str(exc) or "Processing failed."
        if self.jobs:
            result["busy"] = self.jobs[0][0]
        if self.rec:
            r = self.rec
            try:
                if not r.healthy():
                    r.error = "Recording device disconnected."
            except OSError as exc:
                r.error = str(exc)
            if r.error:
                self.stop()
            else:
                result["recording"] = {
                    "id": r.folder.name,
                    "paused": r.paused,
                    "levels": r.levels.copy(),
                    "elapsed": engine.timestamp((r.paused_at if r.paused else time.monotonic()) - r.origin),
                }
        return result

    def detect(self):
        active = engine.active_mics() - {"python.exe", "pythonw.exe", "navi-engine.exe"}
        if self.settings["auto"]:
            action = self.teams.poll(active, time.monotonic(), not self.rec)
            if action == "start":
                return {"id": self.record("Teams", True)}
            if action == "stop" and self.automatic:
                self.stop()
            active = {app for app in active if not self.teams.matches(app)}
        fresh = active - self.seen
        self.seen = active
        if self.settings["watch"] and fresh and not self.rec:
            return {"prompt": "Zoom" if "zoom.exe" in fresh else "Call"}

    def account(self, provider, profile):
        process = self.logins.get(provider)
        if process and process.poll() is None:
            return {"status": "Connecting", "instructions": getattr(process, "instructions", "")}
        if not models.executable(provider):
            return {"status": "Setup required"}
        if provider == "Claude":
            return {"status": engine.claude_plan()}
        if provider == "ChatGPT":
            return {"status": models.codex_status(profile)}
        return {"status": "Available", "installed": models.installed() if provider == "Ollama" else []}

    def handle(self, req):
        op = req["op"]
        if op == "init":
            return {
                "platform": sys.platform,
                "settings": self.settings,
                "choice": models.selected(),
                "providers": models.PROVIDERS,
                "options": models.OPTIONS,
                "items": library(),
            }
        if op == "settings":
            return self.configure(req["changes"])
        if op == "monitors":
            return monitor_devices()
        if op == "list":
            return library(req.get("query", ""))
        if op == "status":
            return self.status()
        if op == "canClose":
            return {"recording": bool(self.rec), "busy": bool(self.jobs)}
        if op == "detect":
            return self.detect()
        if op == "record":
            return self.record(req.get("platform", ""))
        if op == "stop":
            return self.stop()
        if op == "pause" and self.rec:
            return self.rec.toggle()
        if op == "new":
            return new(req["title"].strip() or "Untitled meeting").name
        if op == "join":
            platform, link = transfer.invitation(req["invite"])
            open_external(link)
            return platform
        if op == "import":

            def batch():
                added, skipped, errors = transfer.import_batch(req["paths"], req["kind"], req.get("pasted"))
                return {
                    "count": len(added),
                    "skipped": skipped,
                    "errors": errors[:5],
                    "id": added[-1].name if added else "",
                }

            return self.background("Importing meetings", None, batch)
        if op == "media":
            path = Path(req["path"])
            if path.suffix.lower() not in {
                ".wav",
                ".mp3",
                ".mp4",
                ".m4a",
                ".webm",
                ".ogg",
                ".flac",
                ".mkv",
                ".mov",
            }:
                raise ValueError("Unsupported recording format.")
            folder = new(path.stem)

            def media():
                shutil.copyfile(path, folder / ("Import" + path.suffix))
                engine.transcribe(folder)

            self.background("Importing recording", folder, media)
            return folder.name
        if op == "whisper":

            def download():
                from faster_whisper.utils import download_model

                download_model("small")

            return self.background("Downloading Whisper small", None, download)
        if op in ("login", "account", "cancelLogin", "guide", "model"):
            provider = req["provider"]
            profile = req.get("profile", "")
            if op == "guide":
                return open_external(models.GUIDES[provider])
            if op == "login":
                if provider not in self.logins or self.logins[provider].poll() is not None:
                    self.logins[provider] = models.connect(
                        provider, req["model"], email=req.get("email", ""), device=req.get("device", False)
                    )
                return
            if op == "cancelLogin":
                process = self.logins.get(provider)
                if process and process.poll() is None:
                    process.terminate()
                return
            account = self.account(provider, profile)
            if op == "account":
                return account
            choice = models.validate(provider, req["model"], profile)
            if account["status"] != {"Claude": "max", "ChatGPT": "connected"}.get(provider, "Available"):
                raise ValueError("Finish account setup first.")
            if provider == "Ollama" and choice[1] not in account["installed"]:
                raise ValueError("Download this local model first.")
            engine.save(engine.ROOT / "model.json", json.dumps(choice))
            return choice
        folder = meeting(req["id"])
        if op == "read":
            return {
                "notes": read(folder / "notes.md"),
                "transcript": read(folder / "transcript.txt"),
                "summary": read(folder / "summary.md"),
                "highlights": read(folder / "highlights.txt"),
                "questions": read(folder / "questions.md"),
                "media": any(p.stem in ("Mic", "System", "Import") for p in folder.iterdir()),
            }
        if op in ("notes", "rename"):
            engine.save(folder / ("notes.md" if op == "notes" else "title.txt"), req["text"])
            return
        if op == "task":
            return notebook.update(folder, **req["task"])
        if op == "dismiss":
            path = folder / "dismissed.txt"
            return engine.save(path, read(path) + req["text"] + "\n")
        if op == "export":
            path = Path(req["path"])
            if path.suffix.lower() != ".md":
                raise ValueError("Choose a Markdown (.md) file.")
            contents = notebook.recap(folder)
            if not contents:
                raise ValueError("Add notes, a summary or tasks before exporting.")
            path.write_text(contents, encoding="utf-8")
            return
        if op == "folder":
            return open_external(folder)
        if self.rec or self.jobs:
            raise ValueError("Finish recording or processing first.")
        if op == "transcribe":
            return self.background("Transcribing locally", folder, engine.transcribe, folder)
        if op == "generate":
            choice = models.selected()
            if tuple(req["choice"]) != choice:
                raise ValueError("Model changed. Select it again.")
            question = req.get("question") or None
            return self.background(
                "Answering" if question else "Summarizing", folder, models.process, folder, choice, question
            )
        raise ValueError("Unsupported operation.")

    def close(self):
        if self.rec:
            self.rec.stop()
        self.pool.shutdown()


if __name__ == "__main__":
    import multiprocessing

    multiprocessing.freeze_support()
    sys.stdin.reconfigure(encoding="utf-8")
    output, sys.stdout = sys.stdout, sys.stderr
    service = Desktop()
    try:
        for line in sys.stdin:
            try:
                request = json.loads(line)
                if request.get("op") == "quit":
                    break
                response = json.dumps({"data": service.handle(request)})
            except Exception as error:  # noqa: BLE001 - keep serving after a failed request
                response = json.dumps({"error": str(error)})
            print(response, file=output, flush=True)
    finally:
        service.close()
