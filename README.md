# Retro2000

A Windows 2000 style desktop environment that runs in a single Python file,
using only the standard library (tkinter).

## Run it

```bash
python3 retro2000.py
```

Requires Python 3 with tkinter (included in the standard Windows and macOS
Python installers; on Debian/Ubuntu: `sudo apt install python3-tk`).

## What works

- Boot splash with progress bar
- Desktop icons (double-click to launch): My Computer, Recycle Bin, Notepad,
  Paint, Minesweeper
- Draggable windows with gradient title bars, minimize / maximize / close
- Taskbar with Start button, Start menu (Programs > Accessories), window
  buttons, and a live clock
- Working apps: Notepad (open/save real text files), Paint (color swatches,
  freehand drawing), Minesweeper (9x9, flags, timer, smiley reset)
- My Computer with a fake C: drive listing, Run dialog (try `winver`,
  `notepad`, `mspaint`, `winmine`), Shut Down screen, and a hidden surprise
  if you type `bsod` into Run
