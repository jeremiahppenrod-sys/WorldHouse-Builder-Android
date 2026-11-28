"""Create a static original 3D preview image from the SAME geometry as Android.

This PNG is a CI preview for checking camera, geometry, and colors, not a
screenshot from a running Android device. Requires Pillow only at build time.
"""
from __future__ import annotations
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from PIL import Image, ImageDraw, ImageFont
from house_model import House
from worldhouse_3d import build_scene, project_faces
from graphics_materials import material_for_face

WIDTH,HEIGHT=1080,640


def draw_preview(destination):
    house=House()
    house.new_layout("Villa")
    for kind,x,y in (("Sofa",8,7),("Dining Table",10,10),("Bed",19,7),
                     ("Kitchen Counter",15,10),("Refrigerator",16,10),
                     ("Armchair",7,11),("Bookshelf",18,10),("Plant",17,8),
                     ("Bathtub",18,6),("Stairs",12,6),("Desk",9,12)):
        house.place("Furniture",x,y,kind)
    for name,x,y in (("Tree",1,1),("Tree",25,4),("Shrub",24,13),
                     ("Flower Bed",2,11),("Garden Bed",22,15),
                     ("Path",11,1),("Deck",12,2)):
        house.place("Yard",x,y,name)
    scene=build_scene(house,yaw=42.0,roof=False)
    projected=project_faces(scene,WIDTH-28,HEIGHT-75,yaw=42,elevation=38,zoom=1.17,
                            include_face=True)
    image=Image.new("RGB",(WIDTH,HEIGHT),(155,185,197))
    d=ImageDraw.Draw(image)
    # Soft background and ground horizon are stylized, not photorealistic.
    d.rectangle((0,0,WIDTH,HEIGHT-42),fill=(161,192,202))
    for depth,coords,color,category,face in projected:
        verts=[(p[0]+14,p[1]+38) for p in coords]
        if len(verts)<3:continue
        # Kivy's coordinate system is bottom-up; PIL is top-down.
        points=[(int(x),int(HEIGHT-y)) for x,y in verts]
        color_rgb=tuple(int(color[i:i+2],16) for i in (1,3,5))
        d.polygon(points,fill=color_rgb)
        if category in ("window","trim"):
            d.line(points+[points[0]],fill=(220,232,232),width=1)
    d.rectangle((0,0,WIDTH,68),fill=(20,38,52))
    fontpath="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    big=ImageFont.truetype(fontpath,27) if Path(fontpath).exists() else ImageFont.load_default()
    small=ImageFont.truetype(fontpath,15) if Path(fontpath).exists() else ImageFont.load_default()
    d.text((27,15),"WORLDHOUSE  |  ORIGINAL 3D CUTAWAY",font=big,fill=(230,247,243))
    d.text((27,46),"Geometry preview  •  Textured Android renderer uses generated material atlases",font=small,fill=(141,218,205))
    d.rectangle((0,HEIGHT-43,WIDTH,HEIGHT),fill=(20,38,52))
    d.text((29,HEIGHT-33),"3D View: orbit  •  Edit 2D: build  •  Graphics: Lite / Balanced / Detailed",font=small,fill=(217,228,227))
    destination=Path(destination)
    destination.parent.mkdir(parents=True,exist_ok=True)
    image.save(destination,format="PNG",optimize=True)
    return destination


if __name__=="__main__":
    path=draw_preview(ROOT/"assets"/"worldhouse_preview.png")
    print("Generated",path,path.stat().st_size,"bytes")
