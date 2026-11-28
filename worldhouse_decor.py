"""Original architectural ornaments, furniture details and garden meshes.

Small, intentionally bounded detail geometry preserves mobile performance.
Called by worldhouse_3d.build_scene after the structural model is generated.
All sizes are in metres and all models are original.
"""
from __future__ import annotations

from math import cos, radians, sin
from world_styles import PALETTES


def _local_box(scene, x, y, rotation, a,b,c,d,e,f,color,category="furniture"):
    scene.box(a,b,c,d,e,f,color,category,
              transform=(x+.5,y+.5,rotation))


def decorate_scene(scene, house, roof=False):
    """Add decorative detail to an existing Scene3D, preserving saved data."""
    palette=PALETTES[house.palette]
    layer=house.layer
    # Exterior entry/porch and architectural door/window trims.
    for key,data in layer["edges"].items():
        try:
            ori,x,y=key.split(":")
            x,y=int(x),int(y)
            kind=data[0]
        except (ValueError,IndexError,AttributeError,TypeError):
            continue
        if kind=="window":
            if ori=="H":
                # Front window sill and a decorative header; window geometry
                # itself remains in the structural 3D model.
                scene.box(x,-.084+y,.87,x+1,.084+y,.94,
                          palette["trim"],"trim")
                scene.box(x,-.09+y,2.02,x+1,.09+y,2.09,
                          palette["trim"],"trim")
            elif ori=="V":
                scene.box(x-.084,y,.87,x+.084,y+1,.94,
                          palette["trim"],"trim")
                scene.box(x-.084,y,2.02,x+.084,y+1,2.09,
                          palette["trim"],"trim")
        elif kind=="door" and ori=="H":
            if y not in (0,18):
                # Compact porch in front of the entry; only one per wall edge.
                side=-1 if y<9 else 1
                py0=y-1.12 if side<0 else y+.02
                py1=y-.02 if side<0 else y+1.12
                if py0>=0 and py1<=18:
                    scene.box(x-.18,py0,-.01,x+1.18,py1,.18,
                              "#b8a38b","porch")
                    for xx in (x-.10,x+1.08):
                        scene.box(xx,py0,.18,xx+.065,py0+.07,1.0,
                                  palette["trim"],"porch")
                    start=py0-.40 if side<0 else py1
                    for j in range(3):
                        a=start+j*.12
                        scene.box(x-.05,a,-.03,x+1.05,a+.12,
                                  .10+j*.035,"#b3aa9a","porch")
    # Readable, original furniture details. Respect current object rotation.
    for ob in layer["objects"]:
        try:
            kind=str(ob["kind"])
            x,y=float(ob["x"]),float(ob["y"])
            r=int(ob.get("r",0))%360
        except (KeyError,TypeError,ValueError):
            continue
        def part(x0,y0,z0,x1,y1,z1,c):
            _local_box(scene,x,y,r,x0,y0,z0,x1,y1,z1,c)
        if kind=="Sofa":
            # Two distinct loose cushions rather than a plain couch cuboid.
            for cx in (-.43,.43):
                part(cx-.31,-.22,.71,cx+.31,.24,.82,
                     palette["fabric"])
            part(-.93,.28,.82,.93,.35,.94,
                 palette["trim"])
        elif kind=="Armchair":
            part(-.30,-.25,.70,.30,.25,.83,
                 palette["fabric"])
        elif kind=="Bed":
            part(-.69,-.92,.72,.69,.30,.80,
                 palette["accent"])
            part(-.65,-.89,.80,.65,-.76,.83,
                 palette["trim"])
        elif kind=="Dining Table":
            part(-.15,-.12,.77,.15,.12,.81,
                 palette["trim"])
            part(-.08,-.07,.81,.08,.07,1.02,
                 "#719e84")
        elif kind=="Stove":
            for cx in (-.22,.22):
                for cy in (-.19,.19):
                    part(cx-.115,cy-.095,.98,cx+.115,cy+.095,1.005,
                         "#3c4148")
        elif kind=="Kitchen Counter":
            for cx in (-.23,.23):
                part(cx-.18,-.455,.18,cx+.18,-.445,.63,
                     "#bb936c")
                part(cx-.095,-.465,.50,cx+.095,-.455,.525,
                     "#d4d8d6")
        elif kind=="Island":
            for cx in (-.35,0,.35):
                part(cx-.12,-.445,.40,cx+.12,-.435,.65,
                     palette["trim"])
        elif kind=="Refrigerator":
            part(-.36,-.4,.93,.33,-.39,.95,
                 "#c6cacc")
        elif kind=="Bookshelf":
            for j in range(3):
                z=.50+j*.49
                for k in range(4):
                    a=-.41+k*.20
                    c=palette["accent"] if (j+k)%3 else palette["fabric"]
                    part(a,-.25,z,a+.16,.08,z+.30,c)
        elif kind=="Plant":
            for k in range(3):
                h=.4+k*.17
                part(-.035,-.03,h,.035,.03,h+.18,
                     "#397b4b")
            scene.cone(x+.5,y+.5,.35,.23,.55,
                       "#388d5e",category="furniture")
        elif kind=="Stairs":
            for k in range(3):
                x0=-.45+k*.3
                part(x0,-.84,.05,x0+.04,.84,1.15,
                     "#a58c78")
        elif kind=="Fireplace":
            part(-.28,-.392,.13,.27,-.31,.41,
                 "#e67f3d")
            part(-.14,-.396,.16,.14,-.31,.50,
                 "#f7bb57")
        elif kind=="Desk":
            part(-.22,-.28,.76,.22,.19,.82,
                 "#d0b59b")
    # Garden ornaments: a few branches, raised beds and walkway edges.
    for key,kind in layer["terrain"].items():
        try:
            sx,sy=key.split(",")
            x,y=int(sx),int(sy)
        except (ValueError,TypeError,AttributeError):
            continue
        if kind=="Tree":
            scene.cone(x+.5,y+.5,1.02,.55,1.25,
                       "#367955",category="landscape")
            scene.cone(x+.5,y+.5,1.55,.37,.85,
                       "#54a072",category="landscape")
        elif kind=="Garden Bed":
            scene.box(x+.08,y+.08,0,x+.92,y+.92,.24,
                      "#7c634c","landscape")
            for dx,dy in ((.28,.28),(.70,.38),(.40,.69)):
                scene.cone(x+dx,y+dy,.24,.14,.39,
                           "#548c55",category="landscape")
        elif kind=="Flower Bed":
            for dx,dy in ((.28,.32),(.70,.42),(.46,.74)):
                scene.cone(x+dx,y+dy,.02,.14,.36,
                           "#498f6d",category="landscape")
                scene.cone(x+dx,y+dy,.31,.17,.17,
                           "#dd8ca4",category="landscape")
        elif kind=="Fence":
            for dx in (.08,.88):
                scene.box(x+dx,y+.11,0,x+dx+.065,y+.22,1.00,
                          "#9e805f","landscape")
            for height in (.32,.74):
                scene.box(x+.07,y+.13,height,x+.97,y+.20,height+.09,
                          "#b49a75","landscape")
        elif kind in ("Deck","Patio","Path","Stone Path"):
            col="#ab916f" if kind=="Deck" else "#b4b5a7"
            scene.box(x+.05,y+.05,-.02,x+.95,y+.95,.03,
                      col,"landscape")
        elif kind=="Water":
            scene.face(((x+.17,y+.27,-.016),(x+.83,y+.27,-.016),
                        (x+.83,y+.31,-.016),(x+.17,y+.31,-.016)),
                       "#c8ecf2","landscape")
    # Roof border / trim only if user chooses roof preview.
    if roof:
        for key,val in layer["edges"].items():
            try:ori,x,y=key.split(":");x=int(x);y=int(y)
            except (ValueError,TypeError):continue
            if ori=="H":
                scene.box(x-.04,y-.06,2.75,x+1.04,y+.06,2.85,
                          palette["trim"],"trim")
            elif ori=="V":
                scene.box(x-.06,y-.04,2.75,x+.06,y+1.04,2.85,
                          palette["trim"],"trim")
    return scene
