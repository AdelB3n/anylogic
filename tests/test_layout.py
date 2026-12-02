"""Geometry: layered, deterministic, and driven by config/layout.xml."""

import os
import tempfile
import unittest

from app import jsonio
from utilities import layout as layout_module
from utilities.layout import FlowGrid, Layout, LayoutError, PoolGrid

ROOT = jsonio.repo_root(os.path.dirname(__file__))


class PlacementTest(unittest.TestCase):
    def setUp(self):
        self.layout = Layout()

    def test_a_chain_is_laid_out_left_to_right(self):
        placed = self.layout.place(['a', 'b', 'c'], [('a', 'b'), ('b', 'c')])
        self.assertEqual(placed['a'], (40, 40))
        self.assertEqual(placed['b'], (220, 40))
        self.assertEqual(placed['c'], (400, 40))

    def test_a_branch_shares_the_downstream_column(self):
        placed = self.layout.place(['a', 'b', 'c', 'd'],
                                   [('a', 'b'), ('b', 'c'), ('b', 'd')])
        self.assertEqual(placed['b'], (220, 40))
        self.assertEqual(placed['c'], (400, 40))
        self.assertEqual(placed['d'], (400, 130))

    def test_placement_is_independent_of_edge_order(self):
        nodes = ['a', 'b', 'c']
        edges = [('a', 'b'), ('b', 'c')]
        self.assertEqual(self.layout.place(nodes, edges),
                         self.layout.place(nodes, list(reversed(edges))))

    def test_unknown_endpoints_are_ignored(self):
        placed = self.layout.place(['a', 'b'], [('a', 'ghost'), ('ghost', 'b')])
        self.assertEqual(placed['a'], (40, 40))
        self.assertEqual(placed['b'], (40, 130))

    def test_a_cycle_does_not_hang(self):
        placed = self.layout.place(['a', 'b', 'c'], [('a', 'b'), ('b', 'a'), ('a', 'c')])
        self.assertEqual(set(placed), {'a', 'b', 'c'})

    def test_pools_sit_below_the_flow(self):
        placed = self.layout.place_pools(['Workers', 'Forklifts'])
        self.assertEqual(placed['Workers'], (40, 260))
        self.assertEqual(placed['Forklifts'], (40, 320))


class ConfigTest(unittest.TestCase):
    def test_config_layout_is_read(self):
        layout = Layout.from_file(os.path.join(ROOT, 'config', 'layout.xml'))
        self.assertEqual(layout.flow, FlowGrid(40, 40, 180, 90))
        self.assertEqual(layout.pools, PoolGrid(40, 260, 60))

    def test_load_falls_back_to_defaults_when_the_file_is_absent(self):
        layout = layout_module.load(os.path.join(tempfile.gettempdir(), 'none'))
        self.assertEqual(layout.flow, FlowGrid())

    def test_a_broken_file_is_reported(self):
        handle, path = tempfile.mkstemp(suffix='.xml')
        os.close(handle)
        try:
            with open(path, 'w', encoding='utf-8') as out:
                out.write('<layout><flow originX="1"/><pools/></layout>')
            with self.assertRaises(LayoutError) as caught:
                Layout.from_file(path)
            self.assertIn('originY', str(caught.exception))
        finally:
            os.unlink(path)

    def test_wrong_root_element_is_reported(self):
        handle, path = tempfile.mkstemp(suffix='.xml')
        os.close(handle)
        try:
            with open(path, 'w', encoding='utf-8') as out:
                out.write('<grid/>')
            with self.assertRaises(LayoutError):
                Layout.from_file(path)
        finally:
            os.unlink(path)


if __name__ == '__main__':
    unittest.main()
