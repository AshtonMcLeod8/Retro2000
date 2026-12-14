# Retro88

A text-mode mimic of **Microsoft Windows/286 2.11** running on
**Compaq MS-DOS 3.31G** - in one Python file, standard library only
(no tkinter, no dependencies). Works in any terminal, including
CoCalc's plain terminal.

## Run it

```bash
python3 retro88.py
```

Needs a terminal of at least 80x24 characters (Linux, macOS, Windows
Terminal, or a CoCalc terminal tab all work). Press `Ctrl+C` to bail out.

## What happens

1. **Boot**: COMPAQ 286 ROM BIOS, memory count, `Starting MS-DOS ...`,
   date/time prompts, and the COMPAQ Personal Computer DOS 3.31G banner.
2. **DOS prompt**: `C:\>` with working `DIR`, `CLS`, `VER`, `DATE`,
   `TIME`, `TYPE`, `CD`, `HELP`, `WIN`, `EXIT` commands over a fake C: drive,
   plus `A:` / `C:` drive switching (drive A holds the WordStar Setup disk).
3. **Type `WIN`**: Windows/286 2.11 splash, then the MS-DOS Executive.

## Inside Windows/286

- **MS-DOS Executive**: keyboard-driven file list (arrows + Enter),
  menu bar (File / View / Special) with ESC or F10.
- **File menu**: Run..., Command Prompt, End Session...
- **NOTEPAD.EXE**: a real text editor (arrow keys, Enter, Backspace,
  Save into the fake C: drive - your file then shows up in DIR).
- **CALC.EXE**: working calculator (type digits/operators or navigate
  the keypad with arrows + Enter).
- **CLOCK.EXE**: live clock.
- **REVERSI.EXE**: the full game - you are X, the computer is O.
  Legal moves are marked `*`; arrows move the cursor, Enter places a
  disc, passes are automatic, and the computer plays with a
  corner-aware strategy.
- **TERMINAL.EXE**: dial-up terminal. File -> Dial... types the ATDT
  command, connects at 2400 baud, and logs you into the Retro BBS -
  bulletins (B), file list (F), chat with the Operator (C), and
  Goodbye (G) ending in NO CARRIER.
- **CARDFILE.EXE**: the classic index-card file. Type to edit the
  current card, ESC opens the Card menu to Add, Delete, flip to the
  Next or Previous card, and everything saves to CARDFILE.CRD.
- **WordStar 4.0**: put the Setup disk to work - type
  `A:\SETUP.EXE` at the DOS prompt and run the installer. Afterwards
  `WS` (or `C:\WS4\WS.EXE`, or WS.EXE in the MS-DOS Executive) starts
  the real thing: Pg/Ln/Col status, the ruler line, and authentic
  WordStar commands - the diamond (`^E ^X ^S ^D`) moves the cursor,
  `^G` deletes a character, `^Y` deletes a line, `^KS` saves,
  `^KD` saves and exits, `^KQ` quits without saving.
- **COMMAND.COM**: an MS-DOS prompt inside Windows; `EXIT` returns.
- Other files (CLIPBRD.EXE, PRACTICE.WRI, ...) answer with authentic
  error boxes; README.TXT opens.

## Self-test

```bash
python3 retro88.py --selftest
```

Drives a full scripted session (boot, WIN, Run Notepad, type, End
Session, VER, EXIT) and exits 0 on success.

## Why text mode?

The original plan was a tkinter GUI, but tkinter is not available on
CoCalc. This edition uses only ANSI escape codes and stdlib, so it runs
anywhere Python runs.
