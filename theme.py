"""Shared colors and interaction states for Navi's Windows controls."""
import tkinter as tk

INK = "#102d32"
JADE = "#106b61"
PALE = "#e6f2ec"
WHITE = "#ffffff"
GOLD = "#ffe5a1"
MUTED = "#47645f"
STOP = "#a63335"
UI = ("Segoe UI Semibold", 10)


def colors(fill):
    dark = fill in (JADE, STOP, INK)
    hover = {JADE: "#075248", STOP: "#812428", INK: JADE}.get(fill, "#cbe7da")
    text = WHITE if dark else INK
    return dict(bg=fill, fg=text, activebackground=hover, activeforeground=text)


def control(parent, label, command, fill=PALE):
    return tk.Button(parent, text=label, command=command, **colors(fill),
                     disabledforeground=MUTED, bd=0, relief="flat", font=UI,
                     padx=13, pady=7, cursor="hand2")


def button(parent, label, command, color=PALE, side="left"):
    widget = control(parent, label, command, color)
    widget.pack(side=side, padx=3)
    return widget


def enable(widget, enabled, fill=JADE):
    widget.configure(state="normal" if enabled else "disabled",
                     cursor="hand2" if enabled else "arrow",
                     **colors(fill if enabled else "#e3eae7"))


def configure(root, style):
    # Includes the Tk-generated OK and Cancel buttons in text-entry dialogs.
    for key, value in {"background": PALE, "foreground": INK, "activeBackground": "#cbe7da",
                       "activeForeground": INK, "disabledForeground": MUTED,
                       "relief": "flat", "borderWidth": 0}.items():
        root.option_add(f"*Button.{key}", value)
    root.option_add("*Menu.background", WHITE)
    root.option_add("*Menu.foreground", INK)
    root.option_add("*Menu.activeBackground", JADE)
    root.option_add("*Menu.activeForeground", WHITE)
    root.option_add("*TCombobox*Listbox.selectBackground", JADE)
    root.option_add("*TCombobox*Listbox.selectForeground", WHITE)
    style.configure("TNotebook", background=WHITE, borderwidth=0)
    style.configure("TNotebook.Tab", background=WHITE, foreground=MUTED, borderwidth=0,
                    padding=(9, 10), font=UI)
    style.map("TNotebook.Tab", background=[("selected", PALE), ("active", PALE)],
              foreground=[("selected", JADE), ("active", INK)])
    style.configure("Treeview", rowheight=33, font=("Segoe UI", 10), borderwidth=0,
                    background=WHITE, foreground=INK, fieldbackground=WHITE)
    style.map("Treeview", background=[("selected", JADE)], foreground=[("selected", WHITE)])
    style.configure("Treeview.Heading", background=PALE, foreground=INK, padding=7, font=UI)
    style.map("Treeview.Heading", background=[("active", "#cbe7da")])
    for name in ("TEntry", "TCombobox"):
        style.configure(name, background=PALE, fieldbackground=WHITE, foreground=INK,
                        arrowcolor=INK, selectbackground=JADE, selectforeground=WHITE,
                        bordercolor="#99bdb1", lightcolor=PALE, darkcolor=PALE, padding=4)
        style.map(name, bordercolor=[("focus", JADE)], foreground=[("focus", INK)])
