#!/usr/bin/env python3
"""
Crystal Structures Module
=========================
Handles generation and management of cubic crystal structures.
"""

import numpy as np
from config import CRYSTAL_INFO, ATOM_STYLES


class CrystalStructures:
    """Handle different cubic crystal structures."""
    
    def __init__(self, lattice_parameter=3.0):
        """Initialize crystal structures with lattice parameter."""
        self.a = lattice_parameter  # Lattice parameter
        self.structures = {
            'simple_cubic': self.simple_cubic,
            'bcc': self.body_centered_cubic,
            'fcc': self.face_centered_cubic
        }
    
    def simple_cubic(self):
        """Generate Simple Cubic (SC) lattice points."""
        points = []
        colors = []
        sizes = []
        atom_types = []
        
        # Corner atoms only
        for i in [0, 1]:
            for j in [0, 1]:
                for k in [0, 1]:
                    points.append([i * self.a, j * self.a, k * self.a])
                    colors.append(ATOM_STYLES['corner']['color'])
                    sizes.append(ATOM_STYLES['corner']['size'])
                    atom_types.append('Corner')
        
        info = CRYSTAL_INFO['simple_cubic']
        return {
            'points': np.array(points),
            'colors': colors,
            'sizes': sizes,
            'name': info['name'],
            'description': f"{info['description']}\nCoordination: {info['coordination']}\nPacking: {info['packing_efficiency']}%",
            'atom_types': atom_types,
            'coordination_number': info['coordination'],
            'packing_efficiency': info['packing_efficiency']
        }
    
    def body_centered_cubic(self):
        """Generate Body-Centered Cubic (BCC) lattice points."""
        points = []
        colors = []
        sizes = []
        atom_types = []
        
        # Corner atoms
        for i in [0, 1]:
            for j in [0, 1]:
                for k in [0, 1]:
                    points.append([i * self.a, j * self.a, k * self.a])
                    colors.append(ATOM_STYLES['corner']['color'])
                    sizes.append(ATOM_STYLES['corner']['size'])
                    atom_types.append('Corner')
        
        # Center atom
        points.append([self.a/2, self.a/2, self.a/2])
        colors.append(ATOM_STYLES['center']['color'])
        sizes.append(ATOM_STYLES['center']['size'])
        atom_types.append('Center')
        
        info = CRYSTAL_INFO['bcc']
        return {
            'points': np.array(points),
            'colors': colors,
            'sizes': sizes,
            'name': info['name'],
            'description': f"{info['description']}\nCoordination: {info['coordination']}\nPacking: {info['packing_efficiency']}%",
            'atom_types': atom_types,
            'coordination_number': info['coordination'],
            'packing_efficiency': info['packing_efficiency']
        }
    
    def face_centered_cubic(self):
        """Generate Face-Centered Cubic (FCC) lattice points."""
        points = []
        colors = []
        sizes = []
        atom_types = []
        
        # Corner atoms
        for i in [0, 1]:
            for j in [0, 1]:
                for k in [0, 1]:
                    points.append([i * self.a, j * self.a, k * self.a])
                    colors.append(ATOM_STYLES['corner']['color'])
                    sizes.append(ATOM_STYLES['corner']['size'])
                    atom_types.append('Corner')
        
        # Face-centered atoms
        face_positions = [
            [self.a/2, self.a/2, 0],      # Bottom face center
            [self.a/2, self.a/2, self.a],    # Top face center
            [self.a/2, 0, self.a/2],      # Front face center
            [self.a/2, self.a, self.a/2],    # Back face center
            [0, self.a/2, self.a/2],      # Left face center
            [self.a, self.a/2, self.a/2],    # Right face center
        ]
        
        for pos in face_positions:
            points.append(pos)
            colors.append(ATOM_STYLES['face']['color'])
            sizes.append(ATOM_STYLES['face']['size'])
            atom_types.append('Face')
        
        info = CRYSTAL_INFO['fcc']
        return {
            'points': np.array(points),
            'colors': colors,
            'sizes': sizes,
            'name': info['name'],
            'description': f"{info['description']}\nCoordination: {info['coordination']}\nPacking: {info['packing_efficiency']}%",
            'atom_types': atom_types,
            'coordination_number': info['coordination'],
            'packing_efficiency': info['packing_efficiency']
        }
    
    def get_structure(self, structure_type):
        """Get a specific crystal structure."""
        if structure_type in self.structures:
            return self.structures[structure_type]()
        else:
            available = ', '.join(self.structures.keys())
            raise ValueError(f"Unknown structure type: {structure_type}. Available: {available}")
    
    def get_available_structures(self):
        """Get list of available crystal structures."""
        return list(self.structures.keys())
    
    def set_lattice_parameter(self, lattice_parameter):
        """Update the lattice parameter."""
        self.a = lattice_parameter
    
    def get_lattice_parameter(self):
        """Get current lattice parameter."""
        return self.a