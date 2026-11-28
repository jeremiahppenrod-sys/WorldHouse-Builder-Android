"""Platform-independent build mode engine (only the Python standard library).

Game project files contain only original house-building data, not executable code.
"""
from __future__ import annotations

from copy import deepcopy
import json
from pathlib import Path

from world_styles import REGIONS, PALETTES, FLOOR_TYPES, WALL_TYPES, ROOF_TYPES, LAYOUT_TYPES, FURNITURE_TYPES, OUTDOOR_TYPES

WIDTH, HEIGHT = 28, 18
MAX_LEVELS = 3
GAME_VERSION = '0.2.0-android'


def new_layer():
    return {'floors': {}, 'terrain': {}, 'edges': {}, 'objects': []}


def cell_key(x: int, y: int) -> str:
    return f'{x},{y}'


def edge_key(x: int, y: int, orientation: str) -> str:
    return f'{orientation}:{x}:{y}'


def inside(x, y):
    return 0 <= x < WIDTH and 0 <= y < HEIGHT


def line_cells(x0, y0, x1, y1):
    """Bresenham line for continuous finger strokes even when events are sparse."""
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    error = dx + dy
    while True:
        if inside(x0, y0):
            yield x0, y0
        if x0 == x1 and y0 == y1:
            break
        twice = 2 * error
        if twice >= dy:
            error += dy
            x0 += sx
        if twice <= dx:
            error += dx
            y0 += sy


class House:
    def __init__(self):
        self.levels = [new_layer() for _ in range(MAX_LEVELS)]
        self.level = 0
        self.region = REGIONS[2][0]
        self.palette = 'Nordic Mist'
        self.floor_material = 'Oak'
        self.wall_material = 'Wood'
        self.roof_material = 'Metal'
        self.layout = 'Cottage'
        self.house_name = 'My WorldHouse'
        self.history = []
        self.future = []
        self.new_layout('Cottage')
        self.history.clear()
        self.future.clear()

    @property
    def layer(self):
        return self.levels[self.level]

    def state(self):
        return {'format': 'worldhouse-mobile', 'version': GAME_VERSION, 'width': WIDTH, 'height': HEIGHT,
                'house_name': self.house_name, 'region': self.region, 'palette': self.palette,
                'floor_material': self.floor_material, 'wall_material': self.wall_material,
                'roof_material': self.roof_material, 'layout': self.layout,
                'level': self.level, 'levels': deepcopy(self.levels)}

    def snapshot(self):
        self.history.append(self.state())
        del self.history[:-45]
        self.future.clear()

    def undo(self):
        if not self.history:
            return False
        self.future.append(self.state())
        self._apply_state(self.history.pop())
        return True

    def redo(self):
        if not self.future:
            return False
        self.history.append(self.state())
        self._apply_state(self.future.pop())
        return True

    def _apply_state(self, data):
        if data.get('format') != 'worldhouse-mobile' or data.get('width') != WIDTH or data.get('height') != HEIGHT:
            raise ValueError('Unsupported WorldHouse mobile save file')
        if not isinstance(data.get('levels'), list) or len(data['levels']) != MAX_LEVELS:
            raise ValueError('Invalid floor count in save file')
        for layer in data['levels']:
            if not isinstance(layer, dict) or not all(isinstance(layer.get(k), dict) for k in ('floors', 'terrain', 'edges')) or not isinstance(layer.get('objects'), list):
                raise ValueError('Invalid floor data in save file')
        self.levels = deepcopy(data['levels'])
        self.level = max(0, min(MAX_LEVELS - 1, int(data.get('level', 0))))
        self.house_name = str(data.get('house_name', 'My WorldHouse'))[:80]
        self.region = data.get('region', REGIONS[2][0]) if data.get('region') in [r[0] for r in REGIONS] else REGIONS[2][0]
        self.palette = data.get('palette', 'Nordic Mist') if data.get('palette') in PALETTES else 'Nordic Mist'
        self.floor_material = data.get('floor_material', 'Oak') if data.get('floor_material') in FLOOR_TYPES else 'Oak'
        self.wall_material = data.get('wall_material', 'Wood') if data.get('wall_material') in WALL_TYPES else 'Wood'
        self.roof_material = data.get('roof_material', 'Metal') if data.get('roof_material') in ROOF_TYPES else 'Metal'
        self.layout = data.get('layout', 'Cottage') if data.get('layout') in LAYOUT_TYPES else 'Cottage'

    def save(self, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(self.state(), indent=2, ensure_ascii=False), encoding='utf-8')

    def load(self, path):
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        self._apply_state(data)
        self.history.clear()
        self.future.clear()

    def set_region(self, region):
        for title, floor, wall, roof, layout, palette in REGIONS:
            if region == title:
                self.region = title
                self.floor_material = floor if floor in FLOOR_TYPES else 'Oak'
                self.wall_material = wall if wall in WALL_TYPES else 'Wood'
                self.roof_material = roof if roof in ROOF_TYPES else 'Metal'
                self.layout = layout if layout in LAYOUT_TYPES else 'Cottage'
                self.palette = palette if palette in PALETTES else 'Nordic Mist'
                return
        raise ValueError('Unknown region')

    def new_layout(self, name, level=None):
        """Make editable starter walls/floors in one of 12 layout geometries.

        A regional preset suggests materials, not a historically authentic plan.
        """
        if name not in LAYOUT_TYPES and name != 'Blank':
            raise ValueError('Unknown layout')
        index = self.level if level is None else max(0, min(MAX_LEVELS-1, level))
        self.levels[index] = new_layer()
        layer = self.levels[index]
        self.layout = name if name != 'Blank' else 'Studio'
        if name == 'Blank':
            return
        if name in ('Ranch', 'Longhouse'):
            rects = [(2, 5, 25, 12)]
        elif name in ('Compact', 'Studio'):
            rects = [(8, 4, 20, 14)]
        elif name == 'Row House':
            rects = [(9, 2, 19, 16)]
        elif name in ('Villa', 'Chalet'):
            rects = [(4, 3, 24, 15)]
        elif name == 'Cabin':
            rects = [(6, 5, 22, 14)]
        elif name == 'L-Shaped':
            rects = [(4, 3, 23, 9), (4, 9, 13, 16)]
        elif name == 'U-Shaped':
            rects = [(3, 3, 11, 16), (11, 11, 18, 16), (18, 3, 25, 16)]
        elif name == 'Courtyard':
            rects = [(3, 3, 11, 15), (11, 3, 18, 8), (11, 11, 18, 15), (18, 3, 25, 15)]
        else:
            rects = [(5, 3, 23, 14)]
        occupied = set()
        for x0, y0, x1, y1 in rects:
            for x in range(x0, x1):
                for y in range(y0, y1):
                    occupied.add((x, y))
                    layer['floors'][cell_key(x, y)] = self.floor_material
        # Derive only external boundary edges from floor occupancy.
        for x, y in occupied:
            for dx, dy, ori, ex, ey in [(0, 1, 'H', x, y+1), (0, -1, 'H', x, y),
                                       (-1, 0, 'V', x, y), (1, 0, 'V', x+1, y)]:
                if (x+dx, y+dy) not in occupied:
                    layer['edges'][edge_key(ex, ey, ori)] = ['wall', self.wall_material]
        # Internal room divisions + internal passage at center.
        if name not in ('Studio', 'Compact'):
            middle = min(x for x, _ in occupied) + (max(x for x, _ in occupied) - min(x for x, _ in occupied)) // 2
            spans = sorted(y for x, y in occupied if x == middle and (x+1, y) in occupied)
            if len(spans) >= 5:
                for y in spans:
                    layer['edges'][edge_key(middle+1, y, 'V')] = ['wall', self.wall_material]
                layer['edges'][edge_key(middle+1, spans[len(spans)//2], 'V')] = ['door', self.wall_material]
        # Entrance facing south, window edges facing north.
        edge_candidates = [key for key, value in layer['edges'].items() if key.startswith('H:')]
        if edge_candidates:
            # Each H-edge coordinate is explicit, so choose an accessible low front edge.
            south = sorted(edge_candidates, key=lambda k: (int(k.split(':')[2]), abs(int(k.split(':')[1])-WIDTH//2)))
            layer['edges'][south[0]] = ['door', self.wall_material]
            north = sorted(edge_candidates, key=lambda k: (-int(k.split(':')[2]), abs(int(k.split(':')[1])-WIDTH//2)))
            for k in north[1:4]:
                layer['edges'][k] = ['window', self.wall_material]

    def place(self, mode, x, y, value=None, edge=None):
        """Place/paint one thing. Edge is (horizontal|vertical, gx, gy)."""
        if not inside(x, y):
            return False
        layer = self.layer
        key = cell_key(x, y)
        if mode == 'Floor':
            if value not in FLOOR_TYPES:
                return False
            layer['floors'][key] = value
        elif mode == 'Yard':
            if value not in OUTDOOR_TYPES:
                return False
            layer['terrain'][key] = value
        elif mode in ('Wall', 'Door', 'Window'):
            if edge is None:
                return False
            ori, ex, ey = edge
            if (ori == 'H' and not (0 <= ex < WIDTH and 0 <= ey <= HEIGHT)) or (ori == 'V' and not (0 <= ex <= WIDTH and 0 <= ey < HEIGHT)):
                return False
            layer['edges'][edge_key(ex, ey, ori)] = [mode.lower(), self.wall_material]
        elif mode == 'Furniture':
            if value not in FURNITURE_TYPES:
                return False
            # Tapping an occupied cell selects/replaces rather than stacking items.
            layer['objects'] = [ob for ob in layer['objects'] if (ob['x'], ob['y']) != (x, y)]
            layer['objects'].append({'kind': value, 'x': x, 'y': y, 'r': 0})
        elif mode == 'Erase':
            for i in range(len(layer['objects'])-1, -1, -1):
                if layer['objects'][i]['x'] == x and layer['objects'][i]['y'] == y:
                    del layer['objects'][i]
                    return True
            if edge:
                ori, ex, ey = edge
                keyedge = edge_key(ex, ey, ori)
                if keyedge in layer['edges']:
                    del layer['edges'][keyedge]
                    return True
            if key in layer['floors']:
                del layer['floors'][key]
            elif key in layer['terrain']:
                del layer['terrain'][key]
            else:
                return False
        else:
            return False
        return True

    def object_at(self, x, y):
        for ob in reversed(self.layer['objects']):
            if ob['x'] == x and ob['y'] == y:
                return ob
        return None

    def move_object(self, obj, x, y):
        if obj is None or not inside(x, y):
            return False
        other = self.object_at(x, y)
        if other is not None and other is not obj:
            return False
        obj['x'], obj['y'] = x, y
        return True

    def rotate_object(self, obj):
        if obj is None:
            return False
        obj['r'] = (int(obj.get('r', 0)) + 90) % 360
        return True


def export_svg(house: House, file_path: str):
    """A lightweight shareable picture of the current level, no image assets needed."""
    import html
    cell = 30
    p = PALETTES[house.palette]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH * cell}" height="{HEIGHT * cell}" viewBox="0 0 {WIDTH*cell} {HEIGHT*cell}">',
             f'<rect width="100%" height="100%" fill="{p["terrain"]}"/>']
    for key, value in house.layer['terrain'].items():
        try:
            x, y = (int(v) for v in key.split(','))
            if inside(x, y):
                fill = '#85a574' if value in ('Grass','Shrub','Garden Bed','Tree') else '#b5a792'
                parts.append(f'<rect x="{x*cell}" y="{(HEIGHT-1-y)*cell}" width="{cell}" height="{cell}" fill="{fill}"/>')
        except (ValueError, TypeError):
            continue
    for key, value in house.layer['floors'].items():
        try:
            x, y = (int(v) for v in key.split(','))
            if inside(x, y):
                parts.append(f'<rect x="{x*cell}" y="{(HEIGHT-1-y)*cell}" width="{cell}" height="{cell}" fill="{p["floor"]}" stroke="#ffffff" stroke-opacity=".25"/>')
        except (ValueError, TypeError):
            continue
    for key, v in house.layer['edges'].items():
        try:
            ori, x, y = key.split(':')
            x, y = int(x), int(y)
            mode = v[0]
            if ori == 'H':
                x1, y1, x2, y2 = x*cell, (HEIGHT-y)*cell, (x+1)*cell, (HEIGHT-y)*cell
            elif ori == 'V':
                x1, y1, x2, y2 = x*cell, (HEIGHT-y)*cell, x*cell, (HEIGHT-y-1)*cell
            else:
                continue
            color = '#205d82' if mode == 'window' else '#9c6248' if mode == 'door' else '#344452'
            parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{7 if mode=="wall" else 4}"/>')
        except (ValueError, IndexError, TypeError):
            continue
    for ob in house.layer['objects']:
        if not inside(ob.get('x', -1), ob.get('y', -1)):
            continue
        x, y = ob['x']*cell, (HEIGHT-1-ob['y'])*cell
        parts.append(f'<rect x="{x+3}" y="{y+3}" width="24" height="24" rx="4" fill="{p["fabric"]}"/>')
        parts.append(f'<text x="{x+15}" y="{y+19}" font-size="11" fill="#15222e" text-anchor="middle" font-family="sans-serif">{html.escape(str(ob["kind"])[:2].upper())}</text>')
    parts.append('</svg>')
    Path(file_path).write_text('\n'.join(parts), encoding='utf-8')