import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import bridge
import engine


class DesktopTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        paths = patch.multiple(engine, ROOT=root, LIBRARY=root / "meetings", AUTO_TEAMS=root / "auto")
        paths.start()
        self.addCleanup(paths.stop)
        self.app = bridge.Desktop()
        self.addCleanup(self.app.close)

    def send(self, op, **fields):
        return self.app.handle({"op": op, **fields})

    def test_legacy_library_round_trip(self):
        folder = engine.LIBRARY / "20260101-121212-123456"
        folder.mkdir()
        engine.save(folder / "title.txt", "Review")
        engine.save(folder / "notes.md", "Existing notes")
        engine.save(folder / "transcript.txt", "Private transcript")
        self.assertEqual(self.send("init")["items"][0]["id"], folder.name)
        self.assertEqual(self.send("read", id=folder.name)["notes"], "Existing notes")
        self.send("notes", id=folder.name, text="Updated \u2605")
        self.send("task", id=folder.name, task={"text": "Ship", "owner": "Alex"})
        self.assertEqual(self.send("list", query="alex")[0]["title"], "Review")
        path = engine.ROOT / "recap.md"
        self.send("export", id=folder.name, path=str(path))
        recap = path.read_text(encoding="utf-8")
        self.assertIn("Updated \u2605", recap)
        self.assertIn("Ship | Alex", recap)
        self.assertNotIn("Private transcript", recap)
        with self.assertRaises(ValueError):
            self.send("notes", id="..", text="bad path")

    def test_cloud_destination_must_match(self):
        key = self.send("new", title="Test")
        with self.assertRaisesRegex(ValueError, "Model changed"):
            self.send("generate", id=key, choice=["ChatGPT", "default", "pc"])
        self.assertFalse(self.app.jobs)

    def test_import_survives_restart(self):
        self.send(
            "import", paths=[], kind="Transcript", pasted=["Design", "", "[00:01] Mic: I will test.", ""]
        )
        self.app.jobs[0][2].result(timeout=5)
        key = self.send("status")["finished"]["value"]["id"]
        self.send("settings", changes={"tips": False, "floating": False})
        other = bridge.Desktop()
        self.addCleanup(other.close)
        data = other.handle({"op": "init"})
        self.assertFalse(data["settings"]["floating"])
        self.assertEqual(data["items"][0]["id"], key)
        self.assertEqual(data["items"][0]["suggestions"], ["[00:01] Mic: I will test."])

    def test_platform_capture_and_stop(self):
        with (
            patch.object(engine, "Recorder", autospec=True) as create,
            patch.object(engine, "transcribe") as transcribe,
        ):
            recorder = create.return_value
            recorder.error = None
            key = self.send("record", platform="Zoom")
            recorder.folder = engine.LIBRARY / key
            recorder.start.assert_called_once_with(sys.platform != "win32", None)
            self.send("pause")
            recorder.toggle.assert_called_once()
            self.send("stop")
            self.app.jobs[0][2].result(timeout=5)
            transcribe.assert_called_once_with(recorder.folder)
            recorder.stop.assert_called_once()


if __name__ == "__main__":
    unittest.main()
