#!/usr/bin/env python3
"""Retro88 - a text-mode mimic of Windows/286 2.11 running on
Compaq MS-DOS 3.31G. Pure standard library, ANSI terminal UI."""

import datetime
import os
import random
import shutil
import sys
import time

ESC = "\x1b"


def attr(*codes):
    return ESC + "[" + ";".join(str(c) for c in codes) + "m"


NORMAL = attr(0, 37, 40)
INVERSE = attr(0, 30, 47)
CYAN = attr(0, 36, 40)
YELLOW = attr(0, 33, 40)
RED = attr(0, 31, 40)
WHITE = attr(1, 37, 40)
RESET = attr(0)

COLS, ROWS = 80, 24


class Terminal:
    def __init__(self):
        size = shutil.get_terminal_size((COLS, ROWS))
        self.cols = max(size.columns, COLS)
        self.rows = max(size.lines, ROWS)
        self.out = sys.stdout

    def ok_size(self):
        return shutil.get_terminal_size((COLS, ROWS)).columns >= COLS and \
            shutil.get_terminal_size((COLS, ROWS)).lines >= ROWS

    def text(self, x, y, s, a=NORMAL):
        if x < 0 or y < 0 or x + len(s) > self.cols or y >= self.rows:
            s = s[: max(0, self.cols - x)]
            if x < 0 or not s:
                return
        self.out.write("%s[%d;%dH%s%s%s" % (ESC, y + 1, x + 1, a, s, RESET))

    def clear(self):
        self.out.write(ESC + "[2J" + ESC + "[H")

    def flush(self):
        self.out.flush()

    def sleep(self, seconds):
        if not getattr(self, "fast", False):
            time.sleep(seconds)


class KeyReader:
    def __init__(self, script=None):
        self.script = list(script) if script is not None else None
        self.fd = None
        self.old = None

    def __enter__(self):
        if self.script is None and os.name != "nt":
            import select as _s
            import termios
            import tty
            self.fd = sys.stdin.fileno()
            self.old = termios.tcgetattr(self.fd)
            tty.setraw(self.fd)
        return self

    def __exit__(self, *exc):
        if self.old is not None:
            import termios
            termios.tcsetattr(self.fd, termios.TCSADRAIN, self.old)
        return False

    def read(self):
        if self.script is not None:
            if not self.script:
                raise EOFError("scripted key list exhausted")
            return self._script_name(self.script.pop(0))
        if os.name == "nt":
            import msvcrt
            ch = msvcrt.getwch()
            if ch in ("\x00", "\xe0"):
                ch2 = msvcrt.getwch()
                return {"H": "UP", "P": "DOWN", "K": "LEFT", "M": "RIGHT",
                        "G": "HOME", "O": "END"}.get(ch2, "")
            return self._name(ch)
        ch = os.read(self.fd, 1).decode("utf-8", "replace")
        if ch == ESC:
            seq = ""
            import select as _s
            while True:
                r, _, _ = _s.select([self.fd], [], [], 0.05)
                if not r:
                    break
                seq += os.read(self.fd, 1).decode("utf-8", "replace")
            return {"[A": "UP", "[B": "DOWN", "[C": "RIGHT", "[D": "LEFT",
                    "[H": "HOME", "[F": "END"}.get(seq, "ESC" if not seq else "")
        return self._name(ch)

    def read_timeout(self, seconds):
        if self.script is not None:
            return self.script.pop(0) if self.script else None
        if os.name == "nt":
            import msvcrt
            import msvcrt as m
            t0 = time.time()
            while time.time() - t0 < seconds:
                if m.kbhit():
                    return self.read()
                time.sleep(0.05)
            return None
        import select as _s
        r, _, _ = _s.select([self.fd], [], [], seconds)
        if r:
            return self.read()
        return None

    def _script_name(self, k):
        if k.startswith(ESC) and len(k) > 1:
            return {"[A": "UP", "[B": "DOWN", "[C": "RIGHT", "[D": "LEFT",
                    "[H": "HOME", "[F": "END"}.get(k[1:], "")
        return self._name(k)

    @staticmethod
    def _name(ch):
        if ch in ("\r", "\n"):
            return "ENTER"
        if ch == "\t":
            return "TAB"
        if ch in ("\x7f", "\x08"):
            return "BS"
        if ch == "\x03":
            return "QUIT"
        if ch == ESC:
            return "ESC"
        return ch


class Ctx:
    def __init__(self):
        self.fast = False
        self.dos_cwd = []
        self.win_cwd = ["WINDOWS"]
        self.drive = "C"
        self.contents = {
            (): {
                "AUTOEXEC.BAT": "@ECHO OFF\r\nPROMPT $p$g\r\nPATH C:\\DOS;C:\\WINDOWS\r\nSET TEMP=C:\\TEMP\r\nMOUSE.COM\r\n",
                "CONFIG.SYS": "FILES=30\r\nBUFFERS=20\r\nDEVICE=C:\\DOS\\HIMEM.SYS\r\nSTACKS=9,128\r\n",
            },
            ("WINDOWS",): {
                "README.TXT": "Retro88\r\n\r\nA text-mode tribute to\r\nMicrosoft Windows/286 2.11\r\nrunning on Compaq MS-DOS 3.31G.\r\n\r\nType WIN at the C:\\> prompt.\r\n",
            },
        }
        self.fs = {
            "COMMAND.COM": (25307, " 8-11-88"),
            "AUTOEXEC.BAT": (141, " 8-11-88"),
            "CONFIG.SYS": (87, " 8-11-88"),
            "MOUSE.COM": (56467, " 8-11-88"),
            "WIN.COM": (69312, " 8-11-88"),
            "WINDOWS": {
                "WIN.COM": (69312, " 8-11-88"),
                "WIN200.OVL": (814400, " 8-11-88"),
                "NOTEPAD.EXE": (21712, " 9-14-88"),
                "CALC.EXE": (26976, " 9-14-88"),
                "CLOCK.EXE": (8160, " 9-14-88"),
                "CARDFILE.EXE": (37936, " 9-14-88"),
                "REVERSI.EXE": (15552, " 9-14-88"),
                "TERMINAL.EXE": (45904, " 9-14-88"),
                "CLIPBRD.EXE": (14336, " 9-14-88"),
                "PRACTICE.WRI": (40185, " 9-14-88"),
                "README.TXT": (364, " 9-14-88"),
            },
            "DOS": {
                "FORMAT.COM": (11743, " 8-11-88"),
                "CHKDSK.COM": (16400, " 8-11-88"),
                "DISKCOPY.COM": (4520, " 8-11-88"),
                "EDLIN.EXE": (7526, " 8-11-88"),
                "MORE.COM": (313, " 8-11-88"),
                "SORT.EXE": (1911, " 8-11-88"),
                "HIMEM.SYS": (11312, " 8-11-88"),
            },
            "TEMP": {},
        }
        self.fs_a = {
            "SETUP.EXE": (25076, "10-18-88"),
        }

    def sleep(self, seconds):
        if not self.fast:
            time.sleep(seconds)

    def dir_dict(self, cwd):
        base = self.fs if self.drive == "C" else self.fs_a
        d = base
        for part in cwd:
            d = d[part]
        return d

    def get_text(self, cwd, name):
        cont = self.contents.get(tuple(cwd), {})
        return cont.get(name)


def box(term, x, y, w, h, title=None, double=True, title_inv=True):
    if double:
        tl, tr, bl, br, hh, vv = "\u2554", "\u2557", "\u255a", "\u255d", "\u2550", "\u2551"
    else:
        tl, tr, bl, br, hh, vv = "\u250c", "\u2510", "\u2514", "\u2518", "\u2500", "\u2502"
    term.text(x, y, tl + hh * (w - 2) + tr)
    for i in range(1, h - 1):
        term.text(x, y + i, vv)
        term.text(x + w - 1, y + i, vv)
        term.text(x + 1, y + i, " " * (w - 2))
    term.text(x, y + h - 1, bl + hh * (w - 2) + br)
    if title:
        t = " %s " % title
        tx = x + max(1, (w - len(t)) // 2)
        term.text(tx, y, t, INVERSE if title_inv else CYAN)


def message_box(term, keys, title, lines, buttons=("OK",)):
    w = min(max(max(len(l) for l in lines + [title]) + 8, 32), 76)
    h = len(lines) + 4
    x = (COLS - w) // 2
    y = (ROWS - h) // 2 - 1
    box(term, x, y, w, h, title)
    for i, l in enumerate(lines):
        term.text(x + (w - len(l)) // 2, y + 2 + i, l)
    sel = 0

    def draw_buttons():
        widths = [len(b) + 4 for b in buttons]
        total = sum(widths) + 2 * (len(buttons) - 1)
        bx = x + (w - total) // 2
        for i, b in enumerate(buttons):
            label = "[ %s ]" % b
            term.text(bx, y + h - 2, label, INVERSE if i == sel else NORMAL)
            bx += widths[i] + 2

    draw_buttons()
    term.flush()
    while True:
        k = keys.read()
        if k == "ENTER":
            return sel
        if k == "ESC":
            return -1
        if k in ("LEFT", "UP") and len(buttons) > 1:
            sel = (sel - 1) % len(buttons)
            draw_buttons()
            term.flush()
        if k in ("RIGHT", "DOWN") and len(buttons) > 1:
            sel = (sel + 1) % len(buttons)
            draw_buttons()
            term.flush()


def prompt_box(term, keys, title, label, default=""):
    w = max(len(title) + 8, len(label) + 16, 40)
    h = 6
    x = (COLS - w) // 2
    y = (ROWS - h) // 2 - 1
    box(term, x, y, w, h, title)
    term.text(x + 3, y + 2, label)
    term.text(x + 3 + len(label) + 1, y + 2, default)
    term.text(x + 3, y + 4, "[ OK ]", INVERSE)
    term.flush()
    return read_line(term, keys, x + 3 + len(label) + 1, y + 2, "", default)


def read_line(term, keys, x, y, prompt="", default=""):
    buf = default
    term.text(x, y, prompt + buf, NORMAL)
    term.flush()
    while True:
        k = keys.read()
        if k == "ENTER":
            return buf
        if k == "ESC":
            return None
        if k == "QUIT":
            return None
        if k == "BS":
            buf = buf[:-1]
        elif len(k) == 1 and " " <= k <= "~":
            buf += k
        term.text(x, y, " " * (len(prompt) + len(buf) + 2))
        term.text(x, y, prompt + buf, NORMAL)
        term.flush()


def draw_menubar(term, menus, active, x, y):
    cx = x
    for i, (name, _) in enumerate(menus):
        label = name
        term.text(cx, y, label, INVERSE if i == active else NORMAL)
        cx += len(label) + 4


def menu_loop(term, keys, menus, x, y):
    idx = 0
    offsets = []
    cx = x
    for name, _ in menus:
        offsets.append(cx)
        cx += len(name) + 4
    while True:
        draw_menubar(term, menus, idx, x, y)
        term.flush()
        k = keys.read()
        if k == "ESC" or k == "QUIT":
            draw_menubar(term, menus, -1, x, y)
            term.flush()
            return None
        if k == "LEFT":
            idx = (idx - 1) % len(menus)
        elif k == "RIGHT":
            idx = (idx + 1) % len(menus)
        elif k in ("ENTER", "DOWN", "UP"):
            res = dropdown(term, keys, menus[idx][1], offsets[idx], y + 1)
            draw_menubar(term, menus, -1, x, y)
            term.flush()
            if res is not None:
                return (menus[idx][0], res)
        elif k == "TAB":
            idx = (idx + 1) % len(menus)


def dropdown(term, keys, items, x, y):
    labels = [i for i in items if i != "-"]
    w = max(len(i) for i in items if i != "-") + 6
    h = len(items) + 2
    box(term, x, y, w, h, double=False)
    order = [i for i, it in enumerate(items) if it != "-"]
    sel_pos = 0

    def draw_items():
        for i, it in enumerate(items):
            if it == "-":
                term.text(x + 1, y + 1 + i, "\u2500" * (w - 2))
            else:
                term.text(x + 3, y + 1 + i, it,
                          INVERSE if order[sel_pos] == i else NORMAL)
        term.flush()

    draw_items()
    while True:
        k = keys.read()
        if k == "ESC":
            return None
        if k == "UP":
            sel_pos = (sel_pos - 1) % len(order)
            draw_items()
        elif k == "DOWN":
            sel_pos = (sel_pos + 1) % len(order)
            draw_items()
        elif k == "ENTER":
            return items[order[sel_pos]]


def fmt_size(n):
    return str(n).rjust(7)


def boot(ctx, term, keys):
    term.clear()
    term.flush()
    ctx.sleep(0.6)
    lines = [
        (4, "COMPAQ PERSONAL COMPUTER 286"),
        (5, "ROM BIOS  Version 1.09.C"),
        (7, "640K Base Memory"),
    ]
    for y, l in lines:
        term.text(20, y, l, WHITE)
    term.flush()
    ctx.sleep(0.5)
    if not ctx.fast:
        for k in range(64, 641, 32):
            term.text(20, 8, "%dK Extended Memory Test" % (k * 4), WHITE)
            term.flush()
            time.sleep(0.01)
        term.text(20, 8, "2048K Extended Memory OK   ", WHITE)
    else:
        term.text(20, 8, "2048K Extended Memory OK", WHITE)
    term.flush()
    ctx.sleep(0.6)
    term.text(30, 11, "Starting MS-DOS ...", NORMAL)
    term.flush()
    ctx.sleep(0.8)

    now = datetime.datetime.now()
    term.text(4, 14, "Current date is %s %s" %
              (now.strftime("%a"), now.strftime("%m-%d-%Y")))
    term.flush()
    read_line(term, keys, 4, 15, "Enter new date (mm-dd-yy): ")
    term.text(4, 17, "Current time is %s" % now.strftime("%H:%M:%S.00"))
    term.flush()
    read_line(term, keys, 4, 18, "Enter new time: ")
    term.clear()
    banner = [
        "The COMPAQ Personal Computer DOS",
        "Version 3.31G",
        "",
        "(C)Copyright Compaq Computer Corporation 1982, 1988",
        "(C)Copyright Microsoft Corporation 1981, 1988",
    ]
    for i, l in enumerate(banner):
        term.text(4, 1 + i, l)
    term.flush()
    ctx.sleep(1.2)


def path_str(ctx, cwd):
    return ctx.drive + ":\\" + "\\".join(cwd)


def dos_dir_lines(ctx, cwd):
    d = ctx.dir_dict(cwd)
    vol = "WORDSTAR_SETUP" if ctx.drive == "A" else "COMPAQ_286"
    out = [" Volume in drive %s is %s" % (ctx.drive, vol),
           " Directory of  " + path_str(ctx, cwd), ""]
    dirs = sorted(k for k, v in d.items() if isinstance(v, dict))
    files = sorted(k for k, v in d.items() if not isinstance(v, dict))
    for name in dirs:
        out.append(" %-8s     <DIR>         %s   12:00p" %
                   (name.split(".")[0], d[name] and " 3-11-88" or " 3-11-88"))
    for name in files:
        size, date = d[name]
        parts = name.split(".")
        base = parts[0][:8]
        ext = parts[1][:3] if len(parts) > 1 else ""
        out.append(" %-8s %-3s %s %s  12:00p" % (base, ext, fmt_size(size), date))
    total = sum(v[0] for k, v in d.items() if not isinstance(v, dict))
    n_files = len(files)
    n_dirs = len(dirs)
    out += ["", " %d File(s)   %d bytes" % (n_files, total),
            "            1047552 bytes free"]
    return out


def print_lines(term, keys, lines, page=18):
    for i, l in enumerate(lines):
        term.text(1, (i % page) + 1, " " * (COLS - 2))
        term.text(1, (i % page) + 1, l)
        term.flush()
        if (i + 1) % page == 0 and i + 1 < len(lines):
            term.text(1, ROWS - 1, " Press any key to continue . . . ")
            term.flush()
            keys.read()
            term.text(1, ROWS - 1, " " * (COLS - 2))
            term.text(1, 1, " " * (COLS - 2))
    term.flush()


def resolve_prog(ctx, tok):
    t = tok.strip().upper().replace("/", "\\")
    if not t or t.endswith(":"):
        return None
    name = t.split("\\")[-1]
    if name == "SETUP.EXE":
        if t.startswith("A:"):
            return "setup"
        if ctx.drive == "A" and ":" not in t and "\\" not in t:
            return "setup"
        return None
    if name in ("WS", "WS.EXE"):
        if "WS4" in ctx.fs:
            return "wordstar"
        return "missing"
    return None


def dos_execute(ctx, term, keys, line):
    parts = line.strip().split()
    if not parts:
        return ""
    cmd = parts[0].upper()
    arg = parts[1] if len(parts) > 1 else ""
    cwd = ctx.dos_cwd

    def show(lines):
        print_lines(term, keys, lines)

    if cmd in ("A:", "B:", "C:"):
        if cmd == "B:":
            show(["Not ready reading drive B:", "",
                  "Abort, Retry, Fail?"])
        else:
            ctx.drive = cmd[0]
            ctx.dos_cwd = []
            term.clear()
            term.flush()
        return ""
    prog = resolve_prog(ctx, cmd)
    if prog == "setup":
        setup_app(ctx, term, keys)
        return ""
    if prog == "wordstar":
        wordstar_app(ctx, term, keys)
        return ""
    if prog == "missing":
        show(["File not found"])
        return ""
    if cmd == "DIR":
        show(dos_dir_lines(ctx, cwd))
    elif cmd == "CLS":
        term.clear()
        term.flush()
    elif cmd == "VER":
        show(["", "MS-DOS Version 3.31G", ""])
    elif cmd == "DATE":
        now = datetime.datetime.now()
        show(["Current date is %s %s" %
              (now.strftime("%a"), now.strftime("%m-%d-%Y"))])
        read_line(term, keys, 1, 3, "Enter new date (mm-dd-yy): ")
    elif cmd == "TIME":
        now = datetime.datetime.now()
        show(["Current time is %s" % now.strftime("%H:%M:%S.00")])
        read_line(term, keys, 1, 3, "Enter new time: ")
    elif cmd == "TYPE":
        if not arg:
            show(["Required parameter missing"])
        else:
            name = arg.upper()
            text = ctx.get_text(cwd, name)
            if text is None:
                show(["File not found - %s" % name])
            else:
                show(text.replace("\r\n", "\n").rstrip("\n").split("\n"))
    elif cmd == "CD":
        if not arg:
            show([path_str(ctx, cwd)])
        elif arg == "\\":
            ctx.dos_cwd = []
        elif arg == "..":
            if cwd:
                ctx.dos_cwd.pop()
        else:
            target = arg.upper()
            d = ctx.dir_dict(cwd)
            if target in d and isinstance(d[target], dict):
                ctx.dos_cwd.append(target)
            else:
                show(["Invalid directory"])
    elif cmd == "PROMPT":
        pass
    elif cmd == "HELP":
        show(["Available commands:",
              "  DIR CLS VER DATE TIME TYPE CD WIN EXIT",
              "  A:  C:            switch drives (B: has no disk)",
              "",
              "Put the WordStar Setup disk in drive A and type",
              "A:\\SETUP.EXE to install WordStar 4.0, then type WS.",
              "",
              "Type WIN to start Windows/286 2.11."])
    elif cmd == "WIN":
        return "win"
    elif cmd == "EXIT":
        return "quit"
    else:
        show(["Bad command or file name"])
    return ""


def dos_prompt_line(term, keys, ctx):
    prompt = path_str(ctx, ctx.dos_cwd) + ">"
    term.text(1, 1, " " * (COLS - 2))
    term.text(1, ROWS - 2, " " * (COLS - 2))
    term.text(1, ROWS - 2, prompt, WHITE)
    term.flush()
    line = read_line(term, keys, 1 + len(prompt), ROWS - 2, "")
    return line or ""


def dos_session(ctx, term, keys):
    while True:
        line = dos_prompt_line(term, keys, ctx)
        action = dos_execute(ctx, term, keys, line)
        if action == "win":
            return "win"
        if action == "quit":
            return "quit"


def splash(ctx, term, keys):
    term.clear()
    art = [
        "\u2588\u2588\u2557    \u2588\u2588\u2557\u2588\u2588\u2557\u2588\u2588\u2588\u2557   \u2588\u2588\u2557",
        "\u2588\u2588\u2551    \u2588\u2588\u2551\u2588\u2588\u2551\u2588\u2588\u2588\u2588\u2557  \u2588\u2588\u2551",
        "\u2588\u2588\u2551 \u2588\u2557 \u2588\u2588\u2551\u2588\u2588\u2551\u2588\u2588\u2554\u2588\u2588\u2557 \u2588\u2588\u2551",
        "\u2588\u2588\u2551\u2588\u2588\u2588\u2557\u2588\u2588\u2551\u2588\u2588\u2551\u2588\u2588\u2551\u255a\u2588\u2588\u2557\u2588\u2588\u2551",
        "\u255a\u2588\u2588\u2554\u2588\u2588\u2588\u2554\u255d\u2588\u2588\u2551\u2588\u2588\u2551 \u255a\u2588\u2588\u2588\u2588\u2551",
        " \u255a\u2550\u255d\u255a\u2550\u255d \u255a\u2550\u255d\u255a\u2550\u255d  \u255a\u2550\u2550\u2550\u255d",
    ]
    for i, l in enumerate(art):
        term.text((COLS - len(l)) // 2, 4 + i, l, WHITE)
    box(term, (COLS - 46) // 2, 12, 46, 6)
    term.text((COLS - 26) // 2, 14, "The Microsoft Windows/286", WHITE)
    term.text((COLS - 11) // 2, 15, "Version 2.11")
    term.text((COLS - 40) // 2, 20,
              "(C)Copyright Microsoft Corp. 1985-1988")
    term.text((COLS - 34) // 2, 22, "Retro88", CYAN)
    term.flush()
    t0 = time.time()
    while True:
        k = keys.read_timeout(0.5 if not ctx.fast else 0.01)
        if k or (ctx.fast and time.time() - t0 > 0.1):
            break


EXEC_MENUS = [
    ("File", ["Run...", "Command Prompt", "-", "End Session..."]),
    ("View", ["by Name", "by Date"]),
    ("Special", ["About MS-DOS Executive...", "About Retro88..."]),
]

EX_X, EX_Y, EX_W, EX_H = 3, 1, 74, 21


def exec_entries(ctx, cwd, sort_key):
    d = ctx.dir_dict(cwd)
    dirs = sorted(k for k, v in d.items() if isinstance(v, dict))
    files = [(k, v) for k, v in d.items() if not isinstance(v, dict)]
    if sort_key == "by Date":
        files.sort(key=lambda kv: kv[1][1])
    else:
        files.sort(key=lambda kv: kv[0])
    return [(n, True, 0, " 3-11-88") for n in dirs] + \
           [(n, False, v[0], v[1]) for n, v in files]


def render_exec(term, ctx, cwd, entries, sel, bar_active=False, bar_idx=0):
    term.clear()
    box(term, EX_X, EX_Y, EX_W, EX_H)
    title = " MS-DOS Executive "
    term.text(EX_X + 2, EX_Y, title, INVERSE)
    draw_menubar(term, EXEC_MENUS, bar_idx if bar_active else -1, EX_X + 2, EX_Y + 2)
    drive_y = EX_Y + 3
    term.text(EX_X + 3, drive_y, "A:    B:    ")
    term.text(EX_X + 3 + 12, drive_y, "C:", INVERSE)
    list_y = EX_Y + 5
    max_rows = EX_Y + EX_H - 4 - list_y
    for i, (name, is_dir, size, date) in enumerate(entries[:max_rows]):
        if is_dir:
            line = name.ljust(14) + "<DIR>"
        else:
            line = name.ljust(14) + fmt_size(size) + "  " + date
        term.text(EX_X + 3, list_y + i, line.ljust(EX_W - 7),
                  INVERSE if i == sel else NORMAL)
    term.text(EX_X + 3, EX_Y + EX_H - 2,
              ("C:\\" + "\\".join(cwd)).ljust(EX_W - 6), CYAN)
    hint = " \u2191\u2193=Select  ENTER=Open  ESC=Menu  (type WIN at DOS to exit) "
    term.text(1, ROWS - 1, hint[: COLS - 2], INVERSE)
    term.flush()


def run_program(ctx, term, keys, name):
    base = name.strip().upper()
    tail = base.split("\\")[-1]
    if tail == "SETUP.EXE":
        setup_app(ctx, term, keys, from_windows=True)
        return
    if tail in ("WS", "WS.EXE"):
        if "WS4" in ctx.fs:
            wordstar_app(ctx, term, keys)
        else:
            message_box(term, keys, "WordStar",
                        ["WordStar is not installed.",
                         "Type A:\\SETUP.EXE at the DOS prompt."])
        return
    if tail == "CARDFILE.EXE":
        cardfile_app(ctx, term, keys)
        return
    if base in ("NOTEPAD.EXE", "NOTEPAD"):
        notepad_app(ctx, term, keys)
    elif base in ("CALC.EXE", "CALC"):
        calc_app(ctx, term, keys)
    elif base in ("CLOCK.EXE", "CLOCK"):
        clock_app(ctx, term, keys)
    elif base == "COMMAND.COM":
        dos_prompt_windows(ctx, term, keys)
    elif base == "WIN.COM":
        message_box(term, keys, "Windows/286",
                    ["Windows is already running."])
    elif base in ("TERMINAL.EXE", "TERMINAL"):
        terminal_app(ctx, term, keys)
    elif base in ("REVERSI.EXE", "REVERSI"):
        reversi_app(ctx, term, keys)
    elif base in ("CLIPBRD.EXE", "PRACTICE.WRI"):
        message_box(term, keys, "Retro88",
                    ["%s is not included in" % base,
                     "this edition."])
    elif base == "README.TXT" or base.endswith(".TXT"):
        text = ctx.get_text(ctx.win_cwd, base) or ""
        lines = text.replace("\r\n", "\n").rstrip("\n").split("\n")
        message_box(term, keys, base, lines[:8] or ["(empty)"])
    else:
        message_box(term, keys, "MS-DOS Executive",
                    ["Cannot run %s." % name.strip(),
                     "The file is not executable,",
                     "or is not part of this edition."])


def executive(ctx, term, keys):
    cwd = list(ctx.win_cwd)
    sort_key = "by Name"
    sel = 0
    entries = exec_entries(ctx, cwd, sort_key)
    while True:
        render_exec(term, ctx, cwd, entries, sel)
        k = keys.read()
        if k == "UP":
            sel = max(0, sel - 1)
        elif k == "DOWN":
            sel = min(len(entries) - 1, sel + 1)
        elif k == "QUIT":
            return "end"
        elif k in ("ENTER", "RIGHT"):
            if not entries:
                continue
            name, is_dir, _, _ = entries[sel]
            if is_dir:
                cwd.append(name)
                sel = 0
                entries = exec_entries(ctx, cwd, sort_key)
            else:
                run_program(ctx, term, keys, name)
                entries = exec_entries(ctx, cwd, sort_key)
        elif k in ("ESC", "F10"):
            res = menu_loop(term, keys, EXEC_MENUS, EX_X + 2, EX_Y + 2)
            if res is None:
                continue
            menu, item = res
            if menu == "File" and item == "Run...":
                name = prompt_box(term, keys, "Run", "Program Name:")
                if name and name.strip():
                    run_program(ctx, term, keys, name.strip())
            elif menu == "File" and item == "Command Prompt":
                dos_prompt_windows(ctx, term, keys)
            elif menu == "File" and item == "End Session...":
                r = message_box(term, keys, "MS-DOS Executive",
                                ["This will end your Windows session."],
                                buttons=("OK", "Cancel"))
                if r == 0:
                    return "end"
            elif menu == "View" and item in ("by Name", "by Date"):
                sort_key = item
            elif menu == "Special" and item == "About MS-DOS Executive...":
                message_box(term, keys, "About MS-DOS Executive",
                            ["MS-DOS Executive",
                             "Microsoft Windows/286 Version 2.11",
                             "(C) Microsoft Corp. 1985-1988"])
            elif menu == "Special" and item == "About Retro88...":
                message_box(term, keys, "About Retro88",
                            ["Retro88 - a text-mode tribute",
                             "to Windows/286 2.11 on",
                             "Compaq MS-DOS 3.31G."])
            sel = min(sel, max(0, len(entries) - 1))


def notepad_app(ctx, term, keys, filename=None, text=""):
    lines = text.split("\n") if text else [""]
    cy, cx = 0, 0
    name = filename or "(untitled)"
    modified = False
    menus = [("File", ["New", "Save...", "Exit"])]

    def render():
        term.clear()
        x, y, w, h = 3, 1, 74, 21
        box(term, x, y, w, h)
        star = " *" if modified else ""
        term.text(x + 2, y, " Notepad - %s%s " % (name, star), INVERSE)
        draw_menubar(term, menus, -1, x + 2, y + 2)
        inner_h = h - 5
        for i in range(inner_h):
            ln = lines[i] if i < len(lines) else ""
            ln = ln[: w - 6]
            term.text(x + 2, y + 3 + i, ln.ljust(w - 4))
        cur = lines[cy][: w - 6] if cy < len(lines) else ""
        ch = cur[cx] if cx < len(cur) else " "
        term.text(x + 2 + cx, y + 3 + cy, ch, INVERSE)
        term.text(1, ROWS - 1,
                  " \u2191\u2193\u2190\u2192=Cursor  ENTER=New line  BS=Delete  ESC=Menu ",
                  INVERSE)
        term.flush()

    while True:
        render()
        k = keys.read()
        w_max = 70
        if k in ("UP", "DOWN", "LEFT", "RIGHT"):
            if k == "UP":
                cy = max(0, cy - 1)
                cx = min(cx, len(lines[cy]))
            elif k == "DOWN":
                cy = min(len(lines) - 1, cy + 1)
                cx = min(cx, len(lines[cy]))
            elif k == "LEFT":
                if cx > 0:
                    cx -= 1
                elif cy > 0:
                    cy -= 1
                    cx = len(lines[cy])
            elif k == "RIGHT":
                if cx < len(lines[cy]):
                    cx += 1
                elif cy < len(lines) - 1:
                    cy += 1
                    cx = 0
        elif k == "ENTER":
            rest = lines[cy][cx:]
            lines[cy] = lines[cy][:cx]
            lines.insert(cy + 1, rest)
            cy += 1
            cx = 0
            modified = True
        elif k == "BS":
            if cx > 0:
                lines[cy] = lines[cy][:cx - 1] + lines[cy][cx:]
                cx -= 1
                modified = True
            elif cy > 0:
                cx = len(lines[cy - 1])
                lines[cy - 1] += lines.pop(cy)
                cy -= 1
                modified = True
        elif k in ("ESC",):
            res = menu_loop(term, keys, menus, 5, 3)
            if res is None:
                continue
            item = res[1]
            if item == "New":
                lines = [""]
                cy = cx = 0
                name = "(untitled)"
                modified = False
            elif item == "Save...":
                fname = prompt_box(term, keys, "Save As", "File Name:",
                                   "UNTITLED.TXT")
                if fname:
                    fname = fname.strip().upper()
                    if "." not in fname:
                        fname += ".TXT"
                    content = "\r\n".join(lines) + "\r\n"
                    ctx.dir_dict(ctx.win_cwd)[fname] = (len(content), " 3-11-88")
                    ctx.contents.setdefault(tuple(ctx.win_cwd), {})[fname] = content
                    name = fname
                    modified = False
            elif item == "Exit":
                return
        elif k == "QUIT":
            return
        elif len(k) == 1 and " " <= k <= "~":
            if cx <= w_max:
                lines[cy] = lines[cy][:cx] + k + lines[cy][cx:]
                cx += 1
                modified = True


CALC_LABELS = [
    ["C", "(", ")", "/"],
    ["7", "8", "9", "*"],
    ["4", "5", "6", "-"],
    ["1", "2", "3", "+"],
    ["0", ".", "=", "%"],
]


def calc_app(ctx, term, keys):
    disp = "0"
    acc = None
    op = None
    fresh = True
    pr, pc = 0, 0

    def evaluate(a, o, b):
        try:
            if o == "+":
                r = a + b
            elif o == "-":
                r = a - b
            elif o == "*":
                r = a * b
            elif o == "/":
                r = a / b if b != 0 else None
            elif o == "%":
                r = a % b if b != 0 else None
            else:
                r = b
        except Exception:
            r = None
        return r

    def fmt(v):
        if v is None:
            return "E"
        if abs(v) > 1e12:
            return "E"
        if v == int(v) and abs(v) < 1e12:
            return str(int(v))
        return ("%.10f" % v).rstrip("0").rstrip(".")

    def press(key):
        nonlocal disp, acc, op, fresh
        if key == "C":
            disp, acc, op, fresh = "0", None, None, True
        elif disp == "E" and key != "C":
            return
        elif key in "0123456789":
            if fresh:
                disp = key
                fresh = False
            elif len(disp) < 12:
                disp = disp + key if disp != "0" else key
        elif key == ".":
            if fresh:
                disp, fresh = "0.", False
            elif "." not in disp:
                disp += "."
        elif key in "+-*/%":
            if op and not fresh:
                acc = evaluate(acc, op, float(disp))
                disp = fmt(acc)
            else:
                acc = float(disp) if acc is None else acc
            op = key
            fresh = True
            if disp == "E":
                acc, op, fresh = None, None, True
        elif key == "(":
            disp = "(" + disp if not disp.startswith("(") else disp[1:]
        elif key == ")":
            disp = disp[1:] if disp.startswith("(") else disp
        elif key == "=":
            if op and acc is not None and not fresh:
                try:
                    val = float(disp.replace("(", "").replace(")", ""))
                    r = evaluate(acc, op, val)
                except ValueError:
                    r = None
                disp = fmt(r)
                acc, op, fresh = None, None, True

    def render():
        term.clear()
        x, y, w, h = 27, 4, 26, 14
        box(term, x, y, w, h)
        term.text(x + 2, y, " Calculator ", INVERSE)
        d = disp[-14:].rjust(w - 4)
        term.text(x + 2, y + 2, d, INVERSE)
        for r, row in enumerate(CALC_LABELS):
            for c, lab in enumerate(row):
                bx = x + 3 + c * 5
                by = y + 4 + r
                term.text(bx, by, " %s " % lab.center(2),
                          INVERSE if (r, c) == (pr, pc) else NORMAL)
        term.text(1, ROWS - 1,
                  " Type digits/operators  \u2191\u2193\u2190\u2192=Move  ENTER=Press  ESC=Exit ",
                  INVERSE)
        term.flush()

    while True:
        render()
        k = keys.read()
        if k == "ESC" or k == "QUIT":
            return
        elif k == "UP":
            pr = (pr - 1) % len(CALC_LABELS)
        elif k == "DOWN":
            pr = (pr + 1) % len(CALC_LABELS)
        elif k == "LEFT":
            pc = (pc - 1) % 4
        elif k == "RIGHT":
            pc = (pc + 1) % 4
        elif k == "ENTER":
            press(CALC_LABELS[pr][pc])
        elif len(k) == 1:
            if k in "0123456789.=+-*/%()" or k.upper() == "C":
                press(k.upper() if k in "cC" else k)


def clock_app(ctx, term, keys):
    for _ in range(2 if ctx.fast else 100000):
        term.clear()
        box(term, 25, 7, 30, 10)
        term.text(28, 7, " Clock ", INVERSE)
        now = datetime.datetime.now()
        t = now.strftime("%H:%M:%S")
        term.text(40 - len(t) // 2 - 10, 11, t, WHITE)
        d = now.strftime("%a %m-%d-%Y")
        term.text(40 - len(d) // 2, 13, d)
        term.text(1, ROWS - 1, " ESC=Exit ".ljust(COLS - 2), INVERSE)
        term.flush()
        if ctx.fast:
            ctx.sleep(0.01)
        k = keys.read_timeout(1.0)
        if k:
            return


DIRS8 = [(dr, dc) for dr in (-1, 0, 1) for dc in (-1, 0, 1) if (dr, dc) != (0, 0)]

REVERSI_WEIGHTS = [
    [120, -20, 20, 5, 5, 20, -20, 120],
    [-20, -40, -5, -5, -5, -5, -40, -20],
    [20, -5, 15, 3, 3, 15, -5, 20],
    [5, -5, 3, 3, 3, 3, -5, 5],
    [5, -5, 3, 3, 3, 3, -5, 5],
    [20, -5, 15, 3, 3, 15, -5, 20],
    [-20, -40, -5, -5, -5, -5, -40, -20],
    [120, -20, 20, 5, 5, 20, -20, 120],
]


def reversi_flips(board, p, r, c):
    if board[r][c] != ".":
        return []
    o = "O" if p == "X" else "X"
    flips = []
    for dr, dc in DIRS8:
        line = []
        rr, cc = r + dr, c + dc
        while 0 <= rr < 8 and 0 <= cc < 8 and board[rr][cc] == o:
            line.append((rr, cc))
            rr += dr
            cc += dc
        if line and 0 <= rr < 8 and 0 <= cc < 8 and board[rr][cc] == p:
            flips += line
    return flips


def reversi_moves(board, p):
    moves = {}
    for r in range(8):
        for c in range(8):
            f = reversi_flips(board, p, r, c)
            if f:
                moves[(r, c)] = f
    return moves


def reversi_app(ctx, term, keys):
    board = [["."] * 8 for _ in range(8)]
    board[3][3] = "O"
    board[3][4] = "X"
    board[4][3] = "X"
    board[4][4] = "O"
    human, comp = "X", "O"
    cursor = [2, 3]
    turn = human

    def scores():
        x = sum(row.count("X") for row in board)
        o = sum(row.count("O") for row in board)
        return x, o

    def ai_move():
        moves = reversi_moves(board, comp)
        best, best_score = None, -10 ** 9
        for (r, c), f in moves.items():
            s = REVERSI_WEIGHTS[r][c] + 2 * len(f)
            if s > best_score:
                best, best_score = (r, c), s
        if best:
            board[best[0]][best[1]] = comp
            for r, c in moves[best]:
                board[r][c] = comp
        return best

    def render(status, legal):
        term.clear()
        box(term, 9, 1, 62, 22)
        term.text(11, 1, " Reversi ", INVERSE)
        for c in range(8):
            term.text(15 + c * 5, 3, "ABCDEFGH"[c], CYAN)
        for r in range(8):
            term.text(11, 4 + r, str(r + 1), CYAN)
            for c in range(8):
                piece = board[r][c]
                if piece == ".":
                    ch = "*" if (r, c) in legal else "."
                else:
                    ch = piece
                a = NORMAL
                if (r, c) == tuple(cursor):
                    a = INVERSE
                elif piece == "X":
                    a = WHITE
                term.text(15 + c * 5, 4 + r, "[%s]" % ch, a)
        x, o = scores()
        term.text(11, 13, "You (X): %-3d   Computer (O): %-3d" % (x, o), WHITE)
        term.text(11, 15, status[:56])
        term.text(1, ROWS - 1,
                  " \u2191\u2193\u2190\u2192=Move  ENTER=Place  * =legal move  ESC=Exit ",
                  INVERSE)
        term.flush()

    status = "Your move."
    while True:
        legal_h = reversi_moves(board, human)
        legal_c = reversi_moves(board, comp)
        if not legal_h and not legal_c:
            break
        if turn == human and not legal_h:
            render("You have no legal move - press ENTER to pass.", set())
            keys.read()
            turn = comp
            continue
        if turn == comp and not legal_c:
            render("Computer passes. Your move.", legal_h)
            ctx.sleep(0.8)
            turn = human
            continue
        if turn == human:
            render(status, legal_h)
            k = keys.read()
            if k in ("ESC", "QUIT"):
                return
            if k == "UP":
                cursor[0] = (cursor[0] - 1) % 8
            elif k == "DOWN":
                cursor[0] = (cursor[0] + 1) % 8
            elif k == "LEFT":
                cursor[1] = (cursor[1] - 1) % 8
            elif k == "RIGHT":
                cursor[1] = (cursor[1] + 1) % 8
            elif k == "ENTER":
                mv = tuple(cursor)
                if mv in legal_h:
                    board[mv[0]][mv[1]] = human
                    for r, c in legal_h[mv]:
                        board[r][c] = human
                    turn = comp
                    status = "Computer is thinking . . ."
                else:
                    status = "Not a legal move. Look for * squares."
        else:
            render("Computer is thinking . . .", legal_h)
            ctx.sleep(0.5 if not ctx.fast else 0)
            mv = ai_move()
            if mv:
                status = "Computer played %s%d." % ("ABCDEFGH"[mv[1]], mv[0] + 1)
            turn = human
    x, o = scores()
    if x > o:
        result = "You win, %d to %d!" % (x, o)
    elif o > x:
        result = "The computer wins, %d to %d." % (o, x)
    else:
        result = "A draw, %d to %d." % (x, o)
    render("Game over.", set())
    message_box(term, keys, "Reversi", ["Game over.", result])


BBS_BULLETINS = [
    "01  10-12-88  Welcome to the Retro BBS!  Read me first.",
    "02  10-14-88  System upgraded to 2400 baud. Wheee!",
    "03  10-19-88  Lost: one mouse for a bus card. Reward offered.",
    "04  10-21-88  Meeting of the Local BBS Users Group, Friday 8pm.",
]

BBS_FILES = [
    "LIST.BBS      1024  Listing of this system's files",
    "ANSI.EXE     14336  ANSI.SYS replacement, try it",
    "FONTS.ZIP    52224  256 glorious EGA fonts",
    "JOKES.TXT     2048  Cleaned up for family viewing",
]

BBS_CHAT = [
    "Hello there, %n. Quite a machine you have on the other end.",
    "2400 baud, you say? My modem barely keeps up with my thoughts.",
    "Windows 2.11, eh? I hear it can even overlap windows now.",
    "Well, time to tend to other callers, %n. Happy computing!",
]


def terminal_app(ctx, term, keys):
    menus = [("File", ["Dial...", "Exit"])]

    def render_idle():
        term.clear()
        box(term, 3, 1, 74, 21)
        term.text(5, 1, " Terminal - (disconnected) ", INVERSE)
        draw_menubar(term, menus, -1, 5, 3)
        term.text(8, 6, "COMPAQ 2400 bps External Modem", CYAN)
        term.text(8, 8, "Use File -> Dial... to connect to the Retro BBS.")
        term.text(1, ROWS - 1, " ESC=Menu ", INVERSE)
        term.flush()

    while True:
        render_idle()
        res = menu_loop(term, keys, menus, 5, 3)
        if res is None:
            continue
        item = res[1]
        if item == "Exit":
            return
        if item == "Dial...":
            number = prompt_box(term, keys, "Dial", "Phone Number:",
                                "555-2368")
            if not number:
                continue
            term.clear()
            typed = ""
            for ch in "ATDT" + number.strip():
                typed += ch
                term.text(3, 3, typed)
                term.flush()
                ctx.sleep(0.05)
            ctx.sleep(0.7)
            term.text(3, 5, "CONNECT 2400", WHITE)
            term.flush()
            ctx.sleep(0.9)

            term.clear()
            for i, l in enumerate([
                "\u2554\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2557",
                "\u2551            WELCOME TO THE RETRO BBS             \u2551",
                "\u2551        Running RBBS-PC 5.1  -  2400 baud        \u2551",
                "\u255a\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u255d",
            ]):
                term.text((COLS - 39) // 2, 3 + i, l, WHITE)
            name = read_line(term, keys, 4, 9, "Enter your first name: ", "")
            name = (name or "Guest").strip()[:12] or "Guest"
            term.text(4, 11, "Hello, %s!  Press:" % name)
            term.text(6, 12, "B - Read bulletins")
            term.text(6, 13, "F - List files")
            term.text(6, 14, "C - Chat with the Operator")
            term.text(6, 15, "G - Goodbye (log off)")
            term.text(1, ROWS - 1, " ESC=Hang up ", INVERSE)
            chat_i = 0
            while True:
                k = keys.read()
                if k in ("ESC", "QUIT"):
                    break
                if k in ("g", "G"):
                    term.text(4, 17, "Thanks for calling! Disconnecting . . .")
                    term.flush()
                    ctx.sleep(0.8)
                    term.text(4, 18, "NO CARRIER", RED)
                    term.flush()
                    ctx.sleep(1.0)
                    break
                if k in ("b", "B"):
                    term.text(4, 17, " " * 60)
                    for i, b in enumerate(BBS_BULLETINS):
                        term.text(6, 17 + i, b)
                    term.text(4, 22, "Press B/F/C/G to continue.")
                    term.flush()
                elif k in ("f", "F"):
                    term.text(4, 17, " " * 60)
                    for i, b in enumerate(BBS_BULLETINS):
                        term.text(6, 17 + i, " " * len(b))
                    for i, f in enumerate(BBS_FILES):
                        term.text(6, 17 + i, f)
                    term.text(4, 22, "Downloads are busy. Press B/F/C/G.")
                    term.flush()
                elif k in ("c", "C"):
                    msg = BBS_CHAT[chat_i % len(BBS_CHAT)].replace("%n", name)
                    chat_i += 1
                    term.text(4, 17, " " * 70)
                    term.text(4, 22, " " * 50)
                    term.text(4, 17, "Operator: %s" % msg)
                    if chat_i % len(BBS_CHAT) == 0:
                        term.text(4, 22, "The Operator hung up. (G) to log off.")
                    term.flush()
    return


WS_FILES = [
    ("WS.EXE", 54848),
    ("WSMSGS.OVR", 38144),
    ("WSOVLY1.OVR", 31232),
    ("WSHELP.OVR", 42880),
]


def setup_app(ctx, term, keys, from_windows=False):
    if "WS4" in ctx.fs:
        msg = ["WordStar 4.0 is already installed in C:\\WS4.",
               "Start it by typing WS at the DOS prompt."]
        if from_windows:
            message_box(term, keys, "WordStar Setup", msg)
        else:
            term.clear()
            for i, l in enumerate(msg):
                term.text(4, 3 + i, l)
            term.text(4, 6, "Press any key to continue . . . ")
            term.flush()
            keys.read()
        return
    term.clear()
    box(term, 8, 4, 64, 12)
    term.text(10, 4, " WordStar 4.0 Installation ", INVERSE)
    term.text(10, 6, "Welcome to the WordStar 4.0 installation program.")
    term.text(10, 7, "This program copies WordStar to your fixed disk.")
    term.flush()
    read_line(term, keys, 10, 10, "Install to directory: ", "C:\\WS4")
    term.text(10, 12, " " * 56)
    term.text(10, 12, "Insert the WordStar Program disk in drive A,")
    term.text(10, 13, "then press any key.")
    term.flush()
    keys.read()
    term.clear()
    box(term, 8, 4, 64, 16)
    term.text(10, 4, " WordStar 4.0 Installation ", INVERSE)
    for i, (name, size) in enumerate(WS_FILES):
        term.text(10, 6 + i * 2, "Copying %s  . . ." % name)
        term.flush()
        ctx.sleep(0.5)
        term.text(10, 7 + i * 2, "         %d bytes copied" % size)
        term.flush()
    ctx.fs["WS4"] = {name: (size, "12-14-88") for name, size in WS_FILES}
    term.text(10, 14, "Installation complete.")
    term.text(10, 16, "WordStar 4.0 is now in C:\\WS4.")
    term.text(10, 17, "Type WS to start WordStar.")
    term.text(10, 19, "Press any key to continue . . . ")
    term.flush()
    if from_windows:
        keys.read_timeout(1.5)
    else:
        keys.read()


def wordstar_app(ctx, term, keys, filename="LETTER.DOC"):
    lines = [""]
    cy, cx = 0, 0
    modified = False
    status = ""
    pending_k = False

    def do_save():
        content = "\r\n".join(lines) + "\r\n"
        ctx.fs.setdefault("WS4", {})[filename] = (len(content), "12-14-88")
        ctx.contents.setdefault(("WS4",), {})[filename] = content
        return "Saved to C:\\WS4\\%s" % filename

    def render():
        term.clear()
        head = ("C:\\WS4\\%s%s" % (filename, "*" if modified else "")).ljust(44)
        term.text(1, 0, head, INVERSE)
        pos = "Pg 1  Ln %-3d Col %-3d" % (cy + 1, cx + 1)
        term.text(COLS - 1 - len(pos), 0, pos, INVERSE)
        for i in range(20):
            ln = (lines[i] if i < len(lines) else "")[: 76]
            term.text(2, 1 + i, ln.ljust(77))
        cur = lines[cy][:76] if cy < len(lines) else ""
        ch = cur[cx] if cx < len(cur) else " "
        term.text(2 + cx, 1 + cy, ch, INVERSE)
        ruler = "L" + "----!----" * 8 + "----R"
        term.text(2, 21, ruler[:77], CYAN)
        hint = "^KS=Save  ^KD=Save+Exit  ^KQ=Quit  ^Y=Del line  ^G=Del char"
        term.text(1, 22, " " + (status + "  " + hint)[:78], INVERSE)
        if pending_k:
            term.text(1, 22, " ^K", RED)
        term.flush()

    while True:
        render()
        if pending_k:
            k = keys.read()
            pending_k = False
            if k in ("s", "S", "\x13"):
                status = do_save()
                modified = False
            elif k in ("d", "D", "\x04"):
                do_save()
                return
            elif k in ("q", "Q", "\x11"):
                r = message_box(term, keys, "WordStar",
                                ["Quit without saving?"],
                                buttons=("OK", "Cancel"))
                if r == 0:
                    return
                status = ""
            else:
                status = "Unknown ^K command."
            continue
        k = keys.read()
        w_max = 74
        if k in ("UP", "\x05"):
            cy = max(0, cy - 1)
            cx = min(cx, len(lines[cy]))
        elif k in ("DOWN", "\x18"):
            cy = min(len(lines) - 1, cy + 1)
            cx = min(cx, len(lines[cy]))
        elif k in ("LEFT", "\x13"):
            if cx > 0:
                cx -= 1
            elif cy > 0:
                cy -= 1
                cx = len(lines[cy])
        elif k in ("RIGHT", "\x04"):
            if cx < len(lines[cy]):
                cx += 1
            elif cy < len(lines) - 1:
                cy += 1
                cx = 0
        elif k == "ENTER":
            rest = lines[cy][cx:]
            lines[cy] = lines[cy][:cx]
            lines.insert(cy + 1, rest)
            cy += 1
            cx = 0
            modified = True
        elif k == "BS":
            if cx > 0:
                lines[cy] = lines[cy][:cx - 1] + lines[cy][cx:]
                cx -= 1
                modified = True
            elif cy > 0:
                cx = len(lines[cy - 1])
                lines[cy - 1] += lines.pop(cy)
                cy -= 1
                modified = True
        elif k == "\x19":
            if len(lines) > 1:
                lines.pop(cy)
                cy = min(cy, len(lines) - 1)
                cx = min(cx, len(lines[cy]))
                modified = True
        elif k == "\x07":
            if cx < len(lines[cy]):
                lines[cy] = lines[cy][:cx] + lines[cy][cx + 1:]
            elif cy < len(lines) - 1:
                lines[cy] += lines.pop(cy + 1)
            modified = True
        elif k == "\x0b":
            pending_k = True
        elif k == "ESC":
            status = "Use ^KQ to quit, ^KD to save and exit."
        elif k == "QUIT":
            return
        elif len(k) == 1 and " " <= k <= "~":
            if cx <= w_max:
                lines[cy] = lines[cy][:cx] + k + lines[cy][cx:]
                cx += 1
                modified = True


def cardfile_load(ctx):
    text = ctx.contents.get(("WINDOWS",), {}).get("CARDFILE.CRD")
    cards = []
    if text:
        for line in text.replace("\r\n", "\n").rstrip("\n").split("\n"):
            if line.startswith(">>> "):
                cards.append({"title": line[4:], "lines": []})
            elif cards:
                cards[-1]["lines"].append(line)
    if not cards:
        cards = [{"title": "Retro BBS",
                  "lines": ["555-2368", "2400 baud", "The Operator waits."]}]
    return cards


def cardfile_app(ctx, term, keys):
    cards = cardfile_load(ctx)
    cur = 0
    cx, cy = 0, 0
    status = ""

    def save():
        out = []
        for c in cards:
            out.append(">>> " + c["title"])
            out.extend(c["lines"])
        text = "\r\n".join(out) + "\r\n"
        ctx.fs["WINDOWS"]["CARDFILE.CRD"] = (len(text), " 3-11-88")
        ctx.contents.setdefault(("WINDOWS",), {})["CARDFILE.CRD"] = text

    def render():
        term.clear()
        box(term, 3, 1, 74, 21)
        term.text(5, 1, " Cardfile - CARDFILE.CRD ", INVERSE)
        card = cards[cur]
        term.text(5, 3, (" " + card["title"] + " ").ljust(60), INVERSE)
        for i in range(5):
            ln = card["lines"][i][: 58] if i < len(card["lines"]) else ""
            term.text(6, 4 + i, ln.ljust(58))
        body = card["lines"]
        cur_line = body[cy] if cy < len(body) else ""
        ch = cur_line[cx] if cx < len(cur_line) else " "
        term.text(6 + cx, 4 + cy, ch, INVERSE)
        idx_y = 11
        for j in range(len(cards)):
            pos = (cur + j) % len(cards)
            marker = "\u2591\u2591\u2591" if pos == cur else "   "
            term.text(6, idx_y + j, marker + " " + cards[pos]["title"][:50],
                      CYAN if pos == cur else NORMAL)
            if idx_y + j > 19:
                break
        term.text(5, 20, " " + (status + "  " +
                  "Type=Edit  ESC=Menu")[:68], INVERSE)
        term.flush()

    while True:
        render()
        k = keys.read()
        if k in ("ESC",):
            save()
            menus = [("Card", ["Add...", "Delete", "-", "Next", "Previous",
                               "Exit"])]
            res = menu_loop(term, keys, menus, 5, 3)
            if res is None:
                continue
            item = res[1]
            if item == "Add...":
                title = prompt_box(term, keys, "Add", "Index Line:", "")
                if title and title.strip():
                    cards.insert(cur + 1,
                                 {"title": title.strip()[:40], "lines": [""]})
                    cur += 1
                    cx = cy = 0
            elif item == "Delete":
                if len(cards) > 1:
                    cards.pop(cur)
                    cur %= len(cards)
                    cx = cy = 0
            elif item == "Next":
                cur = (cur + 1) % len(cards)
                cx = cy = 0
            elif item == "Previous":
                cur = (cur - 1) % len(cards)
                cx = cy = 0
            elif item == "Exit":
                save()
                return
        elif k == "QUIT":
            save()
            return
        elif k == "ENTER":
            line = cards[cur]["lines"][cy] if cy < len(cards[cur]["lines"]) else ""
            rest = line[cx:]
            if cy < len(cards[cur]["lines"]):
                cards[cur]["lines"][cy] = line[:cx]
                cards[cur]["lines"].insert(cy + 1, rest)
            else:
                cards[cur]["lines"].append("")
            cy += 1
            cx = 0
            save()
        elif k == "BS":
            body = cards[cur]["lines"]
            if cx > 0 and cy < len(body):
                body[cy] = body[cy][:cx - 1] + body[cy][cx:]
                cx -= 1
            elif cy > 0:
                cx = len(body[cy - 1])
                body[cy - 1] += body.pop(cy)
                cy -= 1
            save()
        elif k == "UP":
            cy = max(0, cy - 1)
            body = cards[cur]["lines"]
            cx = min(cx, len(body[cy]) if cy < len(body) else 0)
        elif k == "DOWN":
            body = cards[cur]["lines"]
            cy = min(max(len(body) - 1, 0), cy + 1)
            cx = min(cx, len(body[cy]) if cy < len(body) else 0)
        elif k == "LEFT":
            if cx > 0:
                cx -= 1
            elif cy > 0:
                cy -= 1
                cx = len(cards[cur]["lines"][cy])
        elif k == "RIGHT":
            body = cards[cur]["lines"]
            line = body[cy] if cy < len(body) else ""
            if cx < len(line):
                cx += 1
            elif cy < len(body):
                cy += 1
                cx = 0
        elif len(k) == 1 and " " <= k <= "~":
            body = cards[cur]["lines"]
            while len(body) <= cy:
                body.append("")
            body[cy] = body[cy][:cx] + k + body[cy][cx:]
            cx += 1
            save()


def dos_prompt_windows(ctx, term, keys):
    term.clear()
    term.text(1, 1, "Type EXIT to return to Windows/286.", CYAN)
    term.flush()
    while True:
        line = dos_prompt_line(term, keys, ctx)
        parts = line.strip().split()
        if parts and parts[0].upper() == "EXIT":
            return
        if parts and parts[0].upper() == "WIN":
            term.text(1, 1, "Windows is already running. Type EXIT to return. " + " " * 10)
            term.flush()
            continue
        dos_execute(ctx, term, keys, line)


def windows_session(ctx, term, keys):
    splash(ctx, term, keys)
    while True:
        result = executive(ctx, term, keys)
        if result == "end":
            term.clear()
            term.text(20, 10, "Windows session ended.", CYAN)
            term.flush()
            ctx.sleep(0.8)
            return


def main():
    fast = "--selftest" in sys.argv
    term = Terminal()
    term.fast = fast
    if not fast and not term.ok_size():
        print("Retro88 needs a terminal of at least 80x24 characters.")
        print("Resize your terminal window and try again.")
        return 1
    script = None
    if fast:
        script = os.environ.get("RETRO_SCRIPT", "")
        script = list(script) if script else DEFAULT_SCRIPT[:]
    ctx = Ctx()
    ctx.fast = fast
    with KeyReader(script) as keys:
        boot(ctx, term, keys)
        state = "dos"
        while True:
            if state == "dos":
                action = dos_session(ctx, term, keys)
                state = "windows" if action == "win" else "quit"
            elif state == "windows":
                windows_session(ctx, term, keys)
                state = "dos"
            else:
                break
        term.clear()
        term.text(1, 1, "Thanks for visiting 1988. Press ENTER to close.")
        term.flush()
        if not fast:
            keys.read()
    return 0


DEFAULT_SCRIPT = [
    "\r", "\r",
    "w", "i", "n", "\r",
    "x",
    ESC, "\r", "\r",
    "N", "O", "T", "E", "P", "A", "D", ".", "E", "X", "E", "\r",
    "h", "e", "l", "l", "o", " ", "r", "e", "t", "r", "o", "\r",
    ESC, "\r",
    ESC + "[B", ESC + "[B", "\r",
    ESC, "\r",
    ESC + "[B", ESC + "[B", "\r", "\r",
    "V", "E", "R", "\r",
    "E", "X", "I", "T", "\r",
]


if __name__ == "__main__":
    sys.exit(main() or 0)
