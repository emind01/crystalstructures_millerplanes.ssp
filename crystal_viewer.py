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
from tkinter import ttk, messagebox
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

from crystal_structures import CrystalStructures
from miller_indices import MillerIndices
from config import (
    DEFAULT_LATTICE_PARAMETER, DEFAULT_VIEWING_LIMIT, DEFAULT_VIEWING_ANGLES,
    WINDOW_SIZE, FIGURE_SIZE, DPI, MIN_WINDOW_SIZE,
    MODERN_COLORS, GUI_THEME, GUI_COLORS, FONT_FAMILY, FONT_SIZES, FONT_WEIGHTS,
    ATOM_STYLES, PLANE_COLORS, PLANE_STYLES, MILLER_PLANE_CATEGORIES,
    VISUALIZATION_STYLES, CRYSTAL_INFO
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
        self.plane_colors = list(PLANE_COLORS.values())
        self.show_multiple_planes = False  # Default: single plane mode
        
        # Display options
        self.show_unit_cell = True
        self.show_coordinate_system = True
        self.show_planes = True
        self.show_labels = True
        
        # GUI setup
        self.setup_main_window()
        
    def setup_main_window(self):
        """Create the main Tkinter window with modern design."""
        self.root = tk.Tk()
        self.root.title("🧬 Crystal Structure & Miller Indices Visualizer")
        self.root.geometry(WINDOW_SIZE)
        self.root.minsize(*MIN_WINDOW_SIZE)
        self.root.configure(bg=GUI_THEME['bg_primary'])
        
        # Configure modern styling
        self.setup_modern_styling()
        
        # Create layout components
        self.create_layout()
        self.create_plot_area()
        self.create_control_panels()
        
        # Initial visualization
        self.update_visualization()
    
    def setup_modern_styling(self):
        """Configure modern styling and themes for the application."""
        # Configure font fallbacks
        self.primary_font = ('SF Pro Display', FONT_SIZES['body'], 'normal')
        self.heading_font = ('SF Pro Display', FONT_SIZES['heading'], FONT_WEIGHTS['semibold'])
        self.title_font = ('SF Pro Display', FONT_SIZES['title'], FONT_WEIGHTS['bold'])
        
        # Try to use system fonts, fallback to cross-platform alternatives
        try:
            self.root.option_add('*Font', self.primary_font)
        except:
            self.primary_font = ('Segoe UI', FONT_SIZES['body'], 'normal')
            self.heading_font = ('Segoe UI', FONT_SIZES['heading'], FONT_WEIGHTS['semibold'])
            self.title_font = ('Segoe UI', FONT_SIZES['title'], FONT_WEIGHTS['bold'])
        
    def create_layout(self):
        """Create the modern layout structure with improved visual hierarchy."""
        # Modern title bar with gradient-like effect
        title_frame = tk.Frame(self.root, bg=GUI_THEME['button_primary'], height=80)
        title_frame.pack(fill=tk.X, padx=8, pady=(8, 4))
        title_frame.pack_propagate(False)
        
        title_label = tk.Label(
            title_frame, 
            text="🧬 Crystal Structure & Miller Indices Visualizer", 
            font=self.title_font,
            fg=GUI_THEME['text_inverse'], 
            bg=GUI_THEME['button_primary']
        )
        title_label.pack(pady=20)
        
        # Main content area with modern spacing
        self.main_frame = tk.Frame(self.root, bg=GUI_THEME['bg_primary'])
        self.main_frame.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)
        
        # Left panel (controls) with modern card design
        self.left_panel = tk.Frame(
            self.main_frame, 
            bg=GUI_THEME['bg_secondary'], 
            width=380,
            relief=tk.FLAT,
            bd=0
        )
        self.left_panel.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 8))
        self.left_panel.pack_propagate(False)
        
        # Right panel (plot) with subtle border
        self.right_panel = tk.Frame(
            self.main_frame, 
            bg=GUI_THEME['bg_secondary'],
            relief=tk.FLAT,
            bd=1
        )
        self.right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
    def create_plot_area(self):
        """Create the matplotlib plot area with modern styling."""
        # Create figure with modern styling
        self.fig = plt.Figure(
            figsize=FIGURE_SIZE, 
            dpi=DPI, 
            facecolor=GUI_THEME['bg_secondary'],
            edgecolor='none'
        )
        self.ax = self.fig.add_subplot(111, projection='3d')
        
        # Apply modern plot styling
        self.ax.set_facecolor(GUI_THEME['bg_secondary'])
        self.fig.patch.set_facecolor(GUI_THEME['bg_secondary'])
        
        # Create canvas with improved integration
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.right_panel)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=12, pady=12)
        
        # Add matplotlib toolbar with custom styling
        toolbar = NavigationToolbar2Tk(self.canvas, self.right_panel)
        toolbar.update()
        
    def create_control_panels(self):
        """Create the control panels for crystal structures and Miller indices."""
        self.create_crystal_controls()
        self.create_miller_controls()
        self.create_visualization_controls()
        
    def create_crystal_controls(self):
        """Create modern crystal structure selection controls."""
        # Modern section header
        crystal_frame = tk.LabelFrame(
            self.left_panel, 
            text="🧬 Crystal Structures", 
            font=self.heading_font,
            bg=GUI_THEME['bg_secondary'], 
            fg=GUI_THEME['text_primary'],
            relief=tk.FLAT,
            bd=0,
            labelanchor='n'
        )
        crystal_frame.pack(fill=tk.X, padx=15, pady=(15, 8))
        
        # Modern structure selection buttons with enhanced styling
        structures = [
            ('Simple Cubic (SC)', 'simple_cubic', GUI_THEME['button_danger']),
            ('Body-Centered (BCC)', 'bcc', GUI_THEME['button_primary']),
            ('Face-Centered (FCC)', 'fcc', GUI_THEME['button_success'])
        ]
        
        button_frame = tk.Frame(crystal_frame, bg=GUI_THEME['bg_secondary'])
        button_frame.pack(fill=tk.X, padx=8, pady=8)
        
        for text, structure, color in structures:
            btn = tk.Button(
                button_frame, 
                text=text, 
                command=lambda s=structure: self.change_structure(s),
                font=self.primary_font,
                bg=color, 
                fg=GUI_THEME['text_inverse'],
                relief=tk.FLAT, 
                bd=0, 
                padx=20, 
                pady=12,
                cursor='hand2',
                activebackground=self._darken_color(color),
                activeforeground=GUI_THEME['text_inverse']
            )
            btn.pack(fill=tk.X, pady=4)
            
            # Add hover effects
            self._add_hover_effect(btn, color)
        
        # Modern structure information display
        info_frame = tk.Frame(crystal_frame, bg=GUI_THEME['bg_secondary'])
        info_frame.pack(fill=tk.X, padx=8, pady=(8, 12))
        
        info_label = tk.Label(
            info_frame,
            text="Structure Information:",
            font=(self.primary_font[0], FONT_SIZES['small'], FONT_WEIGHTS['medium']),
            bg=GUI_THEME['bg_secondary'],
            fg=GUI_THEME['text_secondary']
        )
        info_label.pack(anchor=tk.W)
        
        self.structure_info = tk.Text(
            info_frame, 
            height=6, 
            width=35, 
            font=(self.primary_font[0], FONT_SIZES['small']),
            bg=GUI_THEME['bg_tertiary'], 
            fg=GUI_THEME['text_primary'],
            relief=tk.FLAT, 
            bd=0,
            wrap=tk.WORD,
            padx=12,
            pady=8
        )
        self.structure_info.pack(fill=tk.X, pady=(4, 0))
    
    def _add_hover_effect(self, button, original_color):
        """Add modern hover effects to buttons."""
        def on_enter(event):
            button.configure(bg=self._darken_color(original_color))
            
        def on_leave(event):
            button.configure(bg=original_color)
            
        button.bind('<Enter>', on_enter)
        button.bind('<Leave>', on_leave)
    
    def _darken_color(self, color):
        """Darken a color for hover effects."""
        # Simple darkening - in a real app you'd use proper color manipulation
        color_map = {
            GUI_THEME['button_primary']: MODERN_COLORS['primary_dark'],
            GUI_THEME['button_success']: '#38a169',
            GUI_THEME['button_danger']: '#e53e3e',
            GUI_THEME['button_warning']: '#c05621'
        }
        return color_map.get(color, color)
        
    def create_miller_controls(self):
        """Create Miller indices input and plane controls."""
        miller_frame = tk.LabelFrame(
            self.left_panel,
            text="📐 Miller Indices Planes",
            font=self.heading_font,
            bg=GUI_THEME['bg_secondary'],
            fg=GUI_THEME['text_primary'],
            relief=tk.FLAT,
            bd=0,
            labelanchor='n'
        )
        miller_frame.pack(fill=tk.X, padx=15, pady=(8, 8))

        # Index input label
        tk.Label(
            miller_frame,
            text="Miller Indices (h  k  l):",
            font=(self.primary_font[0], FONT_SIZES['body'], 'bold'),
            bg=GUI_THEME['bg_secondary'],
            fg=GUI_THEME['text_primary']
        ).pack(pady=(8, 4))

        # Spinbox row
        input_grid = tk.Frame(miller_frame, bg=GUI_THEME['bg_secondary'])
        input_grid.pack(fill=tk.X, padx=10, pady=(0, 8))

        self.h_var = tk.IntVar(value=1)
        self.k_var = tk.IntVar(value=0)
        self.l_var = tk.IntVar(value=0)

        spinbox_style = dict(
            font=self.primary_font,
            relief=tk.FLAT,
            bd=1,
            width=6,
            from_=-5,
            to=5,
            justify=tk.CENTER,
            bg=GUI_THEME['bg_tertiary'],
            fg=MODERN_COLORS['gray_900'],
            buttonbackground=GUI_THEME['border_light'],
        )

        for label_text, var, attr in [('h', self.h_var, 'h_spin'), ('k', self.k_var, 'k_spin'), ('l', self.l_var, 'l_spin')]:
            col = tk.Frame(input_grid, bg=GUI_THEME['bg_secondary'])
            col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=4)
            tk.Label(col, text=label_text, font=self.primary_font,
                     bg=GUI_THEME['bg_secondary'], fg=GUI_THEME['text_secondary']).pack()
            spin = tk.Spinbox(col, textvariable=var, command=self.update_miller_indices, **spinbox_style)
            spin.pack(pady=2)
            setattr(self, attr, spin)

        # Common planes quick selection
        self.create_common_planes_section(miller_frame)

        # Plane info text box
        tk.Label(
            miller_frame,
            text="Plane Information:",
            font=(self.primary_font[0], FONT_SIZES['small'], 'bold'),
            bg=GUI_THEME['bg_secondary'],
            fg=GUI_THEME['text_secondary']
        ).pack(anchor=tk.W, padx=10)

        self.plane_info = tk.Text(
            miller_frame,
            height=5,
            width=35,
            font=(self.primary_font[0], FONT_SIZES['small']),
            bg=GUI_THEME['bg_tertiary'],
            fg=GUI_THEME['text_primary'],
            relief=tk.FLAT,
            bd=0,
            wrap=tk.WORD,
            padx=10,
            pady=6
        )
        self.plane_info.pack(fill=tk.X, padx=10, pady=(4, 12))
        
    def create_common_planes_section(self, parent):
        """Create modern common planes quick selection."""
        sep = tk.Frame(parent, bg=GUI_THEME['border_light'], height=1)
        sep.pack(fill=tk.X, padx=10, pady=4)

        tk.Label(
            parent,
            text="Quick Select:",
            font=(self.primary_font[0], FONT_SIZES['small'], 'bold'),
            bg=GUI_THEME['bg_secondary'],
            fg=GUI_THEME['text_secondary']
        ).pack(anchor=tk.W, padx=10, pady=(4, 2))

        grid_frame = tk.Frame(parent, bg=GUI_THEME['bg_secondary'])
        grid_frame.pack(fill=tk.X, padx=10, pady=(0, 8))

        planes = [
            ("(1 0 0)", [1, 0, 0]), ("(1 1 0)", [1, 1, 0]), ("(1 1 1)", [1, 1, 1]),
            ("(2 0 0)", [2, 0, 0]), ("(2 1 0)", [2, 1, 0]), ("(2 2 0)", [2, 2, 0]),
            ("(0 1 0)", [0, 1, 0]), ("(0 0 1)", [0, 0, 1]), ("(1 2 1)", [1, 2, 1]),
            ("(1 0 -1)", [1, 0, -1]), ("(-1 1 0)", [-1, 1, 0]), ("(3 2 1)", [3, 2, 1]),
        ]

        for i in range(0, len(planes), 3):
            row = tk.Frame(grid_frame, bg=GUI_THEME['bg_secondary'])
            row.pack(fill=tk.X, pady=2)
            for j in range(3):
                if i + j < len(planes):
                    text, indices = planes[i + j]
                    btn = tk.Button(
                        row,
                        text=text,
                        command=lambda idx=indices: self.set_miller_indices(idx),
                        font=(self.primary_font[0], FONT_SIZES['tiny']),
                        bg=GUI_THEME['button_primary'],
                        fg=GUI_THEME['text_inverse'],
                        relief=tk.FLAT,
                        bd=0,
                        padx=4,
                        pady=4,
                        cursor='hand2'
                    )
                    btn.pack(side=tk.LEFT, padx=2, expand=True, fill=tk.X)
                    self._add_hover_effect(btn, GUI_THEME['button_primary'])

        # Plane management buttons row
        sep2 = tk.Frame(parent, bg=GUI_THEME['border_light'], height=1)
        sep2.pack(fill=tk.X, padx=10, pady=4)

        mgmt_frame = tk.Frame(parent, bg=GUI_THEME['bg_secondary'])
        mgmt_frame.pack(fill=tk.X, padx=10, pady=(0, 8))

        self.clear_planes_btn = tk.Button(
            mgmt_frame,
            text="🗑️ Clear Planes",
            command=self.clear_all_planes,
            font=self.primary_font,
            bg=GUI_THEME['button_danger'],
            fg=GUI_THEME['text_inverse'],
            relief=tk.FLAT,
            bd=0,
            padx=10,
            pady=6,
            cursor='hand2',
            state=tk.DISABLED
        )
        self.clear_planes_btn.pack(side=tk.LEFT, padx=(0, 4), expand=True, fill=tk.X)

        self.show_planes_info_btn = tk.Button(
            mgmt_frame,
            text="📋 Planes Info",
            command=self.show_active_planes_info,
            font=self.primary_font,
            bg=GUI_THEME['button_primary'],
            fg=GUI_THEME['text_inverse'],
            relief=tk.FLAT,
            bd=0,
            padx=10,
            pady=6,
            cursor='hand2',
            state=tk.DISABLED
        )
        self.show_planes_info_btn.pack(side=tk.RIGHT, expand=True, fill=tk.X)
                    
    def create_visualization_controls(self):
        """Create modern visualization option controls."""
        viz_frame = tk.LabelFrame(
            self.left_panel,
            text="🎨 Display Options",
            font=self.heading_font,
            bg=GUI_THEME['bg_secondary'],
            fg=GUI_THEME['text_primary'],
            relief=tk.FLAT,
            bd=0,
            labelanchor='n'
        )
        viz_frame.pack(fill=tk.X, padx=15, pady=(8, 8))

        inner = tk.Frame(viz_frame, bg=GUI_THEME['bg_secondary'])
        inner.pack(fill=tk.X, padx=10, pady=(4, 8))

        self.show_cell_var = tk.BooleanVar(value=True)
        self.show_coord_var = tk.BooleanVar(value=True)
        self.show_planes_var = tk.BooleanVar(value=True)
        self.show_labels_var = tk.BooleanVar(value=True)
        self.show_multiple_planes_var = tk.BooleanVar(value=False)

        options = [
            ("Show Unit Cell", self.show_cell_var, self.toggle_unit_cell),
            ("Show Coordinates", self.show_coord_var, self.toggle_coordinates),
            ("Show Miller Planes", self.show_planes_var, self.toggle_planes),
            ("Show Atom Labels", self.show_labels_var, self.toggle_labels),
            ("Show Multiple Planes", self.show_multiple_planes_var, self.toggle_multiple_planes),
        ]

        for text, var, cmd in options:
            row = tk.Frame(inner, bg=GUI_THEME['bg_secondary'])
            row.pack(fill=tk.X, pady=3)

            cb = tk.Checkbutton(
                row,
                text=text,
                variable=var,
                command=cmd,
                font=self.primary_font,
                bg=GUI_THEME['bg_secondary'],
                fg=GUI_THEME['text_primary'],
                selectcolor=MODERN_COLORS['primary'],
                activebackground=GUI_THEME['bg_secondary'],
                cursor='hand2'
            )
            cb.pack(anchor=tk.W)

        # Action buttons
        self.create_action_buttons(viz_frame)
        
    def create_action_buttons(self, parent):
        """Create modern action buttons."""
        sep = tk.Frame(parent, bg=GUI_THEME['border_light'], height=1)
        sep.pack(fill=tk.X, padx=10, pady=4)

        action_frame = tk.Frame(parent, bg=GUI_THEME['bg_secondary'])
        action_frame.pack(fill=tk.X, padx=10, pady=(0, 12))

        reset_btn = tk.Button(
            action_frame,
            text="🔄 Reset View",
            command=self.reset_view,
            font=self.primary_font,
            bg=GUI_THEME['button_warning'],
            fg=GUI_THEME['text_inverse'],
            relief=tk.FLAT,
            bd=0,
            pady=8,
            cursor='hand2'
        )
        reset_btn.pack(fill=tk.X, pady=3)
        self._add_hover_effect(reset_btn, GUI_THEME['button_warning'])

        save_btn = tk.Button(
            action_frame,
            text="💾 Save Image",
            command=self.save_image,
            font=self.primary_font,
            bg=GUI_THEME['button_success'],
            fg=GUI_THEME['text_inverse'],
            relief=tk.FLAT,
            bd=0,
            pady=8,
            cursor='hand2'
        )
        save_btn.pack(fill=tk.X, pady=3)
        self._add_hover_effect(save_btn, GUI_THEME['button_success'])
        
    def change_structure(self, structure):
        """Change the current crystal structure."""
        self.current_structure = structure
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
        
    def reset_view(self):
        """Reset the 3D view to default."""
        self.ax.view_init(
            elev=DEFAULT_VIEWING_ANGLES['elev'], 
            azim=DEFAULT_VIEWING_ANGLES['azim']
        )
        self.canvas.draw()
        
    def save_image(self):
        """Save the current visualization as an image."""
        filename = f"crystal_{self.current_structure}_{'_'.join(map(str, self.current_miller))}.png"
        self.fig.savefig(filename, dpi=300, bbox_inches='tight', facecolor='white')
        messagebox.showinfo("Saved", f"Image saved as: {filename}")
        
    def run(self):
        """Start the GUI application."""
        self.update_structure_info()
        self.update_plane_info()
        self.root.mainloop()
        
    # Visualization Methods
    
    def draw_coordinate_system(self):
        """Draw the coordinate system axes."""
        if not self.show_coordinate_system:
            return
            
        limit = DEFAULT_VIEWING_LIMIT
        
        # Enhanced coordinate axes
        self.ax.plot([0, limit], [0, 0], [0, 0], 'r-', linewidth=3, alpha=0.7, label='X-axis')
        self.ax.plot([0, 0], [0, limit], [0, 0], 'g-', linewidth=3, alpha=0.7, label='Y-axis')
        self.ax.plot([0, 0], [0, 0], [0, limit], 'b-', linewidth=3, alpha=0.7, label='Z-axis')
        
        # Subtle grid on XY plane
        for i in range(0, int(limit) + 1):
            self.ax.plot([i, i], [0, limit], [0, 0], 'k-', alpha=0.1, linewidth=0.5)
            self.ax.plot([0, limit], [i, i], [0, 0], 'k-', alpha=0.1, linewidth=0.5)
    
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
        
        # Draw each unit cell
        for offset_x, offset_y, offset_z in unit_cells:
            # Define cube vertices with offset
            vertices = np.array([
                [offset_x, offset_y, offset_z], [offset_x + a, offset_y, offset_z], 
                [offset_x + a, offset_y + a, offset_z], [offset_x, offset_y + a, offset_z],  # Bottom face
                [offset_x, offset_y, offset_z + a], [offset_x + a, offset_y, offset_z + a], 
                [offset_x + a, offset_y + a, offset_z + a], [offset_x, offset_y + a, offset_z + a]   # Top face
            ])
            
            # Define cube edges
            edges = [
                [0, 1], [1, 2], [2, 3], [3, 0],  # Bottom face
                [4, 5], [5, 6], [6, 7], [7, 4],  # Top face
                [0, 4], [1, 5], [2, 6], [3, 7]   # Vertical edges
            ]
            
            # Style: Primary cell vs adjacent cells
            if offset_x == 0 and offset_y == 0 and offset_z == 0:
                # Primary cell - more prominent
                line_color = 'black'
                line_width = 2.5
                alpha_edge = 0.8
                alpha_face = 0.15
                face_color = 'lightblue'
            else:
                # Adjacent cells - more subtle
                line_color = 'gray'
                line_width = 1.8
                alpha_edge = 0.5
                alpha_face = 0.08
                face_color = 'lightcyan'
            
            # Draw edges
            for edge in edges:
                p1, p2 = vertices[edge[0]], vertices[edge[1]]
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
                                        edgecolor='navy', linewidth=0.8)
            self.ax.add_collection3d(collection)
    
    def draw_miller_plane(self):
        """Draw Miller indices planes - single or multiple based on mode."""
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
                                             color=color, alpha=0.6,
                                             linewidth=0, antialiased=True,
                                             shade=True)
                
                # Add clear edge lines to show plane boundaries within unit cell
                self.ax.plot_wireframe(X_masked, Y_masked, Z_masked,
                                     color=color, alpha=1.0, linewidth=2.5,
                                     rstride=5, cstride=5)
                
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
    
    def draw_crystal_structure(self):
        """Draw the crystal structure with enhanced visuals."""
        structure_data = self.crystal.get_structure(self.current_structure)
        points = structure_data['points']
        colors = structure_data['colors']
        sizes = structure_data['sizes']
        atom_types = structure_data['atom_types']
        
        # Draw atoms with enhanced styling and materials
        for i, (point, color, size, atom_type) in enumerate(zip(points, colors, sizes, atom_types)):
            # Main atom sphere with enhanced materials
            self.ax.scatter(point[0], point[1], point[2], 
                          c=color, s=size, alpha=0.95, 
                          edgecolors='black', linewidth=2,
                          depthshade=True)
            
            # Add subtle glow effect
            self.ax.scatter(point[0], point[1], point[2],
                          c=color, s=size*1.3, alpha=0.2,
                          edgecolors='none')
            
            # Add atom labels if enabled
            if self.show_labels:
                label_offset = 0.2
                coord_text = f'({point[0]:.1f},{point[1]:.1f},{point[2]:.1f})'
                self.ax.text(point[0]+label_offset, point[1]+label_offset, point[2]+label_offset,
                           f'{atom_type}\\n{coord_text}', fontsize=8, fontweight='bold',
                           bbox=dict(boxstyle='round,pad=0.2', facecolor='white', 
                                   alpha=0.9, edgecolor='gray', linewidth=1),
                           color='black', ha='left', va='bottom')
        
        # Create enhanced legend
        legend_elements = []
        unique_types = list(set(atom_types))
        
        for atom_type in unique_types:
            idx = atom_types.index(atom_type)
            legend_elements.append(plt.Line2D([0], [0], marker='o', color='w', 
                                            markerfacecolor=colors[idx], markersize=12, 
                                            markeredgecolor='black', markeredgewidth=2,
                                            label=f'{atom_type} atoms'))
        
        if legend_elements:
            self.ax.legend(handles=legend_elements, loc='upper right', fontsize=10,
                          frameon=True, fancybox=True, shadow=True)
    
    def update_visualization(self):
        """Update the complete visualization with dynamic axis limits for negative indices."""
        self.ax.clear()
        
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
        
        # Enhanced axis styling
        self.ax.set_xlabel('X-axis', fontsize=12, fontweight='bold', color='red')
        self.ax.set_ylabel('Y-axis', fontsize=12, fontweight='bold', color='green')
        self.ax.set_zlabel('Z-axis', fontsize=12, fontweight='bold', color='blue')
        
        # Set viewing angle and aspect
        self.ax.view_init(
            elev=DEFAULT_VIEWING_ANGLES['elev'], 
            azim=DEFAULT_VIEWING_ANGLES['azim']
        )
        self.ax.set_box_aspect([1,1,1])
        
        # Enhanced pane styling for cleaner look
        self.ax.xaxis.pane.fill = False
        self.ax.yaxis.pane.fill = False
        self.ax.zaxis.pane.fill = False
        
        self.ax.xaxis.pane.set_edgecolor('gray')
        self.ax.yaxis.pane.set_edgecolor('gray')
        self.ax.zaxis.pane.set_edgecolor('gray')
        self.ax.xaxis.pane.set_alpha(0.1)
        self.ax.yaxis.pane.set_alpha(0.1)
        self.ax.zaxis.pane.set_alpha(0.1)
        
        # Draw all components
        self.draw_coordinate_system()
        self.draw_unit_cell()
        self.draw_crystal_structure()
        self.draw_miller_plane()
        
        # Refresh canvas
        self.canvas.draw()
    
    def update_structure_info(self):
        """Update the structure information display."""
        structure_data = self.crystal.get_structure(self.current_structure)
        
        info_text = f"""Structure: {structure_data['name']}

{structure_data['description']}

Lattice Parameter: {self.crystal.get_lattice_parameter():.1f} Å

Total Atoms: {len(structure_data['points'])}

Coordination: {structure_data['coordination_number']}

Packing Efficiency: {structure_data['packing_efficiency']}%

Atom Types:
"""
        
        # Count atom types
        atom_types = structure_data['atom_types']
        type_counts = {}
        for atom_type in atom_types:
            type_counts[atom_type] = type_counts.get(atom_type, 0) + 1
        
        for atom_type, count in type_counts.items():
            info_text += f"• {atom_type}: {count}\n"
        
        self.structure_info.delete(1.0, tk.END)
        self.structure_info.insert(1.0, info_text)
    
    def update_plane_info(self):
        """Update the Miller plane information display."""
        h, k, l = self.current_miller
        plane_info_data = self.miller.get_plane_info(h, k, l)
        
        info_text = f"""Miller Indices: ({h} {k} {l})

Plane Family: {plane_info_data['family']}

Description: {plane_info_data['description']}

d-spacing: {plane_info_data['d_spacing']:.3f} Å

Intercepts:
"""
        
        intercepts = plane_info_data['intercepts']
        for axis, value in intercepts.items():
            axis_name = axis.split('_')[0].upper()
            if value == float('inf'):
                info_text += f"• {axis_name}-axis: ∞\n"
            else:
                info_text += f"• {axis_name}-axis: {value:.2f} Å\n"
        
        self.plane_info.delete(1.0, tk.END)
        self.plane_info.insert(1.0, info_text)