#!/usr/bin/env python3
"""Retro2000 - a Windows 2000 style desktop environment built with tkinter."""

import datetime
import os
import random
import tkinter as tk
from tkinter import filedialog, messagebox

FACE = "#d4d0c8"
LIGHT = "#ffffff"
SHADOW = "#808080"
DARK = "#404040"
DESKTOP_BG = "#3a6ea5"
TITLE_HI = "#0a246a"
TITLE_LO = "#a6caf0"
TITLE_INACTIVE = "#808080"
MENU_BG = FACE
SELECTED = "#0a246a"

FONT = ("Tahoma", 8)
BOLD = ("Tahoma", 8, "bold")
BIG = ("Tahoma", 16, "bold")
MONO = ("Courier New", 10)
BSOD_FONT = ("Courier New", 12)


def mix(c1, c2, t):
    r1, g1, b1 = int(c1[1:3], 16), int(c1[3:5], 16), int(c1[5:7], 16)
    r2, g2, b2 = int(c2[1:3], 16), int(c2[3:5], 16), int(c2[5:7], 16)
    return "#%02x%02x%02x" % (
        int(r1 + (r2 - r1) * t),
        int(g1 + (g2 - g1) * t),
        int(b1 + (b2 - b1) * t),
    )


def bevel(parent, raised=True, master=None):
    box = tk.Frame(master or parent, bg=FACE, bd=0)
    top_c = LIGHT if raised else DARK
    bot_c = DARK if raised else LIGHT
    tk.Frame(box, bg=top_c, height=1).pack(side="top", fill="x")
    tk.Frame(box, bg=FACE, height=1).pack(side="top", fill="x")
    mid = tk.Frame(box, bg=FACE)
    mid.pack(side="top", fill="both", expand=True)
    tk.Frame(box, bg=SHADOW, height=1).pack(side="bottom", fill="x")
    tk.Frame(box, bg=bot_c, height=1).pack(side="bottom", fill="x")
    left = tk.Frame(box, bg=top_c, width=1)
    left.pack(side="left", fill="y")
    tk.Frame(box, bg=FACE, width=1).pack(side="left", fill="y")
    right = tk.Frame(box, bg=SHADOW, width=1)
    right.pack(side="right", fill="y")
    tk.Frame(box, bg=bot_c, width=1).pack(side="right", fill="y")
    return box, mid


def popup_menu(widget, menu):
    x = widget.winfo_rootx()
    y = widget.winfo_rooty() + widget.winfo_height()
    menu.post(x, y)


class TitleBar(tk.Canvas):
    def __init__(self, master, window, title, width=420):
        super().__init__(master, height=18, highlightthickness=0, bg=TITLE_HI)
        self.window = window
        self.title = title
        self.pack(side="top", fill="x")
        self.bind("<Configure>", self._paint)
        self.bind("<Button-1>", self._start_drag)
        self.bind("<B1-Motion>", self._drag)

        self.btn_close = self._make_button("\u2715", window.close, 4)
        self.btn_max = self._make_button("\u25a1", window.toggle_maximize, 24)
        self.btn_min = self._make_button("_", window.minimize, 44)

    def _make_button(self, text, command, offset):
        size = 16
        box, inner = bevel(self, raised=True)
        box.place_configure(x=offset, y=1)
        box.configure(width=size, height=size)
        box.pack_propagate(False)
        lbl = tk.Label(inner, text=text, font=("Tahoma", 7, "bold"), bg=FACE, fg="black")
        lbl.pack(fill="both", expand=True)
        lbl.bind("<Button-1>", lambda e: command())
        for w in (box, inner):
            w.bind("<Button-1>", lambda e: command())
        return box

    def _paint(self, event=None):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        for i in range(h):
            color = mix(TITLE_HI, TITLE_LO, i / max(h - 1, 1))
            self.create_line(0, i, w, i, fill=color)
        self.create_text(
            66, h // 2, text=self.title, font=BOLD, fill="white", anchor="w"
        )

    def _start_drag(self, event):
        self.window.begin_drag(event)

    def _drag(self, event):
        self.window.do_drag(event)


class AppWindow:
    def __init__(self, desktop, title, width=420, height=300, resizable=False):
        self.desktop = desktop
        self.title = title
        self.width = width
        self.height = height
        self.maximized = False
        self.minimized_state = False
        self.resizable = resizable
        self.save_geom = None

        self.frame, outer = bevel(desktop.content, raised=True)
        self.frame.configure(width=width, height=height)
        self.frame.pack_propagate(False)

        self.titlebar = TitleBar(outer, self, title, width)
        self.body = tk.Frame(outer, bg=FACE)
        self.body.pack(side="top", fill="both", expand=True)

        x = random.randint(30, max(31, desktop.width - width - 40))
        y = random.randint(10, max(11, desktop.height - height - 60))
        self.frame.place(x=x, y=y)

        self.frame.bind("<Button-1>", lambda e: self.focus())
        self.body.bind("<Button-1>", lambda e: self.focus())
        self.focus()

        self.task_button = tk.Button(
            desktop.task_buttons,
            text=title,
            font=FONT,
            bg=FACE,
            relief="sunken",
            anchor="w",
            padx=4,
            command=self.taskbar_click,
        )
        self.task_button.pack(side="left", padx=1, fill="y", pady=1)

    def focus(self):
        self.frame.lift()
        for w in self.desktop.windows:
            w.task_button.configure(relief="raised")
        self.task_button.configure(relief="sunken")

    def begin_drag(self, event):
        if self.maximized:
            return
        self._dx = event.x
        self._dy = event.y

    def do_drag(self, event):
        if self.maximized:
            return
        x = self.frame.winfo_x() + event.x - self._dx
        y = self.frame.winfo_y() + event.y - self._dy
        self.frame.place(x=x, y=y)

    def toggle_maximize(self):
        if not self.resizable:
            return
        if not self.maximized:
            self.save_geom = (
                self.frame.winfo_x(),
                self.frame.winfo_y(),
                self.frame.winfo_width(),
                self.frame.winfo_height(),
            )
            self.frame.place(x=0, y=0)
            self.frame.configure(
                width=self.desktop.width, height=self.desktop.height
            )
            self.maximized = True
        else:
            x, y, w, h = self.save_geom
            self.frame.place(x=x, y=y)
            self.frame.configure(width=w, height=h)
            self.maximized = False

    def minimize(self):
        self.save_geom = (self.frame.winfo_x(), self.frame.winfo_y(),
                          self.frame.winfo_width(), self.frame.winfo_height())
        self.frame.place_forget()
        self.minimized_state = True
        self.task_button.configure(relief="raised")

    def taskbar_click(self):
        if self.minimized_state:
            self.minimized_state = False
            self.frame.place(
                x=self.save_geom[0] if self.save_geom else 40,
                y=self.save_geom[1] if self.save_geom else 40,
            )
            self.focus()
        elif self.frame.winfo_ismapped():
            self.minimize()
        else:
            self.minimized_state = False
            self.focus()

    def close(self):
        self.frame.destroy()
        self.task_button.destroy()
        if self in self.desktop.windows:
            self.desktop.windows.remove(self)


def make_menubar(parent, specs):
    bar = tk.Frame(parent, bg=FACE)
    bar.pack(side="top", fill="x")
    for label, items in specs:
        btn = tk.Label(bar, text=label, font=FONT, bg=FACE, padx=6, pady=1)
        btn.pack(side="left")
        menu = tk.Menu(bar, tearoff=0, bg=MENU_BG, font=FONT)
        for text, cmd in items:
            if text == "-":
                menu.add_separator()
            else:
                menu.add_command(label=text, command=cmd)
        def enter(e, b=btn):
            b.configure(bg=SELECTED, fg="white")
        def leave(e, b=btn):
            b.configure(bg=FACE, fg="black")
        def click(e, m=menu, b=btn):
            popup_menu(b, m)
        btn.bind("<Enter>", enter)
        btn.bind("<Leave>", leave)
        btn.bind("<Button-1>", click)


class NotepadApp:
    def __init__(self, desktop):
        self.win = AppWindow(desktop, "Untitled - Notepad", 460, 340)
        self.desktop = desktop
        make_menubar(
            self.win.body,
            [
                (
                    "File",
                    [
                        ("New", self.new_file),
                        ("Open...", self.open_file),
                        ("Save As...", self.save_file),
                        "-",
                        ("Exit", self.win.close),
                    ],
                ),
                ("Edit", [("Select All", self.select_all)]),
                ("Help", [("About Notepad", self.about)]),
            ],
        )
        frame, inner = bevel(self.win.body, raised=False)
        frame.pack(side="top", fill="both", expand=True, padx=2, pady=2)
        self.text = tk.Text(inner, font=MONO, bg="white", wrap="word", bd=0)
        scroll = tk.Scrollbar(inner, command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.text.pack(side="left", fill="both", expand=True)

    def new_file(self):
        self.text.delete("1.0", "end")
        self.win.titlebar.title = "Untitled - Notepad"
        self.win.titlebar._paint()

    def open_file(self):
        path = filedialog.askopenfilename(
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if path:
            with open(path, "r", errors="replace") as f:
                self.text.delete("1.0", "end")
                self.text.insert("1.0", f.read())
            name = os.path.basename(path) + " - Notepad"
            self.win.titlebar.title = name
            self.win.titlebar._paint()

    def save_file(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".txt", filetypes=[("Text files", "*.txt")]
        )
        if path:
            with open(path, "w") as f:
                f.write(self.text.get("1.0", "end"))
            name = os.path.basename(path) + " - Notepad"
            self.win.titlebar.title = name
            self.win.titlebar._paint()

    def select_all(self):
        self.text.tag_add("sel", "1.0", "end")

    def about(self):
        messagebox.showinfo(
            "About Notepad",
            "Retro2000 Notepad\n\nPart of the Retro2000 experience.",
        )


class PaintApp:
    COLORS = ["black", "red", "green", "blue", "yellow", "magenta", "cyan", "white"]

    def __init__(self, desktop):
        self.win = AppWindow(desktop, "untitled - Paint", 480, 360)
        self.color = "black"
        bar = tk.Frame(self.win.body, bg=FACE)
        bar.pack(side="top", fill="x", pady=2)
        for c in self.COLORS:
            swatch = tk.Frame(bar, bg=c, width=18, height=18, bd=1, relief="sunken")
            swatch.pack(side="left", padx=2)
            swatch.bind("<Button-1>", lambda e, col=c: self.pick(col))
        clear = tk.Button(bar, text="Clear", font=FONT, command=self.clear)
        clear.pack(side="right", padx=4)
        frame, inner = bevel(self.win.body, raised=False)
        frame.pack(side="top", fill="both", expand=True, padx=2, pady=2)
        self.canvas = tk.Canvas(inner, bg="white", cursor="pencil", bd=0,
                                highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Button-1>", self.start)
        self.canvas.bind("<B1-Motion>", self.draw)

    def pick(self, color):
        self.color = color

    def clear(self):
        self.canvas.delete("all")

    def start(self, event):
        self.last = (event.x, event.y)

    def draw(self, event):
        x, y = self.last
        self.canvas.create_line(x, y, event.x, event.y, fill=self.color,
                                width=2, capstyle="round")
        self.last = (event.x, event.y)


class MinesweeperApp:
    COUNT_COLORS = {
        1: "#0000ff", 2: "#008000", 3: "#ff0000", 4: "#000080",
        5: "#800000", 6: "#008080", 7: "#000000", 8: "#808080",
    }

    def __init__(self, desktop, rows=9, cols=9, mines=10):
        self.rows, self.cols, self.mine_count = rows, cols, mines
        self.win = AppWindow(desktop, "Minesweeper", cols * 26 + 20, rows * 26 + 90)
        self.first_click = True
        self.game_over = False
        self.flags = set()

        top = tk.Frame(self.win.body, bg=FACE, pady=3)
        top.pack(side="top", fill="x")
        self.counter = tk.Label(top, text="010", font=("Courier New", 12, "bold"),
                                bg="black", fg="red", padx=4)
        self.counter.pack(side="left", padx=6)
        self.face = tk.Button(top, text=":-)", font=BOLD, width=3,
                              command=self.reset)
        self.face.pack(side="left", padx=4)
        self.timer = tk.Label(top, text="000", font=("Courier New", 12, "bold"),
                              bg="black", fg="red", padx=4)
        self.timer.pack(side="right", padx=6)
        self.time_left = 999
        self._tick()

        self.board = tk.Frame(self.win.body, bg=FACE)
        self.board.pack(side="top", fill="both", expand=True, padx=4, pady=4)
        self.cells = {}
        self.reset()

    def _tick(self):
        if not self.win.body.winfo_exists():
            return
        if not self.game_over and not self.first_click and self.time_left > 0:
            self.time_left -= 1
            self.timer.configure(text="%03d" % self.time_left)
        self.win.body.after(1000, self._tick)

    def reset(self):
        self.game_over = False
        self.first_click = True
        self.flags = set()
        self.mines = set()
        self.revealed = set()
        self.time_left = 999
        self.face.configure(text=":-)")
        self.counter.configure(text="%03d" % self.mine_count)
        for child in self.board.winfo_children():
            child.destroy()
        self.cells = {}
        for r in range(self.rows):
            for c in range(self.cols):
                btn = tk.Button(
                    self.board, width=2, height=1, font=("Tahoma", 8, "bold"),
                    bg=FACE, relief="raised",
                )
                btn.grid(row=r, column=c, padx=0, pady=0, sticky="nsew")
                btn.bind("<Button-1>", lambda e, rc=(r, c): self.reveal(rc))
                btn.bind("<Button-3>", lambda e, rc=(r, c): self.flag(rc))
                self.cells[(r, c)] = btn

    def neighbors(self, rc):
        r, c = rc
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nr, nc = r + dr, c + dc
                if 0 <= nr < self.rows and 0 <= nc < self.cols:
                    yield (nr, nc)

    def place_mines(self, safe):
        pool = [rc for rc in self.cells if rc != safe]
        self.mines = set(random.sample(pool, self.mine_count))

    def count_adjacent(self, rc):
        return sum(1 for n in self.neighbors(rc) if n in self.mines)

    def reveal(self, rc):
        if self.game_over or rc in self.flags:
            return
        if self.first_click:
            self.place_mines(rc)
            self.first_click = False
        if rc in self.mines:
            self.explode(rc)
            return
        stack = [rc]
        while stack:
            cur = stack.pop()
            if cur in self.revealed or cur in self.flags:
                continue
            self.revealed.add(cur)
            btn = self.cells[cur]
            n = self.count_adjacent(cur)
            btn.configure(relief="flat", bg=FACE, state="disabled",
                          disabledforeground=self.COUNT_COLORS.get(n, "black"))
            if n == 0:
                btn.configure(text="")
                stack.extend(nb for nb in self.neighbors(cur) if nb not in self.mines)
            else:
                btn.configure(text=str(n))
        if len(self.revealed) == self.rows * self.cols - self.mine_count:
            self.game_over = True
            self.face.configure(text="B-)")
            messagebox.showinfo("Minesweeper", "You cleared the field!")

    def flag(self, rc):
        if self.game_over or rc in self.revealed:
            return
        if rc in self.flags:
            self.flags.discard(rc)
            self.cells[rc].configure(text="", bg=FACE)
        else:
            self.flags.add(rc)
            self.cells[rc].configure(text="!", bg=FACE, fg="red")
        self.counter.configure(text="%03d" % (self.mine_count - len(self.flags)))

    def explode(self, rc):
        self.game_over = True
        self.face.configure(text="X-(")
        for m in self.mines:
            self.cells[m].configure(text="*", bg="#ff0000" if m == rc else FACE,
                                    fg="black", relief="flat")
        messagebox.showinfo("Minesweeper", "Boom! Game over.")


class MyComputerApp:
    DRIVES = [
        ("3\u00bd Floppy (A:)", "floppy"),
        ("(C:)", "disk"),
        ("Data (D:)", "cd"),
        ("Control Panel", "folder"),
    ]
    C_FILES = ["WINDOWS", "Program Files", "Documents and Settings", "AUTOEXEC.BAT",
               "CONFIG.SYS", "boot.ini", "RETRO2000"]

    def __init__(self, desktop):
        self.win = AppWindow(desktop, "My Computer", 380, 260)
        frame, inner = bevel(self.win.body, raised=False)
        frame.pack(side="top", fill="both", expand=True, padx=2, pady=2)
        self.listbox = tk.Listbox(inner, font=FONT, bg="white", activestyle="none")
        scroll = tk.Scrollbar(inner, command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=scroll.set)
        for name, _ in self.DRIVES:
            self.listbox.insert("end", name)
        self.listbox.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.listbox.bind("<Double-Button-1>", self.open_item)

    def open_item(self, event):
        sel = self.listbox.curselection()
        if not sel:
            return
        name = self.listbox.get(sel[0])
        if "(C:)" in name:
            self.show_c()
        elif "Control Panel" in name:
            messagebox.showinfo("Control Panel", "All settings are already perfect.")
        else:
            messagebox.showerror(
                name,
                "Retro2000 cannot access this device.\n\nThe device is not ready.",
            )

    def show_c(self):
        win = AppWindow(self.desktop_of(), "(C:)", 340, 220)
        frame, inner = bevel(win.body, raised=False)
        frame.pack(side="top", fill="both", expand=True, padx=2, pady=2)
        lb = tk.Listbox(inner, font=FONT, bg="white", activestyle="none")
        for item in self.C_FILES:
            lb.insert("end", item)
        lb.pack(fill="both", expand=True)
        lb.bind("<Double-Button-1>", lambda e: messagebox.showinfo(
            "Retro2000", "Access denied.\n\nThis folder is read-only nostalgia."))

    def desktop_of(self):
        return self.win.desktop


class RecycleBinApp:
    def __init__(self, desktop):
        self.win = AppWindow(desktop, "Recycle Bin", 320, 200)
        frame, inner = bevel(self.win.body, raised=False)
        frame.pack(side="top", fill="both", expand=True, padx=2, pady=2)
        tk.Label(inner, text="The Recycle Bin is empty.", font=FONT, bg="white",
                 anchor="nw", padx=6, pady=6).pack(fill="both", expand=True)


class WinverDialog:
    def __init__(self, desktop):
        win = AppWindow(desktop, "About Retro2000", 320, 180)
        tk.Label(win.body, text="Retro2000", font=BIG, bg=FACE).pack(pady=(16, 2))
        tk.Label(win.body, text="Version 5.0 (Build 2195)", font=FONT,
                 bg=FACE).pack()
        tk.Label(win.body, text="Copyright \u00a9 2000 Nobody, Inc.", font=FONT,
                 bg=FACE).pack(pady=(2, 10))
        tk.Button(win.body, text="OK", font=FONT, width=8,
                  command=win.close).pack(pady=4)


class RunDialog:
    def __init__(self, desktop):
        self.desktop = desktop
        win = AppWindow(desktop, "Run", 320, 130)
        self.win = win
        tk.Label(win.body, text="Type the name of a program, and Retro2000 will "
                 "open it for you.", font=FONT, bg=FACE, wraplength=290,
                 justify="left").pack(anchor="w", padx=8, pady=(8, 4))
        row = tk.Frame(win.body, bg=FACE)
        row.pack(fill="x", padx=8)
        tk.Label(row, text="Open:", font=FONT, bg=FACE).pack(side="left")
        self.entry = tk.Entry(row, font=FONT, bg="white")
        self.entry.pack(side="left", fill="x", expand=True, padx=6)
        self.entry.focus_set()
        self.entry.bind("<Return>", lambda e: self.run())
        btns = tk.Frame(win.body, bg=FACE)
        btns.pack(pady=6)
        tk.Button(btns, text="OK", font=FONT, width=8,
                  command=self.run).pack(side="left", padx=4)
        tk.Button(btns, text="Cancel", font=FONT, width=8,
                  command=win.close).pack(side="left", padx=4)

    def run(self):
        cmd = self.entry.get().strip().lower()
        d = self.desktop
        apps = {
            "notepad": NotepadApp, "mspaint": PaintApp, "paint": PaintApp,
            "winmine": MinesweeperApp, "minesweeper": MinesweeperApp,
        }
        if cmd in apps:
            apps[cmd](d)
        elif cmd == "winver":
            WinverDialog(d)
        elif cmd == "bsod":
            self.win.close()
            d.show_bsod()
        elif cmd:
            messagebox.showerror(
                "Run",
                "Cannot find the file '%s' (or one of its components).\n"
                "Make sure the path and filename are correct." % cmd,
            )
        self.win.close()


class Desktop:
    def __init__(self, root):
        self.root = root
        self.windows = []
        self.width = 900
        self.height = 580

        root.title("Retro2000")
        root.configure(bg=FACE)
        root.resizable(False, False)

        self.taskbar = tk.Frame(root, bg=FACE, height=30)
        self.taskbar.pack(side="bottom", fill="x")
        self.taskbar.pack_propagate(False)

        self.area = tk.Frame(root, bg=FACE)
        self.area.pack(side="top", fill="both", expand=True)

        self.content = tk.Frame(self.area, bg=DESKTOP_BG, height=580)
        self.content.pack(side="top", fill="both", expand=True)
        self.content.pack_propagate(False)

        self.build_taskbar()
        self.build_icons()
        self.build_start_menu()

    def build_taskbar(self):
        start_box, start_inner = bevel(self.taskbar, raised=True)
        start_box.configure(width=60, height=26)
        start_box.pack(side="left", padx=2, pady=2)
        start_box.pack_propagate(False)
        tk.Label(start_inner, text="\u25a0 Start", font=BOLD, bg=FACE).pack(
            fill="both", expand=True)
        start_box.bind("<Button-1>", lambda e: self.toggle_start())
        start_inner.bind("<Button-1>", lambda e: self.toggle_start())

        self.tray, tray_inner = bevel(self.taskbar, raised=False)
        self.tray.configure(width=90, height=26)
        self.tray.pack(side="right", padx=2, pady=2)
        self.tray.pack_propagate(False)
        self.clock = tk.Label(tray_inner, text="", font=FONT, bg=FACE)
        self.clock.pack(expand=True)
        self.update_clock()

        self.task_buttons = tk.Frame(self.taskbar, bg=FACE)
        self.task_buttons.pack(side="left", fill="both", expand=True, padx=2)

    def update_clock(self):
        self.clock.configure(text=datetime.datetime.now().strftime("%H:%M"))
        self.root.after(10000, self.update_clock)

    def build_icons(self):
        icons = [
            ("\U0001f5a5", "My Computer", MyComputerApp),
            ("\U0001f4c1", "My Documents", None),
            ("\U0001f5d1", "Recycle Bin", RecycleBinApp),
            ("\U0001f4dd", "Notepad", NotepadApp),
            ("\U0001f3a8", "Paint", PaintApp),
            ("\U0001f4a3", "Minesweeper", MinesweeperApp),
        ]
        self.icon_labels = []
        for i, (glyph, name, app) in enumerate(icons):
            holder = tk.Frame(self.content, bg=DESKTOP_BG)
            holder.place(x=14, y=14 + i * 76)
            icon = tk.Label(holder, text=glyph, font=("Segoe UI Emoji", 22),
                            bg=DESKTOP_BG, fg="white")
            icon.pack()
            label = tk.Label(holder, text=name, font=FONT, bg=DESKTOP_BG, fg="white")
            label.pack()
            for w in (holder, icon, label):
                w.bind("<Double-Button-1>", lambda e, a=app, n=name: self.launch(a, n))
                w.bind("<Button-1>", lambda e, l=label: self.select_icon(l))
            self.icon_labels.append(label)

    def select_icon(self, label):
        for l in self.icon_labels:
            l.configure(bg=SELECTED if l is label else DESKTOP_BG)
        self.content.focus_set()

    def launch(self, app_class, name):
        if app_class is None:
            messagebox.showinfo(name, "This folder is empty.")
            return
        app_class(self)

    def build_start_menu(self):
        self.menu = tk.Menu(
            self.root, tearoff=0, bg=MENU_BG, font=FONT,
            activebackground=SELECTED, activeforeground="white",
        )
        programs = tk.Menu(self.menu, tearoff=0, bg=MENU_BG, font=FONT,
                           activebackground=SELECTED, activeforeground="white")
        accessories = tk.Menu(programs, tearoff=0, bg=MENU_BG, font=FONT,
                              activebackground=SELECTED, activeforeground="white")
        accessories.add_command(label="Notepad", command=lambda: NotepadApp(self))
        accessories.add_command(label="Paint", command=lambda: PaintApp(self))
        accessories.add_command(label="Minesweeper",
                                command=lambda: MinesweeperApp(self))
        programs.add_cascade(label="Accessories", menu=accessories)
        programs.add_command(label="Windows Explorer",
                             command=lambda: MyComputerApp(self))
        self.menu.add_cascade(label="Programs", menu=programs)
        self.menu.add_command(label="Documents", state="disabled")
        self.menu.add_command(label="Settings", command=self.control_panel)
        self.menu.add_command(label="Help", command=self.help_dialog)
        self.menu.add_command(label="Run...", command=lambda: RunDialog(self))
        self.menu.add_separator()
        self.menu.add_command(label="Shut Down...", command=self.shutdown_dialog)

    def toggle_start(self):
        x = self.taskbar.winfo_rootx() + 4
        y = self.taskbar.winfo_rooty() - 190
        self.menu.post(x, y)

    def control_panel(self):
        messagebox.showinfo("Control Panel", "Display, Sounds, Mouse...\n\n"
                            "Everything is set exactly how you remember it.")

    def help_dialog(self):
        messagebox.showinfo("Retro2000 Help",
                            "Double-click desktop icons to open programs.\n"
                            "Drag windows by their title bars.\n"
                            "Right-click Minesweeper tiles to place flags.\n"
                            "Try Run... with: notepad, mspaint, winmine, winver.")

    def shutdown_dialog(self):
        win = AppWindow(self, "Shut Down Retro2000", 300, 150)
        tk.Label(win.body, text="What do you want the computer to do?",
                 font=FONT, bg=FACE).pack(pady=(14, 8))
        btns = tk.Frame(win.body, bg=FACE)
        btns.pack()
        tk.Button(btns, text="Shut down", font=FONT, width=10,
                  command=lambda: self.power_off(win)).pack(side="left", padx=4)
        tk.Button(btns, text="Restart", font=FONT, width=10,
                  command=lambda: self.restart(win)).pack(side="left", padx=4)
        tk.Button(btns, text="Cancel", font=FONT, width=10,
                  command=win.close).pack(side="left", padx=4)

    def power_off(self, win):
        win.close()
        for w in list(self.windows):
            w.close()
        screen = tk.Frame(self.root, bg="black")
        screen.place(x=0, y=0, relwidth=1, relheight=1)
        tk.Label(screen, bg="black", fg="#ffa500",
                 text="\nIt is now safe to turn off\nyour computer.\n",
                 font=("Tahoma", 18, "bold"), justify="center").pack(expand=True)
        tk.Label(screen, bg="black", fg="#666666",
                 text="(click anywhere to boot again)", font=FONT).pack(
            side="bottom", pady=12)
        screen.bind("<Button-1>", lambda e: (screen.destroy(), self.restart(None)))

    def restart(self, win):
        if win is not None:
            win.close()
        for w in list(self.windows):
            w.close()
        self.root.destroy()
        main()

    def show_bsod(self):
        for w in list(self.windows):
            w.close()
        text = (
            "\n\n\n\n"
            "              A problem has been detected and Retro2000 has been shut\n"
            "              down to prevent damage to your computer.\n\n"
            "              NOSTALGIA_OVERFLOW\n\n"
            "              If this is the first time you've seen this Stop error\n"
            "              screen, rewind your memories and try again. If this\n"
            "              screen appears again, insert a floppy disk.\n\n\n"
            "              Beginning dump of physical memory ...\n"
            "              Physical memory dump complete.\n\n"
            "              Press any key (or click) to continue _"
        )
        screen = tk.Frame(self.root, bg="#0000aa")
        screen.place(x=0, y=0, relwidth=1, relheight=1)
        tk.Label(screen, text=text, font=BSOD_FONT, bg="#0000aa", fg="white",
                 justify="left").pack(expand=True)
        screen.bind("<Button-1>", lambda e: screen.destroy())
        screen.bind("<Key>", lambda e: screen.destroy())
        screen.focus_set()


def boot_splash(root, done):
    screen = tk.Frame(root, bg="black")
    screen.place(x=0, y=0, relwidth=1, relheight=1)
    screen.lift()
    tk.Label(screen, text="Retro2000", font=("Tahoma", 34, "bold"),
             bg="black", fg="#3a6ea5").pack(expand=True)
    tk.Label(screen, text="\u00a9 2000 Nobody, Inc.", font=FONT,
             bg="black", fg="#808080").pack(side="bottom", pady=16)
    bar_bg = tk.Frame(screen, bg="black", width=260, height=14, bd=1,
                      relief="solid")
    bar_bg.pack(side="bottom", pady=20)
    bar_bg.pack_propagate(False)
    bar = tk.Frame(bar_bg, bg="#3a6ea5", width=0, height=10)
    bar.place(x=1, y=1)

    def grow(step=0):
        if step > 40:
            screen.destroy()
            done()
            return
        bar.configure(width=int(256 * step / 40))
        root.after(50, lambda: grow(step + 1))

    grow()


def main():
    root = tk.Tk()
    root.geometry("900x640")
    desktop = Desktop(root)

    def reveal():
        pass

    boot_splash(root, reveal)
    root.mainloop()


if __name__ == "__main__":
    main()
