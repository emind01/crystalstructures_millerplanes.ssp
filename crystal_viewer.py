#!/usr/bin/env python3
"""
Crystal Viewer Module
=====================
Main GUI application for crystal structure and Miller indices visualization.
"""

import matplotlib
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np
import os
import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from crystal_structures import CrystalStructures
from miller_indices import MillerIndices
from config import (
    DEFAULT_LATTICE_PARAMETER, DEFAULT_VIEWING_LIMIT, DEFAULT_VIEWING_ANGLES,
    WINDOW_SIZE, FIGURE_SIZE, DPI, MIN_WINDOW_SIZE,
    MODERN_COLORS, GUI_THEME, GUI_COLORS, FONT_FAMILY, FONT_SIZES, FONT_WEIGHTS,
    ATOM_STYLES, PLANE_COLORS, PLANE_STYLES, MILLER_PLANE_CATEGORIES,
    VISUALIZATION_STYLES, CRYSTAL_INFO, SCENE_DARK, SCENE_LIGHT
)


class CrystalViewer:
    """Enhanced crystal structure and Miller indices viewer with GUI controls."""
    
    def __init__(self):
        """Initialize the crystal viewer application."""
        # Core components
        self.crystal = CrystalStructures(lattice_parameter=DEFAULT_LATTICE_PARAMETER)
        self.miller = MillerIndices(lattice_parameter=DEFAULT_LATTICE_PARAMETER)
        
        # Miller indices properties
        self.current_miller = [1, 0, 0]
        self.current_structure = 'simple_cubic'
        
        # Multiple plane support (optional)
        self.active_planes = []  # List of [h,k,l] for multiple planes
        self.max_planes = 3      # Maximum number of simultaneous planes
        # Ordered palette for multi-plane coloring (same order as PLANE_COLORS)
        self.plane_colors = list(PLANE_COLORS.values())
        self.show_multiple_planes = False  # Default: single plane mode
        self.plane_alpha = 0.35             # Miller plane surface opacity
        self.scene_dark  = False             # 3-D scene theme (True=dark, False=light)
        self._plane_artists   = []          # (surface, wireframe) tuples for opacity updates
        self._intersect_cache = {}          # cache for _find_intersecting_cells results

        # 3-D interaction state
        self._cur_elev        = DEFAULT_VIEWING_ANGLES['elev']
        self._cur_azim        = DEFAULT_VIEWING_ANGLES['azim']
        self._cur_dist        = 10.0
        self._drag_start      = None   # (x, y) Tk pixels at press
        self._drag_elev0      = 0.0
        self._drag_azim0      = 0.0
        self._last_xy         = (0, 0)
        self._inertia_vel     = [0.0, 0.0]
        self._inertia_id      = None

        # Display options
        self.show_unit_cell = True
        self.show_coordinate_system = True
        self.show_planes = True
        self.show_labels = True
        
        # GUI setup
        self.setup_main_window()
        
    def setup_main_window(self):
        """Create the main ttkbootstrap window."""
        self.root = ttk.Window(themename='darkly')
        self.root.title("Crystal Structure & Miller Indices Visualizer")
        self.root.geometry(WINDOW_SIZE)
        self.root.minsize(*MIN_WINDOW_SIZE)

        self.setup_modern_styling()
        self.create_layout()
        self.create_plot_area()
        self.create_control_panels()
    
    def setup_modern_styling(self):
        """Configure fonts and minimal ttk overrides (ttkbootstrap handles theming)."""
        import tkinter.font as tkfont
        _available = tkfont.families()
        F = next((f for f in ['Inter', 'Ubuntu', 'Cantarell', 'DejaVu Sans', 'Arial']
                  if f in _available), 'TkDefaultFont')
        self._F = F
        self.primary_font  = (F, FONT_SIZES['body'],    'normal')
        self.heading_font  = (F, FONT_SIZES['heading'], 'bold')
        self.title_font    = (F, FONT_SIZES['title'],   'bold')
        self.small_font    = (F, FONT_SIZES['small'],   'normal')
        self.tiny_font     = (F, FONT_SIZES['tiny'],    'normal')

        # Use the ttkbootstrap Style object — do NOT call theme_use() here,
        # that would overwrite the 'darkly' theme set in setup_main_window.
        self.style = ttk.Style()

        # Global font override
        self.style.configure('.', font=(F, FONT_SIZES['small']))

        # Preset buttons (small, muted)
        self.style.configure('Preset.TButton',
            font=(F, FONT_SIZES['tiny'], 'normal'), padding=[2, 5])

    def create_layout(self):
        """Header strip + scrollable sidebar + plot area."""
        # ── Header ──────────────────────────────────────────────────────
        header = ttk.Frame(self.root, bootstyle='primary')
        header.pack(fill=tk.X)

        ttk.Label(header,
            text="  ◆  Crystal Structure & Miller Indices Visualizer",
            font=self.heading_font, bootstyle='inverse-primary'
        ).pack(side=tk.LEFT, padx=16, pady=11)

        self.structure_badge = ttk.Label(header, text="Simple Cubic (SC)",
            font=self.small_font, bootstyle='inverse-primary')
        self.structure_badge.pack(side=tk.RIGHT, padx=16, pady=11)

        # ── Main content ─────────────────────────────────────────────────
        self.main_frame = ttk.Frame(self.root)
        self.main_frame.pack(fill=tk.BOTH, expand=True)

        # Left sidebar
        sidebar_outer = ttk.Frame(self.main_frame, width=310)
        sidebar_outer.pack(side=tk.LEFT, fill=tk.Y)
        sidebar_outer.pack_propagate(False)

        self._sidebar_canvas = tk.Canvas(sidebar_outer,
            highlightthickness=0, width=302,
            bg=self.style.colors.bg)
        sb = ttk.Scrollbar(sidebar_outer, orient=tk.VERTICAL,
                           command=self._sidebar_canvas.yview)
        self._sidebar_canvas.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self._sidebar_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.left_panel = ttk.Frame(self._sidebar_canvas)
        self._sidebar_window = self._sidebar_canvas.create_window(
            (0, 0), window=self.left_panel, anchor='nw')

        self.left_panel.bind('<Configure>',
            lambda e: self._sidebar_canvas.configure(
                scrollregion=self._sidebar_canvas.bbox('all')))
        self._sidebar_canvas.bind('<Configure>',
            lambda e: self._sidebar_canvas.itemconfig(
                self._sidebar_window, width=e.width))

        def _on_scroll(e):
            # Don't scroll the sidebar when the pointer is over the 3-D canvas
            if hasattr(self, 'canvas') and e.widget is self.canvas.get_tk_widget():
                return
            self._sidebar_canvas.yview_scroll(
                -1 * (e.delta // 120 or (1 if e.num == 4 else -1)), 'units')
        self._sidebar_canvas.bind_all('<MouseWheel>', _on_scroll)
        self._sidebar_canvas.bind_all('<Button-4>',
            lambda e: None if (hasattr(self, 'canvas') and e.widget is self.canvas.get_tk_widget())
                      else self._sidebar_canvas.yview_scroll(-1, 'units'))
        self._sidebar_canvas.bind_all('<Button-5>',
            lambda e: None if (hasattr(self, 'canvas') and e.widget is self.canvas.get_tk_widget())
                      else self._sidebar_canvas.yview_scroll( 1, 'units'))

        # Right plot panel
        self.right_panel = ttk.Frame(self.main_frame)
        self.right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

    def create_plot_area(self):
        """Matplotlib 3D canvas — no toolbar."""
        bg = self.style.colors.bg
        self.fig = plt.Figure(figsize=FIGURE_SIZE, dpi=DPI,
                              facecolor=bg, edgecolor='none')
        self.ax = self.fig.add_subplot(111, projection='3d')
        self.ax.set_facecolor(bg)
        self.fig.patch.set_facecolor(bg)
        self.fig.subplots_adjust(left=0, right=1, top=1, bottom=0)

        self.canvas = FigureCanvasTkAgg(self.fig, master=self.right_panel)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=8, pady=8)
        self._setup_mouse_interaction()

    def create_control_panels(self):
        """Single scrollable panel — all sections flow vertically."""
        self.create_crystal_controls()
        self.create_miller_controls()
        self.create_visualization_controls()

    # ── Mouse interaction ───────────────────────────────────────────────────
    def _setup_mouse_interaction(self):
        """Replace matplotlib's default 3-D rotation with smooth custom handling."""
        # Unhook matplotlib's built-in drag-to-rotate so it doesn't fight ours
        self.ax.disable_mouse_rotation()

        w = self.canvas.get_tk_widget()
        w.bind('<ButtonPress-1>',   self._on_press)
        w.bind('<B1-Motion>',       self._on_motion)
        w.bind('<ButtonRelease-1>', self._on_release)
        # Zoom via scroll wheel (Linux Button-4/5; Windows/Mac MouseWheel)
        w.bind('<Button-4>',   lambda e: self._on_zoom(-1))
        w.bind('<Button-5>',   lambda e: self._on_zoom(+1))
        w.bind('<MouseWheel>', lambda e: self._on_zoom(-1 if e.delta > 0 else +1))

    def _on_press(self, event):
        # Cancel any running inertia
        if self._inertia_id is not None:
            self.root.after_cancel(self._inertia_id)
            self._inertia_id = None
        self._inertia_vel = [0.0, 0.0]
        self._drag_start  = (event.x, event.y)
        self._drag_elev0  = self._cur_elev
        self._drag_azim0  = self._cur_azim
        self._last_xy     = (event.x, event.y)

    def _on_motion(self, event):
        if self._drag_start is None:
            return
        dx = event.x - self._drag_start[0]
        dy = event.y - self._drag_start[1]

        # Track per-frame velocity for inertia (use last→current delta)
        self._inertia_vel = [
            event.x - self._last_xy[0],
            event.y - self._last_xy[1],
        ]
        self._last_xy = (event.x, event.y)

        SENS = 0.40   # degrees per pixel
        self._cur_azim = self._drag_azim0 - dx * SENS
        self._cur_elev = max(-89.0, min(89.0, self._drag_elev0 + dy * SENS))
        self.ax.view_init(elev=self._cur_elev, azim=self._cur_azim)
        self.canvas.draw_idle()

    def _on_release(self, event):
        if self._drag_start is None:
            return
        self._drag_start = None
        # Launch inertia only if there is meaningful velocity
        vx, vy = self._inertia_vel
        if (vx ** 2 + vy ** 2) ** 0.5 > 1.5:
            self._schedule_inertia()

    def _schedule_inertia(self):
        """Slowly decay rotation velocity after mouse release (globe-spin feel)."""
        DECAY     = 0.86   # velocity multiplied each frame (~16 ms)
        MIN_SPEED = 0.30   # stop when speed falls below this (px/frame)
        SENS      = 0.40

        vx, vy = self._inertia_vel
        if (vx ** 2 + vy ** 2) ** 0.5 < MIN_SPEED:
            self._inertia_vel = [0.0, 0.0]
            self._inertia_id  = None
            return

        self._cur_azim -= vx * SENS
        self._cur_elev  = max(-89.0, min(89.0, self._cur_elev + vy * SENS))
        self.ax.view_init(elev=self._cur_elev, azim=self._cur_azim)
        self.canvas.draw_idle()

        self._inertia_vel = [vx * DECAY, vy * DECAY]
        self._inertia_id  = self.root.after(16, self._schedule_inertia)

    def _on_zoom(self, direction):
        """Scroll-wheel zoom: direction +1 = zoom out, -1 = zoom in."""
        factor = 1.12 if direction > 0 else 0.89
        self._cur_dist = max(3.0, min(30.0, self._cur_dist * factor))
        self.ax.dist = self._cur_dist
        self.canvas.draw_idle()

    # ── helpers ────────────────────────────────────────────────────────
    def _card(self, parent, title):
        """Return a card section with a bold header label."""
        section = ttk.Frame(parent)
        section.pack(fill=tk.X, padx=8, pady=(12, 2))
        ttk.Label(section, text=title.upper(),
                  font=(self._F, FONT_SIZES['tiny'], 'bold'),
                  bootstyle='secondary').pack(anchor=tk.W, padx=4, pady=(0, 4))
        inner = ttk.Frame(section)
        inner.pack(fill=tk.X, padx=4, pady=(0, 4))
        return inner

    def _collapsible_section(self, parent, title):
        """Minimal disclosure-triangle section; starts collapsed."""
        section = ttk.Frame(parent)
        section.pack(fill=tk.X, padx=8, pady=(4, 0))

        lbl = title.upper()
        title_var = tk.StringVar(value=f'▶  {lbl}')
        vis = [False]
        content = ttk.Frame(section)  # not packed yet — starts hidden

        def _toggle():
            if vis[0]:
                content.pack_forget()
                title_var.set(f'▶  {lbl}')
                vis[0] = False
            else:
                content.pack(fill=tk.X, pady=(2, 4))
                title_var.set(f'▼  {lbl}')
                vis[0] = True

        ttk.Button(section, textvariable=title_var, command=_toggle,
                   bootstyle='secondary-link', cursor='hand2',
                   padding=(2, 1)
        ).pack(fill=tk.X, anchor=tk.W)
        return content

    def _irow(self, parent, key):
        """One key/value row inside an info panel; returns the value Label."""
        row = ttk.Frame(parent)
        row.pack(fill=tk.X, pady=1)
        ttk.Label(row, text=key, bootstyle='secondary',
                  font=(self._F, FONT_SIZES['tiny'], 'bold'),
                  width=12, anchor=tk.W
        ).pack(side=tk.LEFT, padx=(6, 2))
        lbl = ttk.Label(row, text='—', font=self.tiny_font, anchor=tk.W)
        lbl.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        return lbl

    # ── Structure tab ────────────────────────────────────────────────────
    def create_crystal_controls(self):
        p = self.left_panel

        # — Structure selector —
        card = self._card(p, 'Crystal Structure')
        structs = [
            ('Simple Cubic  (SC)',  'simple_cubic', 'danger'),
            ('Body-Centered (BCC)', 'bcc',           'primary'),
            ('Face-Centered (FCC)', 'fcc',           'success'),
        ]
        for label, key, bs in structs:
            ttk.Button(card, text=label,
                command=lambda k=key: self.change_structure(k),
                bootstyle=bs, cursor='hand2'
            ).pack(fill=tk.X, pady=3)

        # — Info (collapsible) —
        info_frame = self._collapsible_section(p, 'Structure Info')
        self._si_name    = self._irow(info_frame, 'Structure')
        self._si_a       = self._irow(info_frame, 'Lattice a')
        self._si_atoms   = self._irow(info_frame, 'Atoms')
        self._si_coord   = self._irow(info_frame, 'Coord. #')
        self._si_pack    = self._irow(info_frame, 'Packing')
        ttk.Separator(info_frame, orient='horizontal').pack(fill=tk.X, pady=(4, 2), padx=6)
        self._si_desc = ttk.Label(info_frame, text='', font=self.tiny_font,
                                   wraplength=190, justify=tk.LEFT, anchor=tk.NW,
                                   bootstyle='secondary')
        self._si_desc.pack(fill=tk.X, padx=6, pady=(0, 6))

    # ── Miller tab ────────────────────────────────────────────────────────
    def create_miller_controls(self):
        F = self._F
        p = self.left_panel

        # — h k l spinboxes —
        card = self._card(p, 'Miller Indices  ( h  k  l )')

        spin_row = ttk.Frame(card)
        spin_row.pack(fill=tk.X, pady=(0, 6))
        spin_row.columnconfigure((0, 1, 2), weight=1)

        self.h_var = tk.IntVar(value=1)
        self.k_var = tk.IntVar(value=0)
        self.l_var = tk.IntVar(value=0)

        for col_i, (letter, var) in enumerate(
                [('h', self.h_var), ('k', self.k_var), ('l', self.l_var)]):
            cell = ttk.Frame(spin_row)
            cell.grid(row=0, column=col_i, padx=4, sticky='ew')
            ttk.Label(cell, text=letter,
                font=(F, FONT_SIZES['body'], 'bold')).pack()
            spin = ttk.Spinbox(cell, textvariable=var,
                command=self.update_miller_indices,
                font=self.small_font, from_=-5, to=5,
                justify=tk.CENTER, width=6)
            spin.pack(pady=2)
            setattr(self, f'{letter}_spin', spin)

        # — Quick presets —
        card2 = self._card(p, 'Quick Presets')
        presets = [
            ("(1 0 0)", [1,0,0]), ("(1 1 0)", [1,1,0]), ("(1 1 1)", [1,1,1]),
            ("(0 1 0)", [0,1,0]), ("(0 0 1)", [0,0,1]), ("(2 0 0)", [2,0,0]),
            ("(2 1 0)", [2,1,0]), ("(1 0-1)", [1,0,-1]), ("(3 2 1)", [3,2,1]),
        ]
        grid = ttk.Frame(card2)
        grid.pack(fill=tk.X)
        for i, (txt, idx) in enumerate(presets):
            ttk.Button(grid, text=txt,
                command=lambda i=idx: self.set_miller_indices(i),
                style='Preset.TButton'
            ).grid(row=i // 3, column=i % 3, padx=2, pady=2, sticky='ew')
        for c in range(3):
            grid.columnconfigure(c, weight=1)

        # — Plane management —
        card3 = self._card(p, 'Plane Management')

        # Multiple planes toggle lives here — near the buttons it controls
        self.show_multiple_planes_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(card3, text="Multiple Planes",
            variable=self.show_multiple_planes_var,
            command=self.toggle_multiple_planes,
            bootstyle='round-toggle'
        ).pack(anchor=tk.W, pady=(0, 6))

        mgmt = ttk.Frame(card3)
        mgmt.pack(fill=tk.X, pady=(0, 4))

        self.clear_planes_btn = ttk.Button(mgmt, text="✕  Clear",
            command=self.clear_all_planes,
            bootstyle='danger-outline', state='disabled')
        self.clear_planes_btn.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))

        self.show_planes_info_btn = ttk.Button(mgmt, text="ℹ  Info",
            command=self.show_active_planes_info,
            bootstyle='info-outline', state='disabled')
        self.show_planes_info_btn.pack(side=tk.RIGHT, fill=tk.X, expand=True)

        # — Plane info (collapsible) —
        info_frame2 = self._collapsible_section(p, 'Plane Info')
        self._pi_hkl    = self._irow(info_frame2, '(h k l)')
        self._pi_family = self._irow(info_frame2, 'Family')
        self._pi_d      = self._irow(info_frame2, 'd-spacing')
        self._pi_xi     = self._irow(info_frame2, 'X-intercept')
        self._pi_yi     = self._irow(info_frame2, 'Y-intercept')
        self._pi_zi     = self._irow(info_frame2, 'Z-intercept')
        ttk.Separator(info_frame2, orient='horizontal').pack(fill=tk.X, pady=(4, 2), padx=6)
        self._pi_cuts = ttk.Label(info_frame2, text='', font=self.tiny_font,
                                   wraplength=190, justify=tk.LEFT, anchor=tk.NW,
                                   bootstyle='secondary')
        self._pi_cuts.pack(fill=tk.X, padx=6, pady=(0, 6))

    # ── Display & Actions ─────────────────────────────────────────────────
    def create_visualization_controls(self):
        p = self.left_panel

        # — Display toggles —
        card = self._card(p, 'Display')

        self.show_cell_var   = tk.BooleanVar(value=True)
        self.show_coord_var  = tk.BooleanVar(value=True)
        self.show_planes_var = tk.BooleanVar(value=True)
        self.show_labels_var = tk.BooleanVar(value=True)

        toggles = [
            ("Unit Cell",    self.show_cell_var,   self.toggle_unit_cell),
            ("Coordinates",  self.show_coord_var,  self.toggle_coordinates),
            ("Miller Plane", self.show_planes_var, self.toggle_planes),
            ("Atom Labels",  self.show_labels_var, self.toggle_labels),
        ]
        for text, var, cmd in toggles:
            ttk.Checkbutton(card, text=text, variable=var, command=cmd,
                bootstyle='round-toggle'
            ).pack(anchor=tk.W, pady=3)

        # — Plane Opacity slider —
        ttk.Separator(card, orient='horizontal').pack(fill=tk.X, pady=(8, 6))
        ttk.Label(card, text="Plane Opacity",
                  font=(self._F, FONT_SIZES['tiny'])).pack(anchor=tk.W)
        opacity_row = ttk.Frame(card)
        opacity_row.pack(fill=tk.X, pady=(2, 4))
        self.plane_alpha_var = tk.DoubleVar(value=self.plane_alpha)
        self.alpha_label = ttk.Label(opacity_row,
            text=f"{int(self.plane_alpha * 100)}%",
            font=(self._F, FONT_SIZES['tiny']), width=4)
        self.alpha_label.pack(side=tk.RIGHT)
        ttk.Scale(opacity_row, variable=self.plane_alpha_var,
            from_=0.05, to=0.85, orient='horizontal',
            command=self._on_opacity_change,
            bootstyle='info'
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))

        # — Cell Size (lattice parameter a) slider —
        ttk.Separator(card, orient='horizontal').pack(fill=tk.X, pady=(6, 4))
        ttk.Label(card, text="Cell Size  (a)",
                  font=(self._F, FONT_SIZES['tiny'])).pack(anchor=tk.W)
        size_row = ttk.Frame(card)
        size_row.pack(fill=tk.X, pady=(2, 4))
        self.lattice_a_var = tk.DoubleVar(value=self.crystal.a)
        self.lattice_a_label = ttk.Label(size_row,
            text=f"{self.crystal.a:.1f}Å",
            font=(self._F, FONT_SIZES['tiny']), width=5)
        self.lattice_a_label.pack(side=tk.RIGHT)
        ttk.Scale(size_row, variable=self.lattice_a_var,
            from_=1.0, to=8.0, orient='horizontal',
            command=self._on_lattice_change,
            bootstyle='info'
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))

        # — Actions —
        card2 = self._card(p, 'Actions')

        ttk.Button(card2, text="↺  Reset View",
            command=self.reset_view,
            bootstyle='warning-outline'
        ).pack(fill=tk.X, pady=(0, 6))

        ttk.Button(card2, text="\u2193  Export Render",
            command=self.save_image,
            bootstyle='success-outline'
        ).pack(fill=tk.X, pady=(0, 4))

        # — Scene mode toggle —
        ttk.Separator(card2, orient='horizontal').pack(fill=tk.X, pady=(8, 6))
        self.scene_btn_text = tk.StringVar(value="🌙  Dark Scene")
        ttk.Button(card2, textvariable=self.scene_btn_text,
            command=self.toggle_scene_mode,
            bootstyle='secondary-outline'
        ).pack(fill=tk.X, pady=(0, 4))

        ttk.Frame(p).pack(pady=10)  # bottom spacer

    def _on_opacity_change(self, val):
        """Live-update plane opacity from the slider."""
        self.plane_alpha = float(val)
        self.alpha_label.configure(text=f"{int(float(val) * 100)}%")
        if self._plane_artists:
            for surface, wireframe in self._plane_artists:
                surface.set_alpha(self.plane_alpha)
                wireframe.set_alpha(min(self.plane_alpha + 0.35, 0.95))
            self.canvas.draw_idle()
        else:
            self.update_visualization()

    def _on_lattice_change(self, val):
        """Live-update lattice parameter a (physical cell size) from the slider."""
        a = round(float(val), 2)
        self.crystal.a = a
        self.miller.a  = a
        self._intersect_cache.clear()
        self.lattice_a_label.configure(text=f"{a:.1f}Å")
        self.update_structure_info()
        self.update_visualization()

    # removed separate create_common_planes_section and create_action_buttons
    # (inlined into the tab builders above)
    def change_structure(self, structure):
        """Change the current crystal structure."""
        self.current_structure = structure
        name_map = {
            'simple_cubic': 'Simple Cubic (SC)',
            'bcc': 'Body-Centered (BCC)',
            'fcc': 'Face-Centered (FCC)',
        }
        self.structure_badge.configure(text=name_map.get(structure, structure))
        self.update_visualization()
        self.update_structure_info()
        
    def set_miller_indices(self, indices):
        """Set Miller indices - behavior depends on multiple planes mode."""
        h, k, l = indices
        
        # Update spinbox values
        self.h_var.set(h)
        self.k_var.set(k)
        self.l_var.set(l)
        
        # Update current Miller for display
        self.current_miller = indices
        
        # Only manage active planes list in multiple planes mode
        if self.show_multiple_planes:
            if indices not in self.active_planes:
                if len(self.active_planes) >= self.max_planes:
                    self.active_planes.pop(0)  # Remove oldest
                self.active_planes.append(indices)
        
        self.update_visualization()
        self.update_plane_info()
        
    def update_miller_indices(self):
        """Update Miller indices from spinboxes."""
        indices = [self.h_var.get(), self.k_var.get(), self.l_var.get()]
        
        # Update current Miller for display
        self.current_miller = indices
        
        # Only manage active planes list in multiple planes mode
        if self.show_multiple_planes:
            if indices not in self.active_planes:
                if len(self.active_planes) >= self.max_planes:
                    self.active_planes.pop(0)
                self.active_planes.append(indices)
        
        self.update_visualization()
        self.update_plane_info()

    def clear_all_planes(self):
        """Clear all active planes."""
        self.active_planes.clear()
        self.update_visualization()
        self.update_plane_info()
        
    def show_active_planes_info(self):
        """Display information about all active planes.""" 
        import tkinter.messagebox as msgbox
        
        if not self.active_planes:
            msgbox.showinfo("Active Planes", "No planes are currently active.")
            return
            
        info_text = "Currently Active Planes:\n\n"
        for i, (h, k, l) in enumerate(self.active_planes, 1):
            plane_info = self.miller.get_plane_info(h, k, l)
            color = self.plane_colors[(i-1) % len(self.plane_colors)]
            info_text += f"{i}. ({h} {k} {l}) - Color: {color}\n"
            info_text += f"   d-spacing: {plane_info['d_spacing']:.3f} Å\n"
            info_text += f"   Family: {plane_info['family']}\n"
            info_text += f"   Description: {plane_info['description']}\n\n"
            
        msgbox.showinfo("Active Planes Information", info_text)
        
    def toggle_unit_cell(self):
        """Toggle unit cell visibility."""
        self.show_unit_cell = self.show_cell_var.get()
        self.update_visualization()
        
    def toggle_coordinates(self):
        """Toggle coordinate system visibility."""
        self.show_coordinate_system = self.show_coord_var.get()
        self.update_visualization()
        
    def toggle_planes(self):
        """Toggle Miller planes visibility."""
        self.show_planes = self.show_planes_var.get()
        self.update_visualization()
        
    def toggle_labels(self):
        """Toggle atom labels visibility."""
        self.show_labels = self.show_labels_var.get()
        self.update_visualization()
        
    def toggle_multiple_planes(self):
        """Toggle multiple planes mode and manage UI state."""
        self.show_multiple_planes = self.show_multiple_planes_var.get()
        
        # Enable/disable plane management buttons
        state = tk.NORMAL if self.show_multiple_planes else tk.DISABLED
        self.clear_planes_btn.config(state=state)
        self.show_planes_info_btn.config(state=state)
        
        if not self.show_multiple_planes:
            # When disabling multiple planes, clear the list
            self.active_planes.clear()
        else:
            # When enabling, add current plane to the list
            if self.current_miller not in self.active_planes:
                self.active_planes = [self.current_miller]
                
        self.update_visualization()
        
    def toggle_scene_mode(self):
        """Flip between dark and light 3-D scene."""
        self.scene_dark = not self.scene_dark
        if self.scene_dark:
            self.scene_btn_text.set("☀  Light Scene")
        else:
            self.scene_btn_text.set("🌙  Dark Scene")
        self.update_visualization()

    def reset_view(self):
        """Reset the 3D view to default angles and zoom."""
        if self._inertia_id is not None:
            self.root.after_cancel(self._inertia_id)
            self._inertia_id = None
        self._inertia_vel = [0.0, 0.0]
        self._cur_elev = DEFAULT_VIEWING_ANGLES['elev']
        self._cur_azim = DEFAULT_VIEWING_ANGLES['azim']
        self._cur_dist = 10.0
        self.ax.view_init(elev=self._cur_elev, azim=self._cur_azim)
        self.ax.dist = self._cur_dist
        self.canvas.draw()
        
    def save_image(self):
        """Open a custom export dialog (avoids native dialog text-visibility bugs on Linux)."""
        from tkinter.filedialog import askdirectory as _askdir

        h, k, l = self.current_miller
        stem    = f"crystal_{self.current_structure}_{h}{k}{l}"

        dlg = tk.Toplevel(self.root)
        dlg.title("Export Render")
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()

        # ── Coloured header strip ─────────────────────────────────────────
        accent  = '#4fd1c5' if self.scene_dark else '#2c9e97'
        hdr     = tk.Frame(dlg, bg=accent, height=46)
        hdr.pack(fill='x', side='top')
        hdr.pack_propagate(False)
        tk.Label(hdr, text="  Export Render", bg=accent, fg='#ffffff',
                 font=(FONT_FAMILY, 13, 'bold'), anchor='w').pack(
                     side='left', fill='y', padx=6)
        def _mi(v): return ''.join(c + '\u0304' for c in str(abs(v))) if v < 0 else str(v)
        hkl_lbl = f'({_mi(h)} {_mi(k)} {_mi(l)})'
        tk.Label(hdr, text=hkl_lbl, bg=accent, fg='#c8f5f2',
                 font=(FONT_FAMILY, 11), anchor='e').pack(
                     side='right', fill='y', padx=12)

        # ── Body frame ───────────────────────────────────────────────────
        body = ttk.Frame(dlg)
        body.pack(fill='both', expand=True, padx=16, pady=10)
        body.columnconfigure(1, weight=1)

        # Format
        fmt_var  = tk.StringVar(value='png')
        fmt_desc = tk.StringVar(value='Raster · 200 dpi')
        ttk.Label(body, text="Format", font=(FONT_FAMILY, 9, 'bold')).grid(
            row=0, column=0, sticky='w', pady=(4, 0))
        fmt_frame = ttk.Frame(body)
        fmt_frame.grid(row=0, column=1, columnspan=2, sticky='w', pady=(4, 0))
        for fmt, desc in (('PNG', 'Raster · 200 dpi'), ('SVG', 'Vector · scalable')):
            ttk.Radiobutton(fmt_frame, text=fmt, variable=fmt_var,
                            value=fmt.lower(),
                            command=lambda d=desc: (fmt_desc.set(d), _sync_ext())
                            ).pack(side='left', padx=(0, 16))
        ttk.Label(body, textvariable=fmt_desc,
                  font=(FONT_FAMILY, 8), foreground='gray').grid(
            row=1, column=1, columnspan=2, sticky='w', pady=(0, 2))

        ttk.Separator(body, orient='horizontal').grid(
            row=2, column=0, columnspan=3, sticky='ew', pady=8)

        # Filename
        ttk.Label(body, text="Filename", font=(FONT_FAMILY, 9, 'bold')).grid(
            row=3, column=0, sticky='w', pady=3)
        fname_var = tk.StringVar(value=f"{stem}.png")
        ttk.Entry(body, textvariable=fname_var, width=34).grid(
            row=3, column=1, columnspan=2, sticky='ew', padx=(8, 0), pady=3)

        def _sync_ext():
            base = fname_var.get().rsplit('.', 1)[0]
            fname_var.set(f"{base}.{fmt_var.get()}")

        # Save to
        ttk.Label(body, text="Save to", font=(FONT_FAMILY, 9, 'bold')).grid(
            row=4, column=0, sticky='w', pady=3)
        folder_var = tk.StringVar(value=os.getcwd())
        ttk.Entry(body, textvariable=folder_var, width=28).grid(
            row=4, column=1, sticky='ew', padx=(8, 4), pady=3)
        ttk.Button(body, text="…", width=3, bootstyle='secondary-outline',
                   command=lambda: folder_var.set(
                       _askdir(parent=dlg, initialdir=folder_var.get()) or folder_var.get())
                   ).grid(row=4, column=2, pady=3)

        ttk.Separator(body, orient='horizontal').grid(
            row=5, column=0, columnspan=3, sticky='ew', pady=8)

        # Scene Elements
        show_axes       = tk.BooleanVar(value=True)
        show_intercepts = tk.BooleanVar(value=True)
        show_title      = tk.BooleanVar(value=True)
        show_info       = tk.BooleanVar(value=True)

        ttk.Label(body, text="Scene Elements", font=(FONT_FAMILY, 9, 'bold')).grid(
            row=6, column=0, columnspan=3, sticky='w', pady=(0, 4))
        chk_frame = ttk.Frame(body)
        chk_frame.grid(row=7, column=0, columnspan=3, sticky='ew')
        for idx, (lbl, var) in enumerate([
            ('Axes',             show_axes),
            ('Intercept points', show_intercepts),
            ('HKL title',        show_title),
            ('Info box',         show_info),
        ]):
            ttk.Checkbutton(chk_frame, text=lbl, variable=var).grid(
                row=idx // 3, column=idx % 3, sticky='w', padx=(0, 18), pady=2)

        # Buttons
        ttk.Separator(body, orient='horizontal').grid(
            row=8, column=0, columnspan=3, sticky='ew', pady=(10, 6))
        btn_frame = ttk.Frame(body)
        btn_frame.grid(row=9, column=0, columnspan=3, sticky='e', pady=(0, 2))
        result = [None]

        def _cancel():
            dlg.destroy()

        def _export():
            fname = fname_var.get().strip()
            if not fname:
                messagebox.showwarning("Export", "Please enter a filename.", parent=dlg)
                return
            ext  = fmt_var.get()
            base = fname.rsplit('.', 1)[0] if '.' in fname else fname
            path = os.path.join(folder_var.get().strip(), f"{base}.{ext}")
            result[0] = (path, {
                'show_axes':       show_axes.get(),
                'show_intercepts': show_intercepts.get(),
                'show_title':      show_title.get(),
                'show_info':       show_info.get(),
            })
            dlg.destroy()

        ttk.Button(btn_frame, text="Cancel", bootstyle='secondary-outline',
                   command=_cancel).pack(side='left', padx=(0, 8))
        ttk.Button(btn_frame, text="Export", bootstyle='success',
                   command=_export).pack(side='left')

        self.root.update_idletasks()
        x = self.root.winfo_x() + (self.root.winfo_width()  - 460) // 2
        y = self.root.winfo_y() + (self.root.winfo_height() - 340) // 2
        dlg.geometry(f"460x340+{x}+{y}")

        self.root.wait_window(dlg)
        if result[0]:
            self._do_export_render(*result[0])

    def _do_export_render(self, path, opts=None):
        """Build and save a clean, self-contained render figure."""
        import matplotlib.pyplot as _plt
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection as P3D

        if opts is None:
            opts = {}
        _show_axes       = opts.get('show_axes',       True)
        _show_intercepts = opts.get('show_intercepts', True)
        _show_title      = opts.get('show_title',      True)
        _show_info       = opts.get('show_info',       True)

        a         = self.crystal.a
        h, k, l   = self.current_miller
        sc        = SCENE_DARK if self.scene_dark else SCENE_LIGHT
        bg        = sc['fig_bg']
        fg        = '#dde0f5' if self.scene_dark else '#1e1e2e'
        # muted, sophisticated palette
        edge_col  = '#7a7ab8' if self.scene_dark else '#6464a0'   # desaturated indigo
        plane_col = '#4fd1c5' if self.scene_dark else '#2c9e97'   # soft teal (not raw amber)

        # ── helper: exact plane∩cube polygon via edge-intersection ───────────
        def _cell_plane_polygon(ox, oy, oz):
            """Return ordered polygon vertices where plane hx+ky+lz=a cuts the cube."""
            cv = np.array([
                [ox,   oy,   oz  ], [ox+a, oy,   oz  ],
                [ox+a, oy+a, oz  ], [ox,   oy+a, oz  ],
                [ox,   oy,   oz+a], [ox+a, oy,   oz+a],
                [ox+a, oy+a, oz+a], [ox,   oy+a, oz+a],
            ])
            edge_pairs = [(0,1),(1,2),(2,3),(3,0),
                          (4,5),(5,6),(6,7),(7,4),
                          (0,4),(1,5),(2,6),(3,7)]
            pts = []
            for i, j in edge_pairs:
                s  = cv[i]; d = cv[j] - cv[i]
                dn = h*d[0] + k*d[1] + l*d[2]
                if abs(dn) < 1e-9:
                    continue
                t = (a - h*s[0] - k*s[1] - l*s[2]) / dn
                if -1e-7 <= t <= 1+1e-7:
                    pts.append(s + np.clip(t, 0, 1) * d)
            if len(pts) < 3:
                return None
            pts = np.array(pts)
            # deduplicate near-by points
            unique = [pts[0]]
            for p in pts[1:]:
                if all(np.linalg.norm(p - u) > 1e-8 for u in unique):
                    unique.append(p)
            if len(unique) < 3:
                return None
            pts = np.array(unique)
            # sort by angle around centroid in the plane
            normal = np.array([float(h), float(k), float(l)])
            normal /= np.linalg.norm(normal)
            ref = np.array([1,0,0]) if abs(normal[0]) < 0.9 else np.array([0,1,0])
            u = np.cross(normal, ref); u /= np.linalg.norm(u)
            v = np.cross(normal, u);   v /= np.linalg.norm(v)
            c = pts.mean(axis=0)
            angles = [np.arctan2(float(np.dot(p-c, v)), float(np.dot(p-c, u))) for p in pts]
            return pts[np.argsort(angles)]

        # ── figure & axes ────────────────────────────────────────────────────
        fig = _plt.figure(figsize=(7, 6), dpi=200, facecolor=bg)

        # subtle vertical gradient background
        from matplotlib.colors import to_rgb as _to_rgb
        _g_top = '#0c0c1e' if self.scene_dark else '#f4f4ff'
        _g_bot = '#1c1836' if self.scene_dark else '#e6e6f4'
        _t   = np.linspace(0, 1, 256)[:, None, None]
        _rgb = np.ones((256, 1, 3))
        for _ci, (_ct, _cb) in enumerate(zip(_to_rgb(_g_top), _to_rgb(_g_bot))):
            _rgb[:, :, _ci] = _ct + _t[:, :, 0] * (_cb - _ct)
        _axbg = fig.add_axes([0, 0, 1, 1])
        _axbg.imshow(_rgb, aspect='auto', extent=[0, 1, 0, 1],
                     transform=_axbg.transAxes, interpolation='bilinear')
        _axbg.set_axis_off()

        ax  = fig.add_subplot(111, projection='3d', computed_zorder=False)
        ax.set_facecolor('none')
        fig.patch.set_facecolor(bg)
        ax.view_init(elev=25, azim=35)
        ax.dist = 6.5

        # ── unit cells ───────────────────────────────────────────────────────
        unit_cells = [(0, 0, 0)]
        if h < 0: unit_cells.append((-a, 0, 0))
        if k < 0: unit_cells.append((0, -a, 0))
        if l < 0: unit_cells.append((0, 0, -a))
        if h < 0 and k < 0: unit_cells.append((-a, -a, 0))
        if h < 0 and l < 0: unit_cells.append((-a, 0, -a))
        if k < 0 and l < 0: unit_cells.append((0, -a, -a))
        if h < 0 and k < 0 and l < 0: unit_cells.append((-a, -a, -a))

        intersecting = set(self._find_intersecting_cells(h, k, l)) \
                       if any(x != 0 for x in (h, k, l)) else set()

        drawn_keys = set()
        edgedefs   = [(0,1),(1,2),(2,3),(3,0),
                      (4,5),(5,6),(6,7),(7,4),
                      (0,4),(1,5),(2,6),(3,7)]

        for ox, oy, oz in unit_cells:
            verts = np.array([
                [ox,   oy,   oz  ], [ox+a, oy,   oz  ],
                [ox+a, oy+a, oz  ], [ox,   oy+a, oz  ],
                [ox,   oy,   oz+a], [ox+a, oy,   oz+a],
                [ox+a, oy+a, oz+a], [ox,   oy+a, oz+a],
            ])
            in_plane = (ox, oy, oz) in intersecting
            lw    = 1.8 if in_plane else 0.9
            alpha = 0.95 if in_plane else 0.55
            ec    = ('#e0e0ff' if self.scene_dark else '#222244') if in_plane else edge_col

            for i, j in edgedefs:
                p1, p2 = verts[i], verts[j]
                key = tuple(sorted([
                    (round(p1[0],5), round(p1[1],5), round(p1[2],5)),
                    (round(p2[0],5), round(p2[1],5), round(p2[2],5)),
                ]))
                if key in drawn_keys: continue
                drawn_keys.add(key)
                ax.plot([p1[0],p2[0]], [p1[1],p2[1]], [p1[2],p2[2]],
                        color=ec, lw=lw, alpha=alpha)

            cube_faces = [
                [verts[0],verts[1],verts[2],verts[3]],
                [verts[4],verts[5],verts[6],verts[7]],
                [verts[0],verts[1],verts[5],verts[4]],
                [verts[2],verts[3],verts[7],verts[6]],
                [verts[0],verts[3],verts[7],verts[4]],
                [verts[1],verts[2],verts[6],verts[5]],
            ]
            ax.add_collection3d(P3D(
                [[tuple(p) for p in f] for f in cube_faces],
                alpha=0.06 if in_plane else 0.02,
                facecolor='#1e1848' if self.scene_dark else '#e8e8ff',
                edgecolor='none'))

        # ── Miller plane — exact polygon per intersecting cell (no overhang) ─
        if any(x != 0 for x in (h, k, l)):
            plane_polys = []
            for cell in intersecting:
                poly = _cell_plane_polygon(*cell)
                if poly is not None:
                    plane_polys.append([tuple(p) for p in poly])
            if plane_polys:
                outline_col = '#a0ede8' if self.scene_dark else '#1a7570'
                ax.add_collection3d(P3D(plane_polys,
                    facecolor=plane_col, edgecolor='none',
                    alpha=0.42))
                # anti-aliased polygon outline via explicit ax.plot loop
                for _poly in plane_polys:
                    _xs = [p[0] for p in _poly] + [_poly[0][0]]
                    _ys = [p[1] for p in _poly] + [_poly[0][1]]
                    _zs = [p[2] for p in _poly] + [_poly[0][2]]
                    ax.plot(_xs, _ys, _zs, color=outline_col, lw=1.2, alpha=0.82)

        # ── Intercept markers on cube edges ───────────────────────────────────
        if _show_intercepts:
            x_min_data = -a if h < 0 else -0.05
            y_min_data = -a if k < 0 else -0.05
            z_min_data = -a if l < 0 else -0.05
            lim_data   = a + 0.05

            intercept_pts = []
            if h != 0:
                xi = a / h
                if x_min_data - 1e-6 <= xi <= lim_data + 1e-6:
                    intercept_pts.append((xi, 0.0, 0.0, f'x={xi:.2f}Å', sc['axis_x']))
            if k != 0:
                yi = a / k
                if y_min_data - 1e-6 <= yi <= lim_data + 1e-6:
                    intercept_pts.append((0.0, yi, 0.0, f'y={yi:.2f}Å', sc['axis_y']))
            if l != 0:
                zi = a / l
                if z_min_data - 1e-6 <= zi <= lim_data + 1e-6:
                    intercept_pts.append((0.0, 0.0, zi, f'z={zi:.2f}Å', sc['axis_z']))

            for px, py, pz, lbl, ax_col in intercept_pts:
                ax.scatter(px, py, pz, c=ax_col, s=130, marker='o',
                           edgecolors='white', linewidth=1.5, depthshade=False, zorder=10)
                offset = a * 0.10
                ax.text(px + offset, py + offset, pz + offset, lbl,
                        color=ax_col, fontsize=8.5, fontweight='bold',
                        ha='left', va='bottom',
                        bbox=dict(boxstyle='round,pad=0.25',
                                  facecolor='#07071a' if self.scene_dark else '#f8f8ff',
                                  edgecolor=ax_col, linewidth=0.8, alpha=0.72))

        # ── Bravais atoms ─────────────────────────────────────────────────────
        structure_data = self.crystal.get_structure(self.current_structure)
        for ox, oy, oz in unit_cells:
            for pt, c, s in zip(structure_data['points'],
                                structure_data['colors'],
                                structure_data['sizes']):
                # soft glow halo behind each atom
                ax.scatter(pt[0]+ox, pt[1]+oy, pt[2]+oz,
                           c=c, s=s * 3.5, alpha=0.12,
                           edgecolors='none', depthshade=False)
                ax.scatter(pt[0]+ox, pt[1]+oy, pt[2]+oz,
                           c=c, s=s, alpha=0.95,
                           edgecolors='#ffffff' if self.scene_dark else '#333333',
                           linewidth=1.0, depthshade=True)

        # ── Axis arrows (X/Y/Z only, no grid) ────────────────────────────────
        if _show_axes:
            arrow_len = a * 1.35
            for (dx, dy, dz), color, label in [
                ((arrow_len, 0, 0), sc['axis_x'], 'X'),
                ((0, arrow_len, 0), sc['axis_y'], 'Y'),
                ((0, 0, arrow_len), sc['axis_z'], 'Z'),
            ]:
                ax.quiver(0, 0, 0, dx, dy, dz,
                          color=color, linewidth=2.0, alpha=0.9,
                          arrow_length_ratio=0.14)
                ax.text(dx * 1.14, dy * 1.14, dz * 1.14, label,
                        color=color, fontsize=11, fontweight='normal',
                        fontfamily='monospace',
                        ha='center', va='center', alpha=0.9)

        # ── limits, aspect, hide decoration ──────────────────────────────────
        x_min = -a if h < 0 else -0.3
        y_min = -a if k < 0 else -0.3
        z_min = -a if l < 0 else -0.3
        lim   = a * 1.6   # extra headroom so axis labels/arrows don't get clipped
        ax.set_xlim([x_min, lim]);  ax.set_ylim([y_min, lim]);  ax.set_zlim([z_min, lim])
        ax.set_box_aspect([lim - x_min, lim - y_min, lim - z_min])
        for pane in (ax.xaxis.pane, ax.yaxis.pane, ax.zaxis.pane):
            pane.fill = False;  pane.set_edgecolor('none')
        ax.set_axis_off()
        fig.subplots_adjust(left=0.0, right=1.0, bottom=0.0, top=1.0)

        # ── HKL title — top-left ──────────────────────────────────────────────
        if _show_title:
            def _mi(v): return r'\overline{' + str(abs(v)) + '}' if v < 0 else str(v)
            hkl_title = f'$({_mi(h)}\\,{_mi(k)}\\,{_mi(l)})$'
            fig.text(0.02, 0.97, hkl_title,
                     fontsize=18, fontweight='bold',
                     color=plane_col, va='top', ha='left', alpha=0.92)

        # ── Info box ──────────────────────────────────────────────────────────
        if _show_info:
            pi  = self.miller.get_plane_info(h, k, l)
            ic  = pi['intercepts']
            def _fc(v): return ('     ∞' if v == float('inf') else f'{v:6.2f}')

            sep = '─' * 22
            lines = [
                f'd  {pi["d_spacing"]:.3f} Å    a  {a:.2f} Å',
                f'x {_fc(ic["x_intercept"])} Å  '
                f'y {_fc(ic["y_intercept"])} Å  '
                f'z {_fc(ic["z_intercept"])} Å',
                sep,
                structure_data['name'],
                f'η  {structure_data["packing_efficiency"]:>4} %',
            ]
            fig.text(0.015, 0.015, '\n'.join(lines),
                     fontsize=8, fontfamily='monospace', color=fg,
                     verticalalignment='bottom',
                     bbox=dict(boxstyle='round,pad=0.6',
                               facecolor='#0a0a1a' if self.scene_dark else '#f4f4fb',
                               edgecolor=edge_col, linewidth=1.2, alpha=0.88))

        # credit — bottom-right corner
        credit_fg = '#555570' if self.scene_dark else '#9090aa'
        fig.text(0.985, 0.012, 'github.com/emind01',
                 fontsize=7.5, fontfamily='monospace', color=credit_fg,
                 ha='right', va='bottom', alpha=0.75)

        # ── save ──────────────────────────────────────────────────────────────
        ext = path.rsplit('.', 1)[-1].lower()
        fig.savefig(path, dpi=200, bbox_inches='tight', pad_inches=0.05,
                    facecolor=bg,
                    format=ext if ext in ('png', 'svg', 'pdf') else 'png')
        _plt.close(fig)
        messagebox.showinfo('Exported', f'Render saved:\n{path}')
        
    def run(self):
        """Start the GUI application."""
        self.update_structure_info()
        self.update_plane_info()
        self.root.mainloop()
        
    # Visualization Methods
    
    def draw_coordinate_system(self):
        """Draw coordinate axes with scene-aware colors."""
        if not self.show_coordinate_system:
            return

        sc = SCENE_DARK if self.scene_dark else SCENE_LIGHT
        limit = DEFAULT_VIEWING_LIMIT

        self.ax.plot([0, limit], [0, 0], [0, 0], '-',
            color=sc['axis_x'], linewidth=3, alpha=0.80, label='X-axis')
        self.ax.plot([0, 0], [0, limit], [0, 0], '-',
            color=sc['axis_y'], linewidth=3, alpha=0.80, label='Y-axis')
        self.ax.plot([0, 0], [0, 0], [0, limit], '-',
            color=sc['axis_z'], linewidth=3, alpha=0.80, label='Z-axis')

        for i in range(0, int(limit) + 1):
            self.ax.plot([i, i], [0, limit], [0, 0],
                color=sc['grid_color'], alpha=0.5, linewidth=0.4)
            self.ax.plot([0, limit], [i, i], [0, 0],
                color=sc['grid_color'], alpha=0.5, linewidth=0.4)
    
    def _find_intersecting_cells(self, h, k, l):
        """Return list of (ox, oy, oz) cell origins where plane (hkl) passes through the cube."""
        a = self.crystal.a
        key = (h, k, l, a)
        if key in self._intersect_cache:
            return self._intersect_cache[key]

        unit_cells = [(0, 0, 0)]
        if h < 0: unit_cells.append((-a, 0, 0))
        if k < 0: unit_cells.append((0, -a, 0))
        if l < 0: unit_cells.append((0, 0, -a))
        if h < 0 and k < 0: unit_cells.append((-a, -a, 0))
        if h < 0 and l < 0: unit_cells.append((-a, 0, -a))
        if k < 0 and l < 0: unit_cells.append((0, -a, -a))
        if h < 0 and k < 0 and l < 0: unit_cells.append((-a, -a, -a))

        result = []
        for ox, oy, oz in unit_cells:
            # evaluate hx+ky+lz at all 8 corners; plane is at value = a
            vals = [h*(ox + di*a) + k*(oy + dj*a) + l*(oz + dk*a)
                    for di in (0, 1) for dj in (0, 1) for dk in (0, 1)]
            if min(vals) <= a <= max(vals):
                result.append((ox, oy, oz))

        self._intersect_cache[key] = result
        return result

    def draw_unit_cell(self):
        """Draw enhanced transparent unit cell cube with adjacent cells for negative indices."""
        if not self.show_unit_cell:
            return
            
        a = self.crystal.get_lattice_parameter()
        
        # UPDATED: Multi-cube adjacent rendering for negative indices
        # Determine which adjacent cells need to be drawn based on Miller indices
        draw_negative_x = False
        draw_negative_y = False
        draw_negative_z = False
        
        # Check planes to determine if we need adjacent unit cells
        planes_to_check = []
        if self.show_multiple_planes:
            planes_to_check = self.active_planes
        else:
            if not all(x == 0 for x in self.current_miller):
                planes_to_check = [self.current_miller]
        
        for miller_indices in planes_to_check:
            h, k, l = miller_indices
            if h < 0:
                draw_negative_x = True
            if k < 0:
                draw_negative_y = True
            if l < 0:
                draw_negative_z = True
        
        # Define all unit cells to draw (primary + adjacent cells)
        unit_cells = [(0, 0, 0)]  # Primary cell
        
        if draw_negative_x:
            unit_cells.append((-a, 0, 0))
        if draw_negative_y:
            unit_cells.append((0, -a, 0))
        if draw_negative_z:
            unit_cells.append((0, 0, -a))
        
        # Handle corner cases with multiple negative indices
        if draw_negative_x and draw_negative_y:
            unit_cells.append((-a, -a, 0))
        if draw_negative_x and draw_negative_z:
            unit_cells.append((-a, 0, -a))
        if draw_negative_y and draw_negative_z:
            unit_cells.append((0, -a, -a))
        if draw_negative_x and draw_negative_y and draw_negative_z:
            unit_cells.append((-a, -a, -a))
        
        # Pre-compute which cells are intersected by the current plane(s) for highlighting
        intersecting_cells = set()
        planes_for_highlight = (self.active_planes if self.show_multiple_planes
                                 else ([self.current_miller]
                                       if not all(x == 0 for x in self.current_miller) else []))
        for ph, pk, pl in planes_for_highlight:
            if any(x != 0 for x in (ph, pk, pl)):
                for cell_off in self._find_intersecting_cells(ph, pk, pl):
                    intersecting_cells.add(cell_off)

        # Draw each unit cell
        drawn_edges_keys = set()   # deduplication: skip edges already drawn by another cell

        for offset_x, offset_y, offset_z in unit_cells:
            # Define cube vertices with offset
            vertices = np.array([
                [offset_x, offset_y, offset_z], [offset_x + a, offset_y, offset_z],
                [offset_x + a, offset_y + a, offset_z], [offset_x, offset_y + a, offset_z],
                [offset_x, offset_y, offset_z + a], [offset_x + a, offset_y, offset_z + a],
                [offset_x + a, offset_y + a, offset_z + a], [offset_x, offset_y + a, offset_z + a]
            ])

            # Define cube edges
            edges = [
                [0, 1], [1, 2], [2, 3], [3, 0],  # Bottom face
                [4, 5], [5, 6], [6, 7], [7, 4],  # Top face
                [0, 4], [1, 5], [2, 6], [3, 7]   # Vertical edges
            ]

            is_primary  = (offset_x == 0 and offset_y == 0 and offset_z == 0)
            cell_key    = (offset_x, offset_y, offset_z)
            intersected = cell_key in intersecting_cells

            # Normal edge: blue-lavender.  Intersecting cell: bright white glow (never the plane color)
            if intersected:
                line_color = '#ffffff' if self.scene_dark else '#111111'
            else:
                line_color = '#c0b8f8' if self.scene_dark else '#5548cc'
            line_width = 2.0
            alpha_edge = 1.0 if intersected else 0.85
            alpha_face = 0.14 if intersected else (0.08 if is_primary else 0.04)
            face_color = ('#2e2860' if self.scene_dark else '#dde0ff') if is_primary else \
                         ('#1e1e48' if self.scene_dark else '#ebebf8')
            
            # Draw edges — skip any edge whose two endpoints were already drawn together
            for edge in edges:
                p1, p2 = vertices[edge[0]], vertices[edge[1]]
                key = tuple(sorted([
                    (round(p1[0],6), round(p1[1],6), round(p1[2],6)),
                    (round(p2[0],6), round(p2[1],6), round(p2[2],6)),
                ]))
                if key in drawn_edges_keys:
                    continue
                drawn_edges_keys.add(key)
                self.ax.plot([p1[0], p2[0]], [p1[1], p2[1]], [p1[2], p2[2]],
                            color=line_color, linewidth=line_width, alpha=alpha_edge)
            
            # Draw transparent faces
            faces = [
                [vertices[0], vertices[1], vertices[2], vertices[3]],  # Bottom
                [vertices[4], vertices[5], vertices[6], vertices[7]],  # Top
                [vertices[0], vertices[1], vertices[5], vertices[4]],  # Front
                [vertices[2], vertices[3], vertices[7], vertices[6]],  # Back
                [vertices[0], vertices[3], vertices[7], vertices[4]],  # Left
                [vertices[1], vertices[2], vertices[6], vertices[5]]   # Right
            ]
            
            poly3d = [[tuple(point) for point in face] for face in faces]
            collection = Poly3DCollection(poly3d, alpha=alpha_face, facecolor=face_color,
                                        edgecolor='none')
            self.ax.add_collection3d(collection)
    
    def draw_miller_plane(self):
        """Draw Miller indices planes - single or multiple based on mode."""
        self._plane_artists = []
        if not self.show_planes:
            return
            
        if self.show_multiple_planes:
            # Multiple planes mode
            planes_to_draw = self.active_planes
        else:
            # Single plane mode - only show current Miller indices
            if all(x == 0 for x in self.current_miller):
                return
            planes_to_draw = [self.current_miller]
            
        # Draw the selected planes
        for i, miller_indices in enumerate(planes_to_draw):
            if all(x == 0 for x in miller_indices):
                continue
                
            h, k, l = miller_indices
            plane_data = self.miller.calculate_plane_points(h, k, l, 
                                                          limit=self.crystal.a)
            
            if plane_data is None:
                continue
                
            X, Y, Z, valid = plane_data['X'], plane_data['Y'], plane_data['Z'], plane_data['valid']
            
            # Enhanced surface visualization like reference image
            if np.any(valid):
                # Select color for this plane
                if self.show_multiple_planes:
                    color = self.plane_colors[i % len(self.plane_colors)]
                else:
                    color = PLANE_COLORS['primary']  # Use primary color for single plane
                
                # Create plane surface that cuts through the crystal properly
                X_masked = np.ma.masked_where(~valid, X)
                Y_masked = np.ma.masked_where(~valid, Y) 
                Z_masked = np.ma.masked_where(~valid, Z)
                
                # Main plane surface with proper clipping to unit cell
                surface = self.ax.plot_surface(X_masked, Y_masked, Z_masked,
                                             color=color, alpha=self.plane_alpha,
                                             linewidth=0, antialiased=True,
                                             shade=True)

                # Boundary wireframe — slightly more opaque than the fill
                wireframe = self.ax.plot_wireframe(X_masked, Y_masked, Z_masked,
                                     color=color, alpha=min(self.plane_alpha + 0.35, 0.95),
                                     linewidth=1.8, rstride=5, cstride=5)
                self._plane_artists.append((surface, wireframe))
                
                # Only show detailed info in single plane mode
                if not self.show_multiple_planes:
                    # Enhanced plane normal vector
                    center_x = self.crystal.a / 2
                    center_y = self.crystal.a / 2
                    center_z = self.crystal.a / 2
                    normal = plane_data['normal']
                    normal_length = 1.5
                    
                    if any(normal):
                        self.ax.quiver(center_x, center_y, center_z,
                                      normal[0] * normal_length,
                                      normal[1] * normal_length, 
                                      normal[2] * normal_length,
                                      color='red', linewidth=3,
                                      alpha=0.8, arrow_length_ratio=0.15,
                                      label=f'({h} {k} {l}) Normal')
                    
                    # Add plane information label showing position
                    d_spacing = plane_data['d_spacing']
                    intercepts = plane_data['intercepts']
                    
                    # Create position description
                    position_info = ""
                    if h != 0 and k == 0 and l == 0:
                        position_info = f"x = {self.crystal.a/h:.2f}"
                    elif k != 0 and h == 0 and l == 0:
                        position_info = f"y = {self.crystal.a/k:.2f}"
                    elif l != 0 and h == 0 and k == 0:
                        position_info = f"z = {self.crystal.a/l:.2f}"
                    else:
                        position_info = f"d = {d_spacing:.2f} Å"
                    
                    self.ax.text(center_x + 1.5, center_y + 1.5, center_z + 1,
                               f'({h} {k} {l})\n{position_info}',
                               fontsize=9, fontweight='bold',
                               bbox=dict(boxstyle='round,pad=0.3', 
                                       facecolor=color, alpha=0.9, 
                                       edgecolor='white', linewidth=2),
                               color='white', ha='center', va='center')

                    # ── Intercept markers on axes ──────────────────────────
                    sc  = SCENE_DARK if self.scene_dark else SCENE_LIGHT
                    a   = self.crystal.a
                    ipts = []
                    if h != 0:
                        xi = a / h
                        ipts.append((xi, 0.0, 0.0, f'{xi:.2f} Å', sc['axis_x']))
                    if k != 0:
                        yi = a / k
                        ipts.append((0.0, yi, 0.0, f'{yi:.2f} Å', sc['axis_y']))
                    if l != 0:
                        zi = a / l
                        ipts.append((0.0, 0.0, zi, f'{zi:.2f} Å', sc['axis_z']))
                    for px, py, pz, lbl, ax_col in ipts:
                        self.ax.scatter(px, py, pz, c=ax_col, s=120, marker='o',
                                        edgecolors='white', linewidth=1.5,
                                        depthshade=False, zorder=10)
                        off = a * 0.12
                        self.ax.text(px + off, py + off, pz + off, lbl,
                                     color=ax_col, fontsize=8, fontweight='bold',
                                     ha='left', va='bottom')

    def draw_crystal_structure(self):
        """Draw the crystal structure; also populates adjacent cells when needed."""
        structure_data = self.crystal.get_structure(self.current_structure)
        points     = structure_data['points']
        colors     = structure_data['colors']
        sizes      = structure_data['sizes']
        atom_types = structure_data['atom_types']

        # ── Determine which adjacent cells are visible ─────────────────────
        a = self.crystal.a
        planes_to_check = []
        if self.show_multiple_planes:
            planes_to_check = self.active_planes
        elif not all(x == 0 for x in self.current_miller):
            planes_to_check = [self.current_miller]

        neg_x = any(h < 0 for h, k, l in planes_to_check)
        neg_y = any(k < 0 for h, k, l in planes_to_check)
        neg_z = any(l < 0 for h, k, l in planes_to_check)

        offsets = [(0, 0, 0)]
        if neg_x: offsets.append((-a,  0,  0))
        if neg_y: offsets.append(( 0, -a,  0))
        if neg_z: offsets.append(( 0,  0, -a))
        if neg_x and neg_y: offsets.append((-a, -a,  0))
        if neg_x and neg_z: offsets.append((-a,  0, -a))
        if neg_y and neg_z: offsets.append(( 0, -a, -a))
        if neg_x and neg_y and neg_z: offsets.append((-a, -a, -a))

        # ── Draw atoms for every visible cell ──────────────────────────────
        for (ox, oy, oz) in offsets:
            primary = (ox == 0 and oy == 0 and oz == 0)
            for point, color, size, atom_type in zip(points, colors, sizes, atom_types):
                px, py, pz = point[0] + ox, point[1] + oy, point[2] + oz

                if primary:
                    self.ax.scatter(px, py, pz, c=color, s=size, alpha=0.95,
                                   edgecolors='black', linewidth=2, depthshade=True)
                    self.ax.scatter(px, py, pz, c=color, s=size * 1.3,
                                   alpha=0.20, edgecolors='none')
                    if self.show_labels:
                        self.ax.text(px + 0.2, py + 0.2, pz + 0.2,
                                   f'{atom_type}\n({px:.1f},{py:.1f},{pz:.1f})',
                                   fontsize=7, fontweight='bold',
                                   bbox=dict(boxstyle='round,pad=0.25', facecolor='#1e1e38',
                                           alpha=0.88, edgecolor='#5050a0', linewidth=0.8),
                                   color='#d0d0f0', ha='left', va='bottom')
                else:
                    # Adjacent cell — same clarity as primary, no labels
                    self.ax.scatter(px, py, pz, c=color, s=size, alpha=0.90,
                                   edgecolors='black', linewidth=1.8, depthshade=True)

        # ── Legend (primary cell atom types only) ──────────────────────────
        legend_elements = []
        seen = set()
        for atom_type, color in zip(atom_types, colors):
            if atom_type not in seen:
                seen.add(atom_type)
                legend_elements.append(plt.Line2D([0], [0], marker='o', color='w',
                    markerfacecolor=color, markersize=12,
                    markeredgecolor='black', markeredgewidth=2,
                    label=f'{atom_type} atoms'))

        if legend_elements:
            legend = self.ax.legend(handles=legend_elements, loc='upper right', fontsize=9,
                          frameon=True, fancybox=False, shadow=False,
                          labelcolor=GUI_THEME['text_primary'])
            legend.get_frame().set_facecolor(GUI_THEME['bg_tertiary'])
            legend.get_frame().set_edgecolor(GUI_THEME['border_light'])
            legend.get_frame().set_alpha(0.92)
    
    def update_visualization(self):
        """Update the complete visualization with dynamic axis limits for negative indices."""
        self.ax.clear()
        sc = SCENE_DARK if self.scene_dark else SCENE_LIGHT
        self.ax.set_facecolor(sc['ax_bg'])
        self.fig.patch.set_facecolor(sc['fig_bg'])
        
        # UPDATED: Dynamic axis limits based on negative Miller indices
        limit = DEFAULT_VIEWING_LIMIT
        
        # Check for negative indices in active planes to determine axis limits
        has_negative_h = False
        has_negative_k = False
        has_negative_l = False
        
        # Check planes to determine if we need expanded coordinate space
        planes_to_check = []
        if self.show_multiple_planes:
            planes_to_check = self.active_planes
        else:
            if not all(x == 0 for x in self.current_miller):
                planes_to_check = [self.current_miller]
        
        for miller_indices in planes_to_check:
            h, k, l = miller_indices
            if h < 0:
                has_negative_h = True
            if k < 0:
                has_negative_k = True
            if l < 0:
                has_negative_l = True
        
        # Set coordinate limits based on negative indices
        x_min = -self.crystal.a if has_negative_h else -0.5
        y_min = -self.crystal.a if has_negative_k else -0.5
        z_min = -self.crystal.a if has_negative_l else -0.5

        self.ax.set_xlim([x_min, limit])
        self.ax.set_ylim([y_min, limit])
        self.ax.set_zlim([z_min, limit])

        # Match box aspect to actual data spans so the primary cube stays cubic
        x_span = limit - x_min
        y_span = limit - y_min
        z_span = limit - z_min
        self.ax.set_box_aspect([x_span, y_span, z_span])
        
        # Enhanced axis styling
        self.ax.set_xlabel('X', fontsize=11, fontweight='bold', color=sc['label_x'], labelpad=6)
        self.ax.set_ylabel('Y', fontsize=11, fontweight='bold', color=sc['label_y'], labelpad=6)
        self.ax.set_zlabel('Z', fontsize=11, fontweight='bold', color=sc['label_z'], labelpad=6)
        
        # Preserve current view angle across redraws (don't snap back to default)
        self.ax.view_init(elev=self._cur_elev, azim=self._cur_azim)
        self.ax.dist = self._cur_dist

        # Scene-aware 3D pane styling
        for pane in (self.ax.xaxis.pane, self.ax.yaxis.pane, self.ax.zaxis.pane):
            pane.fill = True
            pane.set_facecolor(sc['pane_bg'])
            pane.set_edgecolor(sc['pane_edge'])
            pane.set_alpha(sc['pane_alpha'])
        for axis_obj in (self.ax.xaxis, self.ax.yaxis, self.ax.zaxis):
            axis_obj.line.set_color(sc['pane_edge'])
        self.ax.tick_params(axis='x', colors=sc['tick_color'], labelsize=7)
        self.ax.tick_params(axis='y', colors=sc['tick_color'], labelsize=7)
        self.ax.tick_params(axis='z', colors=sc['tick_color'], labelsize=7)
        
        # Draw all components
        self.draw_coordinate_system()
        self.draw_unit_cell()
        self.draw_crystal_structure()
        self.draw_miller_plane()
        
        # Refresh canvas
        self.canvas.draw()
    
    def update_structure_info(self):
        """Update the structure information labels."""
        d = self.crystal.get_structure(self.current_structure)
        self._si_name.configure(text=d['name'])
        self._si_a.configure(text=f"{self.crystal.get_lattice_parameter():.2f} Å")
        self._si_atoms.configure(text=str(len(d['points'])))
        self._si_coord.configure(text=str(d['coordination_number']))
        self._si_pack.configure(text=f"{d['packing_efficiency']} %")
        self._si_desc.configure(text=d['description'])
    
    def update_plane_info(self):
        """Update the Miller plane information labels."""
        h, k, l = self.current_miller
        d  = self.miller.get_plane_info(h, k, l)
        ic = d['intercepts']

        def _fmt(v):
            return '\u221e' if v == float('inf') else f'{v:.2f} Å'

        self._pi_hkl.configure(text=f'({h} {k} {l})')
        self._pi_family.configure(text=d['family'])
        self._pi_d.configure(text=f"{d['d_spacing']:.3f} Å")
        self._pi_xi.configure(text=_fmt(ic['x_intercept']))
        self._pi_yi.configure(text=_fmt(ic['y_intercept']))
        self._pi_zi.configure(text=_fmt(ic['z_intercept']))

        if any(x != 0 for x in (h, k, l)):
            a = self.crystal.a
            cells = self._find_intersecting_cells(h, k, l)
            def _cv(v): n = int(round(v / a)); return '0' if n == 0 else f'{n:+d}a'
            labels = [f'[{_cv(ox)},{_cv(oy)},{_cv(oz)}]' for ox, oy, oz in cells]
            self._pi_cuts.configure(text='Cuts: ' + ', '.join(labels))
        else:
            self._pi_cuts.configure(text='')