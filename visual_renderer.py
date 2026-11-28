"""Android-friendly textured 3D cutaway rasterization over Kivy Mesh.

WorldHouse stores genuine xyz furniture/room geometry in worldhouse_3d.py.
This draws its perspective-projected faces with atlas UVs using Kivy's GPU
triangle primitives. Painter ordering is intentionally lightweight; no new
native Android libraries are introduced. 2D editing is left untouched.
"""
from __future__ import annotations

from pathlib import Path

from kivy.core.image import Image as CoreImage
from kivy.graphics import Color, Mesh, Quad, Triangle

from graphics_materials import (
    QUALITY_PRESETS,
    QUALITY_TEXTURE_CATEGORIES,
    QUALITY_TEXTURE_LIMITS,
    QUALITY_ATLAS_SIZE,
    material_for_face,
    tint_for_face,
    uv_coords,
)

ATLAS_ROOT = Path(__file__).resolve().parent / "assets"


def _color(hexcode):
    t=hexcode.lstrip("#")
    return tuple(int(t[i:i+2],16)/255 for i in (0,2,4))+(1.0,)


class TexturedSceneRenderer:
    def __init__(self):
        self._atlas_cache = {}
        self.last_stats = {"drawn_faces":0,"textured_faces":0,"quality":"Lite"}

    def atlas_for_quality(self, quality):
        size=QUALITY_ATLAS_SIZE.get(quality,0)
        if not size:
            return None
        if size not in self._atlas_cache:
            path=ATLAS_ROOT/f"material_atlas_{size}.png"
            if path.is_file():
                try:
                    texture=CoreImage(str(path),mipmap=False).texture
                    texture.mag_filter="linear"
                    texture.min_filter="linear"
                    texture.wrap="clamp_to_edge"
                    self._atlas_cache[size]=texture
                except Exception:
                    self._atlas_cache[size]=None
            else:
                self._atlas_cache[size]=None
        return self._atlas_cache[size]

    def draw(self, shapes, house, board_x, board_y, quality="Balanced"):
        """Append geometry to the active Kivy canvas.

        shapes: projected tuples (depth, relative_xy, color, category, face).
        """
        if quality not in QUALITY_PRESETS:
            quality="Balanced"
        image=self.atlas_for_quality(quality)
        categories=QUALITY_TEXTURE_CATEGORIES[quality]
        budget=QUALITY_TEXTURE_LIMITS[quality]
        textured=drawn=0
        for record in shapes:
            depth,coords,color,category,face=record
            if len(coords) not in (3,4):
                continue
            if not all(-20000 < t < 20000 for p in coords for t in p):
                continue
            if category in categories and image is not None and textured < budget:
                mat=material_for_face(face,house)
                uv=uv_coords(face.points,mat)
                vertices=[]
                for (px,py),(u,v) in zip(coords,uv):
                    vertices.extend((board_x+px,board_y+py,u,v))
                Color(*tint_for_face(face))
                indices=[0,1,2] if len(coords)==3 else [0,1,2,0,2,3]
                Mesh(vertices=vertices,indices=indices,mode="triangles",
                     texture=image)
                textured+=1
            else:
                Color(*_color(color))
                vertices=[]
                for px,py in coords:
                    vertices.extend((board_x+px,board_y+py))
                if len(coords)==3:
                    Triangle(points=vertices)
                else:
                    Quad(points=vertices)
            drawn+=1
        self.last_stats={"drawn_faces":drawn,
                         "textured_faces":textured,
                         "quality":quality}
        return self.last_stats
