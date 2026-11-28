"""Generate original, lightweight, tileable material atlases for Android.

Generative/procedural art: no third-party game textures, models or brand assets.
Requires Pillow only on the CI build runner (not inside the Android game).
Run: python tools/generate_texture_atlas.py
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
# Running this file from tools/ must still import the repository-root modules.
import sys
sys.path.insert(0, str(ROOT))
ASSETS = ROOT / "assets"
# Imported from source so atlas order and Kivy UV lookups can never drift.
from graphics_materials import ATLAS_NAMES, ATLAS_COLUMNS, ATLAS_ROWS

BASE = {
    "Oak": (191, 150, 111), "Walnut": (119, 85, 65),
    "Pine": (210, 174, 117), "Bamboo": (211, 190, 139),
    "Marble": (223, 223, 214), "Mosaic": (128, 164, 169),
    "Stone": (165, 174, 168), "Terracotta": (193, 124, 96),
    "Concrete": (160, 169, 170), "Plaster": (215, 209, 192),
    "Brick": (166, 100, 76), "Wood": (156, 115, 84),
    "Metal": (155, 169, 177), "Fabric": (171, 167, 159),
    "Grass": (107, 154, 100), "Water": (77, 148, 173),
}


def clamp(v):
    return max(0, min(255, int(v)))


def shade(col, factor=1.0):
    return tuple(clamp(v * factor) for v in col)


def tile(name, size, seed=20261128):
    """Return one square material swatch with detailed original drawn patterns."""
    base=BASE[name]
    rng=random.Random(seed + ATLAS_NAMES.index(name)*10007)
    image=Image.new("RGB",(size,size),base)
    d=ImageDraw.Draw(image)
    line=max(1,size//110)
    if name in ("Oak","Walnut","Pine","Bamboo","Wood"):
        plank=max(9,size//5)
        for y in range(0,size,plank):
            hue=rng.uniform(.92,1.07)
            d.rectangle((0,y,size,y+plank),fill=shade(base,hue))
            d.line((0,y,size,y),fill=shade(base,.74),width=line)
            if name=="Bamboo":
                for x in range(size//4,size,size//3):
                    d.line((x,y,x,y+plank),fill=shade(base,.82),width=line)
            else:
                split=size//2 if ((y//plank)%2) else size//3
                d.line((split,y,split,y+plank),fill=shade(base,.84),width=line)
        for _ in range(max(50,size//2)):
            y=rng.randrange(size);x=rng.randrange(size)
            span=rng.randrange(max(5,size//25),max(6,size//4))
            d.arc((x-span,y-2,x+span,y+2),0,160,
                  fill=shade(base,rng.choice((.83,.89,1.09))),
                  width=max(1,line//2))
    elif name in ("Marble","Stone"):
        for _ in range(size*2):
            x,y=rng.randrange(size),rng.randrange(size)
            r=rng.randint(1,max(2,size//30))
            d.ellipse((x-r,y-r,x+r,y+r),
                      fill=shade(base,rng.uniform(.90,1.08)))
        if name=="Marble":
            for k in range(9):
                x0=rng.randrange(-size//4,size)
                curve=rng.randrange(-size//7,size//7)
                pts=[]
                for y in range(-4,size+5,4):
                    x=x0+int(.20*y+math.sin(y/37+k)*curve)
                    pts.append((x,y))
                d.line(pts,fill=shade(base,.77),width=max(1,size//160))
                d.line([(x+2,y) for x,y in pts],fill=shade(base,1.06),width=1)
        else:
            for _ in range(12):
                x,y=rng.randrange(size),rng.randrange(size)
                d.line((x,y,x+rng.randrange(-size//3,size//3),y+rng.randrange(-size//3,size//3)),
                       fill=shade(base,.85),width=line)
    elif name in ("Terracotta","Mosaic"):
        count=6 if name=="Terracotta" else 10
        cell=size/count
        for yi in range(count):
            for xi in range(count):
                x0,y0=round(xi*cell),round(yi*cell)
                x1,y1=round((xi+1)*cell),round((yi+1)*cell)
                local=shade(base,rng.uniform(.85,1.16))
                d.rectangle((x0+1,y0+1,x1-1,y1-1),fill=local)
                d.line((x0,y0,x1,y0),fill=shade(base,.64),width=line)
                d.line((x0,y0,x0,y1),fill=shade(base,.64),width=line)
                if name=="Mosaic" and (xi+yi)%3==0:
                    d.ellipse((x0+cell*.3,y0+cell*.3,x0+cell*.7,y0+cell*.7),
                              fill=shade(base,1.23))
    elif name=="Brick":
        h=max(14,size//8)
        w=max(20,size//3)
        for row,y0 in enumerate(range(0,size,h)):
            offset=(row%2)*w//2
            d.line((0,y0,size,y0),fill=shade(base,.57),width=max(2,line+1))
            for x0 in range(-w+offset,size,w):
                d.rectangle((x0+line,y0+line,x0+w-line,y0+h-line),
                            fill=shade(base,rng.uniform(.87,1.12)))
                d.line((x0,y0,x0,y0+h),fill=shade(base,.56),width=max(2,line))
    elif name in ("Concrete","Plaster","Fabric"):
        d.rectangle((0,0,size,size),fill=base)
        count=size*13 if name!="Fabric" else size*7
        for _ in range(count):
            x,y=rng.randrange(size),rng.randrange(size)
            bright=rng.choice((.80,.90,1.06,1.14))
            col=shade(base,bright)
            d.point((x,y),fill=col)
        if name=="Fabric":
            for p in range(0,size,max(3,size//70)):
                d.line((0,p,size,p),fill=shade(base,.95),width=1)
                d.line((p,0,p,size),fill=shade(base,1.06),width=1)
        elif name=="Concrete":
            for _ in range(5):
                x,y=rng.randrange(size),rng.randrange(size)
                d.arc((x-size//2,y-size//2,x+size//2,y+size//2),0,80,
                      fill=shade(base,.90),width=1)
    elif name=="Metal":
        d.rectangle((0,0,size,size),fill=base)
        for x in range(0,size,max(12,size//7)):
            d.line((x,0,x,size),fill=shade(base,1.20),width=max(2,line))
            d.line((x+3,0,x+3,size),fill=shade(base,.80),width=1)
        for y in (size//15,size-size//15):
            for x in range(size//14,size,size//7):
                r=max(2,size//120)
                d.ellipse((x-r,y-r,x+r,y+r),fill=shade(base,.60))
    elif name=="Grass":
        d.rectangle((0,0,size,size),fill=base)
        for _ in range(size*20):
            x,y=rng.randrange(size),rng.randrange(size)
            col=shade(base,rng.uniform(.7,1.30))
            d.line((x,y,x+rng.choice((-2,-1,0,1,2)),y-rng.randint(1,5)),
                   fill=col,width=1)
    elif name=="Water":
        d.rectangle((0,0,size,size),fill=base)
        for _ in range(size*3):
            x,y=rng.randrange(size),rng.randrange(size)
            width=rng.randrange(4,max(5,size//4))
            color=shade(base,rng.choice((.79,.89,1.06,1.17)))
            d.arc((x-width,y-3,x+width,y+3),0,165,
                  fill=color,width=max(1,line//2))
    return image


def build_atlas(size, destination=None):
    if size%ATLAS_COLUMNS:
        raise ValueError("Atlas dimension must be divisible by four")
    per=size//ATLAS_COLUMNS
    out=Image.new("RGB",(size,size))
    for index,name in enumerate(ATLAS_NAMES):
        row,col=divmod(index,ATLAS_COLUMNS)
        out.paste(tile(name,per),(col*per,row*per))
    if destination is not None:
        path=Path(destination)
        path.parent.mkdir(parents=True,exist_ok=True)
        out.save(path,format="PNG",optimize=True)
    return out


def main():
    ASSETS.mkdir(parents=True,exist_ok=True)
    results={}
    for size in (512,1024):
        path=ASSETS/f"material_atlas_{size}.png"
        image=build_atlas(size,path)
        results[str(size)]={"path":path.name,"size":list(image.size),"bytes":path.stat().st_size}
    manifest={"license":"original procedural art; free for this game's distribution",
              "atlas_order":list(ATLAS_NAMES),"columns":ATLAS_COLUMNS,
              "rows":ATLAS_ROWS,"variants":results}
    (ASSETS/"material_manifest.json").write_text(
        json.dumps(manifest,indent=2),encoding="utf-8")
    print(json.dumps(results,indent=2))


if __name__=="__main__":
    main()
