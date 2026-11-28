"""Regression tests for the metrically scaled original 3D preview engine."""
import math
import unittest

from house_model import House
from world_styles import FURNITURE_TYPES
from worldhouse_3d import (Scene3D, build_scene, furniture, project_xyz,
                           project_faces, WALL_HEIGHT, LOW_WALL_HEIGHT,
                           TILE_METRES, WINDOW_SILL, WINDOW_TOP)


class SceneTests(unittest.TestCase):
    def setUp(self):
        self.house = House()

    def test_one_tile_is_one_metre_and_walls_are_room_height(self):
        self.assertEqual(TILE_METRES, 1.0)
        self.assertGreaterEqual(WALL_HEIGHT, 2.4)
        self.assertGreater(LOW_WALL_HEIGHT, 0)
        self.assertLess(LOW_WALL_HEIGHT, WALL_HEIGHT)
        self.assertLess(WINDOW_SILL, WINDOW_TOP)

    def test_default_house_builds_real_volume(self):
        scene = build_scene(self.house)
        categories = {f.category for f in scene.faces}
        self.assertIn("ground", categories)
        self.assertIn("floor", categories)
        self.assertIn("wall", categories)
        self.assertGreater(len(scene.faces), 100)
        self.assertTrue(all(len(face.points) in (3,4) for face in scene.faces))
        self.assertTrue(any(any(p[2] > 2 for p in f.points)
                            for f in scene.faces if f.category == "wall"))

    def test_bed_and_sofa_extend_beyond_one_tile(self):
        scene = Scene3D()
        furniture(scene,"Bed",3,4)
        pts = [pt for f in scene.faces for pt in f.points]
        self.assertGreater(max(y for x,y,z in pts)-min(y for x,y,z in pts),2)
        scene = Scene3D()
        furniture(scene,"Sofa",3,4)
        pts = [pt for f in scene.faces for pt in f.points]
        self.assertGreater(max(x for x,y,z in pts)-min(x for x,y,z in pts),1.8)

    def test_each_furniture_type_generates_original_geometry(self):
        for name in FURNITURE_TYPES:
            with self.subTest(name=name):
                scene = Scene3D()
                furniture(scene,name,3,4)
                self.assertGreater(len(scene.faces),0)
                self.assertTrue(all(all(math.isfinite(v) for p in f.points for v in p)
                                    for f in scene.faces))

    def test_placement_and_multiple_floors_work(self):
        self.house.place("Furniture",10,9,"Sofa")
        scene = build_scene(self.house)
        self.assertIn("furniture",{f.category for f in scene.faces})
        self.house.level=1
        self.house.new_layout("Ranch")
        upper=build_scene(self.house)
        self.assertTrue(any(f.category=="wall" for f in upper.faces))

    def test_roof_toggle_adds_geometry(self):
        no_roof = build_scene(self.house,roof=False)
        with_roof = build_scene(self.house,roof=True)
        self.assertFalse(any(f.category=="roof" for f in no_roof.faces))
        self.assertTrue(any(f.category=="roof" for f in with_roof.faces))
        self.assertGreater(len(with_roof.faces),len(no_roof.faces))

    def test_orbit_camera_changes_projected_geometry(self):
        point=(7,13,1.0)
        a=project_xyz(point,yaw=20,elevation=34)
        b=project_xyz(point,yaw=95,elevation=34)
        self.assertNotEqual(a[:2],b[:2])
        scene=build_scene(self.house)
        first=project_faces(scene,640,360,yaw=35)
        second=project_faces(scene,640,360,yaw=105)
        self.assertEqual(len(first),len(scene.faces))
        self.assertEqual(len(second),len(scene.faces))
        self.assertNotEqual(first[0][1],second[0][1])
        self.assertTrue(all(all(math.isfinite(n) for xy in face[1] for n in xy)
                            for face in first))

    def test_screen_clipping_input_zero_is_safe(self):
        scene=build_scene(self.house)
        self.assertEqual(project_faces(scene,0,360),[])
        self.assertEqual(project_faces(scene,640,0),[])

    def test_rotations_keep_furniture_footprint(self):
        a=Scene3D()
        b=Scene3D()
        furniture(a,"Sofa",5,5,rotation=0)
        furniture(b,"Sofa",5,5,rotation=90)
        self.assertEqual(len(a.faces),len(b.faces))
        self.assertNotEqual(a.faces[0].points,b.faces[0].points)


if __name__=="__main__":
    unittest.main()
