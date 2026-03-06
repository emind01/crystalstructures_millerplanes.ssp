#!/usr/bin/env python3
"""
Miller Indices Module
====================
Handles Miller indices plane calculations and visualization.
"""

import numpy as np
import math
from config import PLANE_COLORS


class MillerIndices:
    """Handle Miller indices plane calculations and visualization."""
    
    def __init__(self, lattice_parameter=3.0):
        """Initialize Miller indices handler."""
        self.a = lattice_parameter
        self.active_planes = []
        self.plane_colors = PLANE_COLORS
        
    def calculate_plane_points(self, h, k, l, limit=6, density=None):
        """
        Calculate corrected points for a Miller indices plane (h k l) using dynamic axis selection.
        Updated to handle negative indices with coordinate space expansion and dynamic density.
        
        Args:
            h, k, l: Miller indices (can be negative)
            limit: Maximum coordinate value for visualization area
            density: Grid density for smoother surface rendering (auto-calculated if None)
            
        Returns:
            Dictionary with X, Y, Z arrays, valid mask, and plane properties
        """
        # Check validity with tolerance (improved)
        tolerance = 1e-6
        if abs(h) < tolerance and abs(k) < tolerance and abs(l) < tolerance:
            return None
        
        # UPDATED: Dynamic mesh density scaling based on Miller indices
        if density is None:
            density = 20 + (5 * max(abs(h), abs(k), abs(l)))
        
        # UPDATED: Coordinate space expansion for negative indices ("NEIGHBOR" algorithm)
        # Check for negative indices and expand coordinate ranges accordingly
        x_min = -self.a if h < 0 else 0
        x_max = self.a
        y_min = -self.a if k < 0 else 0
        y_max = self.a
        z_min = -self.a if l < 0 else 0
        z_max = self.a
        
        # Create coordinate ranges (expanded for negative indices)
        x_range = np.linspace(x_min, x_max, density)
        y_range = np.linspace(y_min, y_max, density)
        z_range = np.linspace(z_min, z_max, density)
        
        # UPDATED: Floating point buffering for robust boundary checking
        epsilon = 0.001 * self.a
        
        # CORRECTED: Dynamic axis selection based on which indices are zero
        
        # Case A: Simple Axial Planes (two indices are 0)
        if abs(h) > tolerance and abs(k) < tolerance and abs(l) < tolerance:
            # (h 0 0) - plane parallel to YZ at x = a/h
            x_pos = self.a / h
            if x_min <= x_pos <= x_max:
                Y, Z = np.meshgrid(y_range, z_range)
                X = np.full_like(Y, x_pos)
                valid = (Y >= y_min - epsilon) & (Y <= y_max + epsilon) & (Z >= z_min - epsilon) & (Z <= z_max + epsilon)
            else:
                return None
                
        elif abs(k) > tolerance and abs(h) < tolerance and abs(l) < tolerance:
            # (0 k 0) - plane parallel to XZ at y = a/k  
            y_pos = self.a / k
            if y_min <= y_pos <= y_max:
                X, Z = np.meshgrid(x_range, z_range)
                Y = np.full_like(X, y_pos)
                valid = (X >= x_min - epsilon) & (X <= x_max + epsilon) & (Z >= z_min - epsilon) & (Z <= z_max + epsilon)
            else:
                return None
                
        elif abs(l) > tolerance and abs(h) < tolerance and abs(k) < tolerance:
            # (0 0 l) - plane parallel to XY at z = a/l
            z_pos = self.a / l
            if z_min <= z_pos <= z_max:
                X, Y = np.meshgrid(x_range, y_range)
                Z = np.full_like(X, z_pos)
                valid = (X >= x_min - epsilon) & (X <= x_max + epsilon) & (Y >= y_min - epsilon) & (Y <= y_max + epsilon)
            else:
                return None
        
        # Case B: Vertical Planes (one index is 0) - CORRECTED: Proper axis selection
        elif abs(l) < tolerance and abs(h) > tolerance and abs(k) > tolerance:
            # (h k 0) - solve for Y: y = (a - h*x) / k
            X, Z = np.meshgrid(x_range, z_range)
            Y = (self.a - h*X) / k
            valid = (X >= x_min - epsilon) & (X <= x_max + epsilon) & \
                   (Y >= y_min - epsilon) & (Y <= y_max + epsilon) & \
                   (Z >= z_min - epsilon) & (Z <= z_max + epsilon)
            
        elif abs(k) < tolerance and abs(h) > tolerance and abs(l) > tolerance:
            # (h 0 l) - solve for X: x = (a - l*z) / h
            Y, Z = np.meshgrid(y_range, z_range)
            X = (self.a - l*Z) / h
            valid = (X >= x_min - epsilon) & (X <= x_max + epsilon) & \
                   (Y >= y_min - epsilon) & (Y <= y_max + epsilon) & \
                   (Z >= z_min - epsilon) & (Z <= z_max + epsilon)
            
        elif abs(h) < tolerance and abs(k) > tolerance and abs(l) > tolerance:
            # (0 k l) - solve for Y: y = (a - l*z) / k
            X, Z = np.meshgrid(x_range, z_range)
            Y = (self.a - l*Z) / k
            valid = (X >= x_min - epsilon) & (X <= x_max + epsilon) & \
                   (Y >= y_min - epsilon) & (Y <= y_max + epsilon) & \
                   (Z >= z_min - epsilon) & (Z <= z_max + epsilon)
        
        # Case C: General Planes (all three indices non-zero)
        else:
            # (h k l) - solve for Z: z = (a - h*x - k*y) / l
            X, Y = np.meshgrid(x_range, y_range)
            Z = (self.a - h*X - k*Y) / l
            valid = (X >= x_min - epsilon) & (X <= x_max + epsilon) & \
                   (Y >= y_min - epsilon) & (Y <= y_max + epsilon) & \
                   (Z >= z_min - epsilon) & (Z <= z_max + epsilon)
        
        # Calculate corrected plane properties with coordinate range information
        plane_properties = {
            'X': X, 'Y': Y, 'Z': Z, 'valid': valid,
            'normal': self.get_plane_normal(h, k, l),
            'd_spacing': self.calculate_d_spacing(h, k, l),
            'intercepts': self.get_plane_intercepts(h, k, l),
            'equation': f'{h}x + {k}y + {l}z = {self.a}',
            'coordinate_ranges': {
                'x_min': x_min, 'x_max': x_max,
                'y_min': y_min, 'y_max': y_max,
                'z_min': z_min, 'z_max': z_max
            },
            'mesh_density': density
        }
        
        return plane_properties
    
    def get_plane_intercepts(self, h, k, l):
        """
        Calculate intercepts of the plane with coordinate axes.
        Updated to handle negative intercepts properly.
        
        Returns:
            Dictionary with x_intercept, y_intercept, z_intercept
        """
        intercepts = {}
        # UPDATED: Allow negative intercepts - equation h*x + k*y + l*z = a
        intercepts['x_intercept'] = self.a / h if abs(h) > 1e-6 else float('inf')
        intercepts['y_intercept'] = self.a / k if abs(k) > 1e-6 else float('inf')
        intercepts['z_intercept'] = self.a / l if abs(l) > 1e-6 else float('inf')
        
        return intercepts
    
    def calculate_d_spacing(self, h, k, l):
        """
        Calculate d-spacing for cubic crystal system.
        
        Formula: d = a / sqrt(h² + k² + l²)
        """
        if h == 0 and k == 0 and l == 0:
            return float('inf')
        
        return self.a / np.sqrt(h*h + k*k + l*l)
    
    def get_plane_family(self, h, k, l):
        """
        Determine the plane family notation with GCD normalization.
        
        Returns:
            String representation of plane family
        """
        # UPDATED: Index normalization for plane family display
        # Calculate GCD to normalize indices for family notation
        gcd_value = self._calculate_gcd(abs(h), abs(k), abs(l))
        if gcd_value > 1:
            norm_h = h // gcd_value
            norm_k = k // gcd_value  
            norm_l = l // gcd_value
        else:
            norm_h, norm_k, norm_l = h, k, l
        
        # Convert to absolute values for family notation
        abs_h, abs_k, abs_l = abs(norm_h), abs(norm_k), abs(norm_l)
        
        if abs_h == abs_k == abs_l and norm_h != 0:
            # Cubic family like {111}
            return f"{{{abs_h} {abs_k} {abs_l}}}"
        elif (abs_h == abs_k and abs_l == 0) or (abs_h == abs_l and abs_k == 0) or (abs_k == abs_l and abs_h == 0):
            # Families like {110}
            return f"{{{max(abs_h, abs_k, abs_l)}{min(abs_h, abs_k, abs_l) if min(abs_h, abs_k, abs_l) > 0 else max(abs_h, abs_k, abs_l) if min(abs_h, abs_k, abs_l) == 0 else 0}0}}"
        elif (abs_h > 0 and abs_k == 0 and abs_l == 0) or (abs_k > 0 and abs_h == 0 and abs_l == 0) or (abs_l > 0 and abs_h == 0 and abs_k == 0):
            # Families like {100}
            return f"{{100}}"
        else:
            # General case - show normalized indices
            return f"({norm_h} {norm_k} {norm_l})"
    
    def get_plane_description(self, h, k, l):
        """
        Get descriptive information about the plane.
        
        Returns:
            String describing the plane characteristics
        """
        if h == 0 and k == 0 and l == 0:
            return "Invalid plane"
        
        # Special cases
        if abs(h) == abs(k) == abs(l) and h != 0:
            return "Octahedral planes"
        elif (h != 0 and k == 0 and l == 0) or (k != 0 and h == 0 and l == 0) or (l != 0 and h == 0 and k == 0):
            return "Cube face planes"
        elif (abs(h) == abs(k) and l == 0) or (abs(h) == abs(l) and k == 0) or (abs(k) == abs(l) and h == 0):
            return "Edge planes"
        else:
            return "General orientation"
    
    def get_plane_info(self, h, k, l):
        """
        Get comprehensive information about a Miller indices plane.
        
        Returns:
            Dictionary with plane information
        """
        if h == 0 and k == 0 and l == 0:
            return {
                'family': 'Invalid',
                'description': 'Invalid plane (0 0 0)',
                'd_spacing': float('inf'),
                'notation': '(0 0 0)',
                'intercepts': {'x_intercept': 0, 'y_intercept': 0, 'z_intercept': 0}
            }
        
        return {
            'family': self.get_plane_family(h, k, l),
            'description': self.get_plane_description(h, k, l),
            'd_spacing': self.calculate_d_spacing(h, k, l),
            'notation': f"({h} {k} {l})",
            'intercepts': self.get_plane_intercepts(h, k, l)
        }
    
    def get_plane_normal(self, h, k, l):
        """
        Get the normal vector to the plane.
        
        Returns:
            Normalized normal vector [nx, ny, nz]
        """
        if h == 0 and k == 0 and l == 0:
            return [0, 0, 0]
        
        normal_magnitude = np.sqrt(h*h + k*k + l*l)
        return [h/normal_magnitude, k/normal_magnitude, l/normal_magnitude]
    
    def set_lattice_parameter(self, lattice_parameter):
        """Update the lattice parameter."""
        self.a = lattice_parameter
        
    def get_lattice_parameter(self):
        """Get current lattice parameter."""
        return self.a
    
    def _calculate_gcd(self, a, b, c):
        """
        Calculate the Greatest Common Divisor of three integers.
        Used for index normalization in plane family notation.
        """
        def gcd_two(x, y):
            while y:
                x, y = y, x % y
            return x
        
        if a == 0 and b == 0 and c == 0:
            return 1
        return gcd_two(gcd_two(a, b), c)