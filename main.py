"""WorldHouse Builder Mobile — touch-first, 100% Python game logic and vector graphics.

Requires Kivy on desktop; Buildozer packages the same app as an Android APK.
No textures, game sprites, web requests, accounts, or device permissions.
"""
from __future__ import annotations

import math
from pathlib import Path

from kivy.app import App
from kivy.config import Config
from kivy.core.text import Label as TextureLabel
from kivy.core.window import Window
from kivy.graphics import (Color, Ellipse, Line, Rectangle, RoundedRectangle,
                           Triangle, Quad, StencilPush, StencilUse,
                           StencilUnUse, StencilPop)
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.spinner import Spinner
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget

from tutorial_content import hint_for
from tutorial_player import WalkthroughPopup
from worldhouse_3d import build_scene, project_faces
from visual_renderer import TexturedSceneRenderer
from graphics_materials import QUALITY_PRESETS

from house_model import House, WIDTH, HEIGHT, MAX_LEVELS, cell_key, edge_key, inside, line_cells, export_svg
from world_styles import REGIONS, PALETTES, FLOOR_TYPES, WALL_TYPES, ROOF_TYPES, LAYOUT_TYPES, FURNITURE_TYPES, OUTDOOR_TYPES, STYLE_COUNT

Config.set('graphics', 'minimum_width', '320')
Config.set('graphics', 'minimum_height', '260')

BG = '#101925'
DARK = '#172837'
PANEL = '#1d3445'
ACTIVE = '#278b87'
FG = '#edf6f4'
MUTED = '#aec3ca'


def rgba(color, alpha=1.0):
    color = color.lstrip('#')
    return tuple(int(color[i:i+2], 16)/255 for i in (0, 2, 4)) + (alpha,)


def mix(one, two, weight=.5):
    a, b = rgba(one), rgba(two)
    c = [(a[i]*(1-weight)+b[i]*weight) for i in range(3)]
    return tuple(c) + (1.0,)


def color_for_floor(material, palette):
    palette_base = PALETTES[palette]['floor']
    base_colors = {
        'Oak': '#bd9870', 'Walnut': '#82634d', 'Pine': '#d3b07f', 'Bamboo': '#dabd81',
        'Tatami': '#c9c69e', 'Stone': '#aeb2ae', 'Terracotta': '#c67b5f',
        'Mosaic': '#91b5b8', 'Concrete': '#b3b8b7', 'Marble': '#e3e0d6'}
    return mix(palette_base, base_colors.get(material, palette_base), .62)


def terrain_color(name, p):
    return rgba({'Grass':'#79ae77', 'Path':'#c4b395', 'Stone Path':'#abb5ad',
                 'Deck':'#a17e61', 'Patio':'#b0ada0', 'Water':'#579ab4',
                 'Flower Bed':'#ab7e9e', 'Tree':'#579d62', 'Shrub':'#6aaf79',
                 'Fence':'#9e876a', 'Garden Bed':'#816c4c'}.get(name, p['terrain']))


class HouseCanvas(Widget):
    """Everything here is drawn using Kivy lines, rectangles and circles."""
    def __init__(self, editor, **kwargs):
        super().__init__(**kwargs)
        self.editor = editor
        self.drag_preview = None
        self.touch_last = None
        self.held_object = None
        self.is_panning = False
        self.draw_labels = True
        self.renderer3d = TexturedSceneRenderer()
        self._scene3d = None
        self._scene3d_key = None
        self.bind(pos=lambda *_: self.redraw(), size=lambda *_: self.redraw())

    def geometry(self):
        unit = max(1, min((self.width - dp(10)) / WIDTH, (self.height - dp(10)) / HEIGHT))
        unit *= self.editor.zoom
        ox = self.x + (self.width - WIDTH*unit) / 2 + self.editor.pan_x
        oy = self.y + (self.height - HEIGHT*unit) / 2 + self.editor.pan_y
        return ox, oy, unit

    def get_location(self, sx, sy):
        ox, oy, unit = self.geometry()
        fx, fy = (sx-ox)/unit, (sy-oy)/unit
        x, y = math.floor(fx), math.floor(fy)
        if not inside(x, y):
            return None
        fractional_x, fractional_y = fx-x, fy-y
        edge_dists = [(fractional_y, ('H', x, y)), (1-fractional_y, ('H', x, y+1)),
                      (fractional_x, ('V', x, y)), (1-fractional_x, ('V', x+1, y))]
        nearest_edge = min(edge_dists, key=lambda item: item[0])[1]
        return x, y, nearest_edge

    def draw_text(self, txt, x, y, size, color=FG, font_size=11):
        label = TextureLabel(text=txt, font_size=dp(font_size), bold=True,
                             color=rgba(color), halign='center')
        label.refresh()
        if label.texture:
            Color(1,1,1,1)
            Rectangle(texture=label.texture, pos=(x+(size-label.texture.size[0])/2,
                                                  y+(size-label.texture.size[1])/2),
                      size=label.texture.size)

    def draw_object(self, ob, x, y, unit, p, selected=False):
        kind = str(ob.get('kind', 'Chair'))
        rotation = ob.get('r', 0)
        pad = max(1.2, unit*.11)
        x, y = x + pad, y + pad
        s = unit - pad * 2
        fill = rgba(p['fabric'])
        if kind in ('Plant','Tree'):
            fill = rgba('#4e9c6c')
        elif kind in ('Kitchen Counter','Island','Stove','Refrigerator','Sink'):
            fill = rgba('#a1acb2')
        elif kind in ('Toilet','Bathtub','Shower'):
            fill = rgba('#dfe7e6')
        elif kind in ('Lamp','Fireplace'):
            fill = rgba('#dbb46e')
        elif kind in ('Television','Bookshelf'):
            fill = rgba('#526d79')
        Color(0.05,0.13,0.18,.35)
        RoundedRectangle(pos=(x+1,y-1),size=(s,s),radius=[max(2,unit*.10)])
        Color(*fill)
        RoundedRectangle(pos=(x,y), size=(s,s), radius=[max(2,unit*.10)])
        if kind in ('Bed','Sofa','Armchair'):
            Color(*rgba(p['trim']))
            if rotation in (0, 180):
                Rectangle(pos=(x+2,y+s*.70),size=(s-4,s*.19))
            else:
                Rectangle(pos=(x+s*.70,y+2),size=(s*.19,s-4))
        elif kind in ('Dining Table','Side Table'):
            Color(*rgba(p['trim']))
            Ellipse(pos=(x+s*.20,y+s*.20),size=(s*.60,s*.60))
        elif kind in ('Tree','Plant'):
            Color(*rgba('#2c7455'))
            Ellipse(pos=(x+s*.17,y+s*.17),size=(s*.66,s*.66))
        elif kind in ('Bathtub','Toilet','Sink'):
            Color(*rgba('#9bcbd2'))
            Ellipse(pos=(x+s*.20,y+s*.20),size=(s*.60,s*.60))
        elif kind in ('Rug',):
            Color(*rgba(p['accent']))
            Line(rounded_rectangle=(x+s*.16,y+s*.16,s*.68,s*.68,s*.08),width=1)
        elif kind in ('Stairs',):
            Color(*rgba('#f4ede0'))
            for i in range(3):
                Line(points=(x+s*.15,y+s*(.25+i*.19),x+s*.85,y+s*(.25+i*.19)),width=1)
        if unit >= dp(14):
            initials = ''.join(word[0] for word in kind.split()[:2]).upper()
            self.draw_text(initials, x, y, s, '#112736', font_size=max(8, min(11, s*.43/dp(1))))
        if selected:
            Color(*rgba('#4ee3c8'))
            Line(rectangle=(x-1,y-1,s+2,s+2),width=dp(1.7))

    def redraw_3d(self):
        """Project original 3D metre-scale mesh faces with movable camera."""
        editor = self.editor
        # Cache world geometry between camera movements. Rebuild only after
        # editing, changing floors/styles, toggling roofs or crossing the
        # near-wall orientation used for the cutaway.
        model_key = (editor.scene_revision, editor.house.level,
                     editor.house.palette, editor.house.wall_material,
                     editor.house.floor_material, editor.house.roof_material,
                     editor.roof_visible, int(editor.camera_yaw // 90))
        if model_key != self._scene3d_key:
            self._scene3d = build_scene(editor.house, editor.camera_yaw,
                                        editor.roof_visible)
            self._scene3d_key = model_key
        shapes = project_faces(self._scene3d, self.width, self.height,
            yaw=editor.camera_yaw, elevation=editor.camera_elevation,
            zoom=editor.zoom, pan_x=editor.pan_x, pan_y=editor.pan_y,
            include_face=True)
        self.canvas.clear()
        with self.canvas:
            StencilPush()
            Rectangle(pos=self.pos, size=self.size)
            StencilUse()
            Color(*rgba('#9cb8c9'))
            Rectangle(pos=self.pos, size=self.size)
            # Shared atlas + GPU triangle meshes, with plain colored geometry
            # for Lite devices or when texture assets are unavailable.
            self.renderer3d.draw(shapes, editor.house, self.x, self.y,
                                 editor.graphics_quality)
            StencilUnUse()
            Rectangle(pos=self.pos, size=self.size)
            StencilPop()

    def redraw(self):
        if self.editor.view3d:
            self.redraw_3d()
            return
        h = self.editor.house
        p = PALETTES[h.palette]
        layer = h.layer
        ox, oy, u = self.geometry()
        self.canvas.clear()
        with self.canvas:
            Color(*rgba(BG))
            Rectangle(pos=self.pos, size=self.size)
            # Yard/base
            Color(*rgba(p['terrain']))
            Rectangle(pos=(ox,oy),size=(WIDTH*u,HEIGHT*u))
            for key, kind in layer['terrain'].items():
                try:
                    x,y = (int(v) for v in key.split(','))
                except (ValueError, AttributeError):
                    continue
                if not inside(x,y):
                    continue
                Color(*terrain_color(kind, p))
                Rectangle(pos=(ox+x*u,oy+y*u),size=(u,u))
                if kind in ('Flower Bed','Shrub','Garden Bed','Tree') and u>dp(8):
                    Color(*rgba('#e6b6ad' if kind=='Flower Bed' else '#377c4b'))
                    Ellipse(pos=(ox+x*u+u*.18,oy+y*u+u*.18),size=(u*.64,u*.64))
                elif kind == 'Water':
                    Color(*rgba('#d0eef0',.5))
                    Line(ellipse=(ox+x*u+u*.2,oy+y*u+u*.25,u*.60,u*.50), width=1)
            # Materials: each different source has a visibly different base tint and pattern.
            for key, mat in layer['floors'].items():
                try:
                    x,y = (int(v) for v in key.split(','))
                except (ValueError, AttributeError):
                    continue
                if not inside(x,y):
                    continue
                px, py = ox+x*u, oy+y*u
                Color(*color_for_floor(mat,h.palette))
                Rectangle(pos=(px,py),size=(u,u))
                if u > dp(10):
                    Color(0.17,0.19,0.20,.13)
                    if mat in ('Oak','Walnut','Pine','Bamboo'):
                        Line(points=(px+u*.07,py+u*.5,px+u*.93,py+u*.5),width=.5)
                    elif mat in ('Marble','Mosaic','Stone','Terracotta'):
                        Line(points=(px,py,px+u,py+u),width=.5)
            if self.editor.show_grid:
                Color(1,1,1,.12)
                for i in range(WIDTH+1):
                    Line(points=(ox+i*u,oy,ox+i*u,oy+HEIGHT*u),width=.6)
                for j in range(HEIGHT+1):
                    Line(points=(ox,oy+j*u,ox+WIDTH*u,oy+j*u),width=.6)
            # Individual edge placement allows walls, doors and windows.
            for key, info in layer['edges'].items():
                try:
                    ori, x, y = key.split(':')
                    x, y = int(x), int(y)
                    kind = info[0]
                except (ValueError, IndexError, TypeError):
                    continue
                if ori == 'H':
                    x1,y1,x2,y2 = ox+x*u,oy+y*u,ox+(x+1)*u,oy+y*u
                elif ori == 'V':
                    x1,y1,x2,y2 = ox+x*u,oy+y*u,ox+x*u,oy+(y+1)*u
                else:
                    continue
                if kind == 'door':
                    Color(*rgba('#e2b077'))
                    Line(points=(x1,y1,x2,y2),width=max(2,u*.15))
                    Color(*rgba('#fff5db'))
                    Line(points=(x1,y1,x1+(x2-x1)*.33,y1+(y2-y1)*.33),width=max(1,u*.09))
                elif kind == 'window':
                    Color(*rgba('#e1f5f8'))
                    Line(points=(x1,y1,x2,y2),width=max(3,u*.27))
                    Color(*rgba('#3992ac'))
                    Line(points=(x1,y1,x2,y2),width=max(1.7,u*.12))
                else:
                    Color(*rgba('#182936'))
                    Line(points=(x1,y1,x2,y2),width=max(3,u*.28))
                    Color(*rgba(p['trim']))
                    Line(points=(x1,y1,x2,y2),width=max(1.5,u*.11))
            for ob in layer['objects']:
                x,y = ob.get('x',-100),ob.get('y',-100)
                if inside(x,y):
                    self.draw_object(ob,ox+x*u,oy+y*u,u,p,ob is self.editor.selected_object)
            if self.editor.roof_visible:
                Color(*rgba(p['roof'],.75))
                for key in layer['floors']:
                    try:
                        x,y = (int(v) for v in key.split(','))
                    except (ValueError, AttributeError):
                        continue
                    if inside(x,y):
                        Rectangle(pos=(ox+x*u,oy+y*u),size=(u,u))
                if u>dp(10):
                    Color(1,1,1,.25)
                    Line(points=(ox,oy+HEIGHT*u*.5,ox+WIDTH*u,oy+HEIGHT*u*.5),width=dp(1.5))
            if self.drag_preview is not None:
                location = self.get_location(*self.drag_preview)
                if location:
                    x,y,_ = location
                    Color(*rgba('#53e1cb',.55))
                    RoundedRectangle(pos=(ox+x*u,oy+y*u),size=(u,u),radius=[2])
            Color(*rgba('#d4e4e3',.7))
            Line(rectangle=(ox,oy,WIDTH*u,HEIGHT*u),width=dp(1.5))

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        app = self.editor
        if app.view3d:
            self.touch_last = touch.pos
            touch.grab(self)
            return True
        location = self.get_location(*touch.pos)
        if app.mode == 'Pan':
            self.is_panning = True
            self.touch_last = touch.pos
            touch.grab(self)
            return True
        if location is None:
            return True
        x,y,edge = location
        app.house.snapshot()
        self.held_object = None
        if app.mode == 'Move':
            self.held_object = app.house.object_at(x,y)
            app.selected_object = self.held_object
        else:
            app.paint(x,y,edge)
            if app.mode == 'Furniture':
                self.held_object = app.house.object_at(x,y)
        self.touch_last = (x,y)
        touch.grab(self)
        self.redraw()
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return super().on_touch_move(touch)
        app = self.editor
        if app.view3d:
            if self.touch_last is not None:
                dx = touch.x-self.touch_last[0]
                dy = touch.y-self.touch_last[1]
                app.camera_yaw = (app.camera_yaw + dx*.46) % 360
                app.camera_elevation = max(18, min(75, app.camera_elevation + dy*.32))
                self.touch_last = touch.pos
                self.redraw()
            return True
        if self.is_panning:
            app.pan_x += touch.x - self.touch_last[0]
            app.pan_y += touch.y - self.touch_last[1]
            self.touch_last = touch.pos
            self.redraw()
            return True
        location = self.get_location(*touch.pos)
        if location is None:
            return True
        x,y,edge = location
        if self.held_object is not None:
            if app.house.move_object(self.held_object,x,y):
                app.scene_revision += 1
        elif app.mode not in ('Move','Furniture'):
            if self.touch_last:
                for cx,cy in line_cells(self.touch_last[0],self.touch_last[1],x,y):
                    app.paint(cx,cy,edge)
            else:
                app.paint(x,y,edge)
        self.touch_last = (x,y)
        self.redraw()
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return super().on_touch_up(touch)
        touch.ungrab(self)
        if self.editor.view3d:
            self.touch_last = None
            self.editor.update_status()
            return True
        self.is_panning = False
        self.held_object = None
        self.touch_last = None
        self.editor.update_status()
        self.redraw()
        return True


class DragTile(Button):
    """Touch an item to select it or drag directly from the palette onto the house."""
    def __init__(self, editor, name, **kwargs):
        super().__init__(**kwargs)
        self.editor = editor
        self.name = name
        self._started = None
        self._is_dragging = False

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return super().on_touch_down(touch)
        self.editor.select_item(self.name, refresh=False)
        self._started = touch.pos
        self._is_dragging = False
        touch.grab(self)
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is not self:
            return super().on_touch_move(touch)
        if self._started and (touch.x-self._started[0])**2+(touch.y-self._started[1])**2 > dp(9)**2:
            self._is_dragging = True
        if self._is_dragging:
            self.editor.board.drag_preview = touch.pos
            self.editor.board.redraw()
        return True

    def on_touch_up(self, touch):
        if touch.grab_current is not self:
            return super().on_touch_up(touch)
        touch.ungrab(self)
        if self._is_dragging and self.editor.board.collide_point(*touch.pos):
            loc = self.editor.board.get_location(*touch.pos)
            if loc:
                x,y,edge = loc
                self.editor.house.snapshot()
                self.editor.paint(x,y,edge)
                if self.editor.mode == 'Furniture':
                    self.editor.selected_object = self.editor.house.object_at(x,y)
        self.editor.board.drag_preview = None
        self.editor.refresh_palette()
        self.editor.board.redraw()
        self.editor.update_status()
        return True


class WorldHouseAndroid(App):
    title = 'WorldHouse Builder'

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.house = House()
        self.mode = 'Floor'
        self.item = 'Oak'
        self.zoom = 1.0
        self.pan_x = 0.0
        self.pan_y = 0.0
        self.show_grid = True
        self.roof_visible = False
        self.view3d = False
        self.camera_yaw = 40.0
        self.camera_elevation = 36.0
        self.graphics_quality = 'Balanced'
        self.scene_revision = 0
        self.selected_object = None
        self.page = 0
        self.picker = {}
        self.style_spinners = {}
        self.status = None
        self.hint_label = None
        self.hints_enabled = True

    def button(self, text, action, width=82, active=False):
        b = Button(text=text, font_size=dp(13), bold=True,
                   background_normal='', background_down='',
                   background_color=rgba(ACTIVE if active else PANEL),
                   color=rgba(FG), size_hint=(None,1), width=dp(width))
        b.bind(on_release=lambda *_: action())
        return b

    def add_row(self, parent, height, scroll=False):
        row = BoxLayout(size_hint_y=None,height=dp(height),orientation='horizontal',spacing=dp(4),padding=(dp(4),dp(4)))
        if scroll:
            viewport = ScrollView(size_hint_y=None,height=dp(height),do_scroll_x=True,do_scroll_y=False,bar_width=dp(3))
            row.size_hint_x = None
            row.bind(minimum_width=row.setter('width'))
            viewport.add_widget(row)
            parent.add_widget(viewport)
        else:
            parent.add_widget(row)
        return row

    def build(self):
        Window.clearcolor = rgba(BG)
        self.save_file = Path(self.user_data_dir)/'worldhouse_autosave.json'
        self.svg_file = Path(self.user_data_dir)/'worldhouse_plan.svg'
        base = BoxLayout(orientation='vertical',spacing=dp(3),padding=(dp(4),dp(3)))
        nav = self.add_row(base,49,scroll=True)
        nav.add_widget(Label(text='[b]WORLDHOUSE[/b]',markup=True,size_hint=(None,1),width=dp(125),font_size=dp(16),color=rgba('#64dacc')))
        for title,fn,width in [('New',self.new_project,58),('Save',self.save,62),('Load',self.load,62),
                               ('Undo',self.undo,60),('Redo',self.redo,60),('SVG',self.export,57)]:
            nav.add_widget(self.button(title,fn,width))
        nav.add_widget(self.button('Video Guide', self.open_tutorial, 105))
        self.hints_button = self.button('Hints: ON', self.toggle_hints, 93)
        nav.add_widget(self.hints_button)
        nav.add_widget(Label(text='[b]BUILD ONLY[/b]',markup=True,color=rgba(MUTED),font_size=dp(12),size_hint=(None,1),width=dp(100)))

        style = self.add_row(base,54,scroll=True)
        self.add_spinner(style,'Region',[t[0] for t in REGIONS],self.house.region,self.change_region,195)
        self.add_spinner(style,'Colors',list(PALETTES),self.house.palette,lambda v:self.set_attr('palette',v),135)
        self.add_spinner(style,'Floor',FLOOR_TYPES,self.house.floor_material,lambda v:self.set_attr('floor_material',v),112)
        self.add_spinner(style,'Wall',WALL_TYPES,self.house.wall_material,lambda v:self.set_attr('wall_material',v),112)
        self.add_spinner(style,'Roof',ROOF_TYPES,self.house.roof_material,lambda v:self.set_attr('roof_material',v),112)
        self.add_spinner(style,'Plan',LAYOUT_TYPES,self.house.layout,lambda v:self.set_attr('layout',v),115)
        style.add_widget(self.button('Build plan',self.generate_layout,112))

        toolrow = self.add_row(base,46,scroll=True)
        for name in ['Floor','Wall','Door','Window','Furniture','Yard','Move','Erase','Pan']:
            btn = self.button(name,lambda n=name:self.set_mode(n),width=max(65,len(name)*10+16),active=name==self.mode)
            self.picker[name] = btn
            toolrow.add_widget(btn)

        self.board = HouseCanvas(self)
        base.add_widget(self.board)

        palettebar = self.add_row(base,63)
        palettebar.add_widget(self.button('<',lambda:self.change_page(-1),44))
        self.palette_items = BoxLayout(orientation='horizontal',spacing=dp(4),size_hint_x=1)
        palettebar.add_widget(self.palette_items)
        palettebar.add_widget(self.button('>',lambda:self.change_page(1),44))
        tools = self.add_row(base,43,scroll=True)
        self.view3d_button = self.button('3D View',self.toggle_3d,90)
        tools.add_widget(self.view3d_button)
        self.quality_button = self.button('Graphics: Balanced',self.cycle_graphics,145)
        tools.add_widget(self.quality_button)
        tools.add_widget(self.button('Floor -',lambda:self.change_level(-1),75))
        self.level_button = self.button('Level 1/3',lambda:self.change_level(1),100)
        tools.add_widget(self.level_button)
        tools.add_widget(self.button('Rotate',self.rotate,74))
        tools.add_widget(self.button('Roof',self.toggle_roof,60))
        tools.add_widget(self.button('Grid',self.toggle_grid,60))
        tools.add_widget(self.button('Zoom -',lambda:self.adjust_zoom(-.25),80))
        tools.add_widget(self.button('Zoom +',lambda:self.adjust_zoom(.25),80))
        tools.add_widget(self.button('Center',self.center_view,75))
        # Persistent, tool-aware hint bar; status messages share this one row.
        hintbar = BoxLayout(orientation='horizontal', size_hint_y=None, height=dp(36),
                            spacing=dp(7), padding=(dp(7), dp(2)))
        with hintbar.canvas.before:
            Color(*rgba(PANEL))
            hint_background = Rectangle(pos=hintbar.pos, size=hintbar.size)
        hintbar.bind(pos=lambda obj, *_: setattr(hint_background, 'pos', obj.pos),
                     size=lambda obj, *_: setattr(hint_background, 'size', obj.size))
        self.hint_heading = Label(text='TIP', font_size=dp(12), bold=True,
                                  color=rgba('#64dacc'), size_hint_x=None, width=dp(35))
        hintbar.add_widget(self.hint_heading)
        self.hint_label = Label(text='', font_size=dp(12), color=rgba(FG),
                                halign='left', valign='middle', shorten=True,
                                size_hint_x=.72)
        self.hint_label.bind(size=lambda obj, *_: setattr(obj, 'text_size', obj.size))
        hintbar.add_widget(self.hint_label)
        self.status = Label(text='', font_size=dp(11), color=rgba(MUTED),
                            halign='right', valign='middle', shorten=True,
                            size_hint_x=.28)
        self.status.bind(size=lambda obj, *_: setattr(obj, 'text_size', obj.size))
        hintbar.add_widget(self.status)
        base.add_widget(hintbar)
        self.refresh_palette()
        self.update_status()
        return base

    def add_spinner(self, row, label, values, initial, on_change, width):
        sp = Spinner(text=initial,values=list(values),size_hint=(None,1),width=dp(width),
                     font_size=dp(13),background_normal='',background_color=rgba(PANEL),color=rgba(FG))
        sp.bind(text=lambda _,text: on_change(text))
        self.style_spinners[label] = sp
        row.add_widget(sp)

    def change_region(self, value):
        if value == self.house.region:
            return
        self.house.snapshot()
        self.house.set_region(value)
        self.sync_spinners()
        self.board.redraw()
        self.update_status('Style updated; tap Build plan to change the layout.')

    def sync_spinners(self):
        mapping = {'Region':self.house.region,'Colors':self.house.palette,'Floor':self.house.floor_material,
                   'Wall':self.house.wall_material,'Roof':self.house.roof_material,'Plan':self.house.layout}
        for key, value in mapping.items():
            if self.style_spinners[key].text != value:
                self.style_spinners[key].text = value

    def set_attr(self, name, value):
        if getattr(self.house,name) == value:
            return
        self.house.snapshot()
        setattr(self.house,name,value)
        if name == 'floor_material' and self.mode == 'Floor':
            self.item = value
        self.board.redraw()
        self.refresh_palette()
        self.update_status()

    def set_mode(self, name):
        if self.view3d:
            self.view3d = False
            self.view3d_button.text = '3D View'
            self.board.redraw()
        self.mode = name
        self.page = 0
        defaults = {'Floor':self.house.floor_material,'Furniture':'Sofa','Yard':'Grass'}
        if name in defaults:
            self.item = defaults[name]
        for mode,button in self.picker.items():
            button.background_color = rgba(ACTIVE if mode == name else PANEL)
        self.refresh_palette()
        self.update_status()

    def select_item(self, value, refresh=True):
        self.item = value
        if self.mode=='Floor':
            self.house.floor_material = value
            self.sync_spinners()
        elif self.mode=='Wall':
            self.house.wall_material = value
            self.sync_spinners()
        if refresh:
            self.refresh_palette()
        self.update_status()

    def get_items(self):
        return {'Floor':FLOOR_TYPES,'Furniture':FURNITURE_TYPES,'Yard':OUTDOOR_TYPES,
                'Wall':WALL_TYPES}.get(self.mode,[])

    def refresh_palette(self):
        if not hasattr(self,'palette_items'):
            return
        self.palette_items.clear_widgets()
        items = self.get_items()
        if not items:
            self.palette_items.add_widget(Label(text={'Door':'Drag on a wall edge to add doors',
                'Window':'Drag on a wall edge to add windows','Move':'Drag furniture to reposition',
                'Erase':'Tap or drag to erase','Pan':'Drag the map to move the view'}.get(self.mode,''),
                font_size=dp(12),color=rgba(MUTED)))
            return
        # Show paged tiles instead of a touch-conflicting horizontal scroll view.
        count = max(2,min(8,int((Window.width-dp(115))/dp(119))))
        end = min(len(items), (self.page+1)*count)
        start = min(self.page*count, max(0,len(items)-count))
        self.page = start//count
        for name in items[start:end]:
            btn = DragTile(self,name,text=name,font_size=dp(12),bold=name==self.item,
                background_normal='',background_down='',background_color=rgba(ACTIVE if name==self.item else PANEL),
                color=rgba(FG),size_hint=(1,1))
            self.palette_items.add_widget(btn)

    def change_page(self, offset):
        items=self.get_items()
        count=max(2,min(8,int((Window.width-dp(115))/dp(119))))
        self.page=max(0,min(max(0,(len(items)-1)//count),self.page+offset))
        self.refresh_palette()

    def paint(self,x,y,edge):
        self.scene_revision += 1
        value = self.item
        if self.mode == 'Wall':
            self.house.wall_material = value
            self.house.place('Wall',x,y,edge=edge)
        elif self.mode in ('Door','Window'):
            self.house.place(self.mode,x,y,edge=edge)
        elif self.mode in ('Floor','Furniture','Yard','Erase'):
            self.house.place(self.mode,x,y,value=value,edge=edge)

    def generate_layout(self):
        self.scene_revision += 1
        self.house.snapshot()
        self.selected_object = None
        self.house.new_layout(self.house.layout)
        self.board.redraw()
        self.update_status('Generated starter walls and floors. Everything is editable.')

    def new_project(self):
        self.scene_revision += 1
        self.house.snapshot()
        self.house.levels = [dict(floors={},terrain={},edges={},objects=[]) for _ in range(MAX_LEVELS)]
        self.house.level = 0
        self.house.layout = 'Studio'
        self.selected_object=None
        self.sync_spinners()
        self.board.redraw()
        self.update_status('New empty house. Select Plan then Build plan for a starter design.')

    def save(self):
        try:
            self.house.save(self.save_file)
            self.update_status('Saved to app storage: worldhouse_autosave.json')
        except Exception as err:
            self.update_status(f'Save failed: {err}')

    def load(self):
        try:
            if not self.save_file.is_file():
                self.update_status('No saved house yet. Tap Save first.')
                return
            self.house.load(self.save_file)
            self.scene_revision += 1
            self.selected_object=None
            self.sync_spinners()
            self.level_button.text=f'Level {self.house.level+1}/{MAX_LEVELS}'
            self.board.redraw()
            self.update_status('Saved house loaded.')
        except Exception as err:
            self.update_status(f'Load failed: {err}')

    def export(self):
        try:
            export_svg(self.house, self.svg_file)
            self.update_status('Exported SVG to app storage: worldhouse_plan.svg')
        except Exception as err:
            self.update_status(f'Export failed: {err}')

    def undo(self):
        if self.house.undo():
            self.scene_revision += 1
            self.selected_object=None
            self.sync_spinners()
            self.board.redraw()
        self.update_status()

    def redo(self):
        if self.house.redo():
            self.scene_revision += 1
            self.selected_object=None
            self.sync_spinners()
            self.board.redraw()
        self.update_status()

    def rotate(self):
        if self.selected_object and self.selected_object in self.house.layer['objects']:
            self.house.snapshot()
            self.house.rotate_object(self.selected_object)
            self.scene_revision += 1
            self.board.redraw()
            self.update_status('Rotated selected furniture.')
        else:
            self.update_status('Choose Move and tap a piece of furniture first.')

    def change_level(self, diff):
        self.house.level = (self.house.level+diff) % MAX_LEVELS
        self.level_button.text = f'Level {self.house.level+1}/{MAX_LEVELS}'
        self.selected_object = None
        self.board.redraw()
        self.update_status()

    def toggle_3d(self):
        self.view3d = not self.view3d
        self.board._scene3d_key = None
        self.view3d_button.text = 'Edit 2D' if self.view3d else '3D View'
        self.zoom = 1.0
        self.pan_x = self.pan_y = 0.0
        self.board.redraw()
        self.update_status('3D preview: drag to orbit; Edit 2D to place objects.' if self.view3d
                           else '2D editing mode: place and move items on the grid.')

    def cycle_graphics(self):
        current = QUALITY_PRESETS.index(self.graphics_quality)
        self.graphics_quality = QUALITY_PRESETS[(current+1)%len(QUALITY_PRESETS)]
        self.quality_button.text = 'Graphics: '+self.graphics_quality
        if self.view3d:
            self.board.redraw()
        self.update_status('Graphics quality: '+self.graphics_quality)

    def toggle_grid(self):
        self.show_grid = not self.show_grid
        self.board.redraw()

    def toggle_roof(self):
        self.roof_visible = not self.roof_visible
        self.board.redraw()
        self.update_status('Roof preview on (tap Roof again to edit interiors).' if self.roof_visible else 'Roof preview off.')

    def adjust_zoom(self, change):
        self.zoom = max(.7,min(2.5,round(self.zoom+change,2)))
        self.board.redraw()
        self.update_status()

    def center_view(self):
        self.pan_x = self.pan_y = 0
        self.zoom = 1
        self.board.redraw()

    def update_status(self, message=None):
        if self.hint_label is not None:
            self.hint_label.text = ('3D: drag to orbit; Graphics toggles quality; Roof and Zoom control view.' if self.view3d
                                    else hint_for(self.mode, self.item)) if self.hints_enabled else ''
        if self.status is not None:
            self.status.text = message or (f'3D | Level {self.house.level+1} | {int(self.camera_yaw)}deg' if self.view3d
                                           else f'Level {self.house.level+1} | {self.mode}: {self.item}')

    def toggle_hints(self):
        self.hints_enabled = not self.hints_enabled
        self.hints_button.text = 'Hints: ON' if self.hints_enabled else 'Hints: OFF'
        self.hint_heading.text = 'TIP' if self.hints_enabled else 'INFO'
        self.hint_label.size_hint_x = .72 if self.hints_enabled else 0
        self.status.size_hint_x = .28 if self.hints_enabled else 1
        self.update_status()

    def open_tutorial(self):
        # Video playback uses the offline MP4, with PNG slide fallback.
        WalkthroughPopup().open()

    def on_pause(self):
        # Preserve the user's work on backgrounding the app.
        try:
            self.house.save(self.save_file)
        except OSError:
            pass
        return True

    def on_stop(self):
        try:
            self.house.save(self.save_file)
        except OSError:
            pass


if __name__ == '__main__':
    WorldHouseAndroid().run()