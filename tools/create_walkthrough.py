"""Generate original offline instructional MP4 and PNG fallback frames.

Build-time only: Pillow and ffmpeg are not runtime Android requirements.
Run at repository root: python tools/create_walkthrough.py
"""
from __future__ import annotations

import math
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSET = ROOT / 'assets'
FRAMES = ASSET / 'tutorial_frames'
FPS = 8
SCENE_SECONDS = 3.5
STEPS = [
    ('1  START WITH A PLAN', 'Choose Cottage, then tap Build plan.', 'Try the Plan selector first.'),
    ('2  PAINT THE FLOOR', 'Select Floor and drag on the tiles.', 'Oak makes warm, wood-colored squares.'),
    ('3  WALLS AND OPENINGS', 'Use Wall, Door and Window at the edges.', 'Doors are tan; windows are blue.'),
    ('4  PLACE FURNITURE', 'Select a Sofa or Bed, then tap a tile.', 'Each item is a simple top-down shape.'),
    ('5  LANDSCAPE THE YARD', 'Use Yard to add trees, paths and water.', 'Landscaping goes around your rooms.'),
    ('6  MOVE AND ROTATE', 'Choose Move, drag a piece, then Rotate.', 'Undo restores a mistake.'),
    ('7  SAVE YOUR DESIGN', 'Save, Load, switch levels or preview Roof.', 'Your house stays in private app storage.'),
]


def font(size, bold=False):
    candidates = ([
        '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
        '/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf',
    ] if bold else [
        '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
        '/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf',
    ])
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

F32 = font(27, True)
F21 = font(19, True)
F18 = font(18)
F14 = font(14)
F11 = font(11, True)


def rectangle(draw, xy, fill, radius=8, outline=None, width=1):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)


def main_image(step, phase):
    im = Image.new('RGB', (960, 540), '#101925')
    d = ImageDraw.Draw(im)
    # Top navigation and two tool rows; these are illustrative, not a screenshot.
    rectangle(d, (12, 10, 948, 62), '#172837')
    d.text((28, 23), 'WORLDHOUSE', font=F21, fill='#64dacc')
    for x, lab in [(223, 'New'), (298, 'Save'), (373, 'Load'), (447, 'Undo'), (533, 'Video Guide')]:
        rectangle(d, (x, 19, x+max(62, len(lab)*10+20), 51), '#278b87' if (step==6 and lab=='Save') else '#294354', radius=5)
        d.text((x+12, 27), lab, font=F14, fill='#edf6f4')
    d.text((756, 27), 'ILLUSTRATED DEMO', font=F11, fill='#a2b4bf')
    # Style controls.
    for x,w,txt in [(20,172,'Region: Scandinavia'),(202,139,'Colors: Nordic Mist'),(352,121,'Floor: Oak'),(484,160,'Plan: Cottage'),(660,126,'Build plan')]:
        rectangle(d, (x,71,x+w,104), '#278b87' if (step==0 and txt=='Build plan') else '#294354', radius=4)
        d.text((x+10, 81), txt, font=F14, fill='#edf6f4')
    tool_labels = ['Floor','Wall','Door','Window','Furniture','Yard','Move','Erase']
    selected=['Floor','Floor','Wall','Furniture','Yard','Move','Move'][step]
    for i,name in enumerate(tool_labels):
        x=23+i*115
        rectangle(d,(x, 113, x+106, 143), '#278b87' if name==selected else '#1d3445',radius=5)
        d.text((x+10,120),name,font=F14,fill='#edf6f4')
    # Grid board 28 x 18, matches current house dimensions.
    ox,oy=172,152
    unit=18.4
    BW,BH=28*unit,18*unit
    d.rectangle((ox,oy,ox+BW,oy+BH),fill='#8eab8b')
    house_x0,house_x1,house_y0,house_y1=7,22,3,15
    def tile_rect(x,y):
        return (round(ox+x*unit), round(oy+y*unit), round(ox+(x+1)*unit), round(oy+(y+1)*unit))
    for x in range(house_x0,house_x1):
        for y in range(house_y0,house_y1):
            idx=(x-house_x0)+(y-house_y0)*(house_x1-house_x0)
            visible = step != 1 or idx < int(phase*(house_x1-house_x0)*(house_y1-house_y0))
            if visible:
                d.rectangle(tile_rect(x,y),fill='#c9b190' if (x+y)%2 else '#ba9d7e')
                if step>=1:
                    rect=tile_rect(x,y)
                    d.line((rect[0]+2,(rect[1]+rect[3])//2,rect[2]-2,(rect[1]+rect[3])//2),fill='#947b65',width=1)
    if step >=4:
        for x,y in [(3,3),(3,9),(24,5),(24,14)]:
            rect=tile_rect(x,y)
            d.rectangle(rect,fill='#4d9465')
            cx=(rect[0]+rect[2])//2;cy=(rect[1]+rect[3])//2
            d.ellipse((cx-7,cy-7,cx+7,cy+7),fill='#267348')
        for x in range(2,8):
            d.rectangle(tile_rect(x,1),fill='#c3b295')
        for x in range(23,27):
            d.rectangle(tile_rect(x,11),fill='#5ba2bb')
    x0,y0=ox+house_x0*unit,oy+house_y0*unit
    x1,y1=ox+house_x1*unit,oy+house_y1*unit
    if step==2:
        draw_progress=phase
        edges=[((x0,y0),(x1,y0)),((x1,y0),(x1,y1)),((x1,y1),(x0,y1)),((x0,y1),(x0,y0))]
        remain=draw_progress*sum(math.dist(a,b) for a,b in edges)
        for a,b in edges:
            length=math.dist(a,b)
            if remain<=0:break
            frac=min(1,remain/length)
            d.line([a,(a[0]+(b[0]-a[0])*frac,a[1]+(b[1]-a[1])*frac)], fill='#23323f', width=6)
            remain-=length
    else:
        d.rectangle((x0,y0,x1,y1),outline='#253542',width=7)
    if step>=0 and step!=2:
        partition=ox+14*unit
        d.line((partition,y0,partition,y1),fill='#273744',width=5)
        d.line((partition,oy+8*unit,partition,oy+10*unit),fill='#e2b077',width=5)
        d.line((ox+11*unit,y0,ox+14*unit,y0),fill='#64b7d1',width=6)
        d.line((ox+17*unit,y1,ox+20*unit,y1),fill='#64b7d1',width=6)
        d.line((ox+15*unit,y0,ox+17*unit,y0),fill='#e2b077',width=5)
    if step>=3:
        objects=[('S',10,7,'#ac9685'),('B',17,6,'#b1a1a1'),('DT',11,12,'#bfa887'),('K',18,12,'#a5afb6')]
        for label,x,y,fill in objects:
            if step==3 and x==18 and phase<.6: continue
            if step==5 and label=='S': x = 10+int(phase*3)
            r=tile_rect(x,y)
            d.rounded_rectangle((r[0]+2,r[1]+2,r[2]-2,r[3]-2),radius=4,fill=fill)
            d.text((r[0]+4,r[1]+3),label,font=F11,fill='#18313d')
            if step==5 and label=='S':d.rectangle((r[0],r[1],r[2],r[3]),outline='#51dec8',width=2)
    rectangle(d,(707,152,946,484),'#172837')
    d.text((725,171),STEPS[step][0],font=F18,fill='#64dacc')
    desc=STEPS[step][1]
    words=desc.split()
    line='';y=220
    for word in words:
        candidate=(line+' '+word).strip()
        if d.textlength(candidate,font=F18)>198 and line:
            d.text((725,y),line,font=F18,fill='#edf6f4');y+=29;line=word
        else: line=candidate
    if line:d.text((725,y),line,font=F18,fill='#edf6f4')
    d.text((725,390),'LOOK FOR:',font=F14,fill='#98c9ca')
    line='';y=415
    for word in STEPS[step][2].split():
        candidate=(line+' '+word).strip()
        if d.textlength(candidate,font=F14)>198 and line:
            d.text((725,y),line,font=F14,fill='#c8d8da');y+=21;line=word
        else:line=candidate
    if line:d.text((725,y),line,font=F14,fill='#c8d8da')
    if step in (0,1,2,3,4,5,6):
        start=[(725,83),(200,230),(330,335),(395,250),(320,312),(345,255),(345,35)][step]
        end=[(705,87),(565,392),(515,433),(480,315),(260,365),(395,245),(315,35)][step]
        px=start[0]+(end[0]-start[0])*phase
        py=start[1]+(end[1]-start[1])*phase
        radius=7+2*math.sin(phase*math.pi)
        d.ellipse((px-radius-6,py-radius-6,px+radius+6,py+radius+6),outline='#53e1cb',width=2)
        d.ellipse((px-radius,py-radius,px+radius,py+radius),fill='#f5f9f8')
    rectangle(d,(18,495,945,527),'#1d3445',radius=6)
    d.text((33,502),'HINT',font=F14,fill='#6ee5d1')
    d.text((102,502),STEPS[step][2],font=F14,fill='#f1f6f4')
    d.rounded_rectangle((723,513,924,518),radius=2,fill='#3b5160')
    fill_fraction=(step+phase)/len(STEPS)
    d.rounded_rectangle((723,513,723+max(3,201*fill_fraction),518),radius=2,fill='#5dd7bf')
    return im


def main():
    if shutil.which('ffmpeg') is None:
        raise RuntimeError('ffmpeg is needed to render the tutorial MP4 at build time')
    ASSET.mkdir(parents=True,exist_ok=True)
    FRAMES.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='worldhouse_walkthrough_') as directory:
        root=Path(directory)
        count=0
        nper=int(FPS*SCENE_SECONDS)
        for step in range(len(STEPS)):
            for i in range(nper):
                phase=(i+1)/nper
                frame=main_image(step,phase)
                frame.save(root/f'frame_{count:04d}.png',optimize=False)
                if i==nper//2:
                    frame.save(FRAMES/f'step_{step+1}.png',optimize=True)
                count+=1
        out=ASSET/'walkthrough.mp4'
        cmd=['ffmpeg','-y','-hide_banner','-loglevel','error','-framerate',str(FPS),'-i',str(root/'frame_%04d.png'),'-c:v','libx264','-preset','veryfast','-crf','29','-pix_fmt','yuv420p','-movflags','+faststart',str(out)]
        subprocess.run(cmd,check=True)
        if not out.is_file() or out.stat().st_size<10000:
            raise RuntimeError('Walkthrough MP4 was not generated')
        print(f'Created {out}: {out.stat().st_size:,} bytes, {len(STEPS)*SCENE_SECONDS:.1f}s, {count} frames')


if __name__=='__main__':
    main()
