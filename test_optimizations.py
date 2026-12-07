#!/usr/bin/env python3
"""
Tests for the three optimizations applied to crystal_viewer.py:
  1. Duplicate update_plane_info call removed from update_miller_indices
  2. _find_intersecting_cells results are cached per (h, k, l, a)
  3. Opacity slider bypasses full redraw when plane artists exist
"""

from io import BytesIO
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import matplotlib
matplotlib.use('Agg')
import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from crystal_viewer import CAMERA_VIEWS, CrystalViewer

from crystal_structures import CrystalStructures
from miller_indices import MillerIndices
from viewer_preferences import load_preferences, save_preferences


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
        self.index_feedback       = MagicMock()
        self.canvas               = MagicMock()

        self.lattice_a_label = MagicMock()
        self.update_structure_info = MagicMock()
        self.h_var = MagicMock()
        self.k_var = MagicMock()
        self.l_var = MagicMock()
        self.root = MagicMock()
        self.root.getvar.side_effect = ['1', '1', '0']

    _on_opacity_change = CrystalViewer._on_opacity_change
    _on_lattice_change = CrystalViewer._on_lattice_change
    _find_intersecting_cells = CrystalViewer._find_intersecting_cells
    update_miller_indices = CrystalViewer.update_miller_indices
    set_miller_indices = CrystalViewer.set_miller_indices


# ===========================================================================
# Test cases
# ===========================================================================

class TestMillerIndexUpdates(unittest.TestCase):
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
        self.viewer._on_lattice_change('4')
        self.viewer.update_plane_info.assert_called_once()
        self.assertEqual(len(self.viewer._intersect_cache), 0)

    def test_negative_indices_include_adjacent_cell(self):
        result = self.viewer._find_intersecting_cells(-1, 0, 0)
        a = self.viewer.crystal.a
        self.assertIn((-a, 0, 0), result)

    def test_zero_indices_returns_empty(self):
        self.assertEqual(self.viewer._find_intersecting_cells(0, 0, 0), [])

    def test_different_lattice_params_cached_separately(self):
        self.viewer.crystal.a = 3.0
        r1 = self.viewer._find_intersecting_cells(1, 0, 0)
        self.viewer.crystal.a = 4.0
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


class TestViewerRegressions(unittest.TestCase):
    def test_zoom_changes_projection_and_reset_restores_it(self):
        viewer = CrystalViewer.__new__(CrystalViewer)
        viewer._cur_dist = 10
        viewer._inertia_id = None
        viewer.zoom_label = MagicMock()
        viewer.camera_view = MagicMock()
        figure = Figure()
        viewer.canvas = FigureCanvasAgg(figure)
        viewer.ax = figure.add_subplot(projection='3d')
        viewer.reset_view()
        projection = viewer.ax.get_proj().copy()

        viewer._on_zoom(-1)
        viewer.zoom_label.configure.assert_called_with(text="112%")
        self.assertFalse(np.allclose(projection, viewer.ax.get_proj()))
        viewer.reset_view()
        np.testing.assert_allclose(projection, viewer.ax.get_proj(), atol=1e-12)

    def test_camera_preset_preserves_zoom_and_sets_view(self):
        viewer = CrystalViewer.__new__(CrystalViewer)
        viewer._cur_dist = 8
        viewer._inertia_id = None
        viewer.camera_view = MagicMock()
        viewer.ax = MagicMock()
        viewer.canvas = MagicMock()
        viewer.set_camera_view('XY')
        self.assertEqual((viewer._cur_elev, viewer._cur_azim), CAMERA_VIEWS['XY'])
        self.assertEqual(viewer._cur_dist, 8)
        viewer.ax.view_init.assert_called_once_with(elev=90, azim=-90)

    def test_removing_plane_preserves_remaining_plane_color(self):
        viewer = CrystalViewer.__new__(CrystalViewer)
        viewer.active_planes = []
        viewer._active_plane_colors = {}
        viewer.highlighted_plane = None
        viewer.plane_colors = ['red', 'blue', 'green']
        viewer.max_planes = 3
        viewer.update_plane_info = MagicMock()
        viewer.update_visualization = MagicMock()
        viewer._add_active_plane([1, 0, 0])
        viewer._add_active_plane([1, 1, 0])
        viewer.remove_active_plane([1, 0, 0])
        viewer._add_active_plane([2, 0, 0])
        self.assertEqual(viewer.active_planes, [[1, 1, 0], [2, 0, 0]])
        self.assertEqual(viewer._active_plane_colors,
                         {(1, 1, 0): 'blue', (2, 0, 0): 'red'})

    def test_editing_miller_indices_does_not_add_a_comparison(self):
        viewer = _FakeViewer()
        viewer.show_multiple_planes = True
        viewer.update_miller_indices()
        self.assertEqual(viewer.current_miller, [1, 1, 0])
        self.assertEqual(viewer.active_planes, [])

    def test_adding_and_highlighting_are_explicit(self):
        viewer = CrystalViewer.__new__(CrystalViewer)
        viewer.active_planes = []
        viewer._active_plane_colors = {}
        viewer.highlighted_plane = None
        viewer.max_planes = 1
        viewer.plane_colors = ['red']
        viewer.current_miller = [2, 0, 0]
        viewer.update_miller_indices = MagicMock()
        viewer.update_plane_info = MagicMock()
        viewer.update_visualization = MagicMock()
        viewer.add_current_plane()
        self.assertEqual(viewer.active_planes, [[2, 0, 0]])
        self.assertEqual(viewer.highlighted_plane, (2, 0, 0))
        viewer.current_miller = [1, 0, 0]
        viewer.add_current_plane()
        self.assertEqual(viewer.active_planes, [[2, 0, 0]])

    def test_calculation_matches_cubic_plane(self):
        miller = MillerIndices(3)
        text = miller.describe_calculation(2, 0, -1)
        self.assertIn('2x − z = a = 3.00 Å', text)
        self.assertIn('x = a/(2) = 1.50 Å', text)
        self.assertIn('z = a/(-1) = -3.00 Å', text)
        self.assertIn('1.342 Å', text)
        self.assertEqual(miller.describe_calculation(0, 0, 0), '')

    def test_preferences_round_trip_and_invalid_input(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'settings' / 'preferences.json'
            self.assertEqual(load_preferences(path), {})
            prefs = {'dark': True, 'atom_labels': True, 'text_size': 'Large',
                     'export_folder': directory}
            save_preferences(path, prefs)
            self.assertEqual(load_preferences(path), prefs)
            path.write_text('{"dark": false, "atom_labels": 1, "text_size": []}')
            self.assertEqual(load_preferences(path), {'dark': False})
            path.write_text('malformed')
            self.assertEqual(load_preferences(path), {})

    def test_invalid_index_restores_last_value(self):
        viewer = _FakeViewer()
        viewer.root.getvar.side_effect = ['1', '1.5', '0']
        viewer.update_miller_indices()
        viewer.root.bell.assert_called_once()
        viewer.k_var.set.assert_called_once_with(0)
        viewer.update_visualization.assert_not_called()

    def test_polygon_reaches_exact_intercept(self):
        miller = MillerIndices(3)
        polygon = miller.cell_plane_polygon(2, 1, 0, (0, 0, 0))
        np.testing.assert_allclose(polygon @ [2, 1, 0], 3)
        self.assertTrue(any(np.allclose(vertex, [1.5, 0, 0]) for vertex in polygon))

    def test_family_preserves_plane_order(self):
        miller = MillerIndices()
        self.assertEqual(miller.get_plane_family(0, -2, 0), '{2 0 0}')
        self.assertEqual(miller.get_plane_family(1, -3, 2), '{3 2 1}')

    def test_export_preserves_dots_in_filename(self):
        self.assertEqual(CrystalViewer._export_filename('sample.v2', 'svg'), 'sample.v2.svg')
        self.assertEqual(CrystalViewer._export_filename('sample.v2.PNG', 'svg'), 'sample.v2.svg')

    def test_structure_info_counts_atoms_per_cell(self):
        viewer = CrystalViewer.__new__(CrystalViewer)
        viewer.crystal = CrystalStructures()
        viewer._update_atom_legend = MagicMock()
        for field in ('a', 'atoms', 'coord', 'pack', 'desc'):
            setattr(viewer, f'_si_{field}', MagicMock())
        for structure, atoms in [('simple_cubic', '1'), ('bcc', '2'), ('fcc', '4')]:
            with self.subTest(structure=structure):
                viewer.current_structure = structure
                viewer.update_structure_info()
                viewer._si_atoms.configure.assert_called_with(text=atoms)

    def test_export_includes_all_visible_planes(self):
        viewer = CrystalViewer.__new__(CrystalViewer)
        viewer.crystal = CrystalStructures()
        viewer.miller = MillerIndices()
        viewer._intersect_cache = {}
        viewer.current_structure = 'bcc'
        viewer.current_miller = [1, 0, 0]
        viewer.show_multiple_planes = True
        viewer.active_planes = [[1, 0, 0], [1, 0, -1]]
        viewer.show_planes = True
        viewer.show_unit_cell = True
        viewer.scene_dark = False
        viewer._active_plane_colors = {(1, 0, 0): "red", (1, 0, -1): "blue"}
        viewer.plane_alpha = 0.5
        viewer._cur_elev, viewer._cur_azim, viewer._cur_dist = 20, 45, 10
        opts = dict(show_axes=False, show_intercepts=False)
        with tempfile.TemporaryDirectory() as tmp, patch('crystal_viewer.messagebox'):
            path = Path(tmp) / 'planes.svg'
            with patch.object(viewer, '_plane_polygons', wraps=viewer._plane_polygons) as clip:
                viewer._do_export_render(str(path), opts)
                self.assertEqual([call.args for call in clip.call_args_list],
                                 [(1, 0, 0), (1, 0, -1)])
                self.assertIn('<svg', path.read_text())
            with BytesIO() as preview:
                viewer._save_export(preview, 'png', opts, dpi=85)
                self.assertTrue(preview.getvalue().startswith(b'\x89PNG'))
            figure = viewer._export_figure(dict(opts, show_title=False, show_info=False))
            self.assertFalse(any('d  ' in text.get_text() for text in figure.texts))


if __name__ == '__main__':
    unittest.main()
