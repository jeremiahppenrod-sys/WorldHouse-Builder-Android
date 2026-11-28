"""Original low-poly 3D house/furniture geometry and orthographic orbit camera.

Pure Python; no Kivy/NumPy/imported copyrighted meshes. World unit = one metre.
Build mode retains its existing grid. Furnishings use real-world-inspired sizes,
so e.g. a double bed projects over multiple one-metre floor cells.
"""
from __future__ import annotations

from dataclasses import dataclass
from math import cos, radians, sin, isfinite
from world_styles import PALETTES
from house_model import WIDTH, HEIGHT

TILE_METRES = 1.0
WALL_HEIGHT = 2.65
LOW_WALL_HEIGHT = 0.78
DOOR_HEIGHT = 2.12
WINDOW_SILL = 0.95
WINDOW_TOP = 2.03

FLOOR_COLORS = {
    "Oak": "#c2a17c", "Walnut": "#89674f", "Pine": "#d9b887",
    "Bamboo": "#d8bf8b", "Tatami": "#cac7a0", "Stone": "#a6adae",
    "Terracotta": "#c78362", "Mosaic": "#84b1b6", "Concrete": "#a9b1b4",
    "Marble": "#e3dfd5",
}
TERRAIN_COLORS = {
    "Grass": "#78ab79", "Path": "#c6b59a", "Stone Path": "#aab6b3",
    "Deck": "#a47c60", "Patio": "#bab5a5", "Water": "#529aba",
    "Flower Bed": "#b68ba1", "Tree": "#5d936b", "Shrub": "#6eac80",
    "Fence": "#987c5f", "Garden Bed": "#78684b",
}


def tint(color, amount=1.0):
    rgb = [int(color.lstrip("#")[i:i+2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{max(0,min(255,int(v*amount))):02x}" for v in rgb)


def mix(color1, color2, frac=.5):
    a = [int(color1.lstrip("#")[i:i+2], 16) for i in (0, 2, 4)]
    b = [int(color2.lstrip("#")[i:i+2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{max(0,min(255,int(u*(1-frac)+v*frac))):02x}" for u, v in zip(a,b))


@dataclass(frozen=True)
class Face:
    points: tuple
    color: str
    category: str = "model"


class Scene3D:
    def __init__(self):
        self.faces = []

    def face(self, points, color, category="model"):
        pts = tuple(tuple(float(n) for n in p) for p in points)
        if len(pts) not in (3, 4) or any(len(p) != 3 for p in pts):
            raise ValueError("Only triangles or quads with xyz vertices are supported")
        self.faces.append(Face(pts, color, category))

    def box(self, x0, y0, z0, x1, y1, z1, color,
            category="model", transform=None, top=True):
        if min(x1-x0,y1-y0,z1-z0) <= 0:
            return
        def xyz(x, y, z):
            if transform is None:
                return (x, y, z)
            ox, oy, rotation = transform
            a = radians(rotation)
            return (ox+x*cos(a)-y*sin(a),
                    oy+x*sin(a)+y*cos(a), z)
        a,b,c,d = [xyz(x,y,z0) for x,y in
                   ((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
        A,B,C,D = [xyz(x,y,z1) for x,y in
                   ((x0,y0),(x1,y0),(x1,y1),(x0,y1))]
        for verts, light in (([a,b,B,A],.77), ([b,c,C,B],.89),
                             ([c,d,D,C],.70),([d,a,A,D],.94)):
            self.face(verts, tint(color,light),category)
        if top:
            self.face((A,B,C,D),tint(color,1.06),category)

    def tile(self, x, y, z, color, category="floor"):
        self.face(((x,y,z),(x+1,y,z),(x+1,y+1,z),(x,y+1,z)),
                  color, category)

    def cone(self, cx, cy, z0, radius, height, color, sides=7,
             category="landscape"):
        for i in range(sides):
            a,b = radians(i*360/sides), radians((i+1)*360/sides)
            q1=(cx+radius*cos(a), cy+radius*sin(a),z0)
            q2=(cx+radius*cos(b), cy+radius*sin(b),z0)
            self.face((q1,q2,(cx,cy,z0+height)),
                      tint(color,.75+(i%4)*.10),category)


def furniture(scene, kind, x, y, rotation=0, palette=None):
    """Build an original metrically sized model centered on a one-metre anchor."""
    p = palette or PALETTES["Nordic Mist"]
    center=(x+.5, y+.5, rotation)
    fabric=p["fabric"]; wood="#a58062"; trim=p["trim"]
    metal="#98a4ae"; white="#e9e5da"; glass="#8ac5d4"
    def part(x0,y0,z0,x1,y1,z1,col):
        scene.box(x0,y0,z0,x1,y1,z1,col,"furniture",center)
    def feet(width=.6, depth=.6, height=.43):
        for xx in (-width/2+.075,width/2-.075):
            for yy in (-depth/2+.075,depth/2-.075):
                part(xx-.045,yy-.045,0,xx+.045,yy+.045,height,wood)

    if kind in ("Sofa","Armchair"):
        width=1.95 if kind=="Sofa" else .91
        part(-width/2,-.46,.17,width/2,.44,.48,wood)
        part(-width/2,-.43,.46,width/2,.31,.70,fabric)
        part(-width/2,.28,.48,width/2,.46,1.04,fabric)
        for xx in (-width/2,width/2-.17):
            part(xx,-.45,.42,xx+.17,.46,.85,fabric)
        cushions=2 if kind=="Sofa" else 1
        for n in range(cushions):
            cx=-width/2+(n+.5)*width/cushions
            part(cx-width/cushions*.45,-.36,.68,
                 cx+width/cushions*.45,.22,.77,trim)
    elif kind=="Bed":
        part(-.77,-1.06,.22,.77,1.04,.46,wood)
        part(-.71,-1.01,.46,.71,.99,.68,white)
        part(-.70,-1.0,.69,.70,.31,.72,fabric)
        for xx in (-.35,.35):
            part(xx-.31,.52,.7,xx+.31,.92,.83,"#f0efe8")
        part(-.80,.93,.32,.80,1.04,1.02,wood)
    elif kind in ("Dining Table","Side Table","Desk"):
        w,d=(1.55,.88) if kind!="Side Table" else (.65,.60)
        h=.76 if kind!="Side Table" else .56
        part(-w/2,-d/2,h-.08,w/2,d/2,h,wood)
        for xx in (-w/2+.10,w/2-.10):
            for yy in (-d/2+.10,d/2-.10):
                part(xx-.045,yy-.045,0,xx+.045,yy+.045,h-.08,metal)
    elif kind=="Chair":
        part(-.24,-.23,.42,.24,.23,.54,wood)
        part(-.24,.13,.5,.24,.23,1.04,fabric)
        feet(.43,.40,.44)
    elif kind in ("Kitchen Counter","Island","Stove","Sink"):
        w=1.55 if kind=="Island" else 1.0
        part(-w/2,-.42,0,w/2,.42,.87,wood)
        part(-w/2-.025,-.45,.87,w/2+.025,.45,.96,metal)
        if kind in ("Sink","Stove"):
            part(-.28,-.25,.965,.28,.20,.978,
                 "#527c8c" if kind=="Sink" else "#303f49")
        if kind=="Sink":
            part(.12,.13,.96,.18,.21,1.13,metal)
    elif kind=="Refrigerator":
        part(-.42,-.39,0,.42,.39,1.95,white)
        part(.33,-.45,.85,.38,-.39,1.68,metal)
    elif kind in ("Bookshelf","Wardrobe"):
        part(-.48,-.27,0,.48,.28,2.08,wood)
        for z in (.48,.97,1.46):
            part(-.44,-.31,z,.44,.30,z+.06,trim)
    elif kind in ("Bathtub","Shower"):
        part(-.52,-.89,.10,.52,.88,.63,white)
        part(-.40,-.72,.64,.40,.70,.675,glass)
        if kind=="Shower":
            part(-.48,.80,.63,.48,.86,2.05,glass)
    elif kind=="Toilet":
        part(-.30,-.30,.1,.30,.32,.48,white)
        part(-.27,.27,.47,.27,.43,.95,white)
        part(-.21,-.23,.49,.21,.18,.52,glass)
    elif kind=="Stairs":
        for i in range(6):
            w=.85; y0=-.80+i*.26
            part(-w/2,y0,0,w/2,y0+.26,.20+i*.19,wood)
    elif kind in ("Tree","Plant"):
        height=2.25 if kind=="Tree" else .60
        trunk=.13 if kind=="Tree" else .065
        part(-trunk,-trunk,0,trunk,trunk,height*.52,wood)
        scene.cone(x+.5,y+.5,height*.34,
                   .65 if kind=="Tree" else .30,
                   height*.78,"#397f57",category="furniture")
    elif kind=="Fireplace":
        part(-.5,-.34,0,.5,.35,1.24,wood)
        part(-.34,-.36,.12,.34,-.27,.64,"#333940")
        part(-.10,-.38,.13,.10,-.30,.54,"#ef9b46")
    elif kind=="Television":
        part(-.65,-.10,.48,.65,.10,1.20,"#293c46")
        part(-.56,-.13,.57,.56,-.10,1.12,glass)
        part(-.08,-.08,.20,.08,.08,.48,metal)
    elif kind=="Lamp":
        part(-.13,-.13,0,.13,.13,.08,metal)
        part(-.025,-.025,.08,.025,.025,1.24,metal)
        part(-.22,-.22,1.22,.22,.22,1.55,"#eacc86")
    elif kind=="Rug":
        part(-.89,-.60,.055,.89,.60,.075,fabric)
    else:
        # Original recognizable placeholder for rarely used models.
        part(-.35,-.35,0,.35,.35,.75,fabric)
        part(-.27,-.27,.75,.27,.27,.82,trim)


def _edge_world(key):
    ori,sx,sy=key.split(":")
    return ori,int(sx),int(sy)


def build_scene(house, yaw=40.0, roof=False):
    """Create a scaled 3D scene for the selected house level."""
    s=Scene3D()
    p=PALETTES[house.palette]
    layer=house.layer
    s.face(((-1,-1,-.10),(WIDTH+1,-1,-.10),
            (WIDTH+1,HEIGHT+1,-.10),(-1,HEIGHT+1,-.10)),
           mix(p["terrain"],"#547866",.26),"ground")
    for key,name in layer["terrain"].items():
        try: x,y=map(int,key.split(","))
        except (ValueError,AttributeError): continue
        if not(0<=x<WIDTH and 0<=y<HEIGHT): continue
        s.tile(x,y,-.04,TERRAIN_COLORS.get(name,p["terrain"]),"terrain")
        if name in ("Tree","Shrub","Flower Bed","Garden Bed"):
            size={"Tree":(.16,1.75),"Shrub":(.38,.60),
                  "Flower Bed":(.34,.33),"Garden Bed":(.35,.35)}[name]
            if name=="Tree":
                s.box(x+.44,y+.44,-.02,x+.56,y+.56,1.05,"#765f43","landscape")
            s.cone(x+.5,y+.5,size[0],.42 if name=="Tree" else .28,
                   size[1], "#43865c" if name!="Flower Bed" else "#ae718b")
    for key, material in layer["floors"].items():
        try: x,y=map(int,key.split(","))
        except (ValueError,AttributeError): continue
        if 0<=x<WIDTH and 0<=y<HEIGHT:
            c=mix(p["floor"],FLOOR_COLORS.get(material,p["floor"]),.70)
            s.tile(x,y,.028,c)
    for key, info in layer["edges"].items():
        try: ori,x,y=_edge_world(key);kind=info[0]
        except (ValueError,IndexError,AttributeError,TypeError): continue
        if ori=="H":
            x0,y0,x1,y1=x,y-.065,x+1,y+.065
            near=((y<HEIGHT/2 and cos(radians(yaw))>0) or
                  (y>=HEIGHT/2 and cos(radians(yaw))<=0))
        elif ori=="V":
            x0,y0,x1,y1=x-.065,y,x+.065,y+1
            near=((x>=WIDTH/2 and sin(radians(yaw))>0) or
                  (x<WIDTH/2 and sin(radians(yaw))<=0))
        else:continue
        if min(x1-x0,y1-y0)<=0:continue
        h=LOW_WALL_HEIGHT if near else WALL_HEIGHT
        c=mix(p["wall"],"#a9a399",.22)
        if kind=="wall":
            s.box(x0,y0,.03,x1,y1,h,c,"wall")
        elif kind=="door":
            # Open portal on long side: short jambs and a lintel.
            if ori=="H":
                s.box(x0,y0,.03,x0+.12,y1,h,c,"wall")
                s.box(x1-.12,y0,.03,x1,y1,h,c,"wall")
            else:
                s.box(x0,y0,.03,x1,y0+.12,h,c,"wall")
                s.box(x0,y1-.12,.03,x1,y1,h,c,"wall")
            if not near:
                s.box(x0,y0,DOOR_HEIGHT,x1,y1,WALL_HEIGHT,c,"wall")
            # Threshold is oak-toned and the doorway itself is open.
            s.box(x0,y0,.03,x1,y1,.075,"#c99c70","door")
        elif kind=="window":
            if near:
                s.box(x0,y0,.03,x1,y1,LOW_WALL_HEIGHT,c,"wall")
            else:
                s.box(x0,y0,.03,x1,y1,WINDOW_SILL,c,"wall")
                s.box(x0,y0,WINDOW_TOP,x1,y1,WALL_HEIGHT,c,"wall")
                s.box(x0,y0,WINDOW_SILL,x1,y1,WINDOW_TOP,
                      "#85bfce","window")
                if ori=="H":
                    mid=(x0+x1)/2
                    s.box(mid-.027,y0,WINDOW_SILL,mid+.027,y1,WINDOW_TOP,
                          "#e4eee9","window")
                else:
                    mid=(y0+y1)/2
                    s.box(x0,mid-.027,WINDOW_SILL,x1,mid+.027,WINDOW_TOP,
                          "#e4eee9","window")
    for ob in layer["objects"]:
        x,y=ob.get("x",-100),ob.get("y",-100)
        if not (isinstance(x,(int,float)) and isinstance(y,(int,float))
                and 0<=x<WIDTH and 0<=y<HEIGHT):continue
        furniture(s,str(ob.get("kind","Chair")),x,y,int(ob.get("r",0)),p)
    if roof:
        # An original shallow sawtooth roof preview; keep walls toggleable.
        for key in layer["floors"]:
            try:x,y=map(int,key.split(","))
            except(ValueError,AttributeError):continue
            if 0<=x<WIDTH and 0<=y<HEIGHT:
                z=WALL_HEIGHT+.12
                up=.36 if x%2==0 else .15
                s.face(((x,y,z),(x+1,y,z+up),
                        (x+1,y+1,z+up),(x,y+1,z)),
                       tint(p["roof"],.88 if x%2 else 1.02),"roof")
    from worldhouse_decor import decorate_scene
    decorate_scene(s,house,roof=roof)
    return s


def project_xyz(point, yaw=40.0, elevation=36.0):
    """Ortho camera returns (right, up, depth), in unscaled world metres."""
    x,y,z=point
    x-=WIDTH/2; y-=HEIGHT/2
    a=radians(yaw)
    b=radians(elevation)
    r=x*cos(a)+y*sin(a)
    up=-x*sin(a)*sin(b)+y*cos(a)*sin(b)+z*cos(b)
    depth=x*sin(a)*cos(b)-y*cos(a)*cos(b)+z*sin(b)
    return r,up,depth


def project_faces(scene, width, height, yaw=40.0, elevation=36.0,
                  zoom=1.0, pan_x=0.0, pan_y=0.0, include_face=False):
    """Return painter-ordered polygons in screen coordinates, independent of Kivy."""
    if width<=0 or height<=0:
        return []
    basis=[project_xyz(p,yaw,elevation) for p in
           ((-1,-1,0),(WIDTH+1,-1,0),(-1,HEIGHT+1,0),
            (WIDTH+1,HEIGHT+1,0),(WIDTH/2,HEIGHT/2,3.6))]
    xmin=min(v[0] for v in basis);xmax=max(v[0] for v in basis)
    ymin=min(v[1] for v in basis);ymax=max(v[1] for v in basis)
    scale=min((width-18)/max(1,xmax-xmin),(height-18)/max(1,ymax-ymin))
    scale*=max(.4,min(3.0,zoom))
    cx=(xmin+xmax)*.5;cy=(ymin+ymax)*.5
    records=[]
    for face in scene.faces:
        projected=[project_xyz(p,yaw,elevation) for p in face.points]
        coords=tuple((width*.5+(u-cx)*scale+pan_x,
                      height*.5+(v-cy)*scale+pan_y) for u,v,_ in projected)
        depth=sum(d for _,_,d in projected)/len(projected)
        if not all(isfinite(n) for xy in coords for n in xy):
            continue
        record=(depth,coords,face.color,face.category)
        records.append(record+(face,) if include_face else record)
    records.sort(key=lambda t:t[0])
    return records
