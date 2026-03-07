# Crystal Structure & Miller Indices Visualizer

Interactive 3D visualizer for cubic crystal structures and Miller indices planes.

---

## What it does

- Visualizes Simple Cubic, BCC, and FCC crystal structures in 3D
- Draws Miller indices planes (hkl) with exact cube clipping
- Shows intercept points on cube edges
- Supports adjacent unit cells for negative Miller indices
- Exports clean rendered PNG/SVG images with an info box

---

## Setup

### Linux

```bash
# Arch
sudo pacman -S python tk

# Ubuntu / Debian
sudo apt install python3 python3-tk python3-venv

# Then:
git clone https://github.com/emind01/crystalstructures_millerplanes.ssp.git solidstate
cd solidstate
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

If you get "no display" errors on a minimal install, make sure you are running
inside a desktop session. For SSH, use `ssh -X user@host` to forward X11.

---

### macOS

```bash
# Standard python.org installer already includes tkinter.
# If you installed Python via Homebrew and tkinter is missing:
brew install python-tk

git clone https://github.com/emind01/crystalstructures_millerplanes.ssp.git solidstate
cd solidstate
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

---

### Windows

```powershell
# Install Python from https://python.org (check "Add to PATH" during install).
# tkinter is included by default.

git clone https://github.com/emind01/crystalstructures_millerplanes.ssp.git solidstate
cd solidstate
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

If `python` is not found, try `py` instead.

---

## Files

```
main.py               entry point
config.py             colors, constants, theme dicts
crystal_structures.py SC / BCC / FCC geometry and atom data
miller_indices.py     plane equations, d-spacing, intercepts
crystal_viewer.py     GUI (ttkbootstrap + matplotlib TkAgg)
requirements.txt      dependencies
```

---

## Controls

| Action | Input |
|---|---|
| Rotate | Left-click drag |
| Zoom | Scroll wheel |
| Switch structure | SC / BCC / FCC buttons |
| Set plane | h k l spinboxes or quick presets |
| Toggle display | Round toggles in sidebar |
| Plane opacity | Slider in Display card |
| Cell size | Cell Size slider (changes lattice parameter a) |
| Scene light/dark | Button in Actions card |
| Export render | Export Render button (Save As dialog) |

---

## Requirements

- Python 3.10+
- matplotlib
- numpy
- ttkbootstrap
- tkinter (usually bundled with Python)
