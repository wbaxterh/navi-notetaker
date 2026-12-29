import ctypes
import os
import queue
import re
import shutil
import time
import tkinter as tk
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk
from tkinter.scrolledtext import ScrolledText

import engine
import models
import notebook
from companion import Companion
from notebook import read
from picker import Picker
import theme
import connections
from theme import GOLD, INK, JADE, MUTED, PALE, WHITE, button, control, enable

TITLE = "Navi Notetaker   /   Huber Software"
ASSETS = Path(__file__).parent
FONT_READY = ctypes.windll.gdi32.AddFontResourceExW(str(ASSETS / "CinzelDecorative-Bold.ttf"), 16, 0)
HEAD = "Cinzel Decorative" if FONT_READY else "Georgia"


class Navi(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(TITLE)
        self.iconbitmap(str(ASSETS / "navi.ico"))
        self.mark = tk.PhotoImage(file=ASSETS / "mark.png")
        self.geometry("1180x760")
        self.minsize(1000, 610)
        self.configure(bg=WHITE)
        self.option_add("*Font", "{Segoe UI} 10")
        engine.LIBRARY.mkdir(parents=True, exist_ok=True)
        self.display = (HEAD, 16, "bold")
        self.fantasy = (HEAD, 12, "bold")
        self.mono = ("Segoe UI Semibold", 10)
        self.todo_window = None
        self.choice = models.selected()
        self.sprite = None
        self.sprite_off = engine.ROOT / "hide-companion.enabled"
        self.floating = tk.BooleanVar(value=not self.sprite_off.exists())
        self.current = self.recorder = None
        self.save_timer = None
        self.action_rows = {}
        self.events = queue.Queue()
        self.worker = ThreadPoolExecutor(max_workers=1)
        self.busy = 0
        self.seen = set()
        self.query = tk.StringVar()
        self.mic_only = tk.BooleanVar()
        self.watch = tk.BooleanVar()
        self.auto = tk.BooleanVar(value=engine.AUTO_TEAMS.exists())
        self.teams = engine.TeamsWatch()
        self.teams_recording = False
        self.prompting = False
        self.status = tk.StringVar(value="Ready   /   Local transcription on this PC")
        style = ttk.Style(self)
        style.theme_use("clam")
        theme.configure(self, style)

        header = tk.Frame(self, bg=INK, padx=17, pady=15)
        header.pack(fill="x")
        tk.Label(header, image=self.mark, bg=INK).pack(side="left")
        brand = tk.Frame(header, bg=INK)
        brand.pack(side="left", padx=(7, 24))
        tk.Label(brand, text="Navi Notetaker", font=self.display,
                 fg=GOLD, bg=INK).pack(anchor="w")
        tk.Label(brand, text="Huber Software", font=("Segoe UI", 9),
                 fg="#a5d9ca", bg=INK).pack(anchor="w")
        self.capture = button(header, "Record", self.record, JADE)
        self.pause = button(header, "Pause", self.toggle)
        self.pause.config(state="disabled")
        self.pause.pack_forget()
        self.importer = button(header, "Import", lambda: connections.import_dialog(self))
        self.model_button = button(header, self.model_label(), lambda: Picker(self), side="right")
        self.model_button.configure(wraplength=290)
        button(header, "To-dos", self.all_actions, side="right")
        tk.Label(self, textvariable=self.status, anchor="w", padx=20, pady=9,
                 bg="#daeee5", fg="#20534c", font=self.mono).pack(fill="x")
        sidebar = tk.Frame(self, bg=PALE, padx=15, pady=18)
        sidebar.pack(side="left", fill="y")
        tk.Label(sidebar, text="Meetings", bg=PALE, fg=JADE,
                 font=self.fantasy).pack(anchor="w")
        control(sidebar, "Join meeting", lambda: connections.join_dialog(self), JADE).pack(fill="x", pady=(8, 0))
        tk.Entry(sidebar, textvariable=self.query, relief="flat", width=28).pack(fill="x", pady=(12, 3), ipady=6)
        tk.Label(sidebar, text="Search titles, transcripts and notes", bg=PALE,
                 fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 14))
        options = tk.Frame(sidebar, bg=PALE)
        options.pack(side="bottom", fill="x", pady=8)
        tk.Label(options, text="Settings", bg=PALE, fg=JADE,
                 font=self.fantasy).pack(anchor="w", pady=6)
        for label, value in [("Auto Teams", self.auto), ("Prompt for other calls", self.watch),
                             ("Mic only for manual recordings", self.mic_only)]:
            tk.Checkbutton(options, text=label, variable=value, **theme.colors(PALE), selectcolor=WHITE,
                           command=self.auto_changed if value is self.auto else None).pack(anchor="w")
        tk.Checkbutton(options, text="Floating Navi", variable=self.floating, **theme.colors(PALE),
                       selectcolor=WHITE, command=self.toggle_sprite).pack(anchor="w")
        self.listing = tk.Listbox(sidebar, width=30, relief="flat", bg=PALE, fg=INK,
                                 selectbackground=JADE, selectforeground=WHITE, highlightthickness=0, exportselection=False)
        self.listing.pack(fill="both", expand=True)
        self.listing.bind("<<ListboxSelect>>", self.select)
        self.query.trace_add("write", lambda *_: self.refresh())
        body = tk.Frame(self, bg=WHITE, padx=20, pady=17)
        body.pack(fill="both", expand=True)
        self.heading = tk.Label(body, text="", font=("Georgia", 17, "bold"),
                                fg=INK, bg=WHITE, anchor="w")
        self.heading.pack(fill="x")
        actions = tk.Frame(body, bg=WHITE)
        actions.pack(fill="x", pady=12)
        self.toolbar = actions
        self.summarizer = button(actions, "Summarize", self.summarize, JADE)
        self.ask_button = button(actions, "Ask Navi", self.ask, JADE)
        self.export_button = button(actions, "Export recap", self.export)
        more = tk.Menubutton(actions, text="More  ▾", relief="flat", **theme.colors(PALE), font=theme.UI,
                             padx=13, pady=7, cursor="hand2")
        more.pack(side="left", padx=3)
        self.more = tk.Menu(more, tearoff=False)
        more.configure(menu=self.more)
        self.more.add_command(label="Transcribe locally", command=self.transcribe)
        self.more.add_command(label="Rename meeting", command=self.rename)
        self.more.add_command(label="Open folder", command=lambda: os.startfile(self.current or engine.LIBRARY))
        self.tabs = ttk.Notebook(body)
        self.views = []
        for name in ("Transcript", "AI summary", "Highlights", "My notes", "Ask Navi"):
            view = ScrolledText(self.tabs, wrap="word", padx=18, pady=15, relief="flat",
                                font=("Segoe UI", 11), fg=INK, spacing3=5, width=40)
            self.tabs.add(view, text=name)
            view.tag_configure("stamp", foreground=JADE, underline=True)
            view.tag_bind("stamp", "<Button-1>", self.jump)
            view.tag_configure("heading", foreground=JADE, font=("Georgia", 13, "bold"))
            self.views.append(view)
        self.views[3].bind("<<Modified>>", self.notes_changed)
        tasks = tk.Frame(self.tabs, bg=WHITE)
        self.tabs.add(tasks, text="Actions")
        bar = tk.Frame(tasks, bg=WHITE)
        bar.pack(fill="x", pady=10)
        button(bar, "Add to-do", self.edit_action, JADE)
        button(bar, "Edit", lambda: self.edit_action(selected=True))
        button(bar, "Complete / reopen", self.toggle_action)
        self.tree = self.action_table(tasks)
        self.tree.bind("<Double-1>", lambda _: self.edit_action(selected=True))
        footer = tk.Frame(body, bg=WHITE)
        footer.pack(fill="x", side="bottom", pady=(8, 0))
        self.saved = tk.StringVar()
        tk.Label(footer, textvariable=self.saved, fg=JADE, bg=WHITE).pack(side="left")
        self.footer = footer
        button(footer, "Make to-do", self.from_selection, side="right")
        self.stamp_button = button(footer, "Add timestamp", self.add_stamp, side="right")
        self.stamp_button.pack_forget()
        self.tabs.pack(fill="both", expand=True)
        self.welcome = tk.Frame(body, bg=WHITE)
        self.welcome_icon = tk.PhotoImage(file=ASSETS / "navi.png").subsample(5)
        tk.Label(self.welcome, image=self.welcome_icon, bg=WHITE).pack(pady=(20, 12))
        tk.Label(self.welcome, text="Start your meeting notebook", bg=WHITE,
                 fg=INK, font=self.display).pack()
        tk.Label(self.welcome, text="Join a call or import notes, transcripts and recordings.\n"
                 "Your meeting library stays on this PC.",
                 bg=WHITE, fg=MUTED, font=("Segoe UI", 11), pady=13).pack()
        starter = tk.Frame(self.welcome, bg=WHITE)
        starter.pack(pady=6)
        button(starter, "Record meeting", self.record, JADE)
        button(starter, "Import", self.importer.invoke)
        self.refresh()
        self.show(self.items[0] if self.items else None)
        self.protocol("WM_DELETE_WINDOW", self.close_app)
        self.bind("<Control-r>", lambda _: self.capture.invoke())
        self.after(200, self.tick)
        self.after(3000, self.detect)
        self.sprite_start = self.after_idle(self.toggle_sprite)

    def destroy(self):
        if self.sprite_start:
            self.after_cancel(self.sprite_start)
        super().destroy()

    def hide_sprite(self):
        self.floating.set(False)
        self.toggle_sprite()

    def toggle_sprite(self):
        if self.sprite_start:
            self.after_cancel(self.sprite_start)
            self.sprite_start = None
        if self.floating.get():
            self.sprite_off.unlink(missing_ok=True)
            if self.sprite is None:
                self.sprite = Companion(self)
        elif self.sprite:
            self.sprite.destroy()
            self.sprite = None
            self.sprite_off.touch()

    def model_label(self):
        return f"{models.display_name(self.choice)}  ▾"

    def destination(self):
        provider, model, profile = self.choice
        if provider == "ChatGPT":
            provider += " via the PC's default Codex account" if profile else " via Navi's account"
        if provider == "Ollama":
            return f"Process the transcript locally with {model}."
        return f"Send the full transcript to {provider} ({model}). Plan limits or charges may apply."

    def notes_changed(self, _):
        editor = self.views[3]
        if not editor.edit_modified() or not self.current:
            return
        editor.edit_modified(False)
        if self.save_timer:
            self.after_cancel(self.save_timer)
        self.saved.set("Saving...")
        self.save_timer = self.after(400, self.flush_notes)

    def flush_notes(self):
        editor = self.views[3]
        if self.current and (self.save_timer or editor.edit_modified()):
            if self.save_timer:
                self.after_cancel(self.save_timer)
            engine.save(self.current / "notes.md", editor.get("1.0", "end-1c"))
            self.save_timer = None
            editor.edit_modified(False)
            self.saved.set("Saved on this PC")

    def add_stamp(self):
        r = self.recorder
        if not r or r.folder != self.current:
            self.saved.set("Open your active recording to timestamp a note.")
            return
        elapsed = (r.paused_at if r.paused else time.monotonic()) - r.origin
        self.tabs.select(3)
        view = self.views[3]
        view.insert("insert", f"[{engine.timestamp(elapsed)}] ")
        view.focus_set()

    def jump(self, event):
        view = event.widget
        tag = view.tag_prevrange("stamp", f"@{event.x},{event.y}+1c")
        if not tag:
            return
        transcript = self.views[0]
        start = transcript.search(view.get(*tag), "1.0", stopindex="end")
        if not start:
            self.saved.set("This timestamp isn't in the transcript.")
            return
        self.tabs.select(0)
        transcript.tag_remove("source", "1.0", "end")
        transcript.tag_configure("source", background=PALE)
        transcript.tag_add("source", start, f"{start} lineend")
        transcript.see(start)

    def action_table(self, parent):
        table = ttk.Treeview(parent, columns=("status", "action", "owner", "due"), show="headings")
        for name, label, width in [("status", "State", 90), ("action", "Follow-up", 290),
                                   ("owner", "Owner", 105), ("due", "Due", 105)]:
            table.heading(name, text=label, anchor="w")
            table.column(name, width=width, stretch=name == "action")
        scroll = ttk.Scrollbar(parent, command=table.yview)
        scroll.pack(side="right", fill="y")
        table.configure(yscrollcommand=scroll.set)
        table.pack(fill="both", expand=True)
        return table

    def load_actions(self):
        self.tree.delete(*self.tree.get_children())
        self.action_rows.clear()
        if self.current:
            for row in notebook.actions(self.current):
                key = row["key"]
                self.action_rows[key] = row
                self.tree.insert("", "end", iid=key, values=(
                    "Done" if row["done"] else "Open", row["text"], row["owner"], row["due"]))
        self.tabs.tab(5, text=f"To-dos ({sum(not r['done'] for r in self.action_rows.values())})")

    def all_actions(self):
        if self.todo_window and self.todo_window.winfo_exists():
            self.todo_window.destroy()
        window = self.todo_window = tk.Toplevel(self)
        window.title("Navi   /   Meeting to-dos")
        window.geometry("760x400")
        window.configure(bg=WHITE)
        window.bind("<Escape>", lambda _: window.destroy())
        tk.Label(window, text="Meeting to-dos", bg=INK, fg=GOLD, font=self.display,
                 pady=12).pack(fill="x")
        bar = tk.Frame(window, bg=WHITE)
        bar.pack(side="bottom", fill="x", padx=12, pady=10)
        detail = tk.Label(window, bg=PALE, fg=INK, anchor="w", justify="left",
                          wraplength=700, padx=12, pady=7)
        detail.pack(side="bottom", fill="x")
        table = self.action_table(window)
        links = {}
        candidates = []
        for folder in sorted(engine.LIBRARY.iterdir(), reverse=True):
            if folder.is_dir():
                rows = notebook.actions(folder)
                for row in rows:
                    if not row["done"]:
                        item = table.insert("", "end", values=("Open", row["text"],
                                                               row["owner"], row["due"]))
                        links[item] = (folder, row["key"], row["text"])
                candidates.extend((folder, line) for line in notebook.suggestions(folder, rows))
        count = len(links)
        table.tag_configure("suggestion", foreground="#66532d")
        for folder, line in candidates:
            item = table.insert("", "end", values=("Suggested", line, "", ""), tags=("suggestion",))
            links[item] = (folder, None, line)
        if not links:
            detail.configure(text="No open to-dos. Select a line in a meeting and choose Make to-do.")

        def navigate(_=None):
            if table.focus() in links:
                folder, key, _text = links[table.focus()]
                window.destroy()
                self.deiconify()
                self.lift()
                self.query.set("")
                self.show(folder, 5 if key else 2)
                self.refresh()
                if key:
                    self.tree.selection_set(key)
                    self.tree.focus(key)
                    self.tree.see(key)

        def complete(ignore=False):
            if table.focus() in links:
                folder, key, text = links[table.focus()]
                rows = notebook.actions(folder)
                if key:
                    row = next((r for r in rows if r["key"] == key), None)
                    if row:
                        notebook.update(folder, **{**row, "done": True})
                elif ignore:
                    path = folder / "dismissed.txt"
                    engine.save(path, read(path) + text + "\n")
                elif not any(row["text"] == text for row in rows):
                    notebook.update(folder, text)
                if self.current == folder:
                    self.load_actions()
                self.all_actions()

        def selected(_=None):
            if table.focus() in links:
                folder, key, text = links[table.focus()]
                detail.configure(text=f"{read(folder / 'title.txt') or folder.name}\n{text}")
                primary.configure(text="Mark done" if key else "Add to-do")
                if key:
                    dismiss.pack_forget()
                else:
                    dismiss.pack(side="right", padx=5)

        if links:
            first = next(iter(links))
            table.focus(first)
            table.selection_set(first)
            tk.Label(bar, text=f"{count} open  /  {len(candidates)} suggested", bg=WHITE, fg=JADE).pack(side="left")
            primary = control(bar, "Mark done", complete, JADE)
            primary.pack(side="right")
            dismiss = control(bar, "Dismiss", lambda: complete(True))
            control(bar, "Open meeting", navigate).pack(side="right", padx=8)
            table.bind("<<TreeviewSelect>>", selected)
            selected()
        table.bind("<Double-1>", navigate)
        table.bind("<Return>", navigate)
        window.lift()
        table.focus_set()

    def from_selection(self):
        index = self.tabs.index("current")
        if index < len(self.views) and self.views[index].tag_ranges("sel"):
            self.edit_action(seed=self.views[index].get("sel.first", "sel.last"))
        else:
            self.saved.set("Select text in the transcript or notes first.")

    def edit_action(self, selected=False, seed=""):
        if not self.current:
            return
        folder = self.current
        row = self.action_rows.get(self.tree.focus()) if selected else None
        if selected and not row:
            return
        dialog = tk.Toplevel(self)
        dialog.title("Navi   /   Follow-up")
        dialog.configure(bg=WHITE)
        dialog.transient(self)
        dialog.grab_set()
        fields = {}
        for name, label in [("text", "Action"), ("owner", "Owner"), ("due", "Due date")]:
            tk.Label(dialog, text=label, fg=INK, bg=WHITE).pack(anchor="w", padx=18, pady=(12, 2))
            entry = ttk.Entry(dialog, width=56)
            entry.pack(padx=18)
            entry.insert(0, row[name] if row else (" ".join(seed.split()) if name == "text" else ""))
            fields[name] = entry
        fields["text"].focus_set()

        def commit(*_):
            if not fields["text"].get().strip():
                fields["text"].focus_set()
                return
            values = dict(row or {})
            values.update({key: field.get() for key, field in fields.items()})
            notebook.update(folder, **values)
            dialog.destroy()
            if folder == self.current:
                self.load_actions()
                self.tabs.select(5)
        control(dialog, "Save to-do", commit, JADE).pack(pady=18)
        dialog.bind("<Return>", commit)
        dialog.bind("<Escape>", lambda _: dialog.destroy())

    def toggle_action(self):
        row = self.action_rows.get(self.tree.focus())
        if row:
            notebook.update(self.current, **{**row, "done": not row["done"]})
            self.load_actions()
            self.tree.selection_set(row["key"])
            self.tree.focus(row["key"])

    def export(self):
        self.flush_notes()
        folder = self.current
        text = notebook.recap(folder)
        if not text:
            messagebox.showinfo("Export recap", "Write notes, add an action or generate a summary first.")
            return
        name = filedialog.asksaveasfilename(title="Export notes, AI summary and actions",
                                          initialfile=f"Navi-{folder.name}.md", defaultextension=".md",
                                          filetypes=[("Markdown", "*.md")])
        if name:
            path = Path(name).resolve()
            if path.is_relative_to(engine.ROOT.resolve()):
                messagebox.showerror("Export", "Choose a location outside Navi's data folder.")
                return
            try:
                path.write_text(text, encoding="utf-8")
                self.saved.set("Recap exported")
            except OSError as exc:
                messagebox.showerror("Export", str(exc))

    def ask(self):
        folder = self.current
        choice = self.choice
        question = simpledialog.askstring("Ask Navi", self.destination() + "\nAsk about this meeting:")
        if question and question.strip() and self.current == folder and not self.recorder and not self.busy:
            self.job(folder, lambda f: models.process(f, choice, question.strip()), "Checking the transcript...", 4)

    def refresh(self):
        q = self.query.get().strip().casefold()
        self.items = []
        self.listing.delete(0, "end")
        for folder in sorted(engine.LIBRARY.iterdir(), reverse=True):
            if not folder.is_dir():
                continue
            title = read(folder / "title.txt") or folder.name
            if q and q not in title.casefold() and not any(q in read(folder / file).casefold()
                    for file in ("notes.md", "summary.md", "actions.json", "questions.md", "transcript.txt")):
                continue
            self.listing.insert("end", title)
            if folder == self.current:
                self.listing.selection_set(len(self.items))
            self.items.append(folder)

    def select(self, _):
        if self.listing.curselection():
            self.show(self.items[self.listing.curselection()[0]])

    def show(self, folder, tab=0):
        self.flush_notes()
        self.current = folder
        if folder:
            self.welcome.pack_forget()
            if not self.toolbar.winfo_manager():
                self.toolbar.pack(fill="x", pady=12)
                self.footer.pack(fill="x", side="bottom", pady=(8, 0))
            self.tabs.pack(fill="both", expand=True)
            self.heading.config(text=read(folder / "title.txt") or folder.name)
        else:
            self.toolbar.pack_forget()
            self.footer.pack_forget()
            self.tabs.pack_forget()
            self.welcome.pack(fill="both", expand=True)
        defaults = ["Transcript pending. Use Transcribe locally to retry after stopping.",
                     "Choose a model in the header, then select Summarize.",
                    "Timestamped decision, action and question excerpts appear after transcription.",
                     "", "Choose Ask Navi to ask about this transcript with the selected model."]
        if folder and (folder / "import.id").exists():
            defaults[0] = "This export did not include a transcript."
            if not (folder / "transcript.txt").exists():
                defaults[1] = "This export did not include a summary."
                defaults[2] = "Highlights require a transcript."
                defaults[4] = "Ask Navi requires a transcript."
                if tab == 0:
                    tab = 3 if (folder / "notes.md").exists() else 1
        for i, file in enumerate(("transcript.txt", "summary.md", "highlights.txt", "notes.md", "questions.md")):
            view = self.views[i]
            view.config(state="normal")
            view.delete("1.0", "end")
            content = (read(folder / file) if folder else "") or defaults[i]
            view.insert("1.0", content)
            if i != 3:
                for match in re.finditer(r"\[\d+:\d\d\]", content):
                    view.tag_add("stamp", f"1.0+{match.start()}c", f"1.0+{match.end()}c")
                for match in re.finditer(r"^(?:#+ |Possible |Questions$).*", content, re.M):
                    view.tag_add("heading", f"1.0+{match.start()}c", f"1.0+{match.end()}c")
            view.edit_modified(False)
            view.config(state="normal" if i == 3 and folder else "disabled")
        self.saved.set("My notes save locally as you type." if folder else "Record or import to begin.")
        self.load_actions()
        self.tabs.select(tab)
        self.controls()

    def controls(self):
        free = not self.busy and not self.recorder
        enable(self.importer, free, PALE)
        media = self.current and not (self.current / "import.id").exists()
        self.more.entryconfigure(0, state="normal" if free and media else "disabled")
        if self.recorder and self.recorder.folder == self.current:
            self.stamp_button.pack(side="right", padx=3)
        else:
            self.stamp_button.pack_forget()
        ready = free and self.current and (self.current / "transcript.txt").exists()
        enable(self.summarizer, ready)
        enable(self.ask_button, ready)
        enable(self.export_button, self.current, PALE)

    def new(self, title):
        folder = engine.LIBRARY / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        folder.mkdir()
        engine.save(folder / "title.txt", title)
        self.query.set("")
        self.show(folder)
        self.refresh()
        return folder

    def rename(self):
        if self.current:
            name = simpledialog.askstring("Rename", "Meeting title", initialvalue=self.heading["text"])
            if name and name.strip():
                engine.save(self.current / "title.txt", name.strip())
                self.heading.config(text=name.strip())
                self.refresh()

    def record(self, automatic=False, platform=""):
        if self.recorder:
            recorder = self.recorder
            was_teams = self.teams_recording
            self.teams_recording = False
            recorder.stop()
            self.recorder = None
            self.title(TITLE)
            self.capture.config(text="Record", **theme.colors(JADE))
            self.pause.config(text="Pause", state="disabled")
            self.pause.pack_forget()
            self.show(recorder.folder)
            self.refresh()
            if recorder.error:
                messagebox.showwarning("Check recording", recorder.error)
            self.transcribe(tab=2 if was_teams else 0)
            return
        sources = "microphone" if self.mic_only.get() else "microphone and all default playback audio"
        if not automatic:
            self.prompting = True
            try:
                if not messagebox.askokcancel("Record " + (platform or "meeting"), f"Record {sources} locally?\nConfirm participants consent before starting."):
                    return
            finally:
                self.prompting = False
        prefix = "Teams" if automatic else platform
        folder = self.new((prefix + "   " if prefix else "") + datetime.now().strftime("%b %d, %Y   %H:%M"))
        try:
            recorder = engine.Recorder(folder)
            recorder.start(False if automatic else self.mic_only.get())
        except Exception as exc:
            self.status.set("Could not start capture. Check Windows audio permissions and devices.")
            messagebox.showerror("Audio unavailable", str(exc))
            return
        self.recorder = recorder
        self.teams_recording = automatic
        self.title(("Recording Teams" if automatic else "Recording") + "   /   Navi Notetaker")
        self.tabs.select(3)
        self.views[3].focus_set()
        if automatic:
            self.deiconify()
            self.bell()
        self.capture.config(text="Stop", **theme.colors(theme.STOP))
        self.pause.config(state="normal")
        self.pause.pack(side="left", before=self.importer, padx=3)
        self.controls()

    def toggle(self):
        self.recorder.toggle()
        self.pause.config(text="Resume" if self.recorder.paused else "Pause")

    def import_file(self):
        path = filedialog.askopenfilename(filetypes=[("Media", "*.wav *.mp3 *.mp4 *.m4a *.webm *.ogg *.flac *.mkv *.mov")])
        if path:
            source = Path(path)
            folder = self.new(source.stem)

            def process(target):
                shutil.copyfile(source, target / ("Import" + source.suffix))
                engine.transcribe(target)
            self.job(folder, process, "Importing and transcribing on this PC...", 0)

    def transcribe(self, tab=0):
        self.job(self.current, engine.transcribe, "Transcribing locally with Whisper...", tab)

    def summarize(self):
        folder = self.current
        choice = self.choice
        consent = messagebox.askyesno("Summarize", self.destination() + "\nReplace any previous AI summary?")
        if consent and self.current == folder and not self.recorder and not self.busy:
            self.job(folder, lambda f: models.process(f, choice), f"Generating notes with {choice[0]}...", 1)

    def job(self, folder, fn, label, tab):
        self.busy += 1
        self.controls()
        self.status.set(label)

        def worker():
            try:
                fn(folder)
                self.events.put((folder, tab, None))
            except Exception as exc:
                self.events.put((folder, tab, str(exc)))
        self.worker.submit(worker)

    def tick(self):
        if not self.events.empty():
            folder, tab, error = self.events.get()
            self.busy -= 1
            self.refresh()
            self.controls()
            if folder == self.current:
                self.show(folder, tab)
            self.status.set("Processing failed. Check the meeting folder." if error else
                            "Processing next meeting..." if self.busy else "Saved locally")
            if error:
                messagebox.showerror(TITLE, error)
        r = self.recorder
        if r:
            elapsed = engine.timestamp((r.paused_at if r.paused else time.monotonic()) - r.origin)
            meters = "    ".join(f"{name} {'|' * min(24, int(level ** .5 / 4)) or 'quiet'}"
                                 for name, level in r.levels.items())
            self.status.set(f"Paused   {elapsed}" if r.paused else f"Recording   {elapsed}     {meters}")
            try:
                active = all(s.is_active() for s in r.streams)
            except OSError:
                active = False
            if r.error or not active:
                r.error = r.error or "An audio device disconnected. The recording stopped."
                self.record()
        self.after(200, self.tick)

    def auto_changed(self):
        if self.auto.get() and not messagebox.askokcancel(
                "Enable automatic Teams recording?",
                "While this app is open, Teams desktop mic activity will start recording your "
                "default microphone and all default playback, even in the lobby or when muted "
                "in Teams. Mic only applies to manual recordings.\n\n"
                "Use only with participant consent. This setting persists until switched off. "
                "Transcripts and highlights stay local."):
            self.auto.set(False)
            return
        if self.auto.get():
            engine.AUTO_TEAMS.touch()
            self.status.set("Watching for Teams desktop microphone activity")
        else:
            engine.AUTO_TEAMS.unlink(missing_ok=True)
            self.teams = engine.TeamsWatch()
            if self.teams_recording:
                self.record()
            elif not self.recorder and not self.busy:
                self.status.set("Auto Teams off")

    def detect(self):
        self.after(3000, self.detect)
        if self.prompting or not (self.auto.get() or self.watch.get()):
            return
        active = engine.active_mics() - {"python.exe", "pythonw.exe"}
        if self.auto.get():
            action = self.teams.poll(active, time.monotonic(), not self.recorder)
            if action == "start":
                self.record(automatic=True)
            elif action == "stop" and self.teams_recording:
                self.record()
            if any(self.teams.matches(name) for name in active):
                return
        if self.watch.get() and not self.recorder:
            fresh = active - self.seen
            self.seen = active
            if fresh:
                self.status.set(f"Microphone active: {', '.join(sorted(fresh))}")
                self.record(platform=connections.mic_platform(fresh))
        elif not self.watch.get():
            self.seen.clear()

    def close_app(self):
        if self.recorder:
            if messagebox.askyesno("Recording", "Stop and transcribe before closing?"):
                self.record()
        elif self.busy:
            messagebox.showinfo("Processing", "Wait for processing to finish before closing.")
        else:
            self.flush_notes()
            self.worker.shutdown(wait=False)
            self.destroy()


if __name__ == "__main__":
    Navi().mainloop()
