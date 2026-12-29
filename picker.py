import json
import subprocess
import tkinter as tk
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from tkinter import messagebox, ttk

import engine
import models
from theme import INK, JADE, PALE, WHITE, control, enable


class Picker(tk.Toplevel):
    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.checker = ThreadPoolExecutor(max_workers=1)
        self.check = None
        self.timer = None
        self.plan = None
        self.title("Choose model   /   Navi")
        self.transient(app)
        self.resizable(False, False)
        self.configure(bg="white", padx=22, pady=20)
        self.grab_set()
        self.bind("<Escape>", lambda _: self.destroy())
        self.local = models.installed()
        provider, current, project = app.choice
        self.provider = None
        self.drafts = {provider: current}
        tk.Label(self, text="Choose model", font=app.display, bg=WHITE, fg=INK).pack(anchor="w")
        tk.Label(self, text="Active:  " + models.display_name(app.choice), font=app.mono,
                 anchor="w", justify="left", wraplength=420, bg=PALE, fg=JADE,
                 padx=10, pady=7).pack(fill="x", pady=(6, 12))
        self.listing = ttk.Treeview(self, columns=("name", "access"), show="headings",
                                    height=len(models.PROVIDERS), selectmode="browse")
        for key, title in [("name", "Provider"), ("access", "Access")]:
            self.listing.column(key, width=212, anchor="w")
            self.listing.heading(key, text=title, anchor="w")
        for name, (access, _) in models.PROVIDERS.items():
            if not models.executable(name):
                access = "Setup required"
            self.listing.insert("", "end", iid=name, values=(name, access))
        self.listing.pack(fill="x")
        self.listing.selection_set(app.choice[0])
        self.listing.focus(app.choice[0])
        self.listing.bind("<<TreeviewSelect>>", self.changed)
        self.detail = tk.Label(self, justify="left", wraplength=420, anchor="w", height=4,
                               bg=WHITE, fg=INK)
        self.detail.pack(fill="x", pady=8)
        tk.Label(self, text="Model ID", bg=WHITE, fg=INK, font=app.mono).pack(anchor="w")
        self.model = ttk.Combobox(self, exportselection=False)
        self.model.pack(fill="x", ipady=4)
        self.project = tk.Frame(self, bg="white")
        tk.Label(self.project, text="Google Cloud project ID", bg=WHITE, fg=INK).pack(anchor="w")
        self.project_id = ttk.Entry(self.project)
        self.project_id.pack(fill="x")
        if provider == "Google":
            self.project_id.insert(0, project)
        self.pc = tk.BooleanVar(self, provider == "ChatGPT" and project == "pc")
        self.codex = tk.Frame(self, bg=WHITE)
        tk.Checkbutton(self.codex, text="Use this PC's existing Codex sign-in", variable=self.pc,
                       bg=WHITE, fg=INK, activebackground=PALE, activeforeground=INK,
                       command=self.check_profile).pack(side="left")
        self.device = control(self.codex, "Device code", lambda: self.login(device=True))
        self.device.pack(side="right")
        self.personal = tk.Frame(self, bg=WHITE)
        tk.Label(self.personal, text="Personal Max email (optional)", bg=WHITE, fg=INK,
                 font=app.mono).pack(anchor="w")
        self.email = ttk.Entry(self.personal)
        self.email.pack(fill="x")
        self.row = tk.Frame(self, bg="white")
        self.row.pack(fill="x", pady=(16, 0))
        self.connect = control(self.row, "Sign in", self.login)
        self.connect.pack(side="left")
        control(self.row, "Setup guide", lambda: webbrowser.open(
            models.GUIDES[self.provider])).pack(side="left", padx=6)
        self.use = control(self.row, "Use model", self.apply, JADE)
        self.use.pack(side="right")
        self.changed()

    def changed(self, _=None):
        if not self.listing.selection() or self.listing.selection()[0] == self.provider:
            return
        if self.provider and self.model.get().strip():
            self.drafts[self.provider] = self.model.get().strip()
        if self.timer:
            self.after_cancel(self.timer)
            self.timer = None
        self.provider = self.listing.selection()[0]
        local = self.provider == "Ollama"
        available = bool(models.executable(self.provider))
        enable(self.use, available)
        text = models.PROVIDERS[self.provider][1]
        if not available:
            text = "Install via Setup guide, then restart Navi. " + text
        if local:
            text += " Installed: " + (", ".join(self.local) or "none detected")
        self.detail.configure(text=text)
        self.connect.configure(text="Download model" if local else f"Sign in: {self.provider}", command=self.login)
        enable(self.connect, available, PALE)
        options = (self.local if local else []) + models.OPTIONS[self.provider]
        choice = self.drafts.get(self.provider, options[0])
        self.model.configure(values=list(dict.fromkeys([choice, *options])))
        self.model.current(0)
        if self.provider == "Google":
            self.project.pack(before=self.row, fill="x", pady=(8, 0))
        else:
            self.project.pack_forget()
        if self.provider == "ChatGPT" and available:
            self.codex.pack(before=self.row, fill="x", pady=(8, 0))
            self.check_profile()
        else:
            self.codex.pack_forget()
        if self.provider == "Claude" and available:
            self.personal.pack(before=self.row, fill="x", pady=(8, 0))
            self.check_profile()
        else:
            self.personal.pack_forget()
            self.email.delete(0, "end")

    def check_profile(self):
        if self.timer:
            self.after_cancel(self.timer)
            self.timer = None
        self.plan = None
        claude = self.provider == "Claude"
        process = engine.pending_login() if claude else (None if self.pc.get() else models.pending_codex())
        self.listing.set(self.provider, "access", "Checking account...")
        enable(self.use, False)
        enable(self.connect, False, PALE)
        enable(self.device, False, PALE)
        if process is not None:
            self.listing.set(self.provider, "access", "Signing in...")
            self.detail.configure(text=f"Finish {self.provider} sign-in in the new window. Keep it open until "
                                  "authorization completes. If sign-in stalls, cancel and retry.")
            self.connect.configure(text="Cancel sign-in", command=lambda: self.cancel_login(process))
            enable(self.connect, True, PALE)
            self.timer = self.after(600, self.check_profile)
            return
        self.connect.configure(text="Checking...", command=self.login)
        self.detail.configure(text=f"Checking {self.provider} account...")
        self.check = (self.checker.submit(engine.claude_plan) if claude else
                      self.checker.submit(models.codex_status, "pc" if self.pc.get() else ""))
        self.timer = self.after(100, self.finish_check)

    def finish_check(self):
        if not self.check.done():
            self.timer = self.after(100, self.finish_check)
            return
        self.timer = None
        try:
            self.plan = self.check.result()
        except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired):
            self.plan = "could not verify"
        if self.provider == "ChatGPT":
            pc = self.pc.get()
            profile = "PC" if pc else "Navi"
            self.listing.set("ChatGPT", "access", f"{profile}: {self.plan}")
            if self.plan == "connected":
                text = ("Uses the current default Codex account on this PC." if pc else
                        "Uses Navi's separate ChatGPT account.")
                text += " Choose Use model to save this profile."
                enable(self.use, True)
            elif pc:
                text = "No verified ChatGPT session on this PC. Uncheck the box to sign in separately for Navi."
            else:
                text = ("Check the box below to use an existing Codex login. Or sign in separately for Navi "
                        "with ChatGPT. If the browser redirect fails, try Device code.")
            self.detail.configure(text=text)
            self.connect.configure(text="Check again" if pc else "Sign in: ChatGPT")
            enable(self.connect, True, PALE)
            enable(self.device, not pc, PALE)
            return
        if self.plan == "max":
            self.listing.set("Claude", "access", "Max connected")
            self.email.delete(0, "end")
            self.detail.configure(text="Claude Max connected. Select a model and click Use model.")
            enable(self.use, True)
        elif self.plan == "team":
            self.listing.set("Claude", "access", "Team / Max required")
            self.detail.configure(text="Signed in to Claude Team. Navi only sends meetings to personal Max. "
                                  "Enter your Max email and click Switch account. If the browser picks work, "
                                  "open the new sign-in URL in a private window.")
        else:
            self.listing.set("Claude", "access", self.plan.title())
            self.detail.configure(text=f"Claude: {self.plan.title()}. Navi requires personal Max. "
                                  "Select your personal account in the browser. If it defaults to work, "
                                  "open the new Claude sign-in URL in a private window on this PC.")
        self.connect.configure(text="Sign in: Claude" if self.plan == "signed out" else "Switch account")
        enable(self.connect, True, PALE)

    def destroy(self):
        if self.timer:
            self.after_cancel(self.timer)
        self.checker.shutdown(wait=False, cancel_futures=True)
        super().destroy()

    def cancel_login(self, process):
        if process.poll() is None:
            process.terminate()
        self.check_profile()

    def login(self, device=False):
        try:
            if self.provider == "ChatGPT" and self.pc.get():
                self.check_profile()
                return
            model = self.model.get().strip()
            if self.provider == "Ollama" and not messagebox.askyesno(
                    "Download model", f"Download {model} through Ollama? This can use several GB.", parent=self):
                return
            models.connect(self.provider, model, email=self.email.get().strip(), device=device)
            if self.provider in ("Claude", "ChatGPT"):
                self.check_profile()
                return
            self.detail.configure(text="Finish setup in the window that opened. Then choose Use model.")
        except (RuntimeError, ValueError, OSError) as exc:
            messagebox.showerror("Connect model", str(exc), parent=self)

    def apply(self):
        try:
            if self.provider == "Claude" and self.plan != "max":
                raise ValueError("Finish signing into a personal Claude Max account first.")
            project = self.project_id.get().strip()
            if self.provider == "ChatGPT":
                if self.plan != "connected":
                    raise ValueError("Verify a ChatGPT account first.")
                project = "pc" if self.pc.get() else ""
            choice = models.validate(self.provider, self.model.get().strip(), project)
            if not models.executable(self.provider):
                raise ValueError("Install this provider's CLI via Setup guide, then restart Navi.")
            if choice[0] == "Ollama" and choice[1] not in models.installed():
                raise ValueError("Start Ollama and finish downloading this model first.")
            engine.save(engine.ROOT / "model.json", json.dumps(choice))
            self.app.choice = choice
            self.app.model_button.configure(text=self.app.model_label())
            self.destroy()
        except (ValueError, OSError) as exc:
            messagebox.showerror("Choose model", str(exc), parent=self)
