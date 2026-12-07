#!/usr/bin/env python3
"""
Miller Indices Module
====================
Handles Miller indices plane calculations and visualization.
"""

import numpy as np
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
    
    def describe_calculation(self, h, k, l):
        """Format the cubic plane equation, intercepts, and spacing calculation."""
        indices = (h, k, l)
        if not any(indices):
            return ''
        terms = []
        intercepts = []
        for axis, index in zip('xyz', indices):
            if not index:
                continue
            magnitude = str(abs(index)) if abs(index) != 1 else ''
            sign = '−' if index < 0 else '+' if terms else ''
            terms.append(f'{sign} {magnitude}{axis}'.strip())
            intercepts.append(f'{axis} = a/({index}) = {self.a / index:.2f} Å')
        equation = ' '.join(terms)
        squared = ' + '.join(f'({index})²' if index < 0 else f'{index}²'
                             for index in indices)
        spacing = self.calculate_d_spacing(h, k, l)
        return (f'{equation} = a = {self.a:.2f} Å\n'
                + '\n'.join(intercepts)
                + f'\nd = a/√({squared}) = {spacing:.3f} Å')

    def get_plane_family(self, h, k, l):
        """Return the symmetry-equivalent family for a cubic plane."""
        indices = sorted((abs(h), abs(k), abs(l)), reverse=True)
        return '{' + ' '.join(map(str, indices)) + '}'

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

    def cell_plane_polygon(self, h, k, l, origin):
        """Return ordered polygon vertices where plane hx+ky+lz=a cuts the cube."""
        a = self.a
        ox, oy, oz = origin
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
            s = cv[i]
            d = cv[j] - cv[i]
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
        u = np.cross(normal, ref)
        u /= np.linalg.norm(u)
        v = np.cross(normal, u)
        c = pts.mean(axis=0)
        angles = [np.arctan2(float(np.dot(p-c, v)), float(np.dot(p-c, u))) for p in pts]
        return pts[np.argsort(angles)]
