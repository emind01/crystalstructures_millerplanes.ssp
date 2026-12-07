#!/usr/bin/env python3
"""
Configuration and Constants
===========================
Central configuration file for the Crystal Structure Visualizer.
"""

# Visualization settings
DEFAULT_LATTICE_PARAMETER = 3.0
VIEWING_MARGIN = 1.4

# GUI settings - Modern responsive design
WINDOW_SIZE = "1180x760"
FIGURE_SIZE = (12, 9)
DPI = 120
MIN_WINDOW_SIZE = (780, 540)

# Desktop workspace palette used by ttkbootstrap.
WORKSPACE_DARK = {
    'primary': '#28685e',
    'secondary': '#344151',
    'success': '#50a383',
    'info': '#70afdc',
    'warning': '#e9bc73',
    'danger': '#ef8484',
    'light': '#dce7f3',
    'dark': '#101720',
    'bg': '#18212d',
    'fg': '#e7edf4',
    'selectbg': '#355f68',
    'selectfg': '#f7fffd',
    'border': '#354557',
    'inputfg': '#e7edf4',
    'inputbg': '#232f3e',
    'active': '#2c3b4d',
}

WORKSPACE_LIGHT = {
    'primary': '#176a62',
    'secondary': '#64748b',
    'success': '#287950',
    'info': '#306891',
    'warning': '#946018',
    'danger': '#ad4248',
    'light': '#e9eff3',
    'dark': '#243344',
    'bg': '#f7f9fb',
    'fg': '#243344',
    'selectbg': '#dbeeea',
    'selectfg': '#15524c',
    'border': '#cad6df',
    'inputfg': '#243344',
    'inputbg': '#ffffff',
    'active': '#e8eff4',
}

CAMERA_VIEWS = {
    'Isometric': (35.2643897, 45),
    'XY': (90, -90),
    'XZ': (0, -90),
    'YZ': (0, 0),
}

# Dark theme color palette — VS Code / Adobe CC inspired
MODERN_COLORS = {
    # Primary brand colors — brighter for dark bg
    'primary': '#7c6af7',       # Vivid purple
    'primary_dark': '#6b5ae5',  # Pressed/hover state
    'primary_light': '#a89cf8', # Lighter accent

    # Accent colors (vibrant — used in 3D scene)
    'accent_1': '#f093fb',     # Pink
    'accent_2': '#f5576c',     # Red-pink
    'accent_3': '#4facfe',     # Blue
    'accent_4': '#00d4e8',     # Cyan

    # Neutral grays — used for 3D atom edges (keep mid-range)
    'dark': '#13131f',         # Deepest bg
    'gray_900': '#2d3748',     # Atom edge outlines in 3D
    'gray_700': '#4a5568',     # Atom edge outlines in 3D
    'gray_500': '#718096',     # Mid neutral
    'gray_300': '#30304a',     # UI border / divider
    'gray_100': '#252540',     # Input field bg
    'white': '#ffffff',

    # Semantic — bright enough to pop on dark bg
    'success': '#4ade80',      # Bright green
    'warning': '#fb923c',      # Bright orange
    'error':   '#f87171',      # Bright coral
    'info':    '#60a5fa',      # Bright blue

    # Surface hierarchy — dark
    'surface_1': '#13131f',    # App background
    'surface_2': '#1a1a2a',    # Sidebar / panel
    'surface_3': '#20203a',    # Cards / input fields
}

# Typography system
FONT_FAMILY = {
    'primary': 'SF Pro Display',     # macOS system font
    'secondary': 'Segoe UI',         # Windows system font
    'fallback': 'system-ui',         # System fallback
    'monospace': 'SF Mono',          # Monospace for data
    'math': 'Cambria Math'           # Mathematical notation
}

FONT_SIZES = {
    'title': 22,
    'heading': 16,
    'subheading': 14,
    'body': 12,
    'small': 10,
    'tiny': 9
}

FONT_WEIGHTS = {
    'light': 'normal',
    'normal': 'normal',
    'medium': 'bold',
    'semibold': 'bold',
    'bold': 'bold'
}

# Modern atom styling with contemporary colors
ATOM_COLORS = {
    'corner': MODERN_COLORS['error'],       # Crimson red
    'center': MODERN_COLORS['accent_4'],    # Electric blue
    'face': MODERN_COLORS['primary'],       # Purple-blue
    'edge': MODERN_COLORS['success']        # Fresh green
}

# Enhanced atom visualization
ATOM_STYLES = {
    'corner': {'color': MODERN_COLORS['error'], 'size': 180, 'alpha': 0.9, 'edge_color': MODERN_COLORS['gray_700']},
    'center': {'color': MODERN_COLORS['accent_4'], 'size': 220, 'alpha': 0.95, 'edge_color': MODERN_COLORS['gray_700']},
    'face': {'color': MODERN_COLORS['primary'], 'size': 200, 'alpha': 0.9, 'edge_color': MODERN_COLORS['gray_700']},
    'edge': {'color': MODERN_COLORS['success'], 'size': 190, 'alpha': 0.9, 'edge_color': MODERN_COLORS['gray_700']}
}

# Miller plane color palette — perceptually distinct, works on dark AND light backgrounds
PLANE_COLORS = {
    'primary':    '#f5a623',   # warm amber  — plane 0 / single-plane default
    'secondary':  '#50e3c2',   # teal-cyan   — plane 1
    'tertiary':   '#bd10e0',   # vivid violet — plane 2
    'quaternary': '#7ed321',   # lime-green  — plane 3
    'quinary':    '#d0021b',   # crimson red  — plane 4
    'senary':     '#4a90e2',   # steel blue   — plane 5
}

PLANE_STYLES = {
    'alpha': 0.4,              # More subtle transparency
    'edge_alpha': 0.8,         # Crisp edges
    'normal_alpha': 0.9,       # Visible normal vectors
    'wireframe_width': 1.5,    # Thinner, cleaner lines
    'normal_width': 2.5,       # Prominent normal vectors
    'grid_density': 45,        # Higher quality meshes
    'glow_effect': True        # Add subtle glow effect
}

# Dark GUI theme
GUI_THEME = {
    # Background hierarchy
    'bg_primary':   MODERN_COLORS['surface_1'],    # App bg
    'bg_secondary': MODERN_COLORS['surface_2'],    # Sidebar bg
    'bg_tertiary':  MODERN_COLORS['surface_3'],    # Input / card bg

    # Text colors — light on dark
    'text_primary':   '#e0e0f0',   # Main text
    'text_secondary': '#9090b8',   # Dimmed text
    'text_muted':     '#5a5a7a',   # Labels
    'text_inverse':   '#ffffff',

    # Buttons
    'button_primary':        MODERN_COLORS['primary'],
    'button_primary_hover':  MODERN_COLORS['primary_dark'],
    'button_secondary':      MODERN_COLORS['gray_300'],
    'button_secondary_hover':MODERN_COLORS['gray_500'],
    'button_success': MODERN_COLORS['success'],
    'button_warning': MODERN_COLORS['warning'],
    'button_danger':  MODERN_COLORS['error'],

    # Borders
    'border_light':  '#2e2e48',
    'border_medium': '#444466',
    'border_accent': MODERN_COLORS['primary_light'],
}

# Backward compatibility alias for existing code
GUI_COLORS = {
    'bg_main': GUI_THEME['bg_primary'],
    'bg_panel': GUI_THEME['bg_secondary'],
    'bg_title': GUI_THEME['button_primary'],
    'fg_title': GUI_THEME['text_inverse'],
    'fg_text': GUI_THEME['text_primary'],
    'button_sc': GUI_THEME['button_danger'],
    'button_bcc': GUI_THEME['button_primary'], 
    'button_fcc': GUI_THEME['button_success'],
    'button_common': MODERN_COLORS['primary_dark'],
    'button_reset': GUI_THEME['button_warning'],
    'button_save': GUI_THEME['button_success'],
    'accent': GUI_THEME['button_warning'],
    'border': GUI_THEME['border_light'],
    'hover': GUI_THEME['bg_tertiary']
}

# Comprehensive Miller planes with organized categories
MILLER_PLANE_CATEGORIES = {
    'Basic Cube Faces': [
        ("(1 0 0)", [1, 0, 0]), ("(0 1 0)", [0, 1, 0]), ("(0 0 1)", [0, 0, 1])
    ],
    'Higher Order Faces': [
        ("(2 0 0)", [2, 0, 0]), ("(0 2 0)", [0, 2, 0]), ("(0 0 2)", [0, 0, 2])
    ],
    'Edge Planes': [
        ("(1 1 0)", [1, 1, 0]), ("(1 0 1)", [1, 0, 1]), ("(0 1 1)", [0, 1, 1])
    ],
    'Diagonal Planes': [
        ("(1 1 1)", [1, 1, 1]), ("(2 1 1)", [2, 1, 1]), ("(1 2 1)", [1, 2, 1])
    ],
    'Complex Orientations': [
        ("(2 1 0)", [2, 1, 0]), ("(3 2 1)", [3, 2, 1]), ("(2 2 1)", [2, 2, 1])
    ]
}

# 3-D scene presets (dark / light)
SCENE_DARK = {
    'fig_bg':      '#101720',
    'ax_bg':       '#101720',
    'pane_bg':     '#182433',
    'pane_edge':   '#405064',
    'pane_alpha':  0.55,
    'tick_color':  '#aab9ca',
    'grid_color':  '#2e2e52',
    'axis_x':      '#ff6b6b',
    'axis_y':      '#6bffaa',
    'axis_z':      '#6bb5ff',
    'label_x':     '#ff7070',
    'label_y':     '#70ff9e',
    'label_z':     '#70b8ff',
}
SCENE_LIGHT = {
    'fig_bg':      '#fbfcfd',
    'ax_bg':       '#fbfcfd',
    'pane_bg':     '#edf2f6',
    'pane_edge':   '#c6d2dd',
    'pane_alpha':  0.70,
    'tick_color':  '#444466',
    'grid_color':  '#c0c4d8',
    'axis_x':      '#cc2222',
    'axis_y':      '#1a8a3a',
    'axis_z':      '#1a44cc',
    'label_x':     '#cc2222',
    'label_y':     '#1a8a3a',
    'label_z':     '#1a44cc',
}

# 3D Visualization settings
VISUALIZATION_STYLES = {
    'background_gradient': True,
    'ambient_lighting': 0.3,
    'directional_lighting': 0.7,
    'anti_aliasing': True,
    'smooth_surfaces': True,
    'enhanced_edges': True,
    'coordinate_grid': True,
    'professional_axes': True
}

# Crystal structure information
CRYSTAL_INFO = {
    'simple_cubic': {
        'name': 'Simple Cubic (SC)',
        'coordination': 6,
        'packing_efficiency': 52,
        'description': '8 corner atoms'
    },
    'bcc': {
        'name': 'Body-Centered Cubic (BCC)',
        'coordination': 8,
        'packing_efficiency': 68,
        'description': '8 corner + 1 center'
    },
    'fcc': {
        'name': 'Face-Centered Cubic (FCC)',
        'coordination': 12,
        'packing_efficiency': 74,
        'description': '8 corner + 6 face'
    }
}

# Backward compatibility aliases
PLANE_MATERIALS = PLANE_STYLES

COMMON_MILLER_PLANES = [
    ("(1 0 0)", [1, 0, 0]), ("(1 1 0)", [1, 1, 0]), ("(1 1 1)", [1, 1, 1]),
    ("(2 0 0)", [2, 0, 0]), ("(2 1 0)", [2, 1, 0]), ("(2 2 0)", [2, 2, 0]),
    ("(0 1 0)", [0, 1, 0]), ("(0 0 1)", [0, 0, 1]), ("(1 2 1)", [1, 2, 1])
]