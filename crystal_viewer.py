#!/usr/bin/env python3
"""
Crystal Viewer Module
=====================
Main GUI application for crystal structure and Miller indices visualization.
"""

import matplotlib
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from mpl_toolkits.mplot3d.art3d import Line3DCollection, Poly3DCollection
import numpy as np
from io import BytesIO
import logging
import os
import tkinter as tk
from tkinter import messagebox
import ttkbootstrap as ttk
from ttkbootstrap.constants import *
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from crystal_structures import CrystalStructures
from miller_indices import MillerIndices
from viewer_preferences import TEXT_SIZES, load_preferences, preferences_path, save_preferences
from config import (
    DEFAULT_LATTICE_PARAMETER, VIEWING_MARGIN, CAMERA_VIEWS,
    WINDOW_SIZE, FIGURE_SIZE, DPI, MIN_WINDOW_SIZE,
    MODERN_COLORS, GUI_THEME, GUI_COLORS, FONT_SIZES, FONT_WEIGHTS,
    ATOM_STYLES, PLANE_COLORS, PLANE_STYLES, MILLER_PLANE_CATEGORIES,
    VISUALIZATION_STYLES, CRYSTAL_INFO, SCENE_DARK, SCENE_LIGHT, WORKSPACE_DARK, WORKSPACE_LIGHT
)


class CrystalViewer:
    """Enhanced crystal structure and Miller indices viewer with GUI controls."""
    
    def __init__(self):
        """Initialize the crystal viewer application."""
        self._preferences_path = preferences_path()
        preferences = load_preferences(self._preferences_path)
        self.text_size = preferences.get('text_size', 'Standard')
        self.export_folder = preferences.get('export_folder', '')

        # Core components
        self.crystal = CrystalStructures(lattice_parameter=DEFAULT_LATTICE_PARAMETER)
        self.miller = MillerIndices(lattice_parameter=DEFAULT_LATTICE_PARAMETER)
        
        # Miller indices properties
        self.current_miller = [1, 0, 0]
        self.current_structure = 'simple_cubic'
        
        # Multiple plane support (optional)
        self.active_planes = []  # List of [h,k,l] for multiple planes
        self._active_plane_colors = {}
        self.highlighted_plane = None
        self.max_planes = 3      # Maximum number of simultaneous planes
        # Ordered palette for multi-plane coloring (same order as PLANE_COLORS)
        self.plane_colors = list(PLANE_COLORS.values())
        self.show_multiple_planes = False  # Default: single plane mode
        self.plane_alpha = 0.35             # Miller plane surface opacity
        self.scene_dark = preferences.get('dark', False)             # 3-D scene theme (True=dark, False=light)
        self._plane_artists   = []          # (surface, wireframe) tuples for opacity updates
        self._intersect_cache = {}          # cache for _find_intersecting_cells results

        # 3-D interaction state
        self._cur_elev, self._cur_azim = CAMERA_VIEWS['Isometric']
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
        self.show_labels = preferences.get('atom_labels', False)
        
        # GUI setup
        self.setup_main_window()
        
    def setup_main_window(self):
        """Create the main ttkbootstrap window."""
        self.root = ttk.Window(themename='litera')
        self.root.title("Crystal Structure & Miller Indices Visualizer")
        width, height = map(int, WINDOW_SIZE.split('x'))
        width = min(width, self.root.winfo_screenwidth())
        height = min(height, self.root.winfo_screenheight() - 80)
        self.root.geometry(f'{width}x{height}')
        self.root.minsize(min(width, MIN_WINDOW_SIZE[0]), min(height, MIN_WINDOW_SIZE[1]))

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
        self.primary_font = tkfont.Font(family=F)
        self.heading_font = tkfont.Font(family=F, weight='bold')
        self.section_font = tkfont.Font(family=F, weight='bold')
        self.button_font = tkfont.Font(family=F, weight='bold')
        self.small_font = tkfont.Font(family=F)
        self.tiny_font = tkfont.Font(family=F)
        self._resize_fonts()

        from ttkbootstrap.style import ThemeDefinition

        self.style = ttk.Style()
        self.style.register_theme(ThemeDefinition('solidstate-light', WORKSPACE_LIGHT, 'light'))
        self.style.register_theme(ThemeDefinition('solidstate-dark', WORKSPACE_DARK, 'dark'))
        self._inspector_canvases = []
        self._apply_theme()

    def _resize_fonts(self):
        extra = TEXT_SIZES[self.text_size]
        self.primary_font.configure(size=FONT_SIZES['body'] + extra)
        self.heading_font.configure(size=FONT_SIZES['heading'] + extra)
        self.section_font.configure(size=11 + extra)
        self.button_font.configure(size=11 + extra)
        self.small_font.configure(size=FONT_SIZES['small'] + extra)
        self.tiny_font.configure(size=FONT_SIZES['tiny'] + extra)

    def _save_preferences(self):
        try:
            save_preferences(self._preferences_path, {
                'dark': self.scene_dark,
                'atom_labels': self.show_labels,
                'text_size': self.text_size,
                'export_folder': self.export_folder,
            })
        except OSError as exc:
            logging.warning('Could not save viewer preferences: %s', exc)

    def _set_text_size(self, size):
        self.text_size = size
        self._resize_fonts()
        self._save_preferences()

    def _apply_theme(self):
        colors = WORKSPACE_DARK if self.scene_dark else WORKSPACE_LIGHT
        self.style.theme_use('solidstate-dark' if self.scene_dark else 'solidstate-light')
        self.root.configure(background=colors['bg'])
        for canvas in self._inspector_canvases:
            canvas.configure(background=colors['bg'])
        self.style.configure('.', font=self.small_font)
        self._style_buttons(colors)
        self.style.configure('TNotebook.Tab', padding=(12, 8), font=self.section_font)
        self.style.configure('Section.TLabel', font=self.section_font)
        self.style.configure('Muted.TLabel', foreground='#aab9ca' if self.scene_dark else '#516275')
        self.style.configure('Scene.TFrame', background=colors['border'])

    def _style_buttons(self, colors):
        font = self.button_font
        muted = '#8da0b5' if self.scene_dark else '#516275'
        for style in ('Action.TButton', 'Preset.TButton', 'primary.Toolbutton'):
            self.style.configure(style, font=font, padding=(8, 5),
                                 foreground=colors['fg'], background=colors['inputbg'],
                                 bordercolor=colors['border'], focuscolor=colors['fg'])
            self.style.map(
                style,
                foreground=[('disabled', muted), ('selected', '#ffffff'),
                            ('!disabled', colors['fg'])],
                background=[('disabled', colors['bg']), ('selected', colors['primary']),
                            ('pressed', colors['selectbg']), ('active', colors['active'])],
                bordercolor=[('focus', colors['fg']), ('selected', colors['primary']),
                             ('!disabled', colors['border'])],
                focuscolor=[('selected', '#ffffff'), ('!disabled', colors['fg'])],
            )

        primary = colors['primary']
        active = '#347a6e' if self.scene_dark else '#135851'
        self.style.configure('Confirm.TButton', font=font, padding=(10, 6),
                             foreground='#ffffff', background=primary,
                             bordercolor=primary, focuscolor='#ffffff')
        self.style.map('Confirm.TButton',
                       foreground=[('disabled', muted), ('!disabled', '#ffffff')],
                       background=[('disabled', colors['bg']), ('active', active),
                                   ('!disabled', primary)],
                       bordercolor=[('focus', colors['fg']), ('!disabled', primary)])

    def create_layout(self):
        """Lay out the app header, controls, and viewport."""
        header = ttk.Frame(self.root, padding=(20, 14))
        header.pack(fill=tk.X)
        ttk.Label(header, text="Crystal Structure & Miller Indices",
                  font=self.heading_font).pack(side=tk.LEFT)
        ttk.Button(header, text='Export…', command=self.save_image,
                   style='Confirm.TButton').pack(side=tk.RIGHT)
        ttk.Separator(self.root).pack(fill=tk.X)

        content = ttk.Frame(self.root, padding=(14, 12, 14, 14))
        content.pack(fill=tk.BOTH, expand=True)
        split = ttk.Panedwindow(content, orient=tk.HORIZONTAL)
        split.pack(fill=tk.BOTH, expand=True)

        sidebar = ttk.Frame(split, width=340)
        split.add(sidebar, weight=0)
        sidebar.pack_propagate(False)
        self.inspector = ttk.Notebook(sidebar)
        self.inspector.pack(fill=tk.BOTH, expand=True)

        self.right_panel = ttk.Frame(split, padding=(10, 0, 0, 0))
        split.add(self.right_panel, weight=1)

    def _inspector_tab(self, title):
        tab = ttk.Frame(self.inspector)
        self.inspector.add(tab, text=title)
        canvas = tk.Canvas(tab, highlightthickness=0, bg=self.style.colors.bg)
        self._inspector_canvases.append(canvas)
        scrollbar = ttk.Scrollbar(tab, orient=tk.VERTICAL, command=canvas.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        panel = ttk.Frame(canvas, padding=(10, 6, 8, 10))
        window = canvas.create_window(0, 0, window=panel, anchor='nw')
        panel.bind('<Configure>', lambda event: canvas.configure(scrollregion=canvas.bbox('all')))
        canvas.bind('<Configure>', lambda event: canvas.itemconfigure(window, width=event.width))

        def scroll(event):
            if self.inspector.select() != str(tab):
                return
            widget = event.widget
            while widget is not None and widget is not tab:
                widget = getattr(widget, 'master', None)
            if widget is tab:
                up = event.num == 4 or (event.num != 5 and event.delta > 0)
                canvas.yview_scroll(-1 if up else 1, 'units')
                return 'break'

        for sequence in ('<MouseWheel>', '<Button-4>', '<Button-5>'):
            self.root.bind(sequence, scroll, add='+')
        return panel

    def create_plot_area(self):
        """Build the viewport and its camera controls."""
        toolbar = ttk.Frame(self.right_panel, padding=(0, 0, 0, 10))
        toolbar.pack(fill=tk.X)
        self.structure_badge = ttk.Label(toolbar, text="Simple Cubic (SC)",
                                         style='Section.TLabel')
        self.structure_badge.pack(side=tk.LEFT)
        ttk.Button(toolbar, text='Reset', command=self.reset_view,
                   style='Action.TButton').pack(side=tk.RIGHT)
        ttk.Button(toolbar, text='+', width=3, command=lambda: self._on_zoom(-1),
                   style='Action.TButton').pack(side=tk.RIGHT, padx=(0, 6))
        self.zoom_label = ttk.Label(toolbar, text='100%', width=6, anchor=tk.CENTER)
        self.zoom_label.pack(side=tk.RIGHT)
        ttk.Button(toolbar, text='−', width=3, command=lambda: self._on_zoom(1),
                   style='Action.TButton').pack(side=tk.RIGHT, padx=(8, 0))

        self.camera_view = tk.StringVar(value='Isometric')
        view_selector = ttk.Combobox(toolbar, textvariable=self.camera_view,
                                    values=tuple(CAMERA_VIEWS), state='readonly', width=9)
        view_selector.pack(side=tk.RIGHT, padx=(8, 0))
        view_selector.bind('<<ComboboxSelected>>',
                           lambda event: self.set_camera_view(self.camera_view.get()))

        footer = ttk.Frame(self.right_panel, padding=(0, 9, 0, 0))
        footer.pack(side=tk.BOTTOM, fill=tk.X)
        ttk.Label(footer, text='Drag to rotate  ·  Scroll to zoom',
                  style='Muted.TLabel').pack(side=tk.LEFT)
        self.plane_status = ttk.Label(footer, style='Muted.TLabel')
        self.plane_status.pack(side=tk.RIGHT)

        self.atom_legend = ttk.Frame(self.right_panel, padding=(0, 7, 0, 0))
        self.atom_legend.pack(side=tk.BOTTOM, fill=tk.X)

        stage = ttk.Frame(self.right_panel, style='Scene.TFrame', padding=1)
        stage.pack(fill=tk.BOTH, expand=True)

        bg = self.style.colors.bg
        self.fig = plt.Figure(figsize=FIGURE_SIZE, dpi=DPI,
                              facecolor=bg, edgecolor='none')
        self.ax = self.fig.add_subplot(111, projection='3d', proj_type='ortho')
        self.ax.set_facecolor(bg)
        self.fig.patch.set_facecolor(bg)
        self.fig.subplots_adjust(left=0, right=1, top=1, bottom=0)

        self.canvas = FigureCanvasTkAgg(self.fig, master=stage)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self._setup_mouse_interaction()

    def create_control_panels(self):
        """Group the inspector by task."""
        self.create_miller_controls(self._inspector_tab('Plane'))
        self.create_crystal_controls(self._inspector_tab('Crystal'))
        self.create_visualization_controls(self._inspector_tab('Display'))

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
        self.camera_view.set('Custom')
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
        self.ax.set_box_aspect(self.ax.get_box_aspect(), zoom=10 / self._cur_dist)
        self.zoom_label.configure(text=f'{1000 / self._cur_dist:.0f}%')
        self.canvas.draw_idle()

    # ── helpers ────────────────────────────────────────────────────────
    def _card(self, parent, title):
        section = ttk.Frame(parent, padding=(0, 10, 0, 8))
        section.pack(fill=tk.X)
        ttk.Label(section, text=title, style='Section.TLabel').pack(anchor=tk.W, pady=(0, 8))
        inner = ttk.Frame(section)
        inner.pack(fill=tk.X)
        return inner

    def _irow(self, parent, key):
        """One key/value row inside an info panel; returns the value Label."""
        row = ttk.Frame(parent)
        row.pack(fill=tk.X, pady=1)
        ttk.Label(row, text=key, style='Muted.TLabel',
                  font=self.tiny_font,
                  width=14, anchor=tk.W
        ).pack(side=tk.LEFT, padx=(6, 2))
        lbl = ttk.Label(row, text='—', font=self.tiny_font, anchor=tk.W)
        lbl.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        return lbl

    # ── Structure tab ────────────────────────────────────────────────────
    def create_crystal_controls(self, p):

        # — Structure selector —
        card = self._card(p, 'Crystal Structure')
        self.structure_var = tk.StringVar(value=self.current_structure)
        for label, key in (('SC', 'simple_cubic'), ('BCC', 'bcc'), ('FCC', 'fcc')):
            ttk.Radiobutton(card, text=label, value=key, variable=self.structure_var,
                            command=lambda k=key: self.change_structure(k),
                            style='primary.Toolbutton').pack(
                                side=tk.LEFT, fill=tk.X, expand=True, padx=2)

        # — Info (collapsible) —
        info_frame = self._card(p, 'Unit cell properties')
        self._si_a       = self._irow(info_frame, 'Lattice a')
        self._si_atoms   = self._irow(info_frame, 'Atoms per cell')
        self._si_coord   = self._irow(info_frame, 'Coord. #')
        self._si_pack    = self._irow(info_frame, 'Packing')
        ttk.Separator(info_frame, orient='horizontal').pack(fill=tk.X, pady=(4, 2), padx=6)
        self._si_desc = ttk.Label(info_frame, text='', font=self.tiny_font,
                                   wraplength=190, justify=tk.LEFT, anchor=tk.NW,
                                   bootstyle='secondary')
        self._si_desc.pack(fill=tk.X, padx=6, pady=(0, 6))

    # ── Miller tab ────────────────────────────────────────────────────────
    def create_miller_controls(self, p):
        # — h k l spinboxes —
        card = self._card(p, 'Miller indices')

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
                font=self.section_font).pack()
            spin = ttk.Spinbox(cell, textvariable=var,
                command=self.update_miller_indices,
                font=self.small_font, from_=-5, to=5,
                justify=tk.CENTER, width=6)
            spin.bind("<Return>", self.update_miller_indices)
            spin.bind("<FocusOut>", self.update_miller_indices)
            spin.pack(pady=2)
            setattr(self, f'{letter}_spin', spin)

        self.index_feedback = ttk.Label(card, text='Enter integers from −5 to 5',
                                        bootstyle='secondary', font=self.tiny_font)
        self.index_feedback.pack(anchor=tk.W, pady=(2, 0))

        # — Quick presets —
        card2 = self._card(p, 'Presets')
        presets = [
            ("(1 0 0)", [1,0,0]), ("(1 1 0)", [1,1,0]), ("(1 1 1)", [1,1,1]),
            ("(0 1 0)", [0,1,0]), ("(0 0 1)", [0,0,1]), ("(2 0 0)", [2,0,0]),
            ("(2 1 0)", [2,1,0]), ("(1 0 −1)", [1,0,-1]), ("(3 2 1)", [3,2,1]),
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
        card3 = self._card(p, 'Compare planes')

        # Multiple planes toggle lives here — near the buttons it controls
        self.show_multiple_planes_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(card3, text="Multiple Planes",
            variable=self.show_multiple_planes_var,
            command=self.toggle_multiple_planes,
            bootstyle='round-toggle'
        ).pack(anchor=tk.W, pady=(0, 6))

        self.active_planes_panel = ttk.Frame(card3)
        self.active_planes_panel.pack(fill=tk.X)
        self.plane_actions = ttk.Frame(card3)
        self.add_plane_btn = ttk.Button(self.plane_actions, text='Add plane',
                                        command=self.add_current_plane, style='Confirm.TButton')
        self.add_plane_btn.pack(side=tk.LEFT)
        self.clear_planes_btn = ttk.Button(self.plane_actions, text='Clear all',
                                            command=self.clear_all_planes,
                                            style='Action.TButton')
        self.clear_planes_btn.pack(side=tk.RIGHT)

        # — Plane info (collapsible) —
        info_frame2 = self._card(p, 'Plane properties')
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
        self._pi_calculation = ttk.Label(info_frame2, justify=tk.LEFT,
                                         font=self.small_font, style='Muted.TLabel')
        self._pi_calculation.pack(fill=tk.X, padx=6, pady=(0, 8))
        info_frame2.bind('<Configure>', lambda event: self._pi_calculation.configure(
            wraplength=max(1, event.width - 12)))


    # ── Display & Actions ─────────────────────────────────────────────────
    def create_visualization_controls(self, p):

        # — Display toggles —
        card = self._card(p, 'Display')

        self.show_cell_var   = tk.BooleanVar(value=True)
        self.show_coord_var  = tk.BooleanVar(value=True)
        self.show_planes_var = tk.BooleanVar(value=True)
        self.show_labels_var = tk.BooleanVar(value=self.show_labels)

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
                  font=self.tiny_font).pack(anchor=tk.W)
        opacity_row = ttk.Frame(card)
        opacity_row.pack(fill=tk.X, pady=(2, 4))
        self.plane_alpha_var = tk.DoubleVar(value=self.plane_alpha)
        self.alpha_label = ttk.Label(opacity_row,
            text=f"{int(self.plane_alpha * 100)}%",
            font=self.tiny_font, width=4)
        self.alpha_label.pack(side=tk.RIGHT)
        ttk.Scale(opacity_row, variable=self.plane_alpha_var,
            from_=0.05, to=0.85, orient='horizontal',
            command=self._on_opacity_change,
            bootstyle='info'
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))

        # — Cell Size (lattice parameter a) slider —
        ttk.Separator(card, orient='horizontal').pack(fill=tk.X, pady=(6, 4))
        ttk.Label(card, text="Cell Size  (a)",
                  font=self.tiny_font).pack(anchor=tk.W)
        size_row = ttk.Frame(card)
        size_row.pack(fill=tk.X, pady=(2, 4))
        self.lattice_a_var = tk.DoubleVar(value=self.crystal.a)
        self.lattice_a_label = ttk.Label(size_row,
            text=f"{self.crystal.a:.1f}Å",
            font=self.tiny_font, width=5)
        self.lattice_a_label.pack(side=tk.RIGHT)
        ttk.Scale(size_row, variable=self.lattice_a_var,
            from_=1.0, to=8.0, orient='horizontal',
            command=self._on_lattice_change,
            bootstyle='info'
        ).pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))

        ttk.Separator(card, orient='horizontal').pack(fill=tk.X, pady=(8, 6))
        label = "Use light theme" if self.scene_dark else "Use dark theme"
        self.scene_btn_text = tk.StringVar(value=label)
        ttk.Button(card, textvariable=self.scene_btn_text,
            command=self.toggle_scene_mode,
            style='Action.TButton'
        ).pack(fill=tk.X, pady=(0, 4))

        appearance = self._card(p, 'Text size')
        text_size = tk.StringVar(value=self.text_size)
        picker = ttk.Combobox(appearance, textvariable=text_size,
                              values=tuple(TEXT_SIZES), state='readonly')
        picker.pack(fill=tk.X)
        picker.bind('<<ComboboxSelected>>', lambda event: self._set_text_size(text_size.get()))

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
        self.update_plane_info()
        self.update_visualization()

    # removed separate create_common_planes_section and create_action_buttons
    # (inlined into the tab builders above)
    def change_structure(self, structure):
        """Change the current crystal structure."""
        self.current_structure = structure
        self.structure_var.set(structure)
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
        
        self.index_feedback.configure(text='Enter integers from −5 to 5',
                                      bootstyle='secondary')
        self.current_miller = list(indices)
        self.highlighted_plane = None

        self.update_visualization()
        self.update_plane_info()
        
    def update_miller_indices(self, event=None):
        """Commit valid Miller indices from the spinboxes."""
        try:
            indices = [int(str(self.root.getvar(str(var))))
                       for var in (self.h_var, self.k_var, self.l_var)]
            if any(abs(index) > 5 for index in indices):
                raise ValueError
        except ValueError:
            self.root.bell()
            self.index_feedback.configure(text='Use whole numbers from −5 to 5',
                                          bootstyle='warning')
            for var, index in zip((self.h_var, self.k_var, self.l_var),
                                  self.current_miller):
                var.set(index)
            return
        if indices != self.current_miller:
            self.set_miller_indices(indices)

    def add_current_plane(self):
        self.update_miller_indices()
        if not any(self.current_miller):
            return
        if self._add_active_plane(self.current_miller):
            self.highlight_plane(self.current_miller)

    def highlight_plane(self, indices):
        self.highlighted_plane = tuple(indices)
        self.update_plane_info()
        self.update_visualization()

    def _add_active_plane(self, indices):
        if not any(indices) or indices in self.active_planes:
            return False
        if len(self.active_planes) >= self.max_planes:
            return False
        used_colors = self._active_plane_colors.values()
        color = next(color for color in self.plane_colors if color not in used_colors)
        self._active_plane_colors[tuple(indices)] = color
        self.active_planes.append(list(indices))
        return True

    def remove_active_plane(self, indices):
        self.active_planes.remove(indices)
        self._active_plane_colors.pop(tuple(indices))
        if self.highlighted_plane == tuple(indices):
            self.highlighted_plane = None
        self.update_plane_info()
        self.update_visualization()

    def clear_all_planes(self):
        self.active_planes.clear()
        self._active_plane_colors.clear()
        self.highlighted_plane = None
        self.update_plane_info()
        self.update_visualization()

    def _update_active_plane_list(self):
        focus = self.active_planes_panel.focus_get()
        restore_focus = focus is not None and str(focus).startswith(
            f'{self.active_planes_panel}.')
        for child in self.active_planes_panel.winfo_children():
            child.destroy()
        self.plane_actions.pack_forget()
        if not self.show_multiple_planes:
            return
        self.plane_actions.pack(fill=tk.X, pady=(5, 0))
        full = len(self.active_planes) >= self.max_planes
        can_add = (not full and any(self.current_miller)
                   and self.current_miller not in self.active_planes)
        self.add_plane_btn.configure(text='3-plane limit' if full else 'Add plane',
                                     state=tk.NORMAL if can_add else tk.DISABLED)
        self.clear_planes_btn.configure(state=tk.NORMAL if self.active_planes else tk.DISABLED)
        if restore_focus and self.highlighted_plane is None and can_add:
            self.add_plane_btn.focus_set()
        for indices in self.active_planes:
            h, k, l = indices
            spacing = self.miller.calculate_d_spacing(h, k, l)
            row = ttk.Frame(self.active_planes_panel, padding=(0, 3))
            row.pack(fill=tk.X)
            color = self._active_plane_colors[tuple(indices)]
            tk.Frame(row, width=4, bg=color).pack(side=tk.LEFT, fill=tk.Y, padx=(0, 6))
            pick = ttk.Button(row, text=f'({h} {k} {l})  ·  {spacing:.3f} Å',
                              style='Action.TButton',
                              command=lambda plane=indices: self.highlight_plane(plane))
            if self.highlighted_plane == tuple(indices):
                pick.state(['selected'])
            pick.pack(side=tk.LEFT, fill=tk.X, expand=True)
            if restore_focus and self.highlighted_plane == tuple(indices):
                pick.focus_set()
            ttk.Button(row, text='Remove', style='Action.TButton',
                       command=lambda plane=indices: self.remove_active_plane(plane)).pack(
                           side=tk.RIGHT, padx=(4, 0))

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
        self._save_preferences()
        self.update_visualization()
        
    def toggle_multiple_planes(self):
        """Toggle multiple planes mode and manage UI state."""
        self.show_multiple_planes = self.show_multiple_planes_var.get()
        
        if not self.show_multiple_planes:
            self.clear_all_planes()
            return
        self.update_plane_info()
        self.update_visualization()

    def toggle_scene_mode(self):
        """Flip between dark and light 3-D scene."""
        self.scene_dark = not self.scene_dark
        self._apply_theme()
        self._save_preferences()
        self.scene_btn_text.set("Use light theme" if self.scene_dark else "Use dark theme")
        self.update_visualization()

    def set_camera_view(self, view):
        """Apply a named orthographic view and stop any rotation in progress."""
        if self._inertia_id is not None:
            self.root.after_cancel(self._inertia_id)
            self._inertia_id = None
        self._drag_start = None
        self._inertia_vel = [0.0, 0.0]
        self._cur_elev, self._cur_azim = CAMERA_VIEWS[view]
        self.camera_view.set(view)
        self.ax.view_init(elev=self._cur_elev, azim=self._cur_azim)
        self.canvas.draw_idle()

    def reset_view(self):
        """Restore the default isometric view and zoom."""
        self._cur_dist = 10.0
        self.ax.set_box_aspect(self.ax.get_box_aspect(), zoom=1)
        self.zoom_label.configure(text="100%")
        self.set_camera_view('Isometric')

    def save_image(self):
        """Open a custom export dialog (avoids native dialog text-visibility bugs on Linux)."""
        from tkinter.filedialog import askdirectory as _askdir
        from PIL import Image, ImageTk

        h, k, l = self.current_miller
        stem = f"crystal_{self.current_structure}_{h}_{k}_{l}"

        dlg = tk.Toplevel(self.root)
        dlg.title("Export Render")
        dlg.resizable(False, False)
        dlg.transient(self.root)
        dlg.grab_set()

        layout = ttk.Frame(dlg, padding=14)
        layout.pack(fill=tk.BOTH, expand=True)
        body = ttk.Frame(layout)
        body.grid(row=0, column=0, sticky='nsew', padx=(0, 14))
        body.columnconfigure(1, weight=1)
        preview_panel = ttk.Frame(layout)
        preview_panel.grid(row=0, column=1, sticky='n')
        ttk.Label(preview_panel, text='Preview', style='Section.TLabel').pack(anchor=tk.W)
        preview = ttk.Label(preview_panel, anchor=tk.CENTER)
        preview.pack(fill=tk.BOTH, expand=True, pady=(8, 0))

        # Format
        fmt_var  = tk.StringVar(value='png')
        fmt_desc = tk.StringVar(value='Raster · 200 dpi')
        ttk.Label(body, text="Format", font=self.section_font).grid(
            row=0, column=0, sticky='w', pady=(4, 0))
        fmt_frame = ttk.Frame(body)
        fmt_frame.grid(row=0, column=1, columnspan=2, sticky='w', pady=(4, 0))
        for fmt, desc in (('PNG', 'Raster · 200 dpi'), ('SVG', 'Vector · scalable')):
            ttk.Radiobutton(fmt_frame, text=fmt, variable=fmt_var,
                            value=fmt.lower(),
                            command=lambda d=desc: (fmt_desc.set(d), _sync_ext())
                            ).pack(side='left', padx=(0, 16))
        ttk.Label(body, textvariable=fmt_desc,
                  font=self.tiny_font, style='Muted.TLabel').grid(
            row=1, column=1, columnspan=2, sticky='w', pady=(0, 2))

        ttk.Separator(body, orient='horizontal').grid(
            row=2, column=0, columnspan=3, sticky='ew', pady=8)

        # Filename
        ttk.Label(body, text="Filename", font=self.section_font).grid(
            row=3, column=0, sticky='w', pady=3)
        fname_var = tk.StringVar(value=f"{stem}.png")
        filename_entry = ttk.Entry(body, textvariable=fname_var, width=34)
        filename_entry.grid(row=3, column=1, columnspan=2, sticky='ew',
                            padx=(8, 0), pady=3)

        def _sync_ext():
            fname_var.set(self._export_filename(fname_var.get(), fmt_var.get()))

        # Save to
        ttk.Label(body, text="Save to", font=self.section_font).grid(
            row=4, column=0, sticky='w', pady=3)
        folder_var = tk.StringVar(value=self.export_folder if os.path.isdir(self.export_folder)
                                  else os.getcwd())
        ttk.Entry(body, textvariable=folder_var, width=28).grid(
            row=4, column=1, sticky='ew', padx=(8, 4), pady=3)
        ttk.Button(body, text="…", width=3, style='Action.TButton',
                   command=lambda: folder_var.set(
                       _askdir(parent=dlg, initialdir=folder_var.get()) or folder_var.get())
                   ).grid(row=4, column=2, pady=3)

        ttk.Separator(body, orient='horizontal').grid(
            row=5, column=0, columnspan=3, sticky='ew', pady=8)

        # Scene Elements
        show_axes       = tk.BooleanVar(value=self.show_coordinate_system)
        show_intercepts = tk.BooleanVar(value=True)
        show_title      = tk.BooleanVar(value=True)
        show_info       = tk.BooleanVar(value=True)

        ttk.Label(body, text="Scene Elements", font=self.section_font).grid(
            row=6, column=0, columnspan=3, sticky='w', pady=(0, 4))
        chk_frame = ttk.Frame(body)
        chk_frame.grid(row=7, column=0, columnspan=3, sticky='ew')
        overlay_options = {
            'show_axes': ('Axes', show_axes),
            'show_intercepts': ('Intercept points', show_intercepts),
            'show_title': ('HKL title', show_title),
            'show_info': ('Info box', show_info),
        }

        def export_options():
            return {key: var.get() for key, (_, var) in overlay_options.items()}

        def refresh_preview():
            with BytesIO() as output:
                self._save_export(output, 'png', export_options(), dpi=85)
                output.seek(0)
                with Image.open(output) as image:
                    image.thumbnail((320, 320), Image.Resampling.LANCZOS)
                    preview.image = ImageTk.PhotoImage(image, master=dlg)
            preview.configure(image=preview.image)

        for idx, (label, var) in enumerate(overlay_options.values()):
            ttk.Checkbutton(chk_frame, text=label, variable=var,
                            command=refresh_preview).grid(
                row=idx // 2, column=idx % 2, sticky='w', padx=(0, 12), pady=2)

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
            if fname in ('', '.', '..') or '/' in fname or "\\" in fname:
                messagebox.showwarning("Export", "Enter a filename without a folder.",
                                       parent=dlg)
                filename_entry.focus_set()
                return
            folder = os.path.expanduser(folder_var.get().strip())
            if not os.path.isdir(folder):
                messagebox.showwarning("Export", "Choose an existing destination folder.",
                                       parent=dlg)
                return
            path = os.path.join(folder, self._export_filename(fname, fmt_var.get()))
            if os.path.lexists(path) and not messagebox.askyesno(
                    "Replace file?", f"Replace the existing file?\n{path}", parent=dlg):
                return
            result[0] = (path, export_options())
            dlg.destroy()

        ttk.Button(btn_frame, text="Cancel", style='Action.TButton',
                   command=_cancel).pack(side='left', padx=(0, 8))
        ttk.Button(btn_frame, text="Export", style='Confirm.TButton',
                   command=_export).pack(side='left')

        refresh_preview()
        dlg.bind('<Escape>', lambda event: _cancel())
        dlg.bind('<Return>', lambda event: _export())
        dlg.update_idletasks()
        x = max(0, self.root.winfo_rootx() + (self.root.winfo_width() - dlg.winfo_reqwidth()) // 2)
        y = max(0, self.root.winfo_rooty() + (self.root.winfo_height() - dlg.winfo_reqheight()) // 2)
        dlg.geometry(f'+{x}+{y}')
        filename_entry.focus_set()
        filename_entry.selection_range(0, len(stem))

        self.root.wait_window(dlg)
        if result[0]:
            try:
                self._do_export_render(*result[0])
                self.export_folder = os.path.dirname(os.path.abspath(result[0][0]))
                self._save_preferences()
            except (OSError, ValueError) as exc:
                messagebox.showerror("Export failed", str(exc), parent=self.root)

    @staticmethod
    def _export_filename(filename, extension):
        stem, suffix = os.path.splitext(filename)
        if suffix.lower() in ('.png', '.svg', '.pdf'):
            filename = stem
        return f'{filename}.{extension}'

    def _do_export_render(self, path, opts=None):
        """Save the export and report its destination."""
        extension = os.path.splitext(path)[1].lower().lstrip('.')
        self._save_export(path, extension, opts)
        messagebox.showinfo('Exported', f'Render saved:\n{path}')

    def _save_export(self, target, extension, opts, dpi=200):
        fig = self._export_figure(opts)
        fig.savefig(target, dpi=dpi, bbox_inches='tight', pad_inches=0.05,
                    facecolor=fig.get_facecolor(),
                    format=extension if extension in ('png', 'svg', 'pdf') else 'png')

    def _export_figure(self, opts):
        """Build the figure shared by export preview and file output."""
        from matplotlib.figure import Figure

        if opts is None:
            opts = {}
        _show_axes       = opts.get('show_axes',       True)
        _show_intercepts = opts.get('show_intercepts', True)
        _show_title      = opts.get('show_title',      True)
        _show_info       = opts.get('show_info',       True)

        a         = self.crystal.a
        selected = self.active_planes if self.show_multiple_planes else [self.current_miller]
        planes = [indices for indices in selected if any(indices)] if self.show_planes else []
        neg_x, neg_y, neg_z = (any(indices[i] < 0 for indices in selected) for i in range(3))
        sc        = SCENE_DARK if self.scene_dark else SCENE_LIGHT
        bg        = sc['fig_bg']
        fg        = '#dde0f5' if self.scene_dark else '#1e1e2e'
        # muted, sophisticated palette
        edge_col  = '#7a7ab8' if self.scene_dark else '#6464a0'   # desaturated indigo
        plane_col = '#4fd1c5' if self.scene_dark else '#2c9e97'   # soft teal (not raw amber)

        # ── figure & axes ────────────────────────────────────────────────────
        fig = Figure(figsize=(7, 6), facecolor=bg)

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

        ax  = fig.add_subplot(111, projection='3d', proj_type='ortho', computed_zorder=False)
        ax.set_facecolor('none')
        fig.patch.set_facecolor(bg)
        ax.view_init(elev=self._cur_elev, azim=self._cur_azim)

        unit_cells = [(x, y, z)
                      for x in ((0, -a) if neg_x else (0,))
                      for y in ((0, -a) if neg_y else (0,))
                      for z in ((0, -a) if neg_z else (0,))]
        intersecting = {cell for indices in planes
                        for cell in self._find_intersecting_cells(*indices)}

        drawn_keys = set()
        edgedefs   = [(0,1),(1,2),(2,3),(3,0),
                      (4,5),(5,6),(6,7),(7,4),
                      (0,4),(1,5),(2,6),(3,7)]

        for ox, oy, oz in (unit_cells if self.show_unit_cell else []):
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
            ax.add_collection3d(Poly3DCollection(
                [[tuple(p) for p in f] for f in cube_faces],
                alpha=0.06 if in_plane else 0.02,
                facecolor='#1e1848' if self.scene_dark else '#e8e8ff',
                edgecolor='none'))

        for indices in planes:
            polygons = self._plane_polygons(*indices)
            if polygons:
                color = (self._active_plane_colors[tuple(indices)]
                         if self.show_multiple_planes else plane_col)
                ax.add_collection3d(Poly3DCollection(
                    polygons, facecolor=color, edgecolor='none', alpha=self.plane_alpha))
                outlines = [np.vstack((polygon, polygon[0])) for polygon in polygons]
                ax.add_collection3d(Line3DCollection(
                    outlines, colors=color, linewidths=1.2,
                    alpha=min(self.plane_alpha + 0.35, 0.95)))

        if _show_intercepts:
            intercepts = dict.fromkeys((axis, index) for indices in planes
                                       for axis, index in enumerate(indices) if index)
            for axis, index in intercepts:
                name = 'xyz'[axis]
                point = [0.0, 0.0, 0.0]
                point[axis] = a / index
                px, py, pz = point
                lbl = f'{name}={a / index:.2f}Å'
                ax_col = sc[f'axis_{name}']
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

        x_min = -a if neg_x else -0.3
        y_min = -a if neg_y else -0.3
        z_min = -a if neg_z else -0.3
        lim = a * 1.6
        ax.set_xlim([x_min, lim])
        ax.set_ylim([y_min, lim])
        ax.set_zlim([z_min, lim])
        ax.set_box_aspect([lim - x_min, lim - y_min, lim - z_min],
                          zoom=10 / self._cur_dist)
        ax.set_axis_off()
        fig.subplots_adjust(left=0, right=1, bottom=0, top=1)

        if _show_title and planes:
            def format_index(index):
                return r'\overline{' + str(abs(index)) + '}' if index < 0 else str(index)

            titles = [r'\,'.join(map(format_index, indices)) for indices in planes]
            title = '   '.join(f'$({indices})$' for indices in titles)
            fig.text(0.02, 0.97, title, fontsize=18, fontweight='bold',
                     color=plane_col, va='top', ha='left', alpha=0.92)

        if _show_info:
            lines = [f'a  {a:.2f} Å']
            for indices in planes:
                info = self.miller.get_plane_info(*indices)
                lines.append(f'{info["notation"]}   d  {info["d_spacing"]:.3f} Å')
                values = [f'{value:.2f} Å' if np.isfinite(value) else '∞'
                          for value in info['intercepts'].values()]
                lines.append('   '.join(f'{axis} {value}'
                                       for axis, value in zip('xyz', values)))

            sep = '─' * 22
            lines.extend([sep, structure_data['name'],
                          f'η  {structure_data["packing_efficiency"]:>4} %'])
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

        return fig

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
        limit = self.crystal.a * VIEWING_MARGIN

        self.ax.plot([0, limit], [0, 0], [0, 0], '-',
            color=sc['axis_x'], linewidth=3, alpha=0.80, label='X-axis')
        self.ax.plot([0, 0], [0, limit], [0, 0], '-',
            color=sc['axis_y'], linewidth=3, alpha=0.80, label='Y-axis')
        self.ax.plot([0, 0], [0, 0], [0, limit], '-',
            color=sc['axis_z'], linewidth=3, alpha=0.80, label='Z-axis')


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
        normal = (h, k, l)
        low = sum(min(index, 0) for index in normal)
        high = sum(max(index, 0) for index in normal)
        for origin in unit_cells:
            offset = sum(index * round(coord / a)
                         for index, coord in zip(normal, origin))
            if offset + low <= 1 <= offset + high:
                result.append(origin)

        self._intersect_cache[key] = result
        return result

    def _plane_polygons(self, h, k, l):
        polygons = []
        for origin in self._find_intersecting_cells(h, k, l):
            polygon = self.miller.cell_plane_polygon(h, k, l, origin)
            if polygon is not None:
                polygons.append(polygon)
        return polygons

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
        for ph, pk, pl in (planes_for_highlight if self.show_planes else []):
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
                line_color = '#bdcdda' if self.scene_dark else '#425569'
            else:
                line_color = '#71859a' if self.scene_dark else '#93a6b7'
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
        for miller_indices in planes_to_draw:
            if all(x == 0 for x in miller_indices):
                continue
                
            h, k, l = miller_indices
            polygons = self._plane_polygons(h, k, l)
            if polygons:
                color = (self._active_plane_colors[tuple(miller_indices)]
                         if self.show_multiple_planes else PLANE_COLORS['primary'])
                surface = Poly3DCollection(polygons, facecolor=color,
                                           edgecolor='none', alpha=self.plane_alpha)
                outlines = [np.vstack((polygon, polygon[0])) for polygon in polygons]
                selected = self.highlighted_plane == tuple(miller_indices)
                outline = Line3DCollection(outlines, colors=color,
                                           linewidths=3.2 if selected else 1.4,
                                           alpha=min(self.plane_alpha + 0.35, 0.95))
                self.ax.add_collection3d(surface)
                self.ax.add_collection3d(outline)
                self._plane_artists.append((surface, outline))

                # Only show detailed info in single plane mode
                if not self.show_multiple_planes:
                    # Enhanced plane normal vector
                    center_x, center_y, center_z = np.concatenate(polygons).mean(axis=0)
                    normal = self.miller.get_plane_normal(h, k, l)
                    normal_length = 1.5
                    
                    if any(normal):
                        self.ax.quiver(center_x, center_y, center_z,
                                      normal[0] * normal_length,
                                      normal[1] * normal_length, 
                                      normal[2] * normal_length,
                                      color='red', linewidth=3,
                                      alpha=0.8, arrow_length_ratio=0.15,
                                      label=f'({h} {k} {l}) Normal')
                    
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
        limit = self.crystal.a * VIEWING_MARGIN
        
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
        a = self.crystal.a
        x_min = -a if has_negative_h else -a / 6
        y_min = -a if has_negative_k else -a / 6
        z_min = -a if has_negative_l else -a / 6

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
        self.ax.set_box_aspect(self.ax.get_box_aspect(), zoom=10 / self._cur_dist)

        # Scene-aware 3D pane styling
        for pane in (self.ax.xaxis.pane, self.ax.yaxis.pane, self.ax.zaxis.pane):
            pane.fill = True
            pane.set_facecolor(sc['pane_bg'])
            pane.set_edgecolor(sc['pane_edge'])
            pane.set_alpha(sc['pane_alpha'])
        for axis_obj in (self.ax.xaxis, self.ax.yaxis, self.ax.zaxis):
            axis_obj.line.set_color(sc['pane_edge'])
        self.ax.grid(False)
        self.ax.tick_params(axis='x', colors=sc['tick_color'], labelsize=7)
        self.ax.tick_params(axis='y', colors=sc['tick_color'], labelsize=7)
        self.ax.tick_params(axis='z', colors=sc['tick_color'], labelsize=7)
        
        # Draw all components
        self.draw_coordinate_system()
        self.draw_unit_cell()
        self.draw_crystal_structure()
        self.draw_miller_plane()
        
        # Keep the visible canvas status in sync with its plane display.
        if not self.show_planes:
            status = 'Planes hidden'
        elif self.show_multiple_planes:
            count = len(self.active_planes)
            status = f'{count} active ' + ('plane' if count == 1 else 'planes')
            if self.highlighted_plane:
                h, k, l = self.highlighted_plane
                status += f'  ·  ({h} {k} {l})'
        elif any(self.current_miller):
            h, k, l = self.current_miller
            spacing = self.miller.calculate_d_spacing(h, k, l)
            status = f'({h} {k} {l})  ·  d = {spacing:.3f} Å'
        else:
            status = 'No plane selected'
        self.plane_status.configure(text=status)
        self.canvas.draw()
    
    def _update_atom_legend(self, atom_types):
        for child in self.atom_legend.winfo_children():
            child.destroy()
        names = {'Corner': 'Corner', 'Center': 'Body center', 'Face': 'Face center'}
        for atom in dict.fromkeys(atom_types):
            item = ttk.Frame(self.atom_legend)
            item.pack(side=tk.LEFT, padx=(0, 14))
            color = ATOM_STYLES[atom.lower()]['color']
            tk.Frame(item, width=9, height=9, background=color).pack(
                side=tk.LEFT, padx=(0, 5))
            ttk.Label(item, text=names[atom], style='Muted.TLabel').pack(side=tk.LEFT)

    def update_structure_info(self):
        """Update the structure information labels."""
        d = self.crystal.get_structure(self.current_structure)
        self._si_a.configure(text=f"{self.crystal.get_lattice_parameter():.2f} Å")
        fractions = {'Corner': 1 / 8, 'Center': 1, 'Face': 1 / 2}
        atoms_per_cell = sum(fractions[atom] for atom in d['atom_types'])
        self._si_atoms.configure(text=f'{atoms_per_cell:g}')
        self._si_coord.configure(text=str(d['coordination_number']))
        self._si_pack.configure(text=f"{d['packing_efficiency']} %")
        self._si_desc.configure(text=d['description'])
        self._update_atom_legend(d['atom_types'])
    
    def update_plane_info(self):
        """Update the Miller plane information labels."""
        indices = self.highlighted_plane or self.current_miller
        h, k, l = indices
        d = self.miller.get_plane_info(h, k, l)
        ic = d['intercepts']

        def _fmt(v):
            return '\u221e' if v == float('inf') else f'{v:.2f} Å'

        self._update_active_plane_list()
        self._pi_hkl.configure(text=f'({h} {k} {l})')
        self._pi_family.configure(text=d['family'])
        has_plane = any(indices)
        self._pi_d.configure(text=f"{d['d_spacing']:.3f} Å" if has_plane else '—')
        self._pi_xi.configure(text=_fmt(ic['x_intercept']) if has_plane else '—')
        self._pi_yi.configure(text=_fmt(ic['y_intercept']) if has_plane else '—')
        self._pi_zi.configure(text=_fmt(ic['z_intercept']) if has_plane else '—')
        self._pi_calculation.configure(text=self.miller.describe_calculation(h, k, l))

        if has_plane:
            a = self.crystal.a
            cells = self._find_intersecting_cells(h, k, l)
            def _cv(v): n = int(round(v / a)); return '0' if n == 0 else f'{n:+d}a'
            labels = [f'[{_cv(ox)},{_cv(oy)},{_cv(oz)}]' for ox, oy, oz in cells]
            self._pi_cuts.configure(text='Cuts: ' + ', '.join(labels))
        else:
            self._pi_cuts.configure(text='')