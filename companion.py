"""Draggable desktop companion. Animation never starts or changes recording."""
import time
import tkinter as tk
from pathlib import Path

import engine
import notebook
import orb


class Companion(tk.Toplevel):
    SIZE = 180
    KEY = "#ff00ff"

    def __init__(self, app):
        super().__init__(app)
        self.withdraw()
        self.app = app
        self.timer = None
        self.tip_timer = self.dismiss_timer = self.bubble = None
        self.tip_index = 0
        self.dragging = False
        self.muted = engine.ROOT / "companion-tips-off.enabled"
        self.tips = tk.BooleanVar(self, not self.muted.exists())
        self.offset = (0, 0)
        self.overrideredirect(True)
        self.preference = engine.ROOT / "companion-style.txt"
        self.style = notebook.read(self.preference).strip() or "planet"
        if self.style not in ("planet", "firefly", "still"):
            self.style = "planet"
        self.last_label = None
        self.attributes("-topmost", True)
        canvas = tk.Canvas(self, bg=self.KEY, width=self.SIZE, height=self.SIZE,
                           highlightthickness=0, cursor="hand2")
        canvas.pack()
        self.canvas = canvas
        if self.style == "firefly":
            self.attributes("-transparentcolor", self.KEY)
            self.atlas = tk.PhotoImage(master=self, file=Path(__file__).with_name("companion.png"))
            self.tile = tk.PhotoImage(master=self, width=self.SIZE, height=self.SIZE)
            canvas.create_image(0, 0, anchor="nw", image=self.tile)
            self.badge = canvas.create_rectangle(68, 148, 112, 167, fill="#172047", outline="")
            self.state_label = canvas.create_text(90, 157, font=("Consolas", 9, "bold"))
        else:
            self.art = orb.load(self.style)
        canvas.bind("<ButtonPress-1>", self.grab_sprite)
        canvas.bind("<B1-Motion>", self.drag)
        canvas.bind("<ButtonRelease-1>", self.remember)
        self.menu = tk.Menu(self, tearoff=False)
        self.menu.add_command(label="Meeting to-dos", command=self.todos)
        self.menu.add_command(label="Open Navi", command=self.restore)
        self.menu.add_separator()
        self.selected_style = tk.StringVar(self, self.style)
        for value, title in (("planet", "Feathered orb"), ("firefly", "Firefly"), ("still", "Blue orb (still)")):
            self.menu.add_radiobutton(label=title, variable=self.selected_style, value=value,
                                      command=self.switch_style)
        self.menu.add_separator()
        self.menu.add_checkbutton(label="Occasional tips", variable=self.tips, command=self.change_tips)
        self.menu.add_command(label="Hide companion", command=app.hide_sprite)
        canvas.bind("<Button-3>", lambda e: self.menu.tk_popup(e.x_root, e.y_root))
        self.position = engine.ROOT / "companion-position.txt"
        x, y = self.winfo_screenwidth()-215, self.winfo_screenheight()-270
        if self.position.is_file():
            try:
                x, y = map(int, self.position.read_text().split())
            except (OSError, ValueError):
                pass
        self.move(x, y)
        self.update_idletasks()
        self.draw()
        self.deiconify()
        if self.tips.get():
            self.tip_timer = self.after(6000, self.tip)

    def switch_style(self):
        if self.selected_style.get() == self.style:
            return
        engine.save(self.preference, self.selected_style.get())
        self.app.sprite = None
        self.destroy()
        self.app.toggle_sprite()

    def move(self, x, y):
        x = max(0, min(x, self.winfo_screenwidth()-self.SIZE))
        y = max(0, min(y, self.winfo_screenheight()-self.SIZE))
        self.geometry(f"+{x}+{y}")

    def grab_sprite(self, event):
        self.offset = event.x, event.y
        self.dragging = False
        self.dismiss()

    def drag(self, event):
        if not self.dragging and max(abs(event.x-self.offset[0]), abs(event.y-self.offset[1])) < 5:
            return
        self.dragging = True
        self.move(event.x_root-self.offset[0], event.y_root-self.offset[1])

    def remember(self, _):
        if self.dragging:
            self.dragging = False
            engine.save(self.position, f"{self.winfo_x()} {self.winfo_y()}")
        else:
            self.todos()

    def todos(self, _=None):
        self.dismiss()
        self.app.all_actions()

    def change_tips(self):
        if self.tip_timer:
            self.after_cancel(self.tip_timer)
            self.tip_timer = None
        self.dismiss()
        if self.tips.get():
            self.muted.unlink(missing_ok=True)
            self.tip_timer = self.after(1000, self.tip)
        else:
            self.muted.touch()

    def dismiss(self):
        if self.dismiss_timer:
            self.after_cancel(self.dismiss_timer)
            self.dismiss_timer = None
        if self.bubble:
            self.bubble.destroy()
            self.bubble = None

    def tip(self):
        self.tip_timer = self.after(20*60*1000, self.tip)
        if self.app.recorder or self.app.busy or self.dragging or not self.tips.get():
            return
        self.dismiss()
        count = sum(not row["done"] for folder in engine.LIBRARY.iterdir()
                    if folder.is_dir() for row in notebook.actions(folder))
        messages = [
            f"Click me to see {count} open to-do{'s' if count != 1 else ''}." if count
            else "Click me to see your meeting to-dos.",
            "Select a line in your notes to turn it into a to-do.",
            "Click a timestamp in Highlights to find the original line.",
            "Drag me anywhere. Right-click me to turn off these tips.",
        ]
        text = messages[self.tip_index % len(messages)]
        self.tip_index += 1
        box = self.bubble = tk.Toplevel(self)
        box.withdraw()
        box.overrideredirect(True)
        box.attributes("-topmost", True)
        box.configure(bg="#fff9e8", highlightthickness=2, highlightbackground="#b69148")
        for line, font in [("Hey, listen!", self.app.fantasy), (text, ("Segoe UI", 10))]:
            label = tk.Label(box, text=line, font=font, fg="#133e3c", bg="#fff9e8",
                             wraplength=210, justify="left", cursor="hand2")
            label.pack(anchor="w", padx=12, pady=4)
            label.bind("<Button-1>", self.todos)
        box.bind("<Button-3>", lambda _: self.dismiss())
        box.update_idletasks()
        x = self.winfo_x() + 90 - box.winfo_reqwidth()//2
        y = self.winfo_y() + 15 - box.winfo_reqheight()
        if y < 5:
            y = self.winfo_y() + 145
        x = max(4, min(x, self.winfo_screenwidth()-box.winfo_reqwidth()-4))
        box.geometry(f"+{x}+{y}")
        box.deiconify()
        self.dismiss_timer = self.after(8000, self.dismiss)

    def restore(self, _=None):
        self.app.deiconify()
        self.app.lift()
        self.app.focus_force()

    def draw(self):
        recorder = self.app.recorder
        if self.bubble and (recorder or self.app.busy):
            self.dismiss()
        label, color = ("WORK", "#abfaff") if self.app.busy else ("", "#ffffff")
        if recorder:
            label, color = ("HOLD", "#ffda70") if recorder.paused else ("REC", "#ff8099")
        if self.style != "still":
            n = int(time.monotonic()*25) % 120
            x, y = n % 12 * self.SIZE, n // 12 * self.SIZE
        if self.style == "firefly":
            self.tk.call(str(self.tile), "copy", str(self.atlas), "-from", x, y,
                         x+self.SIZE, y+self.SIZE, "-compositingrule", "set")
            self.canvas.itemconfigure(self.badge, state="normal" if label else "hidden")
            self.canvas.itemconfigure(self.state_label, text=label, fill=color)
        elif self.style == "planet":
            image = self.art.crop((x, y, x+self.SIZE, y+self.SIZE))
            orb.paint(self, image, label, color)
        elif self.last_label != label:
            orb.paint(self, self.art, label, color)
            self.last_label = label
        self.timer = self.after(300 if self.style == "still" else 40, self.draw)

    def destroy(self):
        self.dismiss()
        if self.tip_timer:
            self.after_cancel(self.tip_timer)
            self.tip_timer = None
        if self.timer:
            self.after_cancel(self.timer)
            self.timer = None
        super().destroy()
