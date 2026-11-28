"""Materials for WorldHouse's original textured 3D cutaway renderer.

All artwork is original/procedurally generated in tools/generate_texture_atlas.py.
One atlas avoids multiple OpenGL texture bindings on mid-range Android phones.
This module has no Kivy dependency, so its UV/material mapping is unit-testable.
"""
from __future__ import annotations
from math import floor, sqrt

ATLAS_COLUMNS = 4
ATLAS_ROWS = 4
ATLAS_NAMES = (
    "Oak", "Walnut", "Pine", "Bamboo",
    "Marble", "Mosaic", "Stone", "Terracotta",
    "Concrete", "Plaster", "Brick", "Wood",
    "Metal", "Fabric", "Grass", "Water",
)
ATLAS_INDEX = {name: divmod(i, ATLAS_COLUMNS) for i, name in enumerate(ATLAS_NAMES)}
QUALITY_PRESETS = ("Lite", "Balanced", "Detailed")
QUALITY_TEXTURE_CATEGORIES = {
    "Lite": frozenset(),
    "Balanced": frozenset(("floor", "wall", "ground", "terrain", "roof", "door")),
    "Detailed": frozenset(("floor", "wall", "ground", "terrain", "roof", "door",
                           "window", "furniture", "landscape")),
}
# Face budgets protect performance on inexpensive devices.
QUALITY_TEXTURE_LIMITS = {"Lite": 0, "Balanced": 1400, "Detailed": 3000}
QUALITY_ATLAS_SIZE = {"Lite": 0, "Balanced": 512, "Detailed": 1024}
HORIZONTAL_TILE = frozenset(("floor", "ground", "terrain", "roof"))

MATERIAL_ALIASES = {
    "Tatami": "Bamboo", "Shingle": "Wood", "Wood Shingle": "Wood",
    "Clay Tile": "Terracotta", "Thatched": "Grass", "Green Roof": "Grass",
    "Slate": "Stone", "Flat": "Concrete", "Panel": "Wood",
    "Adobe": "Plaster", "Stucco": "Plaster", "Timber Frame": "Wood",
    "Stone Path": "Stone", "Path": "Stone", "Deck": "Wood",
    "Patio": "Stone", "Garden Bed": "Grass", "Shrub": "Grass",
    "Tree": "Grass", "Flower Bed": "Grass", "Fence": "Wood",
    "Kitchen Counter": "Wood", "Island": "Wood",
    "Plank": "Wood", "Roof": "Stone", "Water": "Water",
    "Glass": "Water", "Rug": "Fabric", "Plant": "Grass",
}


def resolve_material(name):
    if name in ATLAS_INDEX:
        return name
    return MATERIAL_ALIASES.get(name, "Concrete")


def uv_rect(material, margin=.013):
    """Atlas UV range in OpenGL's bottom-up (u,v) coordinate system.

    Each atlas tile contains its own edge padding, insetting prevents bleeding
    from the adjacent tile when Bilinear filtering is enabled.
    """
    row, col = ATLAS_INDEX[resolve_material(material)]
    ux = 1.0 / ATLAS_COLUMNS
    vy = 1.0 / ATLAS_ROWS
    inset_u = margin * ux
    inset_v = margin * vy
    return (col * ux + inset_u,
            1 - (row+1) * vy + inset_v,
            (col+1) * ux - inset_u,
            1 - row * vy - inset_v)


def uv_coords(points, material):
    """Map each 3D triangle/quad face onto a tile of the material atlas."""
    if len(points) not in (3, 4):
        raise ValueError("A projected polygon must have 3 or 4 corners")
    # For a face use the two largest dimensions as UV plane; a wall will use
    # its horizontal and Z coordinates, while a floor uses X/Y.
    axes = []
    for axis in range(3):
        nums = [float(p[axis]) for p in points]
        axes.append((max(nums) - min(nums), axis))
    selected = sorted(axes, reverse=True)[:2]
    dim_u = selected[0][1]
    dim_v = selected[1][1]
    uvals = [p[dim_u] for p in points]
    vvals = [p[dim_v] for p in points]
    umin, umax = min(uvals), max(uvals)
    vmin, vmax = min(vvals), max(vvals)
    u0,v0,u1,v1 = uv_rect(material)
    out = []
    for p in points:
        unit_u = (p[dim_u]-umin)/(umax-umin) if umax>umin else .5
        unit_v = (p[dim_v]-vmin)/(vmax-vmin) if vmax>vmin else .5
        out.append((u0+unit_u*(u1-u0),v0+unit_v*(v1-v0)))
    return tuple(out)


def _centroid(face):
    count = len(face.points)
    return tuple(sum(p[i] for p in face.points)/count for i in range(3))


def color_rgb(hex_color):
    value = hex_color.lstrip("#")
    return tuple(int(value[i:i+2], 16)/255.0 for i in (0,2,4))


def material_for_face(face, house):
    """Resolve a render material from scene category, and grid placement.

    This avoids adding texture data to the house JSON format: saved homes from
    earlier versions remain loadable and their materials are inferred.
    """
    cat = face.category
    x,y,z = _centroid(face)
    cell = f"{floor(x)},{floor(y)}"
    layer = house.layer
    if cat == "floor":
        return resolve_material(layer["floors"].get(cell,house.floor_material))
    if cat == "wall":
        return resolve_material(house.wall_material)
    if cat == "roof":
        return resolve_material(house.roof_material)
    if cat == "ground":
        return "Grass"
    if cat == "terrain":
        return resolve_material(layer["terrain"].get(cell,"Grass"))
    if cat == "door":
        return "Wood"
    if cat == "window":
        return "Water"
    if cat == "landscape":
        # Coarse distinction between foliage and bark/soil components.
        r,g,b = color_rgb(face.color)
        return "Wood" if (r>g and r>b) else "Grass"
    if cat == "furniture":
        # Approximate the nearest furniture center and use its surface class.
        best = None
        best_d = 1e6
        for ob in layer["objects"]:
            dx=x-(ob.get("x",-100)+.5)
            dy=y-(ob.get("y",-100)+.5)
            dist=dx*dx+dy*dy
            if dist < best_d:
                best=ob
                best_d=dist
        if best is not None and best_d<4.5:
            kind=best.get("kind","")
            if kind in ("Sofa","Armchair","Bed","Rug","Chair"):
                return "Fabric"
            if kind in ("Stairs","Bookshelf","Wardrobe","Dining Table",
                         "Side Table","Desk","Kitchen Counter","Island","Fireplace"):
                return "Wood"
            if kind in ("Refrigerator","Stove","Sink","Bathtub",
                         "Shower","Toilet","Lamp"):
                return "Metal"
            if kind in ("Tree","Plant"):
                return "Grass"
        return "Fabric"
    return "Concrete"


def face_brightness(face):
    """Simple fixed-direction Lambertian shade on original polygon normals."""
    points=face.points
    if len(points)<3:
        return .85
    a,b,c=points[:3]
    v=(b[0]-a[0],b[1]-a[1],b[2]-a[2])
    w=(c[0]-a[0],c[1]-a[1],c[2]-a[2])
    n=(v[1]*w[2]-v[2]*w[1],v[2]*w[0]-v[0]*w[2],v[0]*w[1]-v[1]*w[0])
    mag=sqrt(sum(t*t for t in n))
    if mag<1e-7:
        return .89
    # Two-sided diffuse because imported models may have reversed winding.
    sun=(-.35,.46,.81)
    light=abs(sum(i*j for i,j in zip(n,sun)) / mag)
    return .57+.42*light


def tint_for_face(face):
    """Multiply original palette colors into predominantly neutral textures."""
    brightness=face_brightness(face)
    if face.category in ("floor","wall","roof","terrain","ground"):
        return (brightness, brightness, brightness, 1.0)
    rgb=color_rgb(face.color)
    return tuple(min(1.0,(.55+.44*v)*brightness) for v in rgb)+(1.0,)
