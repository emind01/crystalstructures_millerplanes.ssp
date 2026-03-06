#!/usr/bin/env python3
"""
Configuration and Constants
===========================
Central configuration file for the Crystal Structure Visualizer.
"""

# Visualization settings
DEFAULT_LATTICE_PARAMETER = 3.0
DEFAULT_VIEWING_LIMIT = 6.5
DEFAULT_VIEWING_ANGLES = {'elev': 20, 'azim': 45}

# GUI settings - Modern responsive design
WINDOW_SIZE = "1500x1000"
FIGURE_SIZE = (12, 9)
DPI = 120
MIN_WINDOW_SIZE = (1200, 800)

# Modern color palette inspired by contemporary scientific applications
MODERN_COLORS = {
    # Primary brand colors
    'primary': '#667eea',      # Modern purple-blue
    'primary_dark': '#5a67d8', # Darker variant
    'primary_light': '#a3bffa', # Lighter variant
    
    # Accent colors
    'accent_1': '#f093fb',     # Pink gradient start
    'accent_2': '#f5576c',     # Pink gradient end
    'accent_3': '#4facfe',     # Blue gradient start
    'accent_4': '#00f2fe',     # Blue gradient end
    
    # Neutral colors
    'dark': '#1a202c',         # Deep dark
    'gray_900': '#2d3748',     # Very dark gray
    'gray_700': '#4a5568',     # Dark gray
    'gray_500': '#718096',     # Medium gray
    'gray_300': '#cbd5e0',     # Light gray
    'gray_100': '#f7fafc',     # Very light gray
    'white': '#ffffff',        # Pure white
    
    # Semantic colors
    'success': '#48bb78',      # Modern green
    'warning': '#ed8936',      # Modern orange
    'error': '#f56565',        # Modern red
    'info': '#4299e1',         # Modern blue
    
    # Surface colors
    'surface_1': '#ffffff',    # Primary surface
    'surface_2': '#f8f9fa',    # Secondary surface
    'surface_3': '#edf2f7',    # Tertiary surface
    'glass': 'rgba(255, 255, 255, 0.25)',  # Glass morphism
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

# Contemporary Miller plane visualization
PLANE_COLORS = {
    'primary': MODERN_COLORS['accent_1'],     # Pink gradient
    'secondary': MODERN_COLORS['primary'],    # Purple-blue
    'tertiary': MODERN_COLORS['accent_3'],    # Blue gradient
    'quaternary': MODERN_COLORS['success'],   # Green
    'quinary': MODERN_COLORS['warning'],      # Orange
    'senary': MODERN_COLORS['accent_2']       # Deep pink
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

# Modern GUI theme with glass morphism and contemporary design
GUI_THEME = {
    # Background hierarchy
    'bg_primary': MODERN_COLORS['surface_1'],      # Main background
    'bg_secondary': MODERN_COLORS['surface_2'],    # Panel backgrounds
    'bg_tertiary': MODERN_COLORS['surface_3'],     # Subtle elements
    'bg_accent': f"linear-gradient(135deg, {MODERN_COLORS['primary']}, {MODERN_COLORS['primary_dark']})",
    
    # Text colors
    'text_primary': MODERN_COLORS['gray_900'],     # Main text
    'text_secondary': MODERN_COLORS['gray_700'],   # Secondary text
    'text_muted': MODERN_COLORS['gray_500'],       # Muted text
    'text_inverse': MODERN_COLORS['white'],        # Light text on dark
    
    # Interactive elements
    'button_primary': MODERN_COLORS['primary'],
    'button_primary_hover': MODERN_COLORS['primary_dark'],
    'button_secondary': MODERN_COLORS['gray_300'],
    'button_secondary_hover': MODERN_COLORS['gray_500'],
    'button_success': MODERN_COLORS['success'],
    'button_warning': MODERN_COLORS['warning'],
    'button_danger': MODERN_COLORS['error'],
    
    # Borders and dividers
    'border_light': MODERN_COLORS['gray_300'],
    'border_medium': MODERN_COLORS['gray_500'],
    'border_accent': MODERN_COLORS['primary_light'],
    
    # Shadows and elevation
    'shadow_sm': 'rgba(0, 0, 0, 0.05)',
    'shadow_md': 'rgba(0, 0, 0, 0.15)',
    'shadow_lg': 'rgba(0, 0, 0, 0.25)',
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