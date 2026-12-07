# Crystal Structure & Miller Indices Visualizer

An interactive desktop viewer for cubic crystals and Miller planes.

---

## What it does

- Explore simple cubic (SC), body-centered cubic (BCC), and face-centered cubic (FCC) structures with a color-coded atom legend.
- Compare up to three planes with exact unit-cell clipping, including adjacent cells for negative Miller indices.
- Inspect each plane's equation, axis intercepts, and interplanar spacing.
- Preview and export the current view as PNG or SVG with adjustable overlays.

---

## Setup

Use Python 3.11 or newer with Tkinter and a desktop display. Install the pinned Python dependencies from `requirements.txt` inside the virtual environment.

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
.\.venv\Scripts\Activate.ps1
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
viewer_preferences.py local theme, text size, labels, and export folder preferences
test_optimizations.py headless regression tests
requirements.txt      dependencies
```

---

## Controls

On first launch, the viewer starts in light mode with atom labels hidden. Use **Display** to switch themes, show labels, or change the text size. Drag the divider to resize the sidebar.

| Action | Input |
|---|---|
| Rotate | Left-click drag |
| Zoom | Scroll wheel or − / + above the plot |
| Camera presets | Choose Isometric, XY, XZ, or YZ above the plot |
| Reset camera | Reset returns to Isometric at 100% zoom |
| Switch structure | SC / BCC / FCC in the Crystal tab |
| Set plane | In the Plane tab, use the h k l spinboxes or quick presets. Press Enter or leave the field to apply a typed value. |
| Compare planes | Turn on **Multiple Planes**, choose indices, and press **Add plane**. Select a row to highlight its plane and inspect the calculations. Use **Remove** to delete that plane. |
| Toggle display | Round toggles in the Display tab |
| Plane opacity | Slider in the Display tab |
| Cell size | Cell Size slider in the Display tab |
| Switch theme | Theme button in the Display tab |
| Export render | **Export** opens a PNG or SVG preview. Toggle axes, intercept points, the Miller-index title, or the info box before saving. |

### Try a comparison

In the **Plane** tab, enable **Multiple Planes**. Select the `(1 0 0)` preset and press **Add plane**, then repeat for `(2 0 0)`. Switch to **XZ** and select each plane in the list. The `(1 0 0)` plane intersects the x-axis at `a`, while `(2 0 0)` intersects it at `a/2`.

---

## Preferences

The viewer remembers the theme, atom-label visibility, text size, and last successful export folder.

- Linux and macOS store preferences in `~/.config/solidstate/preferences.json` by default, under `$XDG_CONFIG_HOME` when set.
- Windows stores preferences in `%APPDATA%\solidstate\preferences.json`.

## Tests

Run the headless regression tests from the project folder with the virtual environment active.

```bash
python -m unittest
```
