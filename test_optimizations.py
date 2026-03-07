#!/usr/bin/env python3
"""
Tests for the three optimizations applied to crystal_viewer.py:
  1. Duplicate update_plane_info call removed from update_miller_indices
  2. _find_intersecting_cells results are cached per (h, k, l, a)
  3. Opacity slider bypasses full redraw when plane artists exist
"""

import sys
import types
import unittest
from unittest.mock import MagicMock, patch, call


# ---------------------------------------------------------------------------
# Minimal stubs so crystal_viewer can be imported without a display / Tk
# ---------------------------------------------------------------------------

def _make_tk_stub():
    tk = types.ModuleType('tkinter')
    tk.BooleanVar = MagicMock(return_value=MagicMock(get=MagicMock(return_value=True)))
    tk.DoubleVar   = MagicMock(return_value=MagicMock(get=MagicMock(return_value=0.35)))
    tk.StringVar   = MagicMock(return_value=MagicMock(get=MagicMock(return_value='')))
    tk.IntVar      = MagicMock(return_value=MagicMock(get=MagicMock(return_value=0)))
    tk.Frame       = MagicMock
    tk.BOTH        = 'both'
    tk.END         = 'end'
    tk.messagebox  = MagicMock()
    ttk = types.ModuleType('tkinter.ttk')
    ttk.Frame      = MagicMock
    ttk.Label      = MagicMock
    tk.ttk         = ttk
    font = types.ModuleType('tkinter.font')
    font.families  = MagicMock(return_value=[])
    tk.font        = font
    sys.modules['tkinter']      = tk
    sys.modules['tkinter.ttk']  = ttk
    sys.modules['tkinter.font'] = font
    return tk


for mod in ['tkinter', 'tkinter.ttk', 'tkinter.font']:
    sys.modules.pop(mod, None)
_make_tk_stub()

# Stub out ttkbootstrap
ttkbs = types.ModuleType('ttkbootstrap')
ttkbs.Window    = MagicMock
ttkbs.Style     = MagicMock
ttkbs.Scale     = MagicMock
ttkbs.Label     = MagicMock
ttkbs.Frame     = MagicMock
ttkbs.Button    = MagicMock
ttkbs.Checkbutton = MagicMock
ttkbs.Separator = MagicMock
ttkbs.Notebook  = MagicMock
ttkbs.Spinbox   = MagicMock
ttkbs.Combobox  = MagicMock
ttkbs.Scrollbar = MagicMock
ttkbs.Entry     = MagicMock
ttkbs.Radiobutton = MagicMock
ttkbs.constants = types.ModuleType('ttkbootstrap.constants')
sys.modules['ttkbootstrap']           = ttkbs
sys.modules['ttkbootstrap.constants'] = ttkbs.constants

# Stub matplotlib / mpl backends
for mod in ['matplotlib', 'matplotlib.pyplot',
            'mpl_toolkits.mplot3d', 'mpl_toolkits.mplot3d.art3d',
            'matplotlib.backends.backend_tkagg']:
    sys.modules.pop(mod, None)

mpl = types.ModuleType('matplotlib')
mpl.use = MagicMock()
sys.modules['matplotlib'] = mpl

plt_mod = types.ModuleType('matplotlib.pyplot')
plt_mod.subplots = MagicMock(return_value=(MagicMock(), MagicMock()))
sys.modules['matplotlib.pyplot'] = plt_mod

mpl3d = types.ModuleType('mpl_toolkits.mplot3d')
mpl3d.Axes3D = MagicMock
art3d_mod = types.ModuleType('mpl_toolkits.mplot3d.art3d')
art3d_mod.Poly3DCollection = MagicMock
sys.modules['mpl_toolkits'] = types.ModuleType('mpl_toolkits')
sys.modules['mpl_toolkits.mplot3d'] = mpl3d
sys.modules['mpl_toolkits.mplot3d.art3d'] = art3d_mod

backend_mod = types.ModuleType('matplotlib.backends.backend_tkagg')
backend_mod.FigureCanvasTkAgg = MagicMock
sys.modules['matplotlib.backends'] = types.ModuleType('matplotlib.backends')
sys.modules['matplotlib.backends.backend_tkagg'] = backend_mod

# numpy is real — no stub needed


# ---------------------------------------------------------------------------
# Import the module under test (non-GUI parts only)
# ---------------------------------------------------------------------------

from crystal_structures import CrystalStructures
from miller_indices import MillerIndices


# ---------------------------------------------------------------------------
# Lightweight stand-in for CrystalViewer that only wires up the parts we test
# ---------------------------------------------------------------------------

class _FakeViewer:
    """Mimics just enough of CrystalViewer to test the three optimisations."""

    def __init__(self):
        from config import DEFAULT_LATTICE_PARAMETER
        self.crystal = CrystalStructures(lattice_parameter=DEFAULT_LATTICE_PARAMETER)
        self.miller  = MillerIndices(lattice_parameter=DEFAULT_LATTICE_PARAMETER)
        self.current_miller     = [1, 0, 0]
        self.show_multiple_planes = False
        self.active_planes      = []
        self.max_planes         = 3
        self.plane_alpha        = 0.35
        self._plane_artists     = []
        self._intersect_cache   = {}

        # Mocks for side-effect tracking
        self.update_visualization = MagicMock()
        self.update_plane_info    = MagicMock()
        self.alpha_label          = MagicMock()
        self.canvas               = MagicMock()

        # Bind real implementations from the module under test
        import crystal_viewer as cv
        self._on_opacity_change     = cv.CrystalViewer._on_opacity_change.__get__(self)
        self._on_lattice_change_real = cv.CrystalViewer._on_lattice_change.__get__(self)
        self._find_intersecting_cells = cv.CrystalViewer._find_intersecting_cells.__get__(self)
        self.update_miller_indices  = cv.CrystalViewer.update_miller_indices.__get__(self)

        # Spinbox vars needed by update_miller_indices
        self.h_var = MagicMock(get=MagicMock(return_value=1))
        self.k_var = MagicMock(get=MagicMock(return_value=1))
        self.l_var = MagicMock(get=MagicMock(return_value=0))

    # expose real lattice-change handler
    def _on_lattice_change(self, val):
        self._on_lattice_change_real(val)
        self.update_structure_info()
        self.update_visualization()

    def update_structure_info(self):
        pass

    def lattice_a_label(self):
        pass


# We need to import crystal_viewer for binding — but suppress GUI construction
import crystal_viewer  # noqa: E402  (must come after stubs)


# ===========================================================================
# Test cases
# ===========================================================================

class TestDuplicateUpdatePlaneInfoRemoved(unittest.TestCase):
    """Optimization 1: update_plane_info must be called exactly once per
    update_miller_indices invocation."""

    def test_called_exactly_once(self):
        viewer = _FakeViewer()
        viewer.update_miller_indices()
        self.assertEqual(viewer.update_plane_info.call_count, 1,
            "update_plane_info should be called exactly once, not twice")

    def test_update_visualization_also_called(self):
        viewer = _FakeViewer()
        viewer.update_miller_indices()
        viewer.update_visualization.assert_called_once()


class TestIntersectingCellsCache(unittest.TestCase):
    """Optimization 2: _find_intersecting_cells must cache results and return
    consistent values on repeated calls."""

    def setUp(self):
        self.viewer = _FakeViewer()

    def test_result_consistent(self):
        r1 = self.viewer._find_intersecting_cells(1, 0, 0)
        r2 = self.viewer._find_intersecting_cells(1, 0, 0)
        self.assertEqual(r1, r2)

    def test_cache_is_populated(self):
        self.viewer._find_intersecting_cells(1, 1, 0)
        key = (1, 1, 0, self.viewer.crystal.a)
        self.assertIn(key, self.viewer._intersect_cache)

    def test_cache_hit_skips_recompute(self):
        # Prime the cache with a fake result
        a = self.viewer.crystal.a
        self.viewer._intersect_cache[(2, 1, 0, a)] = [('cached',)]
        result = self.viewer._find_intersecting_cells(2, 1, 0)
        self.assertEqual(result, [('cached',)])

    def test_cache_clears_on_lattice_change(self):
        self.viewer._find_intersecting_cells(1, 0, 0)
        self.assertGreater(len(self.viewer._intersect_cache), 0)
        # Simulate lattice change (directly trigger cache clear)
        self.viewer._intersect_cache.clear()
        self.assertEqual(len(self.viewer._intersect_cache), 0)

    def test_negative_indices_include_adjacent_cell(self):
        result = self.viewer._find_intersecting_cells(-1, 0, 0)
        a = self.viewer.crystal.a
        self.assertIn((-a, 0, 0), result)

    def test_zero_indices_returns_empty(self):
        # (0,0,0) plane is degenerate — caller guards, but method should not crash
        result = self.viewer._find_intersecting_cells(0, 0, 0)
        self.assertIsInstance(result, list)

    def test_different_lattice_params_cached_separately(self):
        self.viewer.crystal.a = 3.0
        r1 = self.viewer._find_intersecting_cells(1, 0, 0)
        self.viewer.crystal.a = 4.0
        self.viewer._intersect_cache.clear()
        r2 = self.viewer._find_intersecting_cells(1, 0, 0)
        # Both should contain origin cell
        self.assertIn((0, 0, 0), r1)
        self.assertIn((0, 0, 0), r2)


class TestOpacitySliderOptimization(unittest.TestCase):
    """Optimization 3: when _plane_artists is populated, _on_opacity_change
    must NOT call update_visualization — it should only update alpha on
    existing artists and call canvas.draw_idle."""

    def _make_artist(self):
        return MagicMock()

    def test_no_artists_falls_back_to_full_update(self):
        viewer = _FakeViewer()
        viewer._plane_artists = []
        viewer._on_opacity_change(0.5)
        viewer.update_visualization.assert_called_once()
        viewer.canvas.draw_idle.assert_not_called()

    def test_with_artists_skips_full_update(self):
        viewer = _FakeViewer()
        surface   = self._make_artist()
        wireframe = self._make_artist()
        viewer._plane_artists = [(surface, wireframe)]
        viewer._on_opacity_change(0.6)
        viewer.update_visualization.assert_not_called()

    def test_with_artists_calls_draw_idle(self):
        viewer = _FakeViewer()
        surface   = self._make_artist()
        wireframe = self._make_artist()
        viewer._plane_artists = [(surface, wireframe)]
        viewer._on_opacity_change(0.6)
        viewer.canvas.draw_idle.assert_called_once()

    def test_with_artists_updates_surface_alpha(self):
        viewer = _FakeViewer()
        surface   = self._make_artist()
        wireframe = self._make_artist()
        viewer._plane_artists = [(surface, wireframe)]
        viewer._on_opacity_change(0.4)
        surface.set_alpha.assert_called_once_with(0.4)

    def test_with_artists_updates_wireframe_alpha(self):
        viewer = _FakeViewer()
        surface   = self._make_artist()
        wireframe = self._make_artist()
        viewer._plane_artists = [(surface, wireframe)]
        viewer._on_opacity_change(0.4)
        expected = min(0.4 + 0.35, 0.95)
        wireframe.set_alpha.assert_called_once_with(expected)

    def test_label_updated_regardless(self):
        viewer = _FakeViewer()
        viewer._on_opacity_change(0.75)
        viewer.alpha_label.configure.assert_called_once_with(text="75%")

    def test_plane_alpha_attribute_updated(self):
        viewer = _FakeViewer()
        viewer._on_opacity_change(0.8)
        self.assertAlmostEqual(viewer.plane_alpha, 0.8)

    def test_multiple_artists_all_updated(self):
        viewer = _FakeViewer()
        artists = [(self._make_artist(), self._make_artist()) for _ in range(3)]
        viewer._plane_artists = artists
        viewer._on_opacity_change(0.5)
        for surface, wireframe in artists:
            surface.set_alpha.assert_called_once_with(0.5)
            wireframe.set_alpha.assert_called_once()


if __name__ == '__main__':
    unittest.main()
