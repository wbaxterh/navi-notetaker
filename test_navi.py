import tempfile
import unittest
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import app
import engine
import models
import notebook
import transfer
import connections


class NaviTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        config = patch.multiple(engine, ROOT=self.root, LIBRARY=self.root / "library", AUTO_TEAMS=self.root / "auto")
        config.start()
        self.addCleanup(config.stop)
        self.ui = app.Navi()
        self.addCleanup(self.ui.destroy)
        self.addCleanup(self.ui.worker.shutdown)
        self.ui.withdraw()

    def test_notes_survive_fast_switch_and_regeneration(self):
        first = self.ui.new("Design")
        self.ui.views[3].insert("1.0", "Draft agenda")
        second = self.ui.new("Engineering")
        self.assertEqual(notebook.read(first / "notes.md"), "Draft agenda")
        self.assertFalse((second / "notes.md").exists())
        with patch.object(engine, "ask_claude", return_value="New summary"):
            engine.summarize(first)
        self.ui.show(first)
        self.assertEqual(self.ui.views[3].get("1.0", "end-1c"), "Draft agenda")

    def test_bulk_import_preserves_fields_and_edits(self):
        csv = self.root / "granola.csv"
        csv.write_text('Note Title,Note Summary,Transcript,Notes\n'
                       'Design,"Review, Friday","Alex  0:14\nWe agreed to ship.",Sketch\n'
                       'Planning,No changes,,\n', encoding="utf-8-sig")
        added, skipped, errors = transfer.import_batch([csv], "Auto")
        self.assertEqual((len(added), skipped, errors), (2, 0, []))
        first, second = added
        self.assertEqual(notebook.read(first / "summary.md"), "Review, Friday")
        self.assertEqual(notebook.read(first / "notes.md"), "Sketch")
        self.assertIn("[00:14] Alex: We agreed", notebook.read(first / "highlights.txt"))
        self.ui.show(second)
        self.assertEqual(self.ui.tabs.index("current"), 1)
        self.assertEqual(self.ui.summarizer["state"], "disabled")
        engine.save(first / "notes.md", "Local change")
        self.assertEqual(transfer.import_batch([csv], "Auto"), ([], 2, []))
        self.assertEqual(notebook.read(first / "notes.md"), "Local change")

    def test_word_and_timed_captions_with_bad_file(self):
        word = self.root / "Fellow.docx"
        with ZipFile(word, "w") as doc:
            doc.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/'
                         'wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Agenda</w:t></w:r></w:p>'
                         '</w:body></w:document>')
        srt = self.root / "Otter.srt"
        srt.write_text("1\n01:00:12,000 --> 01:00:14,000\nHello\nthere")
        vtt = self.root / "Teams.vtt"
        vtt.write_text("WEBVTT\n\ncue1\n00:02.300 --> 00:05.500\n<v Pat>Yes &amp; no</v>")
        added, _, errors = transfer.import_batch([word, self.root/"missing.txt", srt, vtt], "Auto")
        self.assertEqual(len(errors), 1)
        self.assertEqual(notebook.read(added[0]/"notes.md"), "Agenda")
        self.assertEqual(notebook.read(added[1]/"transcript.txt"), "[60:12] Hello there")
        self.assertEqual(notebook.read(added[2]/"transcript.txt"), "[00:02] Pat: Yes & no")

    def test_invitation_links_and_local_capture(self):
        for name, url in (("Teams", "https://teams.microsoft.com/l/meetup-join/19%3Aabc/0?context=x"),
                          ("Google Meet", "https://meet.google.com/abc-defg-hij"),
                          ("Zoom", "https://us02web.zoom.us/j/123?pwd=abc&x=1"),
                          ("Proton Meet", "https://meet.proton.me/join/id#key")):
            self.assertEqual(transfer.invitation(f"Join here: <{url}>"), (name, url))
        for invalid in ("https://zoom.us.evil.example/j/1", "https://meet.google.com@other.example/a",
                        "file:///test", "https://other.example/"):
            with self.assertRaises(ValueError):
                transfer.invitation(invalid)
        self.assertEqual(connections.mic_platform({"Zoom.exe"}), "Zoom")
        with patch.object(app.messagebox, "askokcancel", return_value=True), patch.object(engine, "Recorder") as recorder:
            self.ui.record(platform="Proton Meet")
            recorder.return_value.start.assert_called_once_with(False)
            self.assertTrue(notebook.read(self.ui.current/"title.txt").startswith("Proton Meet"))

    def test_action_and_export_boundaries(self):
        folder = self.ui.new("Review")
        engine.save(folder / "transcript.txt", "Private recording")
        engine.save(folder / "questions.md", "Private question")
        notebook.update(folder, "Ship it", "Jamie", "Friday")
        self.ui.load_actions()
        self.ui.tree.focus(self.ui.tree.get_children()[0])
        self.ui.toggle_action()
        self.assertEqual(notebook.recap(folder), "# Review\n\n## Actions\n\n- [x] Ship it | Jamie | Friday\n")
        self.ui.toggle_action()
        self.assertFalse(notebook.actions(folder)[0]["done"])

    def test_teams_can_start_during_processing_without_touching_real_audio(self):
        self.ui.auto.set(True)
        self.ui.busy = 1
        self.ui.teams.since = 0
        with patch.object(engine, "active_mics", return_value={"MSTeams_8wekyb3d8bbwe"}), \
                patch.object(engine, "Recorder") as recorder:
            self.ui.detect()
            self.ui.detect()
            recorder.return_value.start.assert_called_once_with(False)
            self.assertTrue(self.ui.teams_recording)

    def test_wrong_profile_fails_before_inference(self):
        with patch.object(engine, "claude", return_value=("claude", {})), \
                patch.object(engine.subprocess, "run") as run:
            run.return_value.returncode = 0
            run.return_value.stdout = '{"loggedIn":true,"authMethod":"claude.ai","subscriptionType":"team"}'
            with self.assertRaisesRegex(RuntimeError, "Nothing sent"):
                engine.ask(self.root, "Who owns the report?")
            run.assert_called_once()
            self.assertEqual(run.call_args.kwargs["input"], "")

    def test_one_claude_listener_until_login_exits(self):
        with patch.object(engine, "_claude_login", None), \
                patch.object(engine, "claude", return_value=("claude", {})), \
                patch.object(engine.subprocess, "Popen") as launch:
            first = models.connect("Claude", "sonnet", email="personal@example.org")
            self.assertEqual(launch.call_args.args[0][-2:], ["--email", "personal@example.org"])
            first.poll.return_value = None
            self.assertIs(models.connect("Claude", "opus"), first)
            launch.assert_called_once()
            first.poll.return_value = 1
            models.connect("Claude", "sonnet")
            self.assertEqual(launch.call_count, 2)

    def test_local_choice_never_uses_an_ollama_cloud_alias(self):
        folder = self.ui.new("Offline")
        engine.save(folder / "transcript.txt", "Private")
        with patch.object(models, "request", return_value={"models": [
                {"name": "qwen3:4b", "size": 2000000, "remote_host": "remote"}]}) as request:
            with self.assertRaisesRegex(RuntimeError, "No cloud request"):
                models.process(folder, models.DEFAULT)
            request.assert_called_once_with(models.OLLAMA + "/api/tags", timeout=1)

    def test_model_choice_scopes_questions_and_summaries(self):
        folder = self.ui.new("Planning")
        engine.save(folder / "transcript.txt", "[00:03] Mic: Tuesday")
        engine.save(folder / "notes.md", "Private notes")
        choice = ("Claude", "haiku", "")
        with patch.object(engine, "ask_claude", return_value="Tuesday [00:03]") as call:
            models.process(folder, choice, "When?")
            call.assert_called_once_with(folder, "When?", "haiku")
            models.process(folder, choice)
            call.assert_called_with(folder, None, "haiku")
        self.assertIn("When?", notebook.read(folder / "questions.md"))
        self.assertNotIn("When?", notebook.read(folder / "summary.md"))
        self.assertNotIn("Private notes", str(engine.meeting_prompt(folder, "When?")))

    def test_codex_device_login_is_isolated_and_reused(self):
        with patch.object(models, "_codex_login", None), \
                patch.object(models, "executable", return_value="codex.exe"), \
                patch.object(models.subprocess, "Popen") as launch:
            process = models.connect("ChatGPT", "default", device=True)
            process.poll.return_value = None
            self.assertIs(models.connect("ChatGPT", "default"), process)
            launch.assert_called_once()
            self.assertEqual(launch.call_args.args[0][1:], ["login", "--device-auth"])
            self.assertEqual(launch.call_args.kwargs["env"]["CODEX_HOME"], str(self.root / "personal-codex"))
            self.assertNotIn("CODEX_HOME", models.cli("ChatGPT", "pc")[1])

    def test_codex_never_falls_back_to_another_profile(self):
        folder = self.ui.new("Private")
        engine.save(folder / "transcript.txt", "Private")
        with patch.object(models, "executable", return_value="codex.exe"), \
                patch.object(models.subprocess, "run") as run:
            run.return_value.returncode = 0
            run.return_value.stderr = "Logged in using an API key"
            run.return_value.stdout = ""
            with self.assertRaisesRegex(RuntimeError, "Nothing sent"):
                models.generate(folder, ("ChatGPT", "default", "pc"))
            run.assert_called_once()
            self.assertNotIn("CODEX_HOME", run.call_args.kwargs["env"])

    def test_custom_model_survives_provider_switch_and_reopening_picker(self):
        with patch.object(models, "installed", return_value=["qwen3:4b"]), \
                patch.object(models, "codex_status", side_effect=lambda p: "connected" if p else "signed out"), \
                patch.object(models, "executable", return_value="codex.exe"):
            picker = app.Picker(self.ui)
            picker.listing.selection_set("ChatGPT")
            picker.changed()
            picker.model.set("custom-model")
            picker.listing.selection_set("Ollama")
            picker.changed()
            self.assertEqual(self.ui.choice, models.DEFAULT)
            picker.listing.selection_set("ChatGPT")
            picker.changed()
            self.assertEqual(picker.model.get(), "custom-model")
            self.assertTrue(picker.use["state"] == "disabled")
            picker.pc.set(True)
            picker.check_profile()
            picker.check.result(timeout=2)
            picker.after_cancel(picker.timer)
            picker.finish_check()
            picker.apply()
            self.assertEqual(models.selected(), ("ChatGPT", "custom-model", "pc"))
            self.assertIn("custom-model", self.ui.model_button["text"])
            reopened = app.Picker(self.ui)
            self.assertTrue(reopened.pc.get())
            self.assertEqual(reopened.model.get(), "custom-model")
            self.assertIn("custom-model", reopened.model["values"])
            reopened.destroy()

    def test_companion_can_be_hidden_and_restored(self):
        self.ui.toggle_sprite()
        self.assertIsNotNone(self.ui.sprite)
        self.ui.hide_sprite()
        self.assertTrue(self.ui.sprite_off.exists())
        self.assertIsNone(self.ui.sprite)
        self.ui.floating.set(True)
        self.ui.toggle_sprite()
        self.assertFalse(self.ui.sprite_off.exists())
        self.assertIsNone(self.ui.recorder)

    def test_click_opens_todos_drag_only_moves_and_tips_mute(self):
        self.ui.toggle_sprite()
        sprite = self.ui.sprite
        event = SimpleNamespace(x=60, y=50, x_root=300, y_root=300)
        sprite.grab_sprite(event)
        sprite.drag(SimpleNamespace(x=76, y=50, x_root=316, y_root=300))
        sprite.remember(event)
        self.assertIsNone(self.ui.todo_window)
        sprite.grab_sprite(event)
        sprite.remember(event)
        self.assertTrue(self.ui.todo_window.winfo_exists())
        sprite.tips.set(False)
        sprite.change_tips()
        self.ui.hide_sprite()
        self.ui.floating.set(True)
        self.ui.toggle_sprite()
        self.assertFalse(self.ui.sprite.tips.get())
        self.assertIsNone(self.ui.sprite.tip_timer)

    def test_suggested_followup_only_exported_after_acceptance(self):
        folder = self.ui.new("Demo")
        line = "[02:30] Mic: I will send Jamie the proposal."
        engine.save(folder / "highlights.txt", engine.highlights(line + "\n[03:12] System: What time?"))
        self.assertEqual(list(notebook.suggestions(folder, [])), [line])
        self.assertEqual(notebook.recap(folder), "")
        self.ui.all_actions()

        def click(label):
            for bar in self.ui.todo_window.winfo_children():
                for child in bar.winfo_children():
                    if child.winfo_class() == "Button" and child["text"] == label:
                        child.invoke()
                        return
            self.fail(f"No {label} button")

        click("Add to-do")
        self.assertIn("- [ ] " + line, notebook.recap(folder))
        click("Mark done")
        self.assertIn("- [x] " + line, notebook.recap(folder))
        self.assertEqual(list(notebook.suggestions(folder, notebook.actions(folder))), [])


if __name__ == "__main__":
    unittest.main()
