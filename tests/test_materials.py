"""3D materials, atlas, renderer input, save compatibility and geometry tests."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from graphics_materials import (
    ATLAS_NAMES, ATLAS_INDEX, QUALITY_PRESETS, QUALITY_TEXTURE_LIMITS,
    resolve_material, uv_rect, uv_coords, material_for_face, face_brightness,
)
from house_model import House
from worldhouse_3d import build_scene, project_faces
from tools.generate_texture_atlas import BASE, build_atlas


class MaterialTests(unittest.TestCase):
    def setUp(self):
        self.house=House()

    def test_sixteen_original_materials_map_to_unique_atlas_cells(self):
        self.assertEqual(len(ATLAS_NAMES),16)
        self.assertEqual(len(set(ATLAS_INDEX.values())),16)
        self.assertEqual(set(ATLAS_NAMES),set(BASE))

    def test_quality_modes_are_mobile_friendly(self):
        self.assertEqual(QUALITY_PRESETS,("Lite","Balanced","Detailed"))
        self.assertEqual(QUALITY_TEXTURE_LIMITS["Lite"],0)
        self.assertGreater(QUALITY_TEXTURE_LIMITS["Detailed"],
                           QUALITY_TEXTURE_LIMITS["Balanced"])

    def test_material_uvs_inside_atlas(self):
        for name in ATLAS_NAMES:
            u0,v0,u1,v1=uv_rect(name)
            self.assertTrue(0<=u0<u1<=1)
            self.assertTrue(0<=v0<v1<=1)
            quad=((3,5,0),(4,5,0),(4,6,0),(3,6,0))
            uv=uv_coords(quad,name)
            self.assertEqual(len(uv),4)
            for u,v in uv:
                self.assertTrue(u0-1e-9<=u<=u1+1e-9)
                self.assertTrue(v0-1e-9<=v<=v1+1e-9)

    def test_aliases_resolve_to_valid_materials(self):
        for name in ("Thatched","Slate","Green Roof","Tatami","Adobe",
                     "Stucco","Wood Shingle","Clay Tile","Stone Path"):
            self.assertIn(resolve_material(name),ATLAS_NAMES)

    def test_original_atlas_is_a_valid_rgb_image(self):
        atlas=build_atlas(512)
        self.assertEqual(atlas.size,(512,512))
        self.assertEqual(atlas.mode,"RGB")
        # Samples at tile centers should not all be the same color.
        centers=[atlas.getpixel((col*128+64,row*128+64))
                 for row in range(4) for col in range(4)]
        self.assertGreater(len(set(centers)),12)
        with tempfile.TemporaryDirectory() as temp:
            png=Path(temp)/"textures.png"
            atlas.save(png)
            self.assertGreater(png.stat().st_size,6000)

    def test_materials_follow_saved_floor_and_house_styles(self):
        layer=self.house.layer
        layer["floors"]["8,8"]="Marble"
        scene=build_scene(self.house)
        floor_face=next(f for f in scene.faces
                        if f.category=="floor" and
                        8 <= sum(p[0] for p in f.points)/4 < 9 and
                        8 <= sum(p[1] for p in f.points)/4 < 9)
        self.assertEqual(material_for_face(floor_face,self.house),"Marble")
        self.house.wall_material="Brick"
        scene=build_scene(self.house)
        wall=next(f for f in scene.faces if f.category=="wall")
        self.assertEqual(material_for_face(wall,self.house),"Brick")

    def test_3d_details_are_original_and_in_scene(self):
        self.house.place("Furniture",11,9,"Sofa")
        self.house.place("Yard",2,2,"Tree")
        scene=build_scene(self.house)
        self.assertTrue(any(f.category=="furniture" for f in scene.faces))
        self.assertTrue(any(f.category=="landscape" for f in scene.faces))
        self.assertTrue(any(f.category=="trim" for f in scene.faces))
        self.assertTrue(any(f.category=="porch" for f in scene.faces))
        for face in scene.faces[::max(1,len(scene.faces)//60)]:
            self.assertTrue(0.0 <= face_brightness(face) <= 1.01)

    def test_projected_face_metadata_matches_default_projection(self):
        scene=build_scene(self.house)
        regular=project_faces(scene,800,480)
        detailed=project_faces(scene,800,480,include_face=True)
        self.assertEqual(len(regular),len(detailed))
        for a,b in zip(regular,detailed):
            self.assertEqual(a,b[:4])
            self.assertIn(b[4],scene.faces)

    def test_older_save_round_trips_unchanged(self):
        state=self.house.state()
        state["version"]="0.2.0-android"
        rebuilt=House()
        rebuilt._apply_state(state)
        scene=build_scene(rebuilt)
        self.assertGreater(len(scene.faces),100)
        self.assertEqual(rebuilt.layer["floors"],self.house.layer["floors"])


if __name__=="__main__":
    unittest.main()
