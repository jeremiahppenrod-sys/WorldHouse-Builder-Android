import json
import sys
import tempfile
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from house_model import House, WIDTH, HEIGHT, inside, line_cells, export_svg
from world_styles import REGIONS, PALETTES, LAYOUT_TYPES, STYLE_COUNT


class TestAndroidHouse(unittest.TestCase):
    def test_initial_layout(self):
        house = House()
        self.assertEqual(len(house.levels), 3)
        self.assertGreater(len(house.layer['floors']), 0)
        self.assertGreater(len(house.layer['edges']), 0)

    def test_all_starter_plans_are_editable(self):
        house = House()
        for name in LAYOUT_TYPES:
            house.new_layout(name)
            self.assertTrue(house.layer['floors'], name)
            self.assertTrue(house.layer['edges'], name)

    def test_empty_project(self):
        h = House()
        h.new_layout('Blank')
        self.assertFalse(h.layer['floors'])

    def test_24_inspired_regions_and_style_combinations(self):
        h = House()
        self.assertEqual(len(REGIONS), 24)
        self.assertEqual(STYLE_COUNT, 207360)
        for region in REGIONS:
            h.set_region(region[0])
            self.assertIn(h.palette, PALETTES)
            self.assertIn(h.layout, LAYOUT_TYPES)

    def test_touch_wall_edge_placement_and_erase(self):
        h = House()
        h.place('Wall', 4, 5, edge=('H', 4, 6))
        self.assertEqual(h.layer['edges']['H:4:6'][0], 'wall')
        h.place('Window', 4, 5, edge=('H', 4, 6))
        self.assertEqual(h.layer['edges']['H:4:6'][0], 'window')
        h.place('Erase', 4, 5, edge=('H', 4, 6))
        self.assertNotIn('H:4:6', h.layer['edges'])

    def test_furniture_move_rotate_and_undo_redo(self):
        h = House()
        h.snapshot()
        h.place('Furniture', 6, 7, 'Sofa')
        obj = h.object_at(6, 7)
        self.assertTrue(h.move_object(obj, 8, 9))
        self.assertTrue(h.rotate_object(obj))
        self.assertEqual(obj['r'], 90)
        self.assertTrue(h.undo())
        self.assertIsNone(h.object_at(8, 9))
        self.assertTrue(h.redo())
        self.assertEqual(h.object_at(8, 9)['r'], 90)

    def test_finger_stroke_interpolation(self):
        coords = list(line_cells(2, 2, 10, 2))
        self.assertEqual(len(coords), 9)
        self.assertEqual(coords[0], (2, 2))
        self.assertEqual(coords[-1], (10, 2))

    def test_save_load_export(self):
        h = House()
        h.level = 2
        h.place('Furniture', 3, 2, 'Bathtub')
        with tempfile.TemporaryDirectory() as td:
            fn = Path(td)/'house.json'
            svg = Path(td)/'plan.svg'
            h.save(fn)
            restored = House()
            restored.load(fn)
            self.assertEqual(restored.level, 2)
            self.assertEqual(restored.object_at(3, 2)['kind'], 'Bathtub')
            export_svg(restored, svg)
            self.assertIn('<svg', svg.read_text())
            self.assertIn('BA', svg.read_text())

    def test_refuses_malformed_save(self):
        h = House()
        with self.assertRaises(ValueError):
            h._apply_state({'format': 'worldhouse-mobile', 'width': 28,
                            'height': 18, 'levels': []})


if __name__ == '__main__':
    unittest.main()
