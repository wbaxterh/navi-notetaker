"""Import and join dialogs for the Windows desktop app."""
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText

import engine
import transfer
from theme import INK, JADE, MUTED, PALE, WHITE, button, control, enable


def mic_platform(names):
    for name in names:
        if engine.TeamsWatch.matches(name):
            return "Teams"
        if name.lower() in ("zoom.exe", "cpthost.exe"):
            return "Zoom"
        if name.lower() in ("proton meet.exe", "protonmeet.exe"):
            return "Proton Meet"
    return ""


def dialog(app, title):
    win = tk.Toplevel(app, bg=WHITE, padx=22, pady=18)
    win.title(title + "   /   Navi")
    win.transient(app)
    win.resizable(False, False)
    win.grab_set()
    win.bind("<Escape>", lambda _: win.destroy())
    tk.Label(win, text=title, bg=WHITE, fg=INK, font=app.display).pack(anchor="w")
    return win


def hint(win, text):
    tk.Label(win, text=text, bg=WHITE, fg=MUTED, justify="left",
             wraplength=455).pack(anchor="w", pady=9)


def join_dialog(app):
    win = dialog(app, "Join meeting")
    hint(win, "Paste an invite or link from Teams, Google Meet, Zoom or Proton Meet.")
    invite = ScrolledText(win, height=4, width=56, wrap="word", fg=INK)
    invite.pack(fill="x")
    invite.focus_set()
    label = tk.StringVar(value="Waiting for a meeting link")
    tk.Label(win, textvariable=label, bg=WHITE, fg=JADE, font=app.mono).pack(anchor="w", pady=(10, 0))
    hint(win, "Opens in your browser or meeting app. For recording, confirm in Navi after joining. "
         "Click Stop in Navi when the meeting ends.")

    def parse():
        return transfer.invitation(invite.get("1.0", "end-1c"))

    def launch(record):
        try:
            platform, link = parse()
            os.startfile(link)
        except (OSError, ValueError) as exc:
            messagebox.showerror("Join meeting", str(exc), parent=win)
            return
        win.destroy()
        if record and not app.recorder:
            app.record(platform=platform)

    row = tk.Frame(win, bg=WHITE)
    row.pack(fill="x")
    join = button(row, "Open meeting", lambda: launch(False))
    capture = button(row, "Open & record", lambda: launch(True), JADE, "right")

    def changed(_=None):
        invite.edit_modified(False)
        try:
            name, _ = parse()
        except ValueError:
            name = ""
        label.set(name or "Paste a supported HTTPS meeting link")
        enable(join, bool(name), fill=PALE)
        enable(capture, bool(name) and not app.recorder)

    invite.bind("<<Modified>>", changed)
    changed()
    return win


def import_dialog(app):
    win = dialog(app, "Import meetings")
    hint(win, "Fellow: export a Word document.   Otter: export TXT, DOCX or SRT.\n"
         "Granola: Settings > Profile > Generate CSV.\n"
         "You can also import Markdown, VTT or copied text.")
    kind = ttk.Combobox(win, values=("Auto", "Notes", "Transcript"), state="readonly")
    kind.current(0)
    kind.pack(fill="x")
    hint(win, "Auto treats plain text as a transcript and untimed Word or Markdown files as notes. "
         "CSV and captions use their own fields.")

    def submit(paths=(), pasted=None):
        if app.busy or app.recorder:
            messagebox.showinfo("Import", "Finish recording or processing first.", parent=win)
            return
        mode = kind.get()
        win.destroy()
        app.busy += 1
        app.controls()
        app.status.set("Importing meetings locally...")
        task = app.worker.submit(transfer.import_batch, paths, mode, pasted)

        def finish():
            if not task.done():
                app.after(100, finish)
                return
            app.busy -= 1
            app.controls()
            try:
                added, duplicates, errors = task.result()
            except Exception as exc:
                app.refresh()
                app.status.set("Import interrupted")
                messagebox.showerror("Import", str(exc), parent=app)
                return
            if added and not app.recorder:
                app.query.set("")
                app.show(added[-1])
            app.refresh()
            result = f"Meetings imported: {len(added)}   /   Duplicates skipped: {duplicates}"
            app.status.set(result)
            if errors:
                messagebox.showwarning("Import", result + f"\n{len(errors)} issues:\n" +
                                       "\n".join(errors[:5]), parent=app)
        app.after(100, finish)

    def choose():
        paths = filedialog.askopenfilenames(parent=win, title="Choose meeting exports",
                                            filetypes=[("Meeting exports", "*.csv *.docx *.md *.txt *.vtt *.srt")])
        if paths:
            submit(paths)

    def audio():
        win.destroy()
        app.import_file()

    row = tk.Frame(win, bg=WHITE)
    row.pack(fill="x")
    button(row, "Choose export files", choose, JADE)
    button(row, "Import recording", audio, side="right")
    ttk.Separator(win).pack(fill="x", pady=15)
    tk.Label(win, text="Or paste a meeting", bg=WHITE, fg=INK, font=app.mono).pack(anchor="w")
    title = ttk.Entry(win)
    title.pack(fill="x", pady=7)
    text = ScrolledText(win, height=6, width=56, wrap="word", fg=INK)
    text.pack(fill="x")

    def paste():
        body = text.get("1.0", "end-1c").strip()
        if not body:
            text.focus_set()
            return
        name = title.get().strip() or body.splitlines()[0][:80]
        notes = kind.get() != "Transcript"
        submit(pasted=(name, body if notes else "", "" if notes else body, ""))

    hint(win, "Optional title above. Pasted text goes to My notes unless you select Transcript.")
    control(win, "Import pasted text", paste, JADE).pack(anchor="e")
    return win
