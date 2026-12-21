#!/usr/bin/python3
"""dotmoth — a small, offline pixel editor for Linux.

Run with /usr/bin/python3 dotmoth.py. On Pop!_OS, Ubuntu or Debian use
sudo apt install python3-pyqt5 python3-numpy python3-pil
"""
import base64
import hashlib
import io
import json
import math
import random
import os
import zlib
import sys
from pathlib import Path

try:
    import numpy as np
    from PIL import Image
    from PyQt5.QtCore import (QSettings, QTimer, QElapsedTimer, Qt, QPoint, QPointF, QRect, QRectF, QSize, QEvent,
                              QIODevice, QSaveFile, QStandardPaths, pyqtSignal)
    from PyQt5.QtGui import (QLinearGradient, QColor, QFont, QIcon, QImage, QImageReader,
                             QKeySequence, QPainter, QPainterPath, QPalette,
                             QPen, QPixmap, QPolygon)
    from PyQt5.QtWidgets import (QCheckBox, QGridLayout, QProgressDialog, QScrollArea,
                                 QApplication, QButtonGroup, QColorDialog,
                                 QComboBox, QDialog, QFileDialog, QFrame,
                                 QHBoxLayout, QLabel, QMainWindow, QMessageBox,
                                 QPushButton, QShortcut, QSizePolicy, QSlider,
                                 QSpacerItem, QSpinBox, QStackedWidget, QVBoxLayout, QWidget)
except ImportError as error:
    raise SystemExit(f"{error}\nOn Pop!_OS, Ubuntu or Debian run:\n"
                     "  sudo apt install python3-pyqt5 python3-numpy python3-pil\n"
                     "Then launch dotmoth with /usr/bin/python3.")

SIDE = 400
HISTORY = 64
ZOOMS = (1/2048,1/1024,1/512,1/256,1/128,1/64,1/32,1/16,1/8,.25,.5,.75,1,2,3,4,6,8,12,16,24,32,48,64)
INK, MUTED = '#2b273d', '#655f79'
PAPER, LINE = '#fcfbff', '#d8d4e4'
ACCENT, LILAC = '#6544ce', '#ede7ff'
DARK,BASE,MATTE,DOT,SHADOW,HOVER=False,'#ffffff','#e9e7f1','#dbd8e7','#d0ccdf','#f1eef9'
TOOLS = ('Pen', 'Fill', 'Pick', 'Dither', 'Gradient', 'Pattern')

# Six columns, four values. The first column always includes real black and white.
# Each column is a coordinated ramp, ordered from shadow to highlight.
SCHEMES = [
    ('Peach dusk', '''
        000000 251e49 302968 153d54 7d2c55 9d4837
        514864 563e89 5254a9 187c88 c8456e e57a42
        ada5bd 9d72cf 8997e7 51c5b7 ff8190 ffba60
        ffffff e2c2f6 c0d4ff b2f2d5 ffc7ae fff3ac'''),
    ('Moon garden', '''
        000000 101434 11225a 073544 3f215c 165245
        394461 2d3268 184790 126a73 79359a 318268
        95a5c5 6667b1 4887d3 33b7b1 c270dc 8acb83
        ffffff a0a5ee 8fc7ff 92f4dd f5b6f8 e3ffc2'''),
    ('Persimmon', '''
        000000 342037 293631 493b24 702531 93381b
        5b4c4a 73394a 56634a 817238 af3b2d d26322
        bbad99 b97463 99a665 c3ab52 e96337 f7a738
        ffffff f0c9a3 cdd89b eada96 ffac6d fff1a5'''),
    ('Electric plum', '''
        000000 190d38 170c69 053345 610561 9c102c
        433851 501496 3420ca 036c8d b31796 f53c22
        a595bd a93fff 5366ff 00cbc2 ff3eac ffb61e
        ffffff ebb0ff 9fbaff 61ffda ff9cc2 ffff6c'''),
    ('Water lilies', '''
        000000 282545 1d385c 074849 622f58 705136
        4a5265 595580 30688b 288573 a55683 b2894f
        a9b7bd 978ac3 71abc5 83bf8e eb8caa e3bd69
        ffffff d6cced c0e6ee d1e6ab ffcfd9 fff2b7'''),
    ('Blue porcelain', '''
        000000 141c36 0b2654 0b3a6a 204763 4e5c6a
        404e62 243361 13428b 1360ae 367494 7e909f
        a8b7c6 586da6 4d80c1 52a1de 75b5d4 bdcfdd
        ffffff a8bce4 a5d0f3 b5e5fe b8efff eaf8ff'''),
    ('Cherry soda', '''
        000000 301b29 263346 123d4c 6b1237 962c2c
        604556 683058 4f6182 007b83 b51449 dd3a38
        c0a2a7 a1557f 89a3ad 49c6b7 f43d67 ff875a
        ffffff e6a9c0 cbe1e0 a6f1dd ffa3b0 fff0bd'''),
    ('Fern hollow', '''
        000000 132627 113b32 2b4425 51311e 595018
        41534b 2e5647 196954 4a743a 8b4d25 93822b
        96ae98 619270 3caf79 84b54b cc7832 e1b838
        ffffff afd6a1 8ee4ac c7e57a ffbc67 fff6a3'''),
    ('Cotton candy', '''
        000000 362542 322972 165173 83285a 8f4549
        675477 935ab6 5e6ad0 2b9eb6 c84789 d76864
        c4b2d8 cd85f3 97afff 6ce8e8 ff82c2 ffab87
        ffffff fec5ff d4daff c0fff4 ffcfe9 fff5b9'''),
    ('Lagoon', '''
        000000 112138 07395c 004445 6a322c 805320
        3e4f61 25446c 046d9e 008775 b85036 c07d24
        9dacb1 527e99 1bb8dc 12cba2 f38049 f4bd26
        ffffff b2d6db 9cf1ff 8effd0 ffc49a fff8ac'''),
    ('Candlelight', '''
        000000 23171f 412128 4b2c21 692226 773b13
        524240 562b33 783531 8d502b b63622 bd680f
        b5a097 985c55 bb6951 cc8540 f76b2d ffa519
        ffffff e7b79c f5ad7f ffc165 ff9951 ffe999'''),
    ('Graphite', '''
        000000 0c0c0c 181818 222222 2e2e2e 383838
        434343 4e4e4e 595959 646464 6f6f6f 7a7a7a
        858585 909090 9b9b9b a6a6a6 b1b1b1 bcbcbc
        ffffff c7c7c7 d2d2d2 dddddd e8e8e8 f3f3f3'''),
    ('Orchid rain', '''
        000000 1c1537 2b225c 123d54 69245d 692331
        47455e 4f3579 5850a8 136f87 b8408d de505b
        a8aac3 965cc2 8e92f1 28c5c8 f282c7 ff9678
        ffffff e8affc c5cdff 9bf0dc fbc8ed ffe7ac'''),
    ('Tin robot', '''
        000000 1c2738 253242 003e46 553433 73421b
        41454e 364665 456077 19797d 9e4938 b87229
        999fa8 607499 849cb3 6abcae dc6946 f4b545
        ffffff c2c9de ccdae0 b9efcf ffa382 fdeca3'''),
    ('Moss temple', '''
        000000 251e2a 243235 233c32 43311c 5c2720
        454040 594044 496068 4b6b3c 805a26 984335
        ada795 96706a 7f9b91 8aac51 c09546 d26139
        ffffff f1c4b4 c6d7c2 cde39a f4df87 ffaf73'''),
    ('Hot circuit', '''
        000000 1b0639 102071 073434 490c60 832403
        44405a 4b1293 143bef 07856c b510b6 f54812
        a198c1 974aff 02a3ff 07f17b ff35b3 ffa000
        ffffff e0adff 93eaff b0ff55 ffadf3 fff13f'''),
    ('Snow lantern', '''
        000000 211d38 173350 143646 571d3c 7f3316
        4f526d 493f75 3f669a 347887 993850 c65929
        b6bdca 8e83b3 80a5d4 85bace e26462 ef9051
        ffffff d4ccec c4def5 d8efea ffb7a0 ffe3a4'''),
    ('Melon milk', '''
        000000 321c36 2e354d 143d32 6d293f 70441f
        5e5259 71375b 6467a8 337953 b7425b c27627
        b5a5ab b57699 9aa3de 79c880 f77889 f6bc4c
        ffffff f2c3d7 cde0ff d6f89f ffc9ac fff4c6''')
]
SCHEMES = [(name, ['#' + code for code in colors.split()]) for name, colors in SCHEMES]


def blank(w=SIDE,h=SIDE):
    check_size(w,h)
    image = QImage(w, h, QImage.Format_RGB32)
    if image.isNull():
        raise MemoryError('Could not allocate the drawing.')
    image.fill(Qt.white)
    return image


def pen_line(image, start, end, color, size):
    """Stamp integer-aligned squares along an all-octant Bresenham line."""
    x, y = start
    ex, ey = end
    dx, dy = abs(ex-x), -abs(ey-y)
    sx, sy = (1 if x < ex else -1), (1 if y < ey else -1)
    err = dx + dy
    r = size // 2
    painter = QPainter(image)
    painter.setCompositionMode(QPainter.CompositionMode_Source)
    ink = QColor(color)
    while True:
        painter.fillRect(x-r, y-r, size, size, ink)
        if x == ex and y == ey:
            break
        twice = 2 * err
        if twice >= dy:
            err += dy
            x += sx
        if twice <= dx:
            err += dx
            y += sy
    painter.end()


def pattern(a, b, density):
    """An image-anchored 2 x 2 ordered dither, by number of primary pixels."""
    return ((a, a if density >= 3 else b),
            (a if density == 4 else b, a if density >= 2 else b))


# The first version of the animation format used one word per pixel. The
# upper byte held a 2 x 2 bit mask and the rest the XOR of its two inks.
# Continue to recognize those PNGs. A set top bit now indexes a recipe in
# the tag layer's own table. The table follows the bitmap through undo/redo.
TILES = (0, 1, 9, 11)
TAG_KEY = 'dotmoth-fill-v1'
RECIPES = 'dotmoth-recipes'
CUSTOM = 0x80000000
# Whole pixel advances keep every tile crisp. One full loop always crosses
# an integer number of complete repeats, including staggered rows.
PAN_VECTORS = {'Off': (0,0), 'Left': (-1,0), 'Right': (1,0), 'Up': (0,-1), 'Down': (0,1)}
RATES = (10,20)
LOOP_MS = 4000
PERIODS = {
    'Slant': (5,5), 'Weave': (7,7), 'Dots': (6,12), 'Crosses': (7,7),
    'Bricks': (10,10), 'Waves': (14,7), 'Zigzag': (8,6), 'Speckle': (16,16),
}


def motif(*rows):
    """One seamless repeat. A # is the primary ink, a dot the secondary."""
    return np.array([[cell=='#' for cell in line] for line in rows],dtype=bool)


MOTIFS = {
    'Scales': motif(
        '.##.########.##.',
        '..###......###..',
        '..#...####...#..',
        '.#..###..###..#.',
        '##.##......##.##',
        '#..#..####..#..#',
        '####.##..##.####',
        '...###....###...',
        '##...#....#...##',
        '.###..#..#..###.',
        '...##.####.##...',
        '##..#..##..#..##'),
    'Honeycomb': motif(
        '....###...',
        '..##...##.',
        '##.......#',
        '#.........',
        '#.........',
        '#.........',
        '##.......#',
        '..##...##.',
        '....###...',
        '.....#....',
        '.....#....',
        '.....#....'),
    'Houndstooth': motif(
        '####.##.',
        '######..',
        '#####..#',
        '####..##',
        '.##.....',
        '##......',
        '#..#....',
        '..##....'),
    'Spirals': motif(
        '###########.',
        '#.........#.',
        '#.#######.#.',
        '#.#.....#.#.',
        '#.#.###.#.#.',
        '#.#.#.#.#.#.',
        '#.#...#.#.#.',
        '#.#####.#.#.',
        '#.......#.#.',
        '#########.#.',
        '..........#.',
        '............'),
    'Stars': motif(
        '.....#..........',
        '.....#..........',
        '....###.........',
        '....###.........',
        '..#######.......',
        '###########.....',
        '..#######.......',
        '....###.........',
        '....###.........',
        '.....#.......#..',
        '.....#.......#..',
        '............###.',
        '...........#####',
        '............###.',
        '.............#..',
        '.............#..'),
    'Hearts': motif(
        '..........',
        '..##..##..',
        '.########.',
        '.########.',
        '.########.',
        '..######..',
        '...####...',
        '....##....',
        '..........',
        '..........'),
    'Flowers': motif(
        '............',
        '.....##.....',
        '..##.##.##..',
        '..########..',
        '...#....#...',
        '.###.##.###.',
        '.###.##.###.',
        '...#....#...',
        '..########..',
        '..##.##.##..',
        '.....##.....',
        '............'),
    'Ghosts': motif(
        '............',
        '....####....',
        '...######...',
        '..########..',
        '..##.##.##..',
        '..##.##.##..',
        '..########..',
        '..###..###..',
        '..########..',
        '..########..',
        '..##.##.##..',
        '............'),
}
PERIODS.update((kind,(tile.shape[1],tile.shape[0])) for kind,tile in MOTIFS.items())
PATTERNS = tuple(PERIODS)


def pan_shift(spec,direction,frame,count):
    """Return a displacement in paper pixels, before wrapping into the tile."""
    dx,dy=PAN_VECTORS[direction]
    if not (dx or dy):
        return 0,0
    span=PERIODS[spec[0]][int(bool(dy))]*spec[3]
    # Aim for 20 px/s. A large tile still travels one complete repeat.
    trips=max(1,(80+span//2)//span)
    step=(frame*trips*span+count//2)//count
    return dx*step,dy*step


BAYER = np.array([[0]],dtype=np.int16)
for _ in range(3):
    BAYER = np.block([[4*BAYER,4*BAYER+2],[4*BAYER+3,4*BAYER+1]])
# One repeatable 16 × 16 speckle tile, shared by the editor and GIF exporter.
SPECKLES = np.random.default_rng(451).permutation(256).reshape(16,16)


def available_memory():
    try:
        with open('/proc/meminfo', encoding='ascii') as f:
            for line in f:
                if line.startswith('MemAvailable:'):
                    return int(line.split()[1])*1024
    except (OSError, ValueError):
        pass
    return 2*1024**3


def check_size(w, h, movie=False):
    if w < 1 or h < 1 or max(w,h) > 1000000:
        raise ValueError('Choose positive dimensions up to 1,000,000 pixels per side.')
    if movie and max(w,h) > 65535:
        raise ValueError('The GIF format supports up to 65,535 pixels per side. You can still save a PNG.')
    # Keep signed Qt byte counts valid and allow room for the editor, its
    # two backing images, the previous state, and temporary working arrays.
    if w*h >= (1<<29) or w*h*(144 if movie else 32) > available_memory()*0.78:
        task = 'animate' if movie else 'edit'
        raise ValueError(f'Not enough available memory to {task} {w} × {h} pixels. Try a smaller canvas.')


def plain_tags(w=SIDE,h=SIDE):
    tags = QImage(w,h,QImage.Format_ARGB32)
    if tags.isNull():
        raise MemoryError('Could not allocate the fill layer.')
    tags.fill(0)
    return tags


def words(image):
    return np.frombuffer(image.constBits().asstring(image.byteCount()),
                         dtype=np.uint32).reshape(image.height(),image.width())


def writable(image):
    # Never keep this view beyond a write to the current QImage.
    ptr = image.bits()
    ptr.setsize(image.byteCount())
    return np.frombuffer(ptr, dtype=np.uint32).reshape(image.height(),image.width())


def phase_map(w=SIDE,h=SIDE):
    y,x = np.ogrid[:h,:w]
    return (((y&1)<<1)|(x&1)).astype(np.uint8)


def recipes(tags):
    text = tags.text(RECIPES)
    return json.loads(text) if text else []


def store_recipes(tags, table):
    tags.setText(RECIPES, json.dumps(table,separators=(',',':')) if table else '')


def describe(kind, first, second, cell=1, levels=65, start=(0,0), end=(1,0), offset=(0,0)):
    if kind=='Dither' and levels not in (1,2,3):
        levels=2
    return [kind, QColor(first).rgb() & 0xffffff, QColor(second).rgb() & 0xffffff,
            int(cell),int(levels),*start,*end,*offset]


def valid_recipe(data):
    return (isinstance(data,list) and len(data)==11 and isinstance(data[0],str)
            and data[0] in PATTERNS+('Linear','Radial','Dither')
            and all(type(i) is int and abs(i)<2**29 for i in data[1:])
            and min(data[1:3])>=0 and max(data[1:3])<=0xffffff
            and 1<=data[3]<=64 and 1<=data[4]<=65
            and (data[0]!='Dither' or data[4]<=3)
            and (data[0] not in ('Linear','Radial') or data[4]>=2))


def foreground(spec,x,y):
    """Evaluate a material in paper coordinates, including in a moving GIF."""
    kind,a,b,size,steps,x0,y0,x1,y1,ox,oy = spec
    u,v = (x-ox)//size,(y-oy)//size
    if kind in ('Linear','Radial'):
        # Both distance and threshold use whole dots, even on a diagonal.
        sx,sy = (x0-ox)//size,(y0-oy)//size
        dx,dy = (x1-ox)//size-sx,(y1-oy)//size-sy
        if dx==dy==0:
            dx,dy = (x1>x0)-(x1<x0),(y1>y0)-(y1<y0)
        norm = max(1,dx*dx+dy*dy)
        if kind=='Linear':
            d = ((u-sx)*dx+(v-sy)*dy)/norm
        else:
            d = np.hypot(u-sx,v-sy)/math.sqrt(norm)
        # Quantize the ratio first. The number of bands is independent
        # of the physical cell size and of the length of the drag.
        fraction = np.rint((1-np.clip(d,0,1))*(steps-1))/(steps-1)
        return BAYER[v%8,u%8] < np.rint(64*fraction)
    if kind=='Dither':
        return (TILES[steps] >> (2*(v%2)+u%2)) & 1 != 0
    if kind=='Slant':
        return (u+v)%5 == 0
    if kind=='Weave':
        return ((u-v)%7==0) | ((u+v)%7==0)
    if kind=='Dots':
        return ((u+3*((v//6)%2))%6-2)**2 + (v%6-2)**2 <= 2
    if kind=='Crosses':
        return ((u%7==3)&(np.abs(v%7-3)<3)) | ((v%7==3)&(np.abs(u%7-3)<3))
    if kind=='Bricks':
        return (v%5==0) | ((u+5*((v//5)%2))%10==0)
    if kind=='Waves':
        wave = np.array([0,0,1,2,2,2,1,0,0,-1,-2,-2,-2,-1],dtype=np.int32)
        return (v-wave[u%14])%7==0
    if kind=='Zigzag':
        return (v-np.abs(u%8-4))%6 < 2
    if kind=='Speckle':
        return SPECKLES[v%16,u%16]<72
    if kind in MOTIFS:
        tile=MOTIFS[kind]
        return tile[v%tile.shape[0],u%tile.shape[1]]
    raise ValueError('Unknown fill pattern.')


def color_field(spec,x,y):
    return np.where(foreground(spec,x,y),np.uint32(spec[1]),np.uint32(spec[2]))


def connected(image,x,y):
    """Find a four-connected region once, then reuse it for each drag event."""
    w,h=image.width(),image.height()
    if not (0<=x<w and 0<=y<h):
        return None
    match=words(image)==image.pixel(x,y)
    if match.all():
        return (0,0,w,h,None)
    # Consecutive equal pixels are horizontal runs. Visit a run once.
    seen=np.zeros((h,w),dtype=bool)
    spans={}
    queue=[(x,y)]
    x0,x1,y0,y1=x,x+1,y,y+1
    def ranges(j):
        if j not in spans:
            line=match[j]
            cuts=np.flatnonzero(np.diff(line,prepend=False,append=False))
            spans[j]=(cuts[::2],cuts[1::2])
        return spans[j]
    while queue:
        i,j=queue.pop()
        if seen[j,i]:
            continue
        starts,ends=ranges(j)
        k=ends.searchsorted(i,side='right')
        lo,hi=int(starts[k]),int(ends[k])
        seen[j,lo:hi]=True
        x0,x1,y0,y1=min(x0,lo),max(x1,hi),min(y0,j),max(y1,j+1)
        for adj in (j-1,j+1):
            if 0<=adj<h:
                starts2,ends2=ranges(adj)
                k=int(ends2.searchsorted(lo,side='right'))
                while k<len(starts2) and starts2[k]<hi:
                    p=int(starts2[k])
                    if not seen[adj,p]:
                        queue.append((p,adj))
                    k+=1
    return x0,y0,x1,y1,seen[y0:y1,x0:x1].copy()


def paint_region(image,tags,area,spec,preview=False):
    """Apply one ordered pattern, in strips to bound temporary memory."""
    if area is None:
        return
    x0,y0,x1,y1,mask=area
    kind,a,b,size,steps=spec[:5]
    code=0
    if tags is not None and not preview:
        if a!=b:
            if kind=='Dither' and size==1:
                code=(TILES[steps]<<24)|(a^b)
            else:
                table=recipes(tags)
                if spec not in table:
                    table.append(spec)
                    store_recipes(tags,table)
                code=CUSTOM|table.index(spec)
        section=writable(tags)[y0:y1,x0:x1]
        if mask is None:
            section[:]=code
        else:
            section[mask]=code
    dest=writable(image)
    x=np.arange(x0,x1,dtype=np.int64)[None,:]
    rows=max(1,262144//(x1-x0))
    for lo in range(y0,y1,rows):
        hi=min(lo+rows,y1)
        pixels=dest[lo:hi,x0:x1]
        if a==b:
            data=np.uint32(0xff000000|a)
        else:
            y=np.arange(lo,hi,dtype=np.int64)[:,None]
            data=color_field(spec,x,y)|np.uint32(0xff000000)
        if mask is None:
            pixels[:]=data
        else:
            np.copyto(pixels,data,where=mask[lo-y0:hi-y0])


def flood(image,x,y,primary,secondary=None,density=2,tags=None,cell=1,kind='Dither'):
    spec=describe(kind,primary,secondary or primary,cell,density)
    paint_region(image,tags,connected(image,x,y),spec)


def resize_art(image,tags,w,h,anchor=4):
    """Pad or crop without resampling. Translate the texture origin as well."""
    check_size(w,h)
    dx=((w-image.width())*(anchor%3))//2
    dy=((h-image.height())*(anchor//3))//2
    dest,marks=blank(w,h),plain_tags(w,h)
    sx,sy=max(0,-dx),max(0,-dy)
    tx,ty=max(0,dx),max(0,dy)
    width,height=min(image.width()-sx,w-tx),min(image.height()-sy,h-ty)
    for src,out in ((image,dest),(tags,marks)):
        writable(out)[ty:ty+height,tx:tx+width]=words(src)[sy:sy+height,sx:sx+width]
    table=recipes(tags)
    for spec in table:
        for i in (5,7,9):
            spec[i]+=dx
            spec[i+1]+=dy
    store_recipes(marks,table)
    shift=(dx&1)+2*(dy&1)
    if shift:
        # Rotate v1's phase bits when padding by an odd number of pixels.
        words_out=writable(marks)
        rot=np.arange(256,dtype=np.uint32)
        for mask in range(1,16):
            rot[mask]=sum(((mask>>(j^shift))&1)<<j for j in range(4))
        for y in range(0,h,128):
            block=words_out[y:y+128]
            block[:]=(rot[block>>24]<<24)|(block&0xffffff)
    return dest,marks


def guess_tags(image):
    """Recover repeated Dotmoth tiles in a flat PNG with no paint data.

    Require repetitions two pixels apart to avoid treating a corner or
    isolated dot as a dither. Use overlapping windows to cover edges.
    """
    w,h=image.width(),image.height()
    if min(w,h)<2:
        return plain_tags(w,h)
    if w*h>1500000:
        # Use overlapping windows so old artwork can be recognized without
        # allocating dozens of full-resolution temporary arrays.
        out=plain_tags(w,h)
        for y in range(0,h,768):
            for x in range(0,w,768):
                x0,y0=max(x-8,0),max(y-8,0)
                w1,h1=min(w-x,768),min(h-y,768)
                piece=image.copy(x0,y0,min(w,x+w1+8)-x0,min(h,y+h1+8)-y0)
                sub=guess_tags(piece)
                writable(out)[y:y+h1,x:x+w1]=words(sub)[y-y0:y-y0+h1,x-x0:x-x0+w1]
        return out
    rgb = words(image) & 0xffffff
    if np.all(rgb==rgb[0,0]):
        return plain_tags(w,h)
    tags = np.zeros_like(rgb)
    # At every window align colors to the document's even/even origin.
    y, x = np.mgrid[:h-1, :w-1]
    a, b, c, d = [rgb[y+((y^(i>>1))&1), x+((x^i)&1)] for i in range(4)]
    mask = np.zeros_like(a)
    mask[(a != b) & (b == c) & (c == d)] = 1
    mask[(a == d) & (b == c) & (a != b)] = 9
    mask[(a == b) & (b == d) & (a != c)] = 11
    if not np.any(mask):
        return plain_tags(w,h)
    code = (mask << 24) | (a ^ c)
    key = ((code.astype(np.uint64) << 24) | a) * (mask != 0)
    same = np.zeros_like(mask, dtype=bool)
    for view, valid in ((key,same), (key.T,same.T)):
        hit = ((view[2:] == view[:-2]) & (view[1:-1] == view[2:]) & (view[2:] != 0))
        valid[:-2] |= hit
        valid[1:-1] |= hit
        valid[2:] |= hit
    for dy in (0,1):
        for dx in (0,1):
            part = tags[dy:dy+h-1, dx:dx+w-1]
            np.copyto(part, code, where=same)
    # Complete partial tiles on curved or diagonal edges, only where the
    # actual pixel matches the candidate ink at its fixed screen position.
    for _ in range(2):
        missing = tags == 0
        n = tags.copy()
        bit = ((n >> 24) >> phase_map(w,h)) & 1
        for dy, dx in ((1,0),(-1,0),(0,1),(0,-1)):
            near = np.roll(n,(dy,dx),(0,1))
            expected = np.roll(rgb ^ (bit * (n & 0xffffff)), (dy,dx), (0,1))
            expected ^= (((near >> 24) >> phase_map(w,h)) & 1) * (near & 0xffffff)
            ok = missing & (near != 0) & (expected == rgb)
            if dy:
                ok[0 if dy > 0 else -1] = False
            if dx:
                ok[:, 0 if dx > 0 else -1] = False
            tags[ok] = near[ok]
            missing[ok] = False
    return QImage(tags.data,w,h,w*4,QImage.Format_ARGB32).copy()


def pixel_hash(image):
    return hashlib.sha256(words(image).astype('<u4',copy=False).tobytes()).digest()


def pack_tags(image,tags):
    # Compact unused recipes before writing to avoid keeping erased colors.
    codes=words(tags).copy()
    table=recipes(tags)
    active=[]
    if table:
        used=np.unique(codes[codes>=CUSTOM])
        if len(used):
            active=[table[int(i)-CUSTOM] for i in used]
            lookup=np.zeros(len(table),dtype=np.uint32)
            lookup[used-CUSTOM]=np.arange(len(used),dtype=np.uint32)|CUSTOM
            for y in range(0,len(codes),128):
                block=codes[y:y+128]
                mask=block>=CUSTOM
                block[mask]=lookup[block[mask]-CUSTOM]
    meta=json.dumps(active,separators=(',',':')).encode('ascii')
    raw=len(meta).to_bytes(4,'little')+meta+codes.astype('<u4',copy=False).tobytes()
    data=pixel_hash(image)+zlib.compress(raw,6)
    return 'v2.'+base64.b64encode(data).decode('ascii')


def restore_tags(image,text):
    w,h=image.width(),image.height()
    if text and len(text)<w*h*8+24000000:
        try:
            version2=text.startswith('v2.')
            raw=base64.b64decode(text[3:] if version2 else text,validate=True)
            if raw[:32]!=pixel_hash(image):
                raise ValueError()
            decoder=zlib.decompressobj()
            data=decoder.decompress(raw[32:],w*h*4+16777216+5)
            if not decoder.eof:
                raise ValueError()
            offset=0
            table=[]
            if version2:
                offset=4+int.from_bytes(data[:4],'little')
                if offset>16777220 or len(data)!=offset+w*h*4:
                    raise ValueError()
                table=json.loads(data[4:offset].decode('ascii'))
                if not isinstance(table,list) or not all(valid_recipe(rec) for rec in table):
                    raise ValueError()
            if len(data)!=offset+w*h*4:
                raise ValueError()
            codes=np.frombuffer(data,dtype='<u4',offset=offset).astype(np.uint32)
            if np.any((codes>=0x10000000)&(codes<CUSTOM)) or np.any(codes>=CUSTOM+len(table)):
                raise ValueError()
            tags=plain_tags(w,h)
            writable(tags)[:]=codes.reshape(h,w)
            store_recipes(tags,table)
            return tags
        except (ValueError,TypeError,OverflowError,RecursionError,zlib.error):
            pass
    return guess_tags(image)


def write_png(image,path,tags=None):
    output=QSaveFile(str(path))
    if not output.open(QIODevice.WriteOnly):
        raise OSError(output.errorString())
    if tags is not None:
        image=QImage(image)
        text=pack_tags(image,tags)
        for i in range(0,len(text),480000):
            key=TAG_KEY if not i else TAG_KEY+'-'+str(i//480000)
            image.setText(key,text[i:i+480000])
    if not image.save(output,'PNG'):
        output.cancelWriting()
        raise OSError('Could not encode the PNG.')
    if not output.commit():
        raise OSError(output.errorString())


def read_png(path,with_tags=False):
    reader=QImageReader(str(path),b'png')
    reader.setAutoDetectImageFormat(False)
    if not reader.canRead():
        raise ValueError('Choose a valid PNG file.')
    w,h=reader.size().width(),reader.size().height()
    check_size(w,h)
    original=reader.read()
    if original.isNull():
        raise ValueError(reader.errorString())
    original.setDevicePixelRatio(1)
    image=blank(w,h)
    painter=QPainter(image)
    painter.drawImage(0,0,original)
    painter.end()
    if with_tags:
        keys=set(original.textKeys())
        values=[original.text(TAG_KEY)]
        while TAG_KEY+'-'+str(len(values)) in keys:
            values.append(original.text(TAG_KEY+'-'+str(len(values))))
        return image,original.hasAlphaChannel(),restore_tags(image,''.join(values))
    return image,original.hasAlphaChannel()


class Wiggle:
    """A cyclic, pixel-aligned animation of a single immutable drawing.

    Geometry is sampled from one shared motion field. Color is resolved
    separately, using the destination's parity for a patterned material.
    No frame is derived from a previous frame, so motion cannot accumulate.
    """
    def __init__(self,image,tags):
        self.w,self.h=image.width(),image.height()
        check_size(self.w,self.h,True)
        self.n=self.w*self.h
        self.grid=np.arange(self.n,dtype=np.int32)
        rgb=words(image)&0xffffff
        material=words(tags)
        self.codes=material.ravel()
        self.programs=recipes(tags)
        self.rgb=rgb.ravel()
        # Old 2 x 2 fills need a normalized color so all cells in the
        # same material count as one area during edge repair.
        legacy=(material!=0)&(material<CUSTOM)
        base=rgb.copy()
        if legacy.any():
            bits=material>>24
            bits=((bits>>phase_map(self.w,self.h))^bits)&1
            base[legacy]^=((material&0xffffff)*bits)[legacy]
        base[material>=CUSTOM]=0
        self.materials=(base.astype(np.uint64)|(material.astype(np.uint64)<<24)).ravel()
        self.uniform=bool((self.materials==self.materials[0]).all())
        # Reserve both inks, including those first exposed when a tiny fill
        # pans. Ignore unused recipes left behind after painting over a fill.
        inks=[]
        self.patterns={}
        active,counts=np.unique(material[material>=CUSTOM],return_counts=True)
        for idx in np.argsort(-counts):
            code=int(active[idx])
            rec=self.programs[code-CUSTOM]
            inks.extend(rec[1:3])
            if rec[0] in PATTERNS:
                self.patterns[code]=rec
        if legacy.any():
            inks.extend(np.unique(rgb[legacy]).tolist())
            inks.extend(np.unique((rgb[legacy]^material[legacy])&0xffffff).tolist())
        self.make_palette(rgb,inks)
        self.table=[0xff000000|(int(r)<<16)|(int(g)<<8)|int(b) for r,g,b in self.palette]
        self.color_ids={c&0xffffff:i for i,c in enumerate(self.table)}

        # One tiny index tile per active pattern. The texture is evaluated
        # at the destination, independently of how its boundary is moving.
        self.tiles={}
        for code,spec in self.patterns.items():
            width,height=PERIODS[spec[0]]
            y,x=np.ogrid[:height,:width]
            cell=describe(spec[0],'#000000','#ffffff')
            self.tiles[code]=np.where(foreground(cell,x,y),self.color_id(spec[1]),
                                      self.color_id(spec[2])).astype(np.uint8)
        self._trace_fine_lines(rgb,material)
        self.interior=np.zeros((self.h,self.w),dtype=bool)
        if min(self.w,self.h)<3:
            self.interior=self.interior.ravel()
            self.tips=self.interior
        else:
            self._prepare_edges()
        self.frames={}
        self.settings=None
        self.configure()

    def make_palette(self,rgb,inks):
        """Preserve exact colors whenever possible and use one palette throughout."""
        colors=np.union1d(np.unique(rgb),np.asarray(inks,dtype=np.uint32))
        self.reduced=len(colors)>256
        def channels(values):
            return np.stack([(values>>b)&255 for b in (16,8,0)],axis=-1).astype(np.uint8)
        if not self.reduced:
            self.palette=channels(colors)
            self.indices=np.searchsorted(colors,self.rgb).astype(np.uint8)
            return

        # For a busy imported picture keep the actual inks used to animate
        # fills. Median cut then spends its budget on the other pixels.
        reserved=np.array(sorted(list(dict.fromkeys(inks))[:96]),dtype=np.uint32)
        budget=256-len(reserved)
        if len(reserved):
            protected=np.isin(self.rgb,reserved)
            remaining=self.rgb[~protected]
            self.indices=np.empty(self.n,dtype=np.uint8)
            self.indices[protected]=np.searchsorted(reserved,self.rgb[protected])
        else:
            protected=None
            remaining=self.rgb
        if remaining.size:
            # Pad the last row for Pillow, with a color already in the image.
            width=min(len(remaining),2048)
            pad=(-len(remaining))%width
            samples=np.pad(remaining,(0,pad),mode='edge') if pad else remaining
            source=Image.fromarray(channels(samples.reshape(-1,width)))
            q=source.quantize(budget,method=0,dither=0)
            mapped=np.asarray(q).ravel()[:len(remaining)]
            table=np.asarray(q.getpalette(),dtype=np.uint8).reshape(-1,3)[:budget]
            self.palette=np.vstack((channels(reserved),table))
            if protected is None:
                self.indices=mapped
            else:
                self.indices[~protected]=mapped+len(reserved)
        else:
            self.palette=channels(reserved)

    def color_id(self,value):
        code=int(value)
        if code not in self.color_ids:
            rgb=np.array([(code>>k)&255 for k in (16,8,0)],dtype=np.int32)
            self.color_ids[code]=int(np.argmin(((self.palette-rgb)**2).sum(axis=1)))
        return self.color_ids[code]

    def _prepare_edges(self):
        lab = self.materials.reshape(self.h,self.w)
        mid = lab[1:-1,1:-1]
        # A pixel qualifies for isolated-fill cleanup only if it was
        # part of a solid 3 x 3 patch. Never prune slender diagonal ink.
        patch = np.ones_like(mid,dtype=bool)
        for y in range(3):
            for x in range(3):
                patch &= lab[y:y+self.h-2,x:x+self.w-2] == mid
        for y in range(3):
            for x in range(3):
                self.interior[y:y+self.h-2,x:x+self.w-2] |= patch
        self.interior = self.interior.ravel()
        # Include tips a step or two from a solid patch, but only when
        # the tip has become completely surrounded by one other color.
        near = self.interior.reshape(self.h,self.w).copy()
        for _ in range(2):
            grown = near.copy()
            for y,x in ((1,0),(0,1),(1,2),(2,1)):
                view = np.s_[y:y+self.h-2,x:x+self.w-2]
                grown[1:-1,1:-1] |= near[view] & (lab[view]==mid)
            near = grown
        self.tips = near.ravel()

    def _trace_fine_lines(self, rgb, material):
        # Pull sampling can skip a single-pixel stroke when it is compressed.
        # Keep the neighboring ink centers so we can also project those
        # strokes forward and bridge any gaps, including diagonal steps.
        solid = material == 0
        key = np.where(solid, rgb, np.uint32(0xffffffff))
        pad = np.pad(key,1,mode='edge')
        fine = solid & (((pad[1:-1,:-2]!=key) & (pad[1:-1,2:]!=key)) |
                        ((pad[:-2,1:-1]!=key) & (pad[2:,1:-1]!=key)))
        ids = np.flatnonzero(fine).astype(np.int32)
        # Photographic texture is not a set of one-pixel line drawings.
        if len(ids) > self.n//2 or min(self.w,self.h)<2:
            ids = np.empty(0,dtype=np.int32)
        self.fine = ids
        self.py, self.px = [d.astype(np.float32) for d in np.divmod(ids,self.w)]
        if len(ids) == 0:
            return
        which = np.full(self.n,-1,dtype=np.int32)
        which[ids] = np.arange(len(ids),dtype=np.int32)
        a,b = [],[]
        for dx,dy in ((1,0),(-1,1),(0,1),(1,1)):
            ix = np.flatnonzero((self.px+dx>=0) & (self.px+dx<self.w) &
                                (self.py+dy<self.h)).astype(np.int32)
            j = ids[ix]+dx+dy*self.w
            ok = (which[j]>=0) & (rgb.ravel()[j] == rgb.ravel()[ids[ix]])
            a.append(ix[ok])
            b.append(which[j[ok]])
        self.link_a = np.concatenate(a)
        self.link_b = np.concatenate(b)

    def configure(self, amount=3, style=0, seed=103, pan='Off', fps=10):
        if fps not in RATES or pan not in PAN_VECTORS:
            raise ValueError('Unsupported GIF settings.')
        if not self.patterns:
            pan='Off'
        settings = (amount,style,seed,pan,fps)
        if self.settings == settings:
            return
        self.settings = settings
        self.frames.clear()
        self.amount = amount
        self.pan=pan
        self.fps=fps
        self.frame_ms=1000//fps
        self.nframes=LOOP_MS//self.frame_ms
        self.wiggling=bool(amount) and not self.uniform
        self.fixed=not self.wiggling and self.pan=='Off'
        # Sample the same four-second trajectory at either frame rate.
        # All frequencies are integral, with no duplicate endpoint.
        freq = (2,4,5,7,9,12,15) if style == 0 else (1,2,3,4)
        t = 2*np.pi*np.arange(self.nframes)[:,None]*np.array(freq)[None,:]/self.nframes
        self.weights = (np.concatenate([np.cos(t),np.sin(t)],axis=1)/np.sqrt(len(freq))).astype(np.float32)
        rng = np.random.default_rng(seed)
        self.layers = []
        for pitch, weight in ((34+amount*2,.75),(9+amount*2,.54),(4+amount*1.35,.14)):
            rows,cols = max(1,round(self.h/pitch)),max(1,round(self.w/pitch))
            self.layers.append(rng.standard_normal((2*len(freq),2,rows,cols)).astype(np.float32)*weight)
        # Pin only the component normal to the paper edge. This also prevents
        # outside colors from being introduced along a filled canvas border.
        def pin(span):
            t = np.arange(span,dtype=np.float32)
            return (amount*np.minimum(1,np.minimum(t,t[::-1])/(2*amount+3))).astype(np.float32)
        self.pin_x,self.pin_y=pin(self.w),pin(self.h)

    def displacement(self, frame):
        out = np.zeros((2,self.h,self.w),dtype=np.float32)
        weights = self.weights[frame % self.nframes]
        for layer in self.layers:
            # Smooth the motion, never the artwork. PIL mode F keeps subpixel
            # precision until the final sampling of the original pixel grid.
            small = np.einsum('i,ijkl->jkl',weights,layer)
            for axis in (0,1):
                out[axis] += np.asarray(Image.fromarray(small[axis]).resize((self.w,self.h),resample=3))
        out *= .73
        np.tanh(out,out=out)
        out[0] *= self.pin_x[None,:]
        out[1] *= self.pin_y[:,None]
        return out.reshape(2,-1)

    def source_map(self, frame):
        dx,dy = self.displacement(frame)
        src = self.grid - np.rint(dx).astype(np.int32) - np.rint(dy).astype(np.int32)*self.w
        if self.fine.size:
            # Invert the continuous sampling field at the original ink
            # centers. Do not round inside the iteration, as that can
            # oscillate by one pixel on either side of a diagonal.
            u,v = self.px,self.py
            for _ in range(5):
                ix = np.minimum(u.astype(np.int32),self.w-2)
                iy = np.minimum(v.astype(np.int32),self.h-2)
                a,b = u-ix.astype(np.float32), v-iy.astype(np.float32)
                idx = ix+iy*self.w
                def at(f):
                    upper = f[idx]*(1-a)+f[idx+1]*a
                    lower = f[idx+self.w]*(1-a)+f[idx+self.w+1]*a
                    return upper*(1-b)+lower*b
                u = np.clip(self.px + at(dx),0,self.w-1)
                v = np.clip(self.py + at(dy),0,self.h-1)
            x = np.rint(u).astype(np.int32)
            y = np.rint(v).astype(np.int32)
            src[x + self.w*y] = self.fine
            a,b = self.link_a,self.link_b
            gaps = (np.abs(x[a]-x[b])>1) | (np.abs(y[a]-y[b])>1)
            if gaps.any():
                a,b = a[gaps],b[gaps]
                length = np.maximum(np.abs(x[a]-x[b]),np.abs(y[a]-y[b]))
                for j in range(1,int(length.max())):
                    which = length > j
                    u,v = a[which], b[which]
                    step = j/length[which]
                    ix = x[u]+np.rint((x[v]-x[u])*step).astype(np.int32)
                    iy = y[u]+np.rint((y[v]-y[u])*step).astype(np.int32)
                    src[ix+self.w*iy] = self.fine[u]
        if min(self.w,self.h)<3:
            return src
        # At a sharp bend, independent X and Y rounding can strand a
        # single fill pixel on the other side of the pen. Correct only
        # artifacts from broad areas, leaving intended dots and thin lines.
        flat = self.materials[src]
        lab = flat.reshape(self.h,self.w)
        mid = lab[1:-1,1:-1]
        y,x = np.nonzero((mid!=lab[:-2,1:-1]) & (mid!=lab[2:,1:-1]) &
                         (mid!=lab[1:-1,:-2]) & (mid!=lab[1:-1,2:]))
        candidates = (y+1)*self.w+x+1
        top = flat[candidates-self.w]
        surrounded = ((top == flat[candidates+self.w]) & (top == flat[candidates-1]) &
                      (top == flat[candidates+1]))
        ids = candidates[self.interior[src[candidates]] | (surrounded & self.tips[src[candidates]])]
        if len(ids):
            # Use a repeated neighboring material if one exists.
            left,up,right,down = ids-1,ids-self.w,ids+1,ids+self.w
            a,b,c,d = flat[left],flat[up],flat[right],flat[down]
            choice = np.where((a==b)|(a==c)|(a==d),left,
                         np.where((b==c)|(b==d),up,np.where(c==d,right,ids)))
            src[ids] = src[choice]
        return src

    def pattern_at(self,code,x,y,i):
        spec=self.patterns[code]
        ax,ay=pan_shift(spec,self.pan,i,self.nframes)
        size=spec[3]
        tile=self.tiles[code]
        u=((x-spec[9]-ax)//size)%tile.shape[1]
        v=((y-spec[10]-ay)//size)%tile.shape[0]
        return tile[v,u]

    def render_patterns(self,result,src,i):
        # Look up the material at the moving source, then sample the tile
        # at the destination. Never translate a raster cut from the drawing.
        if self.uniform:
            y,x=np.ogrid[:self.h,:self.w]
            return self.pattern_at(int(self.codes[0]),x,y,i).ravel()
        codes=self.codes if src is None else self.codes[src]
        if len(self.patterns)<=4:
            for code in self.patterns:
                indices=np.flatnonzero(codes==code)
                y,x=np.divmod(indices,self.w)
                result[indices]=self.pattern_at(code,x,y,i)
        else:
            # Group once, avoiding a full canvas scan per fill in busy art.
            ids=np.flatnonzero(codes>=CUSTOM)
            labels=codes[ids]
            order=np.argsort(labels,kind='stable')
            ids,labels=ids[order],labels[order]
            for code in self.patterns:
                lo,hi=np.searchsorted(labels,[code,code+1])
                indices=ids[lo:hi]
                y,x=np.divmod(indices,self.w)
                result[indices]=self.pattern_at(code,x,y,i)
        return result

    def frame(self,number):
        i=0 if self.fixed else number%self.nframes
        if i in self.frames:
            return self.frames[i]
        result=self.indices
        src=None
        if not self.fixed:
            if not self.uniform:
                result=self.indices.copy()
            if self.wiggling:
                src=self.source_map(i)
                # Use the unmodified bitmap where the material has not
                # changed. Stationary dither and gradients never shimmer.
                moved=self.grid[self.materials[src]!=self.materials]
                mapped=src[moved]
                result[moved]=self.indices[mapped]
                marks=self.codes[mapped]
                old=(marks!=0)&(marks<CUSTOM)
                if old.any():
                    a,b=mapped[old],moved[old]
                    def parity(addr):
                        return 2*((addr//self.w)&1)+((addr%self.w)&1)
                    masks=marks[old]>>24
                    switch=(((masks>>parity(a))^(masks>>parity(b)))&1)!=0
                    other=(self.rgb[a[switch]]^marks[old][switch])&0xffffff
                    unique,rev=np.unique(other,return_inverse=True)
                    ids=np.array([self.color_id(c) for c in unique],dtype=np.uint8)
                    result[b[switch]]=ids[rev.ravel()]
                custom=marks>=CUSTOM
                for code in np.unique(marks[custom]):
                    if self.pan!='Off' and int(code) in self.patterns:
                        continue
                    spec=self.programs[int(code)-CUSTOM]
                    target=moved[marks==code]
                    x,y=(target%self.w).astype(np.int64),(target//self.w).astype(np.int64)
                    result[target]=np.where(foreground(spec,x,y),self.color_id(spec[1]),
                                            self.color_id(spec[2]))
            if self.pan!='Off':
                result=self.render_patterns(result,src,i)
        if len(self.frames)>=max(1,48000000//self.n):
            self.frames.pop(next(iter(self.frames)))
        self.frames[i]=result.reshape(self.h,self.w)
        return self.frames[i]

    def preview(self,number):
        pixels=self.frame(number)
        image=QImage(pixels.data,self.w,self.h,self.w,QImage.Format_Indexed8).copy()
        image.setColorTable(self.table)
        return image

    def _gif_parts(self,progress=None):
        """Stream indexed frames with a shared palette and exact pixel deltas."""
        palette=self.palette.tobytes().ljust(768,b'\0')
        count=1 if self.fixed else self.nframes
        delay=LOOP_MS//count//10

        def compress(pixels):
            height,width=pixels.shape
            frame=Image.frombytes('P',(width,height),pixels.tobytes())
            frame.putpalette(palette)
            buf=io.BytesIO()
            frame.save(buf,format='GIF',optimize=False,interlace=False)
            encoded=buf.getvalue()
            header=13+(3*(2<<(encoded[10]&7)) if encoded[10]&128 else 0)
            if encoded[header:header+1]!=b',' or encoded[-1:]!=b';':
                raise OSError('Unexpected single-frame GIF encoding.')
            return encoded[6:header],encoded[header:-1]

        previous=None
        for i in range(count):
            if progress is not None and not progress(i):
                raise InterruptedError()
            pixels=self.frame(i)
            left=top=0
            block=pixels
            mask=None
            if previous is not None:
                different=pixels!=previous
                rows=np.flatnonzero(different.any(axis=1))
                if rows.size:
                    cols=np.flatnonzero(different.any(axis=0))
                    top,left=int(rows[0]),int(cols[0])
                    bounds=np.s_[top:rows[-1]+1,left:cols[-1]+1]
                    block=pixels[bounds]
                    mask=different[bounds]
                else:
                    # Keep exact frame timing even when pixel rounding
                    # happens to give two identical consecutive frames.
                    block=pixels[:1,:1]
            screen,descriptor=compress(block)
            transparent=False
            if i==0:
                yield b'GIF89a'+screen+b'!\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00'
            elif mask is not None and len(self.palette)<256 and np.count_nonzero(mask)<.80*mask.size:
                # Index 255 is free only when all colors fit in 0..254.
                # Keep the smaller encoding. No actual ink is sacrificed.
                delta=np.where(mask,block,np.uint8(255))
                _,candidate=compress(delta)
                if len(candidate)<len(descriptor):
                    descriptor=candidate
                    transparent=True
            # Disposal 1 keeps the last frame. A fully opaque first frame
            # resets everything at the seam, including the drawing edges.
            yield (b'!\xf9\x04'+bytes([5 if transparent else 4])+delay.to_bytes(2,'little')
                   +bytes([255 if transparent else 0,0]))
            yield b','+left.to_bytes(2,'little')+top.to_bytes(2,'little')+descriptor[5:]
            previous=pixels
        yield b';'

    def encode(self):
        return b''.join(self._gif_parts())

    def save(self,path,progress=None):
        output=QSaveFile(str(path))
        if not output.open(QIODevice.WriteOnly):
            raise OSError(output.errorString())
        try:
            for data in self._gif_parts(progress):
                if output.write(data)!=len(data):
                    raise OSError(output.errorString())
        except Exception:
            output.cancelWriting()
            raise
        if not output.commit():
            raise OSError(output.errorString())


# Original, grid-aligned artwork for the application chrome. These images are
# only used by the interface and never composited into the user's document.
MOTH = (
    '......#.......#......',
    '.......#.....#.......',
    '.####..#.....#..####.',
    '#pppp##.#####.##pppp#',
    '#pvvvpp#ooooo#ppvvvp#',
    '#vvwwvv#o#o#o#vvwwvv#',
    '.#vwwvvv#ooo#vvvwwv#.',
    '.#vvvppv#yyy#vppvvv#.',
    '..##pvvv#ooo#vvvp##..',
    '....####nyyyn####....',
    '...#qttt#ooo#tttq#...',
    '...#ttqt#oyo#tqtt#...',
    '...#qqt#.###.#tqq#...',
    '....###.......###....',
)
MOTH_INK = {'#': INK, 'n': INK, 'p': '#d2acff', 'v': '#8961ed',
            'q': '#abead5', 't': '#40b2a7', 'o': '#ff9863',
            'y': '#ffdc7f', 'w': '#ffe7b2'}

def pixels(rows, colors, scale=1):
    image = QImage(max(map(len, rows)), len(rows), QImage.Format_ARGB32)
    image.fill(Qt.transparent)
    for y, row in enumerate(rows):
        for x, key in enumerate(row):
            if key in colors:
                image.setPixelColor(x, y, QColor(colors[key]))
    if scale != 1:
        image = image.scaled(image.size() * scale, Qt.IgnoreAspectRatio, Qt.FastTransformation)
    return QPixmap.fromImage(image)


def wordmark():
    letters = {
        'd': ('00001','00001','01111','10001','10001','10001','01111'),
        'o': ('00000','00000','01110','10001','10001','10001','01110'),
        't': ('0100','0100','1111','0100','0100','0100','0011'),
        'm': ('0000000','0000000','1110110','1001001','1001001','1001001','1001001'),
        'h': ('10000','10000','11110','10001','10001','10001','10001'),
    }
    rows = ['0'.join(letters[letter][y] for letter in 'dotmoth') for y in range(7)]
    return pixels(rows, {'1': INK}, 3)


def landscape(colors):
    """A little palette sampler. Every point is an actual selectable swatch."""
    import random
    rng = random.Random(197)
    w, h = 136, 40
    img = QImage(w, h, QImage.Format_RGB32)
    c = [QColor(col).rgb() for col in colors]

    def px(x, y, index):
        if 0 <= x < w and 0 <= y < h:
            img.setPixel(x, y, c[index])

    def stripe(y, left, right, index):
        for x in range(left, right+1):
            px(x, y, index)

    def ridge(points, index):
        for (a, ya), (b, yb) in zip(points, points[1:]):
            for x in range(a, b):
                top = round(ya+(yb-ya)*(x-a)/(b-a))
                for y in range(top, 26):
                    px(x, y, index)

    def pine(x, base, height, index):
        for i in range(height):
            y = base-height+i
            r = int(i*0.22 - (i%4)*0.12)
            stripe(y, x-r, x+r, index)
            if r and not i % 3:
                px(x-r-1, y, index)
                px(x+r+1, y, index)
        px(x, base, index)

    # A band of ordered dithering between each pair of sky colors.
    for y in range(h):
        for x in range(w):
            if y < 26:
                col = (13, 19, 16, 22, 17)[min(y//5, 4)]
                if y % 5 == 4 and y < 20 and (x+y)%2:
                    col = (19, 16, 22, 17)[y//5]
                if (x-48)**2+(y-15)**2 <= 49:
                    col = 23
            else:
                col = 14 if y < 29 else (8 if y < 35 else 2)
                if y in (28, 34) and (x+y)%2:
                    col = 8 if y == 28 else 2
            px(x, y, col)
    for x, y in [(4,4),(12,9),(29,3),(75,5),(94,2),(128,7),(110,9),(67,1)]:
        px(x, y, 18)
        if x in (29,75,128):
            for offset in (-1,1):
                px(x+offset, y, 23)
                px(x, y+offset, 23)
    for y, x, length in [(10,1,17),(9,10,13),(8,12,4),(14,33,12),(16,51,17),
                         (11,70,14),(10,73,6),(13,87,19),(12,95,15),(6,116,7)]:
        stripe(y, x, x+length, 22)
    ridge([(0,12),(13,18),(23,13),(42,22),(58,19),(64,20),(82,11),
           (101,23),(116,22),(136,15)], 13)
    ridge([(0,16),(19,21),(26,20),(51,25),(62,22),(68,23),(87,18),
           (100,25),(114,25),(136,16)], 7)
    for x in range(0, w):
        if x < 34 or 77 < x < 94 or x > 120:
            pine(x, 25, rng.randint(1, max(2, min(9, abs(x-53)//7))), 2)
    for y in range(26, h):
        for _ in range(6):
            x = rng.randrange(w)
            stripe(y, x, x + rng.randint(1,7), rng.choice((14,8,13,20) if y < 31 else (7,8,14)))
        if y < 36:
            r = rng.randint(2,9) if y < 32 else rng.randint(1,4)
            stripe(y, 48-r+rng.randint(-2,3), 48+r, 23 if y < 29 else 17)
    for x, base, height in [(2,29,18),(9,29,21),(16,30,13),(22,30,11),
                             (82,30,9),(89,28,12),(132,28,17),(125,29,12)]:
        pine(x, base, height, 1)
    for x in range(w):
        base = min(28 + x//4, 29 + abs(x-116)//3)
        if x > 118:
            base = 29-(x-115)//6
        top = base+rng.randrange(3)
        if x < 26 or 87 < x < 96 or x > 118:
            for y in range(top-rng.randint(1,4), top):
                px(x, y, 9 if x%2 else 1)
        for y in range(top, h):
            px(x, y, 1)
        if x % 4 == 0 and (80 < x < 96 or x > 118):
            px(x, top-2, 17 if x%3 else 16)
    # A cat on the shore, watching the reflection.
    cat = (
        '..#.....#...........', '..##...##...........',
        '..#######...........', '.#########..........',
        '.#########..........', '..#######...........',
        '...#####............', '...######...........',
        '...#######..........', '..#########.......##',
        '..#########.......##', '..##########.....##.',
        '..################..', '..###############...',
    )
    for dy, line in enumerate(cat):
        for dx, bit in enumerate(line):
            if bit == '#':
                px(98+dx, 17+dy, 1)
    for y in (30,31,32):
        stripe(y, 99, 111, 1)
    return img


def glyph(name, color=INK, size=20):
    """Compact line icons with a 24-unit coordinate grid."""
    pm = QPixmap(size*3, size*3)
    pm.fill(Qt.transparent)
    pm.setDevicePixelRatio(3)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(size/24, size/24)
    paint = QColor(color)
    p.setPen(QPen(paint, 1.9, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))

    def line(*points):
        p.drawPolyline(QPolygon([QPoint(x,y) for x,y in points]))

    def box(x, y, w, h, r=1):
        p.drawRoundedRect(QRectF(x, y, w, h), r, r)

    if name == 'Pen':
        line((4,15),(16,3),(21,8),(9,20),(3,21),(4,15),(9,20))
        line((13,6),(18,11))
    elif name == 'Fill':
        line((2,13),(11,4),(20,13),(11,21),(2,13))
        line((6,2),(12,9))
        line((3,13),(19,13))
        p.setBrush(paint)
        p.drawEllipse(QRectF(18.3,17.3,2.8,3.2))
    elif name in ('Gradient','Linear'):
        for xx in range(5):
            for yy in range(5):
                if xx==0 or (xx==1 and yy!=3) or (xx==2 and yy%2==0) or (xx==3 and yy in (1,3)) or (xx==4 and yy==2):
                    p.fillRect(2+xx*4,2+yy*4,3,3,paint)
    elif name=='Radial':
        for n in (3,8):
            p.drawEllipse(QPoint(12,12),n,n)
    elif name=='Pattern':
        for y in (4,12,20):
            for x in (4,12,20):
                if (x+y)%16:
                    line((x-2,y),(x+2,y))
                    line((x,y-2),(x,y+2))
                else:
                    p.fillRect(x-1,y-1,2,2,paint)
    elif name=='moon':
        path=QPainterPath(QPointF(20,15))
        path.cubicTo(14,18,6,10,10,3)
        path.cubicTo(-3,7,4,25,16,20)
        path.cubicTo(18,19,20,17,20,15)
        p.drawPath(path)
        line((17,3),(17,9))
        line((14,6),(20,6))
    elif name=='sun':
        p.drawEllipse(QPoint(12,12),5,5)
        for k in range(8):
            ang=k*math.pi/4
            line(*[(12+round(r*math.cos(ang)),12+round(r*math.sin(ang))) for r in (8,10)])
    elif name == 'Dither':
        p.setRenderHint(QPainter.Antialiasing, False)
        for yy in range(4):
            for xx in range(4):
                if not (xx+yy)%2:
                    p.fillRect(3+xx*4,3+yy*4,4,4,paint)
        p.setPen(QPen(paint, 1.3))
        box(3,3,16,16,0)
    elif name == 'Pick':
        line((11,8),(4,15),(4,18),(3,21),(6,20),(9,20),(16,13))
        line((9,6),(18,15))
        line((12,9),(17,4),(19,3),(21,5),(20,7),(15,12))
    elif name == 'wiggle':
        for y in (9,16):
            path = QPainterPath(QPointF(2,y))
            path.cubicTo(6,y-10, 9,y+10, 14,y)
            path.cubicTo(17,y-6, 20,y-3, 22,y)
            p.drawPath(path)
    elif name == 'pause':
        p.fillRect(6,4,4,16,paint)
        p.fillRect(14,4,4,16,paint)
    elif name == 'play':
        p.setBrush(paint)
        p.drawPolygon(QPolygon([QPoint(7,4),QPoint(19,12),QPoint(7,20)]))
    elif name == 'shuffle':
        line((3,6),(6,6),(9,9))
        line((14,15),(17,18),(21,18))
        line((18,15),(21,18),(18,21))
        line((3,18),(6,18),(17,6),(21,6))
        line((18,3),(21,6),(18,9))
    elif name == 'new':
        line((5,3),(14,3),(19,8),(19,21),(5,21),(5,3))
        line((14,3),(14,8),(19,8))
        line((9,14),(15,14))
        line((12,11),(12,17))
    elif name == 'open':
        line((3,17),(3,5),(10,5),(12,8),(19,8),(19,11))
        line((3,19),(6,11),(22,11),(19,19),(3,19))
    elif name == 'save':
        line((4,3),(16,3),(20,7),(20,21),(4,21),(4,3))
        line((8,3),(8,9),(15,9),(15,3))
        line((8,20),(8,14),(16,14),(16,20))
    elif name in ('undo','redo'):
        if name == 'redo':
            p.translate(24,0)
            p.scale(-1,1)
        line((9,4),(3,10),(9,16))
        path = QPainterPath(QPointF(4,10))
        path.lineTo(13,10)
        path.cubicTo(19,10,21,14,21,19)
        p.drawPath(path)
    elif name in ('left','right','down'):
        if name == 'right':
            p.translate(24,0)
            p.scale(-1,1)
        elif name == 'down':
            p.translate(0,24)
            p.rotate(-90)
        line((15,5),(8,12),(15,19))
    elif name == 'swap':
        line((3,8),(20,8),(16,4))
        line((21,16),(4,16),(8,20))
    elif name in ('plus','minus'):
        line((5,12),(19,12))
        if name == 'plus':
            line((12,5),(12,19))
    elif name in ('primary','secondary'):
        box(5,2,14,20,7)
        line((12,2),(12,10))
        line((5,10),(19,10))
        p.setBrush(paint)
        box(7 if name=='primary' else 13,5,3.8,4,1)
    elif name == 'bounds':
        box(4,4,16,16,0)
        for x in (3,17):
            for y in (3,17):
                p.fillRect(x,y,5,5,paint)
    elif name == 'cross':
        p.drawEllipse(QRect(5,5,14,14))
        line((12,2),(12,7))
        line((12,17),(12,22))
        line((2,12),(7,12))
        line((17,12),(22,12))
    elif name == 'help':
        p.drawEllipse(QRectF(2.5,2.5,19,19))
        path = QPainterPath(QPointF(9,9))
        path.cubicTo(9,5,16,5,15,9)
        path.cubicTo(15,11,12,11,12,14)
        p.drawPath(path)
        line((12,17),(12,17))
    p.end()
    return pm


def pixels_between(a,b):
    """Every next pen center on a line, omitting the already drawn start."""
    x,y=a
    ex,ey=b
    dx,dy=abs(ex-x),-abs(ey-y)
    sx,sy=(1 if x<ex else -1),(1 if y<ey else -1)
    err=dx+dy
    while (x,y)!=(ex,ey):
        twice=2*err
        if twice>=dy:
            err+=dy
            x+=sx
        if twice<=dx:
            err+=dx
            y+=sy
        yield x,y


class Stroke:
    """Sample by distance rather than event time, even during a fast drag."""
    def __init__(self,point,ink,size,wiggle,perfect):
        self.raw=self.target=point
        self.ink,self.width=ink,size
        self.amount,self.perfect=wiggle,perfect
        self.distance=0
        self.phase=random.random()*math.tau if wiggle else 0
        self.prev=self.pending=None

    def offset(self,p):
        x,y=p
        t=self.distance/(4+self.amount*.8)
        s=self.phase
        a=min(self.distance*.38,self.amount)
        return (x+round(a*(.72*math.sin(t+s)+.28*math.cos(2.41*t-s))),
                y+round(a*(.74*math.sin(1.23*t-s)+.26*math.cos(2.88*t+s))))

    def advance(self,end):
        for pt in pixels_between(self.raw,end):
            self.distance+=math.hypot(pt[0]-self.raw[0],pt[1]-self.raw[1])
            self.raw=pt
            target=self.offset(pt) if self.amount else pt
            yield from pixels_between(self.target,target)
            self.target=target

    def apply(self,image,tags,end=None,finish=False):
        # Delay one point so an elbow can be removed without erasing
        # pre-existing paint beneath the stroke, even on self-intersections.
        painter,mask=QPainter(image),QPainter(tags)
        mask.setCompositionMode(QPainter.CompositionMode_Source)
        ink=QColor(self.ink)
        n=self.width
        def stamp(pt):
            x,y=pt[0]-n//2,pt[1]-n//2
            painter.fillRect(x,y,n,n,ink)
            mask.fillRect(x,y,n,n,Qt.transparent)
        if end is None and not finish:
            stamp(self.raw)
            self.prev=self.raw
        if end is not None:
            for pt in self.advance(end):
                if not self.perfect:
                    stamp(pt)
                else:
                    if self.pending is not None:
                        ax,ay=self.prev
                        bx,by=self.pending
                        cx,cy=pt
                        corner=(abs(cx-ax)==abs(cy-ay)==1 and
                                abs(bx-ax)+abs(by-ay)==1 and abs(cx-bx)+abs(cy-by)==1)
                        if not corner:
                            stamp(self.pending)
                            self.prev=self.pending
                    self.pending=pt
        if finish and self.pending is not None:
            stamp(self.pending)
            self.pending=None
        painter.end()
        mask.end()


class Canvas(QWidget):
    drawingChanged=pyqtSignal()
    changed=pyqtSignal()
    picked=pyqtSignal(str,int)
    coords=pyqtSignal(str)
    zoomed=pyqtSignal(float)

    def __init__(self,w=SIDE,h=SIDE):
        super().__init__()
        self.setMinimumSize(424,390)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.ClickFocus)
        self.setAccessibleName('Drawing canvas')
        self.image=blank(w,h)
        self.tags=plain_tags(w,h)
        self.mark_saved()
        self.undo_items,self.redo_items=[],[]
        self.zoom=1
        self.offset=QPoint()
        self.tool,self.size_px,self.density='Pen',1,2
        self.cell,self.levels=1,33
        self.gradient_mode='Linear'
        self.texture=PATTERNS[0]
        self.wobble=0
        self.perfect=False
        self.colors=['#000000','#ffffff']
        self.cursor_pos=self.pan_start=self.previous=None
        self.space=False
        self.before=self.pen=self.drag=None
        self.stroke_button=self.pan_button=None
        self.small_key=self.small_image=None
        self.update_matte()

    def update_matte(self):
        self.pattern=QPixmap(16,16)
        self.pattern.fill(QColor(MATTE))
        p=QPainter(self.pattern)
        p.fillRect(7,7,2,2,QColor(DOT))
        p.end()
        self.update()

    def snapshot(self):
        return QImage(self.image),QImage(self.tags)

    def mark_saved(self):
        self.saved,self.saved_tags=self.snapshot()

    def dirty(self):
        return self.image!=self.saved or self.tags!=self.saved_tags

    def replace(self,image,tags=None):
        self.finish()
        self.image=image
        self.tags=tags if tags is not None else guess_tags(image)
        self.mark_saved()
        self.drawingChanged.emit()
        self.undo_items.clear()
        self.redo_items.clear()
        self.fit()
        self.changed.emit()
        self.update()

    def resize_artwork(self,w,h,anchor):
        self.finish()
        if (w,h)==(self.image.width(),self.image.height()):
            return
        before=self.snapshot()
        self.image,self.tags=resize_art(self.image,self.tags,w,h,anchor)
        self.commit(before)
        self.fit()

    def commit(self,before):
        if before[0]!=self.image or before[1]!=self.tags:
            self.undo_items.append(before)
            self.redo_items.clear()
            # Limit the retained bitmap history for large canvases.
            total=sum(im.byteCount()*2 for im,_ in self.undo_items)
            while len(self.undo_items)>1 and (len(self.undo_items)>HISTORY or total>256*1024**2):
                total-=self.undo_items.pop(0)[0].byteCount()*2
            self.changed.emit()
            self.update()

    def finish(self,cancel=False):
        if self.before is not None:
            before,self.before=self.before,None
            self.stroke_button=None
            if cancel or (self.drag and self.drag['start']==self.drag['end']):
                self.image,self.tags=before
            else:
                if self.drag:
                    self.render_drag(False)
                elif self.pen:
                    self.pen.apply(self.image,self.tags,finish=True)
                self.commit(before)
            self.pen=self.drag=None
            self.update()
        self.pan_start=self.pan_button=None
        self.refresh_cursor()

    def undo(self,redo=False):
        self.finish()
        src,dst=((self.redo_items,self.undo_items) if redo else
                 (self.undo_items,self.redo_items))
        if src:
            size=self.image.size()
            dst.append(self.snapshot())
            self.image,self.tags=src.pop()
            if self.image.size()!=size:
                self.fit()
            self.changed.emit()
            self.update()

    def paper_size(self):
        return QSize(max(1,round(self.image.width()*self.zoom)),
                     max(1,round(self.image.height()*self.zoom)))

    def home(self):
        box=self.paper_size()
        return QPoint((self.width()-box.width())//2,(self.height()-box.height())//2)

    def origin(self):
        return self.home()+self.offset

    def image_pos(self,pos):
        rel=pos-self.origin()
        box=self.paper_size()
        return (rel.x()*self.image.width()//box.width(),rel.y()*self.image.height()//box.height())

    def screen_pos(self,point):
        box=self.paper_size()
        return self.origin()+QPoint(round((point[0]+.5)*box.width()/self.image.width()),
                                    round((point[1]+.5)*box.height()/self.image.height()))

    def constrain(self):
        def limit(v,span,canvas):
            excess=max(0,(canvas-span)//2+16)
            return min(max(v,-excess),excess)
        box=self.paper_size()
        self.offset=QPoint(limit(self.offset.x(),self.width(),box.width()),
                           limit(self.offset.y(),self.height(),box.height()))

    def resizeEvent(self,event):
        self.constrain()
        self.refresh_cursor()

    def fit(self):
        self.offset=QPoint()
        scale=min((max(1,self.width()-32))/self.image.width(),
                  (max(1,self.height()-32))/self.image.height(),1)
        self.set_zoom(scale)
        self.offset=QPoint()
        self.refresh_cursor()
        self.update()

    def set_zoom(self,value,anchor=None):
        if self.before is not None or self.pan_start is not None:
            return
        if anchor is None:
            anchor=self.rect().center()
        old=self.zoom
        rel=anchor-self.origin()
        self.zoom=value
        self.offset=anchor-self.home()-QPoint(round(rel.x()*value/old),round(rel.y()*value/old))
        self.constrain()
        self.zoomed.emit(self.zoom)
        self.refresh_cursor()
        self.update()

    def step(self,delta,anchor=None):
        if delta>0:
            value=next((z for z in ZOOMS if z>self.zoom+1e-6),ZOOMS[-1])
        else:
            value=next((z for z in reversed(ZOOMS) if z<self.zoom-1e-6),self.zoom)
        self.set_zoom(value,anchor)

    def wheelEvent(self,event):
        dy=event.angleDelta().y()
        if dy:
            self.step(1 if dy>0 else -1,event.pos())
        event.accept()

    def refresh_cursor(self):
        inside=False
        coord_text='— , —'
        if self.cursor_pos is not None:
            x,y=self.image_pos(self.cursor_pos)
            inside=self.image.valid(x,y)
            if inside:
                coord_text=f'{x}, {y}'
        if self.pan_start is not None:
            cursor=Qt.ClosedHandCursor
        elif self.space:
            cursor=Qt.OpenHandCursor
        elif inside or self.before is not None:
            cursor=Qt.CrossCursor
        else:
            cursor=Qt.ArrowCursor
        if self.cursor().shape()!=cursor:
            self.setCursor(cursor)
        self.coords.emit(coord_text)

    def mousePressEvent(self,event):
        button=event.button()
        if self.before is not None or self.pan_start is not None:
            return
        self.cursor_pos=event.pos()
        if button==Qt.MiddleButton or self.space:
            self.pan_start=event.pos()-self.offset
            self.pan_button=button
            self.refresh_cursor()
            self.update()
            return
        x,y=self.image_pos(event.pos())
        if not self.image.valid(x,y) or button not in (Qt.LeftButton,Qt.RightButton):
            return
        which=int(button==Qt.RightButton or bool(event.modifiers() & Qt.ShiftModifier))
        a,b=self.colors[which],self.colors[1-which]
        if self.tool=='Pick' or event.modifiers() & Qt.ControlModifier:
            self.picked.emit(self.image.pixelColor(x,y).name(),which)
        elif self.tool in ('Fill','Dither','Pattern'):
            before=self.snapshot()
            flood(self.image,x,y,a,b if self.tool!='Fill' else None,
                  self.density,self.tags,self.cell,self.texture if self.tool=='Pattern' else 'Dither')
            self.commit(before)
        else:
            self.before=self.snapshot()
            self.stroke_button=button
            if self.tool=='Gradient':
                self.drag=dict(area=connected(self.image,x,y),start=(x,y),end=(x,y),
                               mode=self.gradient_mode,inks=(a,b),cell=self.cell,levels=self.levels)
            else:
                self.pen=Stroke((x,y),a,self.size_px,self.wobble,self.perfect)
                self.pen.apply(self.image,self.tags)
        self.refresh_cursor()
        self.update()

    def render_drag(self,preview=True):
        data=self.drag
        spec=describe(data['mode'],*data['inks'],data['cell'],data['levels'],
                      data['start'],data['end'])
        paint_region(self.image,self.tags,data['area'],spec,preview)

    def extend(self,pos):
        point=self.image_pos(pos)
        if self.drag:
            if self.drag['end']!=point:
                self.drag['end']=point
                if point==self.drag['start']:
                    self.image=QImage(self.before[0])
                else:
                    self.render_drag()
        elif self.pen and self.pen.raw!=point:
            self.pen.apply(self.image,self.tags,point)

    def mouseMoveEvent(self,event):
        self.cursor_pos=event.pos()
        if self.pan_start is not None:
            self.offset=event.pos()-self.pan_start
            self.constrain()
        elif self.before is not None:
            self.extend(event.pos())
        self.refresh_cursor()
        self.update()

    def mouseReleaseEvent(self,event):
        self.cursor_pos=event.pos() if self.rect().contains(event.pos()) else None
        if self.before is not None and event.button()==self.stroke_button:
            self.extend(event.pos())
            self.finish()
        elif self.pan_start is not None and event.button()==self.pan_button:
            self.finish()
        self.refresh_cursor()
        self.update()

    def leaveEvent(self,event):
        self.cursor_pos=None
        self.refresh_cursor()
        self.update()

    def paintEvent(self,event):
        p=QPainter(self)
        p.drawTiledPixmap(self.rect(),self.pattern)
        square=QRect(self.origin(),self.paper_size())
        p.fillRect(square.adjusted(-1,-1,1,1).translated(3,4),QColor(SHADOW))
        p.fillRect(square.adjusted(-1,-1,1,1),QColor('#817b95' if DARK else '#a6a1b9'))
        p.setRenderHint(QPainter.SmoothPixmapTransform,False)
        # Average only the reduced preview. Sampling every other pixel at
        # 50% would make a two-color checkerboard look like a solid fill.
        if self.zoom<1:
            key=(self.image.cacheKey(),square.width(),square.height())
            if key!=self.small_key:
                self.small_image=self.image.scaled(square.size(),Qt.IgnoreAspectRatio,Qt.SmoothTransformation)
                self.small_key=key
            p.drawImage(square,self.small_image)
        else:
            self.small_key=self.small_image=None
            p.drawImage(square,self.image)
        p.setClipRect(square)
        if self.drag:
            a,b=self.screen_pos(self.drag['start']),self.screen_pos(self.drag['end'])
            for color,thickness in ((Qt.black,3),(Qt.white,1)):
                p.setPen(QPen(color,thickness))
                p.drawLine(a,b)
                p.drawEllipse(a,4,4)
                p.drawEllipse(b,4,4)
                if self.drag['mode']=='Radial':
                    r=round(math.hypot(a.x()-b.x(),a.y()-b.y()))
                    p.drawEllipse(a,r,r)
        if self.pen and self.pen.pending is not None:
            x,y=self.pen.pending
            n=self.pen.width
            z=self.zoom
            p.fillRect(QRectF(square.x()+(x-n//2)*z,square.y()+(y-n//2)*z,n*z,n*z),
                       QColor(self.pen.ink))
        if self.cursor_pos is not None and self.tool=='Pen' and not self.space and self.pan_start is None:
            x,y=self.image_pos(self.cursor_pos)
            if self.image.valid(x,y):
                n=self.pen.width if self.pen else self.size_px
                z=self.zoom
                if n*z>=4:
                    tip=QRect(self.origin()+QPoint(round((x-n//2)*z),round((y-n//2)*z)),
                              QSize(round(n*z),round(n*z)))
                    p.setPen(QPen(Qt.white,1))
                    p.drawRect(tip.adjusted(-2,-2,1,1))
                    p.setPen(QPen(Qt.black,1))
                    p.drawRect(tip.adjusted(-1,-1,0,0))
        p.end()


def row(spacing=0):
    layout = QHBoxLayout()
    layout.setContentsMargins(0,0,0,0)
    layout.setSpacing(spacing)
    return layout


def column(spacing=0):
    layout = QVBoxLayout()
    layout.setContentsMargins(0,0,0,0)
    layout.setSpacing(spacing)
    return layout


def label(text, name='label'):
    obj = QLabel(text)
    obj.setObjectName(name)
    return obj


def symbol(name, size=18):
    img = label('')
    img._symbol,img._glyph_size=name,size
    img.setPixmap(glyph(name, MUTED, size))
    return img


def divider(vertical=False):
    obj = QFrame()
    obj.setObjectName('divider')
    if vertical:
        obj.setFixedSize(1,24)
    else:
        obj.setFixedHeight(1)
    return obj


def button(icon, hint, action, text='', name='flat', width=34, height=34, size=19):
    result = QPushButton(text)
    result._symbol=icon
    result.setObjectName(name)
    result.setFocusPolicy(Qt.TabFocus)
    if icon:
        pm = glyph(icon, '#ffffff' if name == 'save' else INK, size)
        result.setIcon(QIcon(pm))
        result.setIconSize(QSize(size,size))
    result.setToolTip(hint)
    result.setAccessibleName(hint.split('  ')[0])
    result.setFixedSize(width, height)
    result.setCursor(Qt.PointingHandCursor)
    result.clicked.connect(lambda checked=False: action())
    return result


class ToolButton(QPushButton):
    def __init__(self, tool, hint):
        super().__init__()
        self.tool = tool
        self.setToolTip(hint)
        self.setAccessibleName(tool)
        self.setFixedSize(86, 53)
        self.setCursor(Qt.PointingHandCursor)
        self.setCheckable(True)
        self.setFocusPolicy(Qt.TabFocus)
        self.icons = [glyph(tool,c,21) for c in (INK,ACCENT)]

    def paintEvent(self,event):
        p = QPainter(self)
        on = self.isChecked()
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(ACCENT if on or self.hasFocus() else LINE), 1.5 if on else 1))
        p.setBrush(QColor(LILAC if on else HOVER if self.underMouse() else BASE))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1,1,-1,-1),7,7)
        p.drawPixmap(33,6,self.icons[int(on)])
        p.setPen(QColor(ACCENT if on else INK))
        font = p.font()
        font.setPixelSize(13)
        font.setBold(True)
        p.setFont(font)
        p.drawText(QRect(0,27,86,21),Qt.AlignCenter,self.tool)
        p.end()


class InkButton(QPushButton):
    def __init__(self, which):
        super().__init__()
        self.which = which
        self.setFocusPolicy(Qt.TabFocus)
        self.setFixedSize(115,38)
        self.setToolTip('Choose a custom ' + ('secondary' if which else 'primary') + ' color')
        self.setCursor(Qt.PointingHandCursor)
        self.color = '#000000'

    def set_color(self, color):
        self.color = color
        self.setAccessibleName(('Secondary ' if self.which else 'Primary ') + color)
        self.update()

    def paintEvent(self,event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(ACCENT if self.hasFocus() or self.underMouse() else LINE),1))
        p.setBrush(QColor(BASE))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(.5,.5,-.5,-.5),6,6)
        p.setPen(QPen(QColor(0,0,0,40),1))
        p.setBrush(QColor(self.color))
        p.drawRoundedRect(QRectF(7,7,24,24),3,3)
        p.setPen(QColor(INK))
        font = QFont('DejaVu Sans Mono')
        font.setPixelSize(13)
        p.setFont(font)
        p.drawText(QRect(36,0,73,38), Qt.AlignCenter, self.color.upper())
        p.end()


class PaletteView(QWidget):
    selected = pyqtSignal(int, int)
    HEIGHT = 144

    def __init__(self):
        super().__init__()
        self.setAccessibleName('Color swatches')
        self.setFixedSize(272,self.HEIGHT)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.TabFocus)
        self.colors, self.active = SCHEMES[0][1], ['#000000','#ffffff']
        self.hover, self.focus_cell = -1, 0

    def cell(self, i):
        return QRect((i%6)*46, (i//6)*37, 42, 33)

    def index_at(self, pos):
        i = (pos.y()//37)*6 + pos.x()//46
        return i if 0 <= i < 24 and self.cell(i).contains(pos) else -1

    def mouseMoveEvent(self,event):
        i = self.index_at(event.pos())
        if i != self.hover:
            self.hover = i
            self.setCursor(Qt.PointingHandCursor if i >= 0 else Qt.ArrowCursor)
            self.setToolTip((self.colors[i].upper() + '  ·  Left for primary, right for secondary') if i >= 0 else '')
            self.update()

    def leaveEvent(self,event):
        self.hover = -1
        self.update()

    def mousePressEvent(self,event):
        i = self.index_at(event.pos())
        if i >= 0 and event.button() in (Qt.LeftButton, Qt.RightButton):
            self.focus_cell = i
            secondary = int(event.button() == Qt.RightButton or bool(event.modifiers() & Qt.ShiftModifier))
            self.selected.emit(i,secondary)
            self.update()

    def keyPressEvent(self,event):
        key = event.key()
        moves = {Qt.Key_Left:-1, Qt.Key_Right:1, Qt.Key_Up:-6, Qt.Key_Down:6}
        if key in moves:
            self.focus_cell = (self.focus_cell+moves[key])%24
            self.update()
        elif key in (Qt.Key_Return, Qt.Key_Enter, Qt.Key_Space):
            self.selected.emit(self.focus_cell, int(bool(event.modifiers() & Qt.ShiftModifier)))
        else:
            super().keyPressEvent(event)

    def paintEvent(self,event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        for i, value in enumerate(self.colors):
            rect = QRectF(self.cell(i)).adjusted(.5,.5,-.5,-.5)
            p.setBrush(QColor(value))
            hover = i == self.hover or (self.hasFocus() and i == self.focus_cell and self.hover < 0)
            p.setPen(QPen(QColor(INK) if hover else QColor(0,0,0,32),2 if hover else 1))
            p.drawRoundedRect(rect, 4, 4)
            if hover:
                p.setPen(QPen(Qt.white,1))
                p.setBrush(Qt.NoBrush)
                p.drawRoundedRect(rect.adjusted(2,2,-2,-2),2,2)
            for j, active in enumerate(self.active):
                if active != value:
                    continue
                marker = QRectF(rect.x()+4+18*j, rect.y()+8, 16,16)
                p.setBrush(QColor('#ffffff' if j==0 else '#2b273d'))
                p.setPen(QPen(QColor('#2b273d' if j==0 else '#ffffff'),1))
                p.drawEllipse(marker)
                f = p.font()
                f.setBold(True)
                f.setPixelSize(10)
                p.setFont(f)
                p.drawText(marker, Qt.AlignCenter, 'S' if j else 'P')
        p.end()


class Sampler(QLabel):
    selected = pyqtSignal(str,int)

    def __init__(self):
        super().__init__()
        self.setFixedSize(272,80)
        self.setCursor(Qt.CrossCursor)
        self.setToolTip('Sample this palette preview with the left or right mouse button.')
        self.setAccessibleName('Palette preview')

    def show_scheme(self, swatches):
        self.scene = landscape(swatches)
        self.setPixmap(QPixmap.fromImage(self.scene.scaled(272,80,Qt.IgnoreAspectRatio,Qt.FastTransformation)))

    def mousePressEvent(self,event):
        if event.button() in (Qt.LeftButton,Qt.RightButton):
            i = int(event.button() == Qt.RightButton or bool(event.modifiers() & Qt.ShiftModifier))
            self.selected.emit(self.scene.pixelColor(event.x()//2,event.y()//2).name(), i)


class SchemeBox(QComboBox):
    def __init__(self):
        super().__init__()
        self.setFocusPolicy(Qt.TabFocus)
        self.setFixedSize(188,34)
        self.setMaxVisibleItems(12)
        self.setIconSize(QSize(35,14))
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName('Color scheme')
        self.setToolTip('Select a color scheme. Existing artwork stays as it is.')
        for name, scheme in SCHEMES:
            thumb = QPixmap(35,14)
            p = QPainter(thumb)
            for i, swatch in enumerate((1,8,15,16,23)):
                p.fillRect(i*7,0,7,14,QColor(scheme[swatch]))
            p.end()
            self.addItem(QIcon(thumb), name)
        self.arrow = glyph('down',INK,16)

    def wheelEvent(self, event):
        event.ignore()

    def paintEvent(self,event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor(BASE))
        p.setPen(QPen(QColor(ACCENT if self.underMouse() or self.hasFocus() else LINE),1))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(.5,.5,-.5,-.5),5,5)
        p.drawPixmap(10,10,self.itemIcon(self.currentIndex()).pixmap(35,14))
        p.setPen(QColor(INK))
        f = p.font()
        f.setPixelSize(13)
        f.setBold(True)
        p.setFont(f)
        p.drawText(QRect(54,0,110,34),Qt.AlignLeft|Qt.AlignVCenter,self.currentText())
        p.drawPixmap(162,9,self.arrow)
        p.end()


class MixButton(QPushButton):
    def __init__(self, density, canvas):
        super().__init__()
        self.density, self.canvas = density, canvas
        self.setFixedSize(86,34)
        self.setCursor(Qt.PointingHandCursor)
        self.setCheckable(True)
        self.setFocusPolicy(Qt.TabFocus)
        self.setToolTip(f'{density*25}% primary, {100-density*25}% secondary')
        self.setAccessibleName(self.toolTip())

    def paintEvent(self,event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor(LILAC if self.isChecked() else BASE))
        hot = self.isChecked() or self.underMouse() or self.hasFocus()
        p.setPen(QPen(QColor(ACCENT if hot else LINE),1.5 if hot else 1))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1,1,-1,-1),5,5)
        pat = pattern(*map(QColor,self.canvas.colors), self.density)
        for y in range(6):
            for x in range(8):
                p.fillRect(9+x*3,8+y*3,3,3,pat[y%2][x%2])
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(0,0,0,35)))
        p.drawRect(QRectF(9,8,24,18))
        p.setPen(QColor(ACCENT if self.isChecked() else INK))
        p.drawText(QRect(36,0,44,34), Qt.AlignCenter, f'{self.density*25}%')
        p.end()


STYLE = '''
QWidget#paper, QWidget#bar, QWidget#sidebar, QWidget#status { background: #fcfbff; }
QFrame#divider { background: #d8d4e4; }
QDialog#wiggleDialog { background: #fcfbff; }
QWidget#stage { background: #e9e7f1; }
QLabel#movie { background: #fff; border: 1px solid #a6a1b9; }
QLabel#movieTitle { font-size: 18px; font-weight: bold; }
QPushButton#outlined:checked, QPushButton#outlined:checked:hover, QPushButton#outlined:checked:focus {
    color: #5836bb; background: #ede7ff; border-color: #7351dc;
}
QLabel#caption, QLabel#hint { color: #655f79; font-size: 12px; }
QLabel#caption { font-weight: bold; }
QLabel#field { font-weight: bold; }
QLabel#coordinates { color: #655f79; font-family: "DejaVu Sans Mono", monospace; font-size: 12px; }
QPushButton#flat, QPushButton#save, QPushButton#outlined, QPushButton#zoom {
    border: 1px solid transparent; border-radius: 6px; background: transparent;
    font-weight: bold; color: #2b273d;
}
QPushButton#outlined { border-color: #cac5db; background-color: #ffffff; }
QPushButton#flat:hover, QPushButton#outlined:hover, QPushButton#zoom:hover {
    background: #ede7ff; border-color: #d0c3fc;
}
QPushButton#flat:pressed, QPushButton#outlined:pressed, QPushButton#zoom:pressed {
    background: #e2d9ff;
}
QPushButton#flat:focus, QPushButton#outlined:focus, QPushButton#zoom:focus {
    border-color: #8b6de8;
}
QPushButton#save { color: white; background: #6544ce; border-color: #5836bb; }
QPushButton#save:hover, QPushButton#save:focus { background: #5433bb; }
QPushButton#save:pressed { background: #4626a2; }
QSlider::groove:horizontal { height: 5px; border-radius: 2px; background: #dbd6ea; }
QSlider::sub-page:horizontal { background: #6544ce; border-radius: 2px; }
QSlider::handle:horizontal {
    background: #6544ce; border: 2px solid #6544ce; border-radius: 8px;
    width: 12px; height: 12px; margin: -6px 0;
}
QSlider::handle:horizontal:hover { background: #987fe8; }
QSpinBox#size { border: 1px solid #cac5db; background: white; border-radius: 5px; padding: 2px; }
QSpinBox#size:focus { border-color: #6544ce; }
QComboBox QAbstractItemView { background: #ffffff; selection-background-color: #ede7ff;
    selection-color: #2b273d; padding: 4px; outline: none; }
QComboBox QAbstractItemView::item { min-height: 26px; }
QToolTip { color: #ffffff; background: #322b4a; border: 0; padding: 5px; }
'''


def theme(dark):
    global DARK,INK,MUTED,LINE,PAPER,ACCENT,LILAC,BASE,MATTE,DOT,SHADOW,HOVER
    DARK=bool(dark)
    if DARK:
        INK,MUTED,LINE,PAPER='#f0edf9','#bbb5ce','#47415a','#252331'
        ACCENT,LILAC,BASE='#c3acff','#423760','#302d40'
        MATTE,DOT,SHADOW,HOVER='#181722','#2c293c','#0f0f18','#39334e'
    else:
        INK,MUTED,LINE,PAPER='#2b273d','#655f79','#d8d4e4','#fcfbff'
        ACCENT,LILAC,BASE='#6544ce','#ede7ff','#ffffff'
        MATTE,DOT,SHADOW,HOVER='#e9e7f1','#dbd8e7','#d0ccdf','#f1eef9'
    app=QApplication.instance()
    if app is not None:
        palette=app.style().standardPalette()
        for role,val in ((QPalette.Window,PAPER),(QPalette.Base,BASE),(QPalette.WindowText,INK),
                         (QPalette.Text,INK),(QPalette.ButtonText,INK),(QPalette.Button,BASE),
                         (QPalette.AlternateBase,HOVER),(QPalette.ToolTipText,INK),
                         (QPalette.ToolTipBase,BASE),(QPalette.Highlight,'#7654dc'),
                         (QPalette.HighlightedText,'#ffffff'),(QPalette.Link,ACCENT)):
            palette.setColor(role,QColor(val))
        for role in (QPalette.Text,QPalette.ButtonText,QPalette.WindowText):
            palette.setColor(QPalette.Disabled,role,QColor(MUTED))
        app.setPalette(palette)


def stylesheet():
    return STYLE+'''
    QComboBox#choice, QSpinBox#dimension {
        background: %s; border: 1px solid %s; border-radius: 5px;
        padding: 4px 8px; color: %s;
    }
    QSpinBox#dimension:focus, QComboBox#choice:focus { border-color: %s; }
    QComboBox QAbstractItemView { background: %s; color: %s;
        selection-background-color: %s; selection-color: %s; }
    QScrollArea, QScrollArea > QWidget, QScrollArea > QWidget > QWidget { background: %s; }
    QWidget#paper, QWidget#bar, QWidget#sidebar, QWidget#status, QDialog#wiggleDialog {background: %s;}
    QFrame#divider {background: %s;}
    QWidget#stage, QLabel#movie {background: %s;}
    QLabel#caption, QLabel#hint, QLabel#coordinates {color: %s;}
    QPushButton#flat, QPushButton#outlined, QPushButton#zoom {color: %s;}
    QPushButton#outlined, QSpinBox#size {background: %s; color: %s; border: 1px solid %s;}
    QPushButton#flat:hover, QPushButton#outlined:hover, QPushButton#zoom:hover {
        background: %s; border-color: %s;
    }
    QPushButton#outlined:checked, QPushButton#outlined:checked:hover, QPushButton#outlined:checked:focus {
        background: %s; color: %s; border-color: %s;
    }
    QPushButton#outlined:disabled {color: %s; border-color: %s;}
    QSlider::groove:horizontal {background: %s;}
    QSlider::sub-page:horizontal {background: %s;}
    QSlider::handle:horizontal {background: %s; border-color: %s;}
    QSlider::handle:horizontal:hover {background: %s;}
    QCheckBox {spacing: 7px;}
    QCheckBox::indicator {width: 16px; height: 16px;}
    QScrollBar:vertical {width: 10px; background: %s; margin: 0px;}
    QScrollBar::handle:vertical {background: %s; border-radius: 4px; min-height: 32px;}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {height:0px;}
    ''' % (BASE,LINE,INK,ACCENT,BASE,INK,LILAC,ACCENT,PAPER,PAPER,LINE,MATTE,
           MUTED,INK,BASE,INK,LINE,HOVER,ACCENT,LILAC,ACCENT,ACCENT,MUTED,LINE,LINE,ACCENT,
           ACCENT,ACCENT,MUTED,PAPER,LINE)


def default_canvas(settings):
    try:
        w,h=[int(v) for v in settings.value('canvas','400x400',type=str).split('x')]
        check_size(w,h)
        return w,h
    except (ValueError,TypeError,OverflowError):
        return SIDE,SIDE


class SizeDialog(QDialog):
    PRESETS=((64,64),(128,128),(256,256),(400,400),(512,512),(640,480),(800,800),
             (960,540),(1280,720),(1080,1080),(1080,1920),(1920,1080))
    def __init__(self,editor,resizing=False):
        super().__init__(editor)
        self.setWindowTitle('Canvas size' if resizing else 'New drawing')
        self.resizing=resizing
        self.original=editor.canvas.image.size()
        self.current=default_canvas(editor.settings)
        w,h=(self.original.width(),self.original.height()) if resizing else self.current
        box=column(12)
        self.setLayout(box)
        box.setContentsMargins(22,19,22,20)
        title=row(9)
        title.addWidget(symbol('bounds',21))
        title.addWidget(label(self.windowTitle(),'movieTitle'))
        title.addStretch()
        box.addLayout(title)
        self.presets=QComboBox()
        self.presets.setObjectName('choice')
        self.presets.setAccessibleName('Size presets')
        self.presets.setFixedHeight(34)
        self.presets.addItem('Custom size')
        for pw,ph in self.PRESETS:
            self.presets.addItem(f'{pw} × {ph} px')
        box.addWidget(self.presets)
        dims=row(10)
        self.inputs=[]
        for name,size in (('Width',w),('Height',h)):
            group=column(5)
            group.addWidget(label(name,'caption'))
            field=QSpinBox()
            field.setObjectName('dimension')
            field.setAccessibleName(name)
            field.setRange(1,1000000)
            field.setButtonSymbols(QSpinBox.NoButtons)
            field.setValue(size)
            field.setSuffix(' px')
            field.setFixedSize(142,36)
            group.addWidget(field)
            if self.inputs:
                flip=button('swap','Swap width and height',self.flip)
                dims.addWidget(flip,0,Qt.AlignBottom)
            self.inputs.append(field)
            dims.addLayout(group)
        box.addLayout(dims)
        self.anchors=QButtonGroup(self)
        if resizing:
            box.addWidget(divider())
            r=row(18)
            grid=QGridLayout()
            grid.setSpacing(3)
            for n,text in enumerate(('↖','↑','↗','←','•','→','↙','↓','↘')):
                opt=button(None,('Top left','Top','Top right','Left','Center','Right',
                                  'Bottom left','Bottom','Bottom right')[n],
                           lambda:None,text,'outlined',32,30)
                opt.setCheckable(True)
                self.anchors.addButton(opt,n)
                opt.setChecked(n==4)
                grid.addWidget(opt,n//3,n%3)
            r.addLayout(grid)
            right=column(5)
            right.addWidget(label('Keep artwork aligned to','field'))
            self.tip=label('','hint')
            self.tip.setFixedWidth(212)
            self.tip.setWordWrap(True)
            right.addWidget(self.tip)
            r.addLayout(right)
            box.addLayout(r)
        box.addWidget(divider())
        self.remember=QCheckBox('Remember this size as the default')
        box.addWidget(self.remember)
        box.addWidget(label('Current default   %d × %d px'%self.current,'hint'))
        actions=row(6)
        actions.addStretch()
        actions.addWidget(button(None,'Cancel',self.reject,'Cancel','flat',83,36))
        self.apply=button(None,'Apply size',self.accept,'Resize' if resizing else 'Create','save',103,36)
        actions.addWidget(self.apply)
        box.addLayout(actions)
        for b in self.findChildren(QPushButton):
            b.setAutoDefault(False)
        self.apply.setDefault(True)
        for field in self.inputs:
            field.valueChanged.connect(self.update_hints)
        self.presets.activated.connect(self.preset)
        self.update_hints()
        self.inputs[0].selectAll()
        self.inputs[0].setFocus()
        self.setFixedSize(self.sizeHint())

    def dimensions(self):
        return tuple(field.value() for field in self.inputs)

    def flip(self):
        w,h=self.dimensions()
        self.inputs[0].setValue(h)
        self.inputs[1].setValue(w)

    def preset(self,index):
        if index:
            for field,n in zip(self.inputs,self.PRESETS[index-1]):
                field.setValue(n)

    def update_hints(self):
        size=self.dimensions()
        self.presets.setCurrentIndex(self.PRESETS.index(size)+1 if size in self.PRESETS else 0)
        if self.resizing:
            cropped=size[0]<self.original.width() or size[1]<self.original.height()
            self.tip.setText('Anything outside the new edges will be cropped. Undo restores it.'
                             if cropped else 'New space is filled with white. The drawing keeps its pixel size.')

    def accept(self):
        try:
            check_size(*self.dimensions())
        except ValueError as e:
            QMessageBox.warning(self,'Canvas size',str(e))
            return
        super().accept()


class HueStrip(QWidget):
    """Quick hue changes. The color chips open the full HSV/RGB editor."""
    def __init__(self,editor):
        super().__init__()
        self.editor=editor
        self.setFixedSize(272,17)
        self.setAccessibleName('Hue strip')
        self.setToolTip('Drag to choose a hue. Right-drag for secondary. Click a color value for the full picker.')
        self.setCursor(Qt.CrossCursor)
        self.track=None

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        brush=QLinearGradient(0,0,self.width(),0)
        for i in range(13):
            brush.setColorAt(i/12,QColor.fromHsv((i*30)%360,208,245))
        p.setPen(Qt.NoPen)
        p.setBrush(brush)
        p.drawRoundedRect(QRectF(0,2,272,13),4,4)
        for i,col in enumerate(self.editor.canvas.colors):
            hue=QColor(col).hsvHue()
            if hue>=0:
                x=max(4,min(268,round(hue*271/359)))
                p.setBrush(QColor(col))
                p.setPen(QPen(Qt.black,3))
                p.drawEllipse(QPoint(x,6+i*5),4,4)
                p.setPen(QPen(Qt.white,1))
                p.drawEllipse(QPoint(x,6+i*5),4,4)
        p.end()

    def choose(self,x):
        if self.track is not None:
            i,s,v=self.track
            hue=round(max(0,min(271,x))*359/271)
            self.editor.slots[i]=None
            self.editor.canvas.colors[i]=QColor.fromHsv(hue,s,v).name()
            self.editor.sync_colors()

    def mousePressEvent(self,event):
        if event.button() in (Qt.LeftButton,Qt.RightButton):
            i=int(event.button()==Qt.RightButton or bool(event.modifiers()&Qt.ShiftModifier))
            h,s,v,_=QColor(self.editor.canvas.colors[i]).getHsv()
            if h<0 or not s or not v:
                s,v=220,245
            self.track=(i,s,v)
            self.choose(event.x())

    def mouseMoveEvent(self,event):
        self.choose(event.x())

    def mouseReleaseEvent(self,event):
        self.choose(event.x())
        self.track=None


class PatternChip(QPushButton):
    def __init__(self,name,canvas):
        super().__init__()
        self.kind,self.canvas=name,canvas
        self.setFixedSize(64,28)
        self.setCursor(Qt.PointingHandCursor)
        self.setCheckable(True)
        self.setFocusPolicy(Qt.TabFocus)
        self.setToolTip(name)
        self.setAccessibleName(name)

    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        active=self.isChecked() or self.hasFocus() or self.underMouse()
        p.setPen(QPen(QColor(ACCENT if active else LINE),2 if active else 1))
        p.setBrush(QColor(LILAC if active else BASE))
        p.drawRoundedRect(QRectF(1,1,62,26),4,4)
        x,y=np.ogrid[:20,:56]
        spec=describe(self.kind,*self.canvas.colors)
        pixels=color_field(spec,y,x)|np.uint32(0xff000000)
        tile=QImage(pixels.data,56,20,56*4,QImage.Format_RGB32)
        p.drawImage(4,4,tile)
        p.end()


class WiggleDialog(QDialog):
    """A non-destructive view of the animation at its actual output resolution."""
    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor
        self.setWindowTitle('Wiggle vision — dotmoth')
        self.setObjectName('wiggleDialog')
        self.loop = Wiggle(editor.canvas.image, editor.canvas.tags)
        amount, style, self.seed = editor.motion
        self.playing = False
        self.position = 0
        self.clock = QElapsedTimer()
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.timeout.connect(self.tick)
        layout = row()
        self.setLayout(layout)
        stage = QWidget()
        stage.setObjectName('stage')
        stage_layout = column(12)
        stage_layout.setContentsMargins(18,18,18,14)
        stage.setLayout(stage_layout)
        self.picture = label('', 'movie')
        self.picture.setFixedSize(402,402)
        self.picture.setAlignment(Qt.AlignCenter)
        self.picture.setAccessibleName('Animated preview')
        stage_layout.addWidget(self.picture,0,Qt.AlignCenter)
        controls = row(10)
        self.play = button('pause','Pause preview  ·  Space',self.toggle,
                           name='outlined',width=34,height=30,size=18)
        controls.addWidget(self.play)
        self.timeline = QSlider(Qt.Horizontal)
        self.timeline.setFocusPolicy(Qt.NoFocus)
        self.timeline.setAccessibleName('Preview frame')
        self.timeline.setToolTip('Drag to inspect a frame  ·  Left and right arrows step through frames')
        self.timeline.sliderPressed.connect(self.pause)
        self.timeline.valueChanged.connect(self.seek)
        controls.addWidget(self.timeline,1)
        self.timecode = label('0.0 / 4.0 s','coordinates')
        self.timecode.setFixedWidth(98)
        self.timecode.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        controls.addWidget(self.timecode)
        stage_layout.addLayout(controls)
        layout.addWidget(stage)
        rule = QFrame()
        rule.setObjectName('divider')
        rule.setFixedWidth(1)
        layout.addWidget(rule)
        panel = QWidget()
        panel.setFixedWidth(264)
        opts = column()
        panel.setLayout(opts)
        opts.setContentsMargins(20,17,20,17)
        title = row(9)
        wiggle = label('')
        wiggle.setPixmap(glyph('wiggle', ACCENT, 24))
        title.addWidget(wiggle)
        title.addWidget(label('Wiggle vision','movieTitle'))
        title.addStretch()
        opts.addLayout(title)
        opts.addSpacing(5)
        opts.addWidget(label(f'4 s loop  ·  {self.loop.w} × {self.loop.h} px','hint'))
        opts.addSpacing(12)
        opts.addWidget(divider())
        opts.addSpacing(12)
        opts.addWidget(label('Motion','field'))
        opts.addSpacing(6)
        self.modes = QButtonGroup(self)
        motion = row(8)
        for i,title in enumerate(('Sketch','Flow')):
            opt = button(None, ('Quick, irregular redraws','Smooth, continuous movement')[i],
                         self.refresh, title,'outlined',108,32)
            opt.setCheckable(True)
            self.modes.addButton(opt,i)
            opt.setChecked(i==style)
            motion.addWidget(opt)
        opts.addLayout(motion)
        opts.addSpacing(12)
        strength = row()
        strength.addWidget(label('Wiggle strength','field'))
        strength.addStretch()
        self.amount_text = label('', 'caption')
        strength.addWidget(self.amount_text)
        opts.addLayout(strength)
        opts.addSpacing(6)
        self.power = QSlider(Qt.Horizontal)
        self.power.setRange(0,6)
        self.power.setValue(amount)
        self.power.setFocusPolicy(Qt.TabFocus)
        self.power.setAccessibleName('Wiggle strength in pixels')
        self.power.setToolTip('Set to 0 for a still outline with moving patterns.')
        self.power.valueChanged.connect(self.refresh)
        opts.addWidget(self.power)
        opts.addSpacing(10)
        self.vary = button('shuffle','Try another movement with the same settings',
                           self.remix,'New variation','outlined',224,31,18)
        opts.addWidget(self.vary)
        opts.addSpacing(12)
        opts.addWidget(divider())
        opts.addSpacing(12)
        pan_row=row()
        pan_row.addWidget(label('Pattern pan','field'))
        pan_row.addStretch()
        self.pan_text=label('','caption')
        pan_row.addWidget(self.pan_text)
        opts.addLayout(pan_row)
        opts.addSpacing(6)
        self.pan_buttons=QButtonGroup(self)
        directions=row(6)
        has_pattern=bool(self.loop.patterns)
        selected=editor.pattern_pan if has_pattern else 'Off'
        for i,(key,title) in enumerate(zip(PAN_VECTORS,('Off','←','→','↑','↓'))):
            tip='Keep all patterns still' if not i else 'Pan all pattern fills '+key.lower()
            if i and not has_pattern:
                tip='Use Pattern to fill an area before panning.'
            opt=button(None,tip,self.refresh,title,'outlined',44 if not i else 39,32)
            opt.setCheckable(True)
            opt.setChecked(key==selected)
            opt.setAccessibleName('Pattern pan '+key.lower())
            opt.setEnabled(has_pattern or not i)
            if i:
                font=opt.font()
                font.setPixelSize(19)
                opt.setFont(font)
            self.pan_buttons.addButton(opt,i)
            directions.addWidget(opt)
        opts.addLayout(directions)
        opts.addSpacing(12)
        rate_row=row()
        rate_row.addWidget(label('Frame rate','field'))
        rate_row.addStretch()
        self.rate_text=label('','caption')
        rate_row.addWidget(self.rate_text)
        opts.addLayout(rate_row)
        opts.addSpacing(6)
        self.rates=QButtonGroup(self)
        rates=row(8)
        for fps in RATES:
            opt=button(None,f'{fps*4} frames in a four-second loop',self.refresh,
                       f'{fps} fps','outlined',108,32)
            opt.setCheckable(True)
            opt.setChecked(fps==editor.gif_fps)
            self.rates.addButton(opt,fps)
            rates.addWidget(opt)
        opts.addLayout(rates)
        opts.addSpacing(9)
        self.note = label('','hint')
        self.note.setWordWrap(True)
        self.note.setFixedSize(224,45)
        self.note.setAlignment(Qt.AlignLeft|Qt.AlignTop)
        opts.addWidget(self.note)
        opts.addStretch()
        actions = row(8)
        self.cancel = button(None,'Return to drawing  ·  Esc',self.reject,'Close','flat',80,38)
        self.export = button('save','Export the looping GIF  ·  Ctrl+S',
                             self.save_gif,'Save GIF','save',136,38)
        actions.addWidget(self.cancel)
        actions.addWidget(self.export)
        opts.addLayout(actions)
        layout.addWidget(panel)
        for widget in self.findChildren(QPushButton):
            widget.setAutoDefault(False)
        self.export.setDefault(True)
        self.keys = []
        for key,action in (('Space',self.toggle),('Ctrl+S',self.save_gif),
                           ('Left',lambda: self.seek(self.position-1)),
                           ('Right',lambda: self.seek(self.position+1))):
            sc = QShortcut(QKeySequence(key),self)
            sc.activated.connect(action)
            self.keys.append(sc)
        self.refresh()
        self.setFixedSize(self.sizeHint())
        self.toggle()

    def refresh(self):
        mode = self.modes.checkedId()
        amount = self.power.value()
        fps=self.rates.checkedId()
        pan=tuple(PAN_VECTORS)[self.pan_buttons.checkedId()]
        elapsed=self.position*self.loop.frame_ms
        self.amount_text.setText(f'{amount} px' if amount else 'Off')
        self.pan_text.setText(pan)
        self.rate_text.setText('Smooth' if fps==20 else 'Compact')
        self.vary.setEnabled(bool(amount) and not self.loop.uniform)
        self.editor.motion = (amount,mode,self.seed)
        self.editor.pattern_pan=pan
        self.editor.gif_fps=fps
        self.loop.configure(*self.editor.motion,pan=pan,fps=fps)
        self.timeline.blockSignals(True)
        self.timeline.setRange(0,self.loop.nframes-1)
        self.timeline.blockSignals(False)
        if self.loop.fixed and self.loop.patterns:
            note='Pick an arrow to pan this pattern, even with wiggle off.'
        elif self.loop.fixed:
            note='Nothing is moving. Add a line or pattern, or turn up the wiggle.'
        elif not self.loop.patterns:
            note='Use the Pattern tool in the editor to enable panning.'
        elif pan=='Off':
            note='Patterns stay still. Pick an arrow to move them all together.'
        else:
            note='Patterns pan '+pan.lower()+'. Dither dots and gradients stay in place.'
        if self.loop.reduced:
            note+=' GIF uses 256 colors.'
        self.note.setText(note)
        self.show_frame(elapsed//self.loop.frame_ms)
        if self.playing:
            self.start_frame=self.position
            self.clock.restart()
            self.timer.start(self.loop.frame_ms)

    def remix(self):
        self.seed += 1
        self.refresh()

    def show_frame(self, number):
        self.position = number % self.loop.nframes
        frame=self.loop.preview(self.position)
        scale=400/max(frame.width(),frame.height())
        if scale!=1:
            frame=frame.scaled(max(1,round(frame.width()*scale)),max(1,round(frame.height()*scale)),
                               Qt.IgnoreAspectRatio,Qt.SmoothTransformation if scale<1 else Qt.FastTransformation)
        self.picture.setPixmap(QPixmap.fromImage(frame))
        self.timeline.blockSignals(True)
        self.timeline.setValue(self.position)
        self.timeline.blockSignals(False)
        self.timecode.setText(f'{self.position*self.loop.frame_ms/1000:.2f} / 4.0 s')

    def seek(self, number):
        self.pause()
        self.show_frame(number)

    def pause(self):
        self.timer.stop()
        self.playing = False
        self.play.setIcon(QIcon(glyph('play',INK,18)))
        self.play.setToolTip('Play preview  ·  Space')
        self.play.setAccessibleName('Play preview')

    def toggle(self):
        if self.playing:
            self.pause()
            return
        self.playing = True
        self.play.setIcon(QIcon(glyph('pause',INK,18)))
        self.play.setToolTip('Pause preview  ·  Space')
        self.play.setAccessibleName('Pause preview')
        self.start_frame = self.position
        self.clock.start()
        self.timer.start(self.loop.frame_ms)

    def tick(self):
        number = (self.start_frame + (self.clock.elapsed()+2)//self.loop.frame_ms) % self.loop.nframes
        if self.playing and number != self.position:
            self.show_frame(number)

    def save_gif(self):
        running = self.playing
        self.pause()
        stem = Path(self.editor.path).stem if self.editor.path else 'drawing'
        destination = QFileDialog(self, 'Save looping GIF', self.editor.last_dir,
                                  'GIF animation (*.gif)')
        destination.setAcceptMode(QFileDialog.AcceptSave)
        destination.setDefaultSuffix('gif')
        destination.selectFile(stem + '-wiggle.gif')
        try:
            if destination.exec_() != QDialog.Accepted:
                return
            path = destination.selectedFiles()[0]
            if not path.lower().endswith('.gif'):
                path += '.gif'
                if os.path.exists(path):
                    choice = QMessageBox.question(self,'Replace GIF?',
                        'A file named ' + Path(path).name + ' already exists. Replace it?',
                        QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
                    if choice != QMessageBox.Yes:
                        return
            progress=QProgressDialog('Saving GIF…','Cancel',0,self.loop.nframes,self)
            progress.setWindowModality(Qt.WindowModal)
            progress.setMinimumDuration(350)
            def update(n):
                progress.setValue(n)
                return not progress.wasCanceled()
            try:
                self.loop.save(path,update)
            except InterruptedError:
                return
            finally:
                progress.close()
            self.editor.last_dir = str(Path(path).parent)
            running = False
            self.accept()
        except (OSError, ValueError, RuntimeError, MemoryError) as exc:
            QMessageBox.critical(self,'Could not save GIF',str(exc) or 'Insufficient memory.')
        finally:
            if running:
                self.toggle()

    def done(self, result):
        self.pause()
        super().done(result)


class Dotmoth(QMainWindow):
    def __init__(self):
        super().__init__()
        self.path = None
        self.last_dir = QStandardPaths.writableLocation(QStandardPaths.PicturesLocation)
        if not self.last_dir or not Path(self.last_dir).is_dir():
            self.last_dir = str(Path.home())
        self.settings=QSettings('dotmoth','dotmoth')
        theme(self.settings.value('dark',False,type=bool))
        self.canvas = Canvas(*default_canvas(self.settings))
        self.scheme_index = 0
        self.motion = (3,0,103)
        self.gif_fps = 20
        self.pattern_pan = 'Off'
        self.canvas.drawingChanged.connect(self.reset_pan)
        self.slots = [0, 18]
        self.previous_tool = 'Pen'
        self.setWindowIcon(QIcon(pixels(MOTH,MOTH_INK,6)))
        self.setStyleSheet(stylesheet())
        paper = QWidget()
        paper.setObjectName('paper')
        self.setCentralWidget(paper)
        base = column()
        paper.setLayout(base)
        base.addWidget(self.header())
        base.addWidget(divider())
        body = row()
        base.addLayout(body,1)
        stage = column()
        body.addLayout(stage,1)
        stage.addWidget(self.canvas,1)
        stage.addWidget(divider())
        stage.addWidget(self.status())
        rule = QFrame()
        rule.setObjectName('divider')
        rule.setFixedWidth(1)
        body.addWidget(rule)
        self.side_scroll=QScrollArea()
        self.side_scroll.setObjectName('sidebarScroll')
        self.side_scroll.setWidgetResizable(True)
        self.side_scroll.setFixedWidth(322)
        self.side_scroll.setFrameShape(QFrame.NoFrame)
        self.side_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.side_scroll.setWidget(self.sidebar())
        body.addWidget(self.side_scroll)
        self.canvas.changed.connect(self.modified)
        self.canvas.coords.connect(self.position.setText)
        self.canvas.picked.connect(self.sample)
        self.canvas.zoomed.connect(self.zoom_label)
        self.hotkeys()
        self.apply_scheme(0)
        self.select_tool('Pen')
        self.modified()
        self.zoom_label(1)
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(min(966,screen.width()-12), min(806,screen.height()-36))
        QTimer.singleShot(0,self.canvas.fit)
        self.canvas.setFocus()
        QApplication.instance().installEventFilter(self)

    def header(self):
        bar = QWidget()
        bar.setObjectName('bar')
        bar.setFixedHeight(66)
        head = row(6)
        bar.setLayout(head)
        head.setContentsMargins(19,0,20,0)
        icon = label('')
        icon.setPixmap(pixels(MOTH,MOTH_INK,2))
        title = label('')
        self.brand=title
        title.setPixmap(wordmark())
        head.addWidget(icon)
        head.addSpacing(3)
        head.addWidget(title)
        head.addSpacing(17)
        head.addWidget(divider(True))
        head.addSpacing(6)
        self.new_btn = button('new','New drawing  ·  Ctrl+N',self.new,'New',width=72)
        self.open_btn = button('open','Open a PNG  ·  Ctrl+O',self.open_dialog,'Open',width=80)
        head.addWidget(self.new_btn)
        head.addWidget(self.open_btn)
        head.addSpacing(4)
        head.addWidget(divider(True))
        head.addSpacing(4)
        self.back = button('undo','Undo  ·  Ctrl+Z',self.canvas.undo,size=22)
        self.forward = button('redo','Redo  ·  Ctrl+Shift+Z',lambda: self.canvas.undo(True),size=22)
        head.addWidget(self.back)
        head.addWidget(self.forward)
        head.addStretch()
        self.theme_btn=button('sun' if DARK else 'moon','Use light mode' if DARK else 'Use dark mode',
                              lambda:self.use_theme(not DARK),size=21)
        head.addWidget(self.theme_btn)
        self.help_btn = button('help','Controls and shortcuts  ·  F1',self.help,size=21)
        head.addWidget(self.help_btn)
        head.addSpacing(5)
        self.wiggle_btn = button('wiggle','Preview and save a looping GIF  ·  Ctrl+G',
                                 self.wiggle,'Wiggle GIF','outlined',125,38,21)
        head.addWidget(self.wiggle_btn)
        head.addSpacing(2)
        self.save_btn = button('save','Save as PNG  ·  Ctrl+Shift+S',lambda: self.save(True),
                               'Save PNG','save',122,38,20)
        head.addWidget(self.save_btn)
        self.compact_header(QApplication.primaryScreen().availableGeometry().width()-12)
        return bar

    def compact_header(self,width):
        for b,txt,wide in ((self.new_btn,'New',72),(self.open_btn,'Open',80)):
            b.setText('' if width < 864 else txt)
            b.setFixedWidth(34 if width < 864 else wide)

    def reset_pan(self):
        self.pattern_pan='Off'

    def wiggle(self):
        self.canvas.finish()
        try:
            dialog = WiggleDialog(self)
            dialog.exec_()
            dialog.deleteLater()
        except (OSError,ValueError,MemoryError,RuntimeError) as error:
            QMessageBox.warning(self,'Could not preview animation',str(error) or 'Insufficient memory.')
        self.canvas.setFocus()

    def status(self):
        bar = QWidget()
        bar.setObjectName('status')
        bar.setFixedHeight(48)
        line = row(3)
        line.setContentsMargins(17,0,12,0)
        bar.setLayout(line)
        self.resize_btn=button('bounds','Resize canvas  ·  Ctrl+Alt+C',self.canvas_size,'',name='outlined',width=149,height=30,size=17)
        line.addWidget(self.resize_btn)
        line.addSpacing(3)
        line.addWidget(divider(True))
        line.addSpacing(3)
        line.addWidget(symbol('cross',17))
        line.addSpacing(4)
        self.position = label('— , —','coordinates')
        self.position.setMinimumWidth(57)
        line.addWidget(self.position)
        line.addSpacing(6)
        self.pan_hint = label('Space + drag to pan','hint')
        self.pan_hint.setMinimumWidth(0)
        self.pan_hint.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.pan_hint.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        line.addWidget(self.pan_hint, 1)
        line.addSpacing(4)
        self.minus = button('minus','Zoom out  ·  −',lambda: self.canvas.step(-1),width=30,height=30)
        self.plus = button('plus','Zoom in  ·  +',lambda: self.canvas.step(1),width=30,height=30)
        self.factor = button(None,'Return to 100%  ·  1',lambda: self.canvas.set_zoom(1),
                             '100%','zoom',61,30)
        for widget in (self.minus,self.factor,self.plus):
            line.addWidget(widget)
        return bar

    def zoom_label(self, scale):
        self.factor.setText(f'{scale*100:.0f}%' if scale>=.1 else f'{scale*100:.2g}%')
        self.minus.setEnabled(scale > ZOOMS[0])
        self.plus.setEnabled(scale < ZOOMS[-1])
        hint='Space + drag to pan' if scale>1 else '1 for actual pixels' if scale<1 else ''
        if self.canvas.tool=='Gradient':
            hint='Drag from the center' if self.canvas.gradient_mode=='Radial' else 'Drag to set the fade'
        self.pan_hint.setText(hint if self.width()>=932 else '')

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self,'pan_hint'):
            self.compact_header(self.width())
            self.zoom_label(self.canvas.zoom)

    def sidebar(self):
        panel = QWidget()
        panel.setObjectName('sidebar')
        panel.setFixedWidth(312)
        col = column()
        col.setContentsMargins(20,6,20,6)
        # Keep the palette reachable on shorter laptop displays.
        def gap(height):
            col.addSpacing(3)
            col.addSpacerItem(QSpacerItem(0, height-3, QSizePolicy.Minimum, QSizePolicy.Preferred))
        gap(13)
        panel.setLayout(col)
        tools_grid=QGridLayout()
        tools_grid.setSpacing(6)
        self.buttons = {}
        self.tools = QButtonGroup(self)
        tips = ('Hard square pen  ·  P','Solid flood fill  ·  F','Pick a canvas color  ·  I',
                'Two-color dither  ·  D','Click and drag a dithered gradient  ·  G','Pattern fill  ·  T')
        for index, tool in enumerate(TOOLS):
            b = ToolButton(tool, tips[index])
            self.buttons[tool] = b
            self.tools.addButton(b,index)
            b.clicked.connect(lambda checked, t=tool: self.select_tool(t))
            tools_grid.addWidget(b,index//3,index%3)
        col.addLayout(tools_grid)
        gap(11)
        col.addWidget(self.tool_options())
        gap(16)
        col.addWidget(divider())
        gap(16)
        pair = row()
        self.inks = []
        for i, name in enumerate(('Primary','Secondary')):
            if i:
                pair.addStretch()
                swap = button('swap','Swap primary and secondary  ·  X',self.swap,size=21)
                pair.addWidget(swap,0, Qt.AlignBottom)
                pair.addStretch()
            group = column(6)
            title = row(4)
            title.addWidget(symbol(name.lower(),17))
            title.addWidget(label(name,'caption'))
            title.addStretch()
            group.addLayout(title)
            ink = InkButton(i)
            ink.clicked.connect(lambda checked, which=i: self.custom_color(which))
            self.inks.append(ink)
            group.addWidget(ink)
            pair.addLayout(group)
        col.addLayout(pair)
        gap(8)
        self.hue=HueStrip(self)
        col.addWidget(self.hue)
        gap(11)
        col.addWidget(divider())
        gap(16)
        palette_head = row()
        palette_head.addWidget(label('Color scheme','field'))
        palette_head.addStretch()
        self.scheme_number = label('', 'hint')
        palette_head.addWidget(self.scheme_number)
        col.addLayout(palette_head)
        gap(9)
        chooser = row()
        self.scheme = SchemeBox()
        self.scheme.currentIndexChanged.connect(self.apply_scheme)
        chooser.addWidget(self.scheme)
        chooser.addStretch()
        self.prev_scheme = button('left','Previous scheme',lambda: self.cycle(-1),name='outlined',size=18)
        self.next_scheme = button('right','Next scheme',lambda: self.cycle(1),name='outlined',size=18)
        chooser.addWidget(self.prev_scheme)
        chooser.addSpacing(6)
        chooser.addWidget(self.next_scheme)
        col.addLayout(chooser)
        gap(10)
        self.preview = Sampler()
        self.preview.selected.connect(self.sample)
        col.addWidget(self.preview)
        gap(10)
        self.swatches = PaletteView()
        self.swatches.selected.connect(self.choose)
        col.addWidget(self.swatches)
        gap(12)
        instructions = row(4)
        instructions.addStretch()
        instructions.addWidget(symbol('primary',16))
        instructions.addWidget(label('Left for primary', 'hint'))
        instructions.addStretch()
        instructions.addWidget(symbol('secondary',16))
        instructions.addWidget(label('Right for secondary', 'hint'))
        instructions.addStretch()
        col.addLayout(instructions)
        gap(12)
        col.addStretch()
        return panel

    def setting(self,title,lo,hi,value,action,unit=' px',off=False):
        line=row(8)
        caption=label(title,'field')
        caption.setFixedWidth(75)
        line.addWidget(caption)
        slider=QSlider(Qt.Horizontal)
        slider.setRange(lo,hi)
        slider.setValue(value)
        slider.setFocusPolicy(Qt.TabFocus)
        slider.setAccessibleName(title)
        number=QSpinBox()
        number.setObjectName('size')
        number.setFixedSize(59,28)
        number.setButtonSymbols(QSpinBox.NoButtons)
        number.setSuffix(unit)
        number.setAlignment(Qt.AlignCenter)
        number.setRange(lo,hi)
        number.setValue(value)
        number.setAccessibleName(title)
        number.setKeyboardTracking(False)
        if off:
            number.setSpecialValueText('Off')
        slider.valueChanged.connect(number.setValue)
        number.valueChanged.connect(slider.setValue)
        slider.valueChanged.connect(action)
        number.lineEdit().returnPressed.connect(self.canvas.setFocus)
        line.addWidget(slider,1)
        line.addWidget(number)
        return line,slider,number

    def tool_options(self):
        options=QStackedWidget()
        options.setFixedSize(272,100)
        self.options=options
        self.cell_sliders=[]
        self.buttons_pattern=QButtonGroup(self)
        self.mix_buttons=QButtonGroup(self)
        self.gradient_buttons=QButtonGroup(self)
        for tool in TOOLS:
            page=QWidget()
            box=column(5)
            page.setLayout(box)
            options.addWidget(page)
            if tool=='Pen':
                line,self.slider,self.spin=self.setting('Pen size',1,32,1,self.set_size)
                self.slider.setToolTip('Square pen width  ·  [ or ]')
                box.addLayout(line)
                line,self.wiggle_slider,self.wiggle_spin=self.setting(
                    'Wiggle',0,12,0,lambda n:setattr(self.canvas,'wobble',n),off=True)
                self.wiggle_slider.setToolTip('Add a wavy edge to your pen strokes. Set to zero for a steady line.')
                box.addLayout(line)
                self.pixel_perfect=QCheckBox('Pixel perfect')
                self.pixel_perfect.setToolTip('Remove the extra corner pixel when a stroke turns diagonally.')
                self.pixel_perfect.toggled.connect(lambda value:setattr(self.canvas,'perfect',value))
                box.addWidget(self.pixel_perfect)
            if tool in ('Fill','Pick'):
                a=label('Solid fill' if tool=='Fill' else 'Eyedropper','field')
                box.addWidget(a)
                b=label('Click to fill a connected area. Right-click for the secondary color.'
                        if tool=='Fill' else 'Click a pixel to sample it. You’ll return to the previous tool.','hint')
                b.setWordWrap(True)
                box.addWidget(b)
            if tool=='Dither':
                choices=row(7)
                for n in range(1,4):
                    b=MixButton(n,self.canvas)
                    self.mix_buttons.addButton(b,n)
                    b.setChecked(n==2)
                    b.clicked.connect(lambda checked,amount=n:self.set_mix(amount))
                    choices.addWidget(b)
                box.addLayout(choices)
            if tool=='Gradient':
                choices=row(8)
                for n,key in enumerate(('Linear','Radial')):
                    b=button(key,'Drag from the first ink to the second',
                             lambda k=key:self.change_gradient(k),
                             key,'outlined',132,30,18)
                    b.setCheckable(True)
                    self.gradient_buttons.addButton(b,n)
                    b.setChecked(n==0)
                    choices.addWidget(b)
                box.addLayout(choices)
            if tool=='Pattern':
                for i in range(len(PATTERNS)//4):
                    choices=row()
                    for j in range(4):
                        n=i*4+j
                        b=PatternChip(PATTERNS[n],self.canvas)
                        self.buttons_pattern.addButton(b,n)
                        b.setChecked(n==0)
                        b.clicked.connect(lambda checked,k=PATTERNS[n]:setattr(self.canvas,'texture',k))
                        if j:
                            choices.addStretch()
                        choices.addWidget(b)
                    box.addLayout(choices)
            if tool in ('Dither','Gradient','Pattern'):
                line,slider,_=self.setting('Cell size' if tool=='Pattern' else 'Dot size',
                                           1,16,1,self.set_cell)
                self.cell_sliders.append(slider)
                box.addLayout(line)
            if tool=='Gradient':
                line,self.level_slider,self.level_spin=self.setting(
                    'Levels',2,65,33,lambda n:setattr(self.canvas,'levels',n),unit='')
                self.level_slider.setToolTip('More levels give a smoother transition. Drag farther to spread it out.')
                box.addLayout(line)
            if tool=='Dither':
                box.addWidget(label('The percentage sets the primary share.','hint'))
        return options

    def change_gradient(self,mode):
        self.canvas.gradient_mode=mode
        self.zoom_label(self.canvas.zoom)

    def set_cell(self,value):
        self.canvas.cell=value
        for slider in self.cell_sliders:
            if slider.value()!=value:
                slider.setValue(value)

    def use_theme(self,checked):
        theme(checked)
        self.settings.setValue('dark',DARK)
        self.settings.sync()
        self.setStyleSheet(stylesheet())
        self.brand.setPixmap(wordmark())
        self.canvas.update_matte()
        self.theme_btn._symbol='sun' if DARK else 'moon'
        self.theme_btn.setToolTip('Use light mode' if DARK else 'Use dark mode')
        self.theme_btn.setAccessibleName(self.theme_btn.toolTip())
        for obj in self.findChildren(QPushButton):
            if getattr(obj,'_symbol',None):
                obj.setIcon(QIcon(glyph(obj._symbol,'#ffffff' if obj.objectName()=='save' else INK,
                                         obj.iconSize().width())))
        for obj in self.findChildren(QLabel):
            if getattr(obj,'_symbol',None):
                obj.setPixmap(glyph(obj._symbol,MUTED,obj._glyph_size))
        for obj in self.buttons.values():
            obj.icons=[glyph(obj.tool,c,21) for c in (INK,ACCENT)]
        self.scheme.arrow=glyph('down',INK,16)
        self.update()

    def canvas_size(self,resizing=True):
        self.canvas.finish()
        dialog=SizeDialog(self,resizing)
        try:
            if dialog.exec_()!=QDialog.Accepted:
                return
            w,h=dialog.dimensions()
            if resizing:
                self.canvas.resize_artwork(w,h,dialog.anchors.checkedId())
            else:
                if not self.confirm():
                    return
                self.canvas.replace(blank(w,h),plain_tags(w,h))
                self.path=None
                self.modified()
                self.select_tool('Pen')
            if dialog.remember.isChecked():
                self.settings.setValue('canvas',f'{w}x{h}')
                self.settings.sync()
            self.canvas.setFocus()
        except (ValueError,MemoryError) as exc:
            QMessageBox.warning(self,'Canvas size',str(exc) or 'Insufficient memory.')
        finally:
            dialog.deleteLater()

    def set_size(self, size):
        self.canvas.size_px = size
        self.canvas.update()

    def set_mix(self, amount):
        self.canvas.density = amount

    def select_tool(self, tool):
        self.canvas.finish()
        if tool != 'Pick':
            self.previous_tool = tool
        self.canvas.tool = tool
        self.zoom_label(self.canvas.zoom)
        self.options.setFixedHeight({'Fill':66,'Pick':66,'Dither':93,'Pattern':160,'Gradient':100,'Pen':96}[tool])
        self.buttons[tool].setChecked(True)
        self.options.setCurrentIndex(TOOLS.index(tool))
        self.side_scroll.verticalScrollBar().setValue(0)
        self.canvas.setFocus()
        self.canvas.update()

    def apply_scheme(self, index):
        self.scheme_index = index
        self.scheme_number.setText(f'{index+1} / {len(SCHEMES)}')
        items = SCHEMES[index][1]
        self.swatches.colors = items
        self.preview.show_scheme(items)
        for which, slot in enumerate(self.slots):
            if slot is not None:
                self.canvas.colors[which] = items[slot]
        self.sync_colors()

    def cycle(self, delta):
        self.scheme.setCurrentIndex((self.scheme_index+delta) % len(SCHEMES))

    def sync_colors(self):
        for button_, color in zip(self.inks,self.canvas.colors):
            button_.set_color(color)
        self.swatches.active = self.canvas.colors
        self.swatches.update()
        self.hue.update()
        for chip in self.buttons_pattern.buttons():
            chip.update()
        for b in self.mix_buttons.buttons():
            b.update()

    def choose(self, slot, which):
        self.slots[which] = slot
        self.canvas.colors[which] = self.swatches.colors[slot]
        self.sync_colors()

    def sample(self, color, which):
        self.slots[which] = self.swatches.colors.index(color) if color in self.swatches.colors else None
        self.canvas.colors[which] = color
        self.sync_colors()
        if self.canvas.tool == 'Pick':
            self.select_tool(self.previous_tool)

    def custom_color(self, which):
        color = QColorDialog.getColor(QColor(self.canvas.colors[which]), self,
                                      'Secondary color' if which else 'Primary color',
                                      QColorDialog.DontUseNativeDialog)
        if color.isValid():
            self.slots[which] = None
            self.canvas.colors[which] = color.name()
            self.sync_colors()

    def swap(self):
        self.slots.reverse()
        self.canvas.colors.reverse()
        self.sync_colors()

    def modified(self):
        size=f'{self.canvas.image.width()} × {self.canvas.image.height()}'
        self.resize_btn.setText(size + (' px' if len(size)<=11 else ''))
        self.resize_btn.setFixedWidth(max(149,self.resize_btn.fontMetrics().horizontalAdvance(self.resize_btn.text())+44))
        self.back.setEnabled(bool(self.canvas.undo_items))
        self.forward.setEnabled(bool(self.canvas.redo_items))
        title = Path(self.path).name if self.path else 'Untitled'
        dirty = self.canvas.dirty()
        self.setWindowTitle(('*' if dirty else '') + title + ' — dotmoth')

    def save(self, save_as=False):
        self.canvas.finish()
        path = self.path
        if not path or save_as:
            dialog = QFileDialog(self, 'Save PNG', self.last_dir, 'PNG image (*.png)')
            dialog.setAcceptMode(QFileDialog.AcceptSave)
            dialog.setDefaultSuffix('png')
            dialog.selectFile(Path(path).name if path else 'drawing.png')
            if dialog.exec_() != QDialog.Accepted:
                return False
            path = dialog.selectedFiles()[0]
            if not path.lower().endswith('.png'):
                path += '.png'
                if os.path.exists(path):
                    choice = QMessageBox.question(self,'Replace PNG?',
                        'A file named ' + Path(path).name + ' already exists. Replace it?',
                        QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
                    if choice != QMessageBox.Yes:
                        return False
        try:
            write_png(self.canvas.image, path, self.canvas.tags)
        except (OSError,MemoryError) as exc:
            QMessageBox.critical(self, 'Could not save PNG', str(exc) or 'Insufficient memory.')
            return False
        self.path = path
        self.last_dir = str(Path(path).parent)
        self.canvas.mark_saved()
        self.modified()
        return True

    def confirm(self):
        self.canvas.finish()
        if not self.canvas.dirty():
            return True
        prompt = QMessageBox(QMessageBox.Question,'Unsaved drawing',
                             'Save your changes before continuing?',
                             QMessageBox.Save|QMessageBox.Discard|QMessageBox.Cancel, self)
        prompt.setDefaultButton(QMessageBox.Save)
        prompt.setEscapeButton(QMessageBox.Cancel)
        decision = prompt.exec_()
        if decision == QMessageBox.Save:
            return self.save()
        return decision == QMessageBox.Discard

    def new(self):
        self.canvas_size(False)

    def load(self, path):
        try:
            image, transparent, tags = read_png(path, with_tags=True)
        except (OSError, ValueError, MemoryError) as exc:
            QMessageBox.warning(self,'Could not open PNG',str(exc))
            return False
        if not self.confirm():
            return False
        # Re-read when the user saved changes back to the requested file.
        if self.path and os.path.realpath(path) == os.path.realpath(self.path):
            try:
                image, transparent, tags = read_png(path, with_tags=True)
            except (OSError, ValueError, MemoryError) as exc:
                QMessageBox.warning(self, 'Could not open PNG', str(exc))
                return False
        # Alpha is flattened onto white. Ask for a fresh destination on save.
        self.path = None if transparent else str(path)
        self.last_dir = str(Path(path).parent)
        self.canvas.replace(image, tags)
        self.select_tool('Pen')
        return True

    def open_dialog(self):
        path, _ = QFileDialog.getOpenFileName(self,'Open PNG', self.last_dir,
                                               'PNG image (*.png *.PNG)')
        if path:
            self.load(path)

    def closeEvent(self, event):
        if self.confirm():
            event.accept()
        else:
            event.ignore()

    def event(self,event):
        if event.type() == QEvent.WindowDeactivate and hasattr(self,'canvas'):
            self.canvas.space = False
            self.canvas.finish()
            self.canvas.update()
        return super().event(event)

    def help(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('Using dotmoth')
        layout = QVBoxLayout(dialog)
        layout.setSpacing(4)
        layout.setContentsMargins(22,12,22,12)
        title = row(12)
        logo = label('')
        logo.setPixmap(pixels(MOTH,MOTH_INK,2))
        title.addWidget(logo)
        title.addWidget(label('Drawing in dotmoth', 'field'))
        title.addStretch()
        layout.addLayout(title)
        layout.addWidget(divider())
        text = label(
            '<p>Left-click a swatch, the landscape or the hue strip for primary ink.<br>'
            'Right-click for secondary. Click a hex value for the full color picker.<br>'
            'Use white to erase. The moon or sun switches the interface theme.</p>'
            '<p>Wiggle adds waves as you draw. Pixel perfect cleans up corners.<br>'
            'Click the size at bottom left to crop or extend the canvas.</p>'
            '<p>Drag inside a solid area for a gradient. Drag farther for a longer<br>'
            'fade or raise Levels for a smoother one. Right-drag to reverse<br>'
            'the colors. Press Esc to cancel a stroke or gradient.</p>'
            '<p>In Wiggle GIF, use the arrows to pan all Pattern fills together.<br>'
            'Set wiggle strength to zero for moving patterns alone.</p>')
        layout.addWidget(text)
        layout.addWidget(divider())
        for keys, use in (
            ('P   F   D   I','Pen, fill, dither, pick'),
            ('G   /   T','Drag a gradient  /  Pattern fill'),
            ('[   ]   /   X','Pen size  /  Swap colors'),
            ('Ctrl + click','Sample from your drawing'),
            ('Wheel or − / +','Zoom  ·  Press 1 for actual size'),
            ('Space + drag','Pan  ·  Middle-drag also works'),
            ('Ctrl + Z   /   Ctrl + Shift + Z','Undo  /  Redo'),
            ('Ctrl + N   /   Ctrl + O','New  /  Open PNG'),
            ('Ctrl + S   /   Ctrl + Shift + S','Save  /  Save as PNG'),
            ('Ctrl + G','Preview and save a 4-second GIF'),
            ('Ctrl + Alt + C   /   0','Resize canvas  /  Fit in window'),
        ):
            entry = row(18)
            a = label(keys, 'field')
            a.setMinimumWidth(202)
            entry.addWidget(a)
            entry.addWidget(label(use))
            entry.addStretch()
            layout.addLayout(entry)
        layout.addWidget(divider())
        layout.addWidget(label('PNG files with transparency open on a white background.', 'hint'))
        done = button(None,'Close help',dialog.accept,'Done','save',82,32)
        done.setDefault(True)
        layout.addWidget(done,0,Qt.AlignRight)
        dialog.exec_()
        dialog.deleteLater()

    def hotkeys(self):
        self.keys = []
        for key, action in (
            ('Ctrl+N', self.new), ('Ctrl+O', self.open_dialog), ('Ctrl+S', self.save),
            ('Ctrl+Shift+S', lambda: self.save(True)), ('Ctrl+Z', self.canvas.undo),
            ('Ctrl+Shift+Z', lambda: self.canvas.undo(True)),
            ('Ctrl+Y', lambda: self.canvas.undo(True)), ('Ctrl+Q', self.close),
            ('Ctrl+Alt+C',self.canvas_size), ('0',self.canvas.fit),
            ('G',lambda:self.select_tool('Gradient')),('T',lambda:self.select_tool('Pattern')),
            ('F1', self.help), ('X', self.swap), ('Ctrl+G',self.wiggle),
            ('P',lambda: self.select_tool('Pen')), ('B',lambda: self.select_tool('Pen')),
            ('F',lambda: self.select_tool('Fill')), ('D',lambda: self.select_tool('Dither')),
            ('I',lambda: self.select_tool('Pick')),
            ('[',lambda: self.slider.setValue(self.slider.value()-1)),
            (']',lambda: self.slider.setValue(self.slider.value()+1)),
            ('+',lambda: self.canvas.step(1)), ('=',lambda: self.canvas.step(1)),
            ('-',lambda: self.canvas.step(-1)), ('1',lambda: self.canvas.set_zoom(1)),
            ('Escape',self.escape),
        ):
            command = QShortcut(QKeySequence(key),self)
            command.activated.connect(action)
            self.keys.append(command)

    def escape(self):
        self.canvas.finish(cancel=True)
        self.select_tool(self.previous_tool)

    def eventFilter(self, obj, event):
        if (event.type() in (QEvent.KeyPress, QEvent.KeyRelease) and event.key() == Qt.Key_Space
                and self.isActiveWindow() and not QApplication.activePopupWidget()
                and (self.canvas.space or self.canvas.underMouse())
                and QApplication.activeModalWidget() is None):
            if not event.isAutoRepeat():
                self.canvas.space = event.type() == QEvent.KeyPress
                self.canvas.refresh_cursor()
                self.canvas.update()
            return True
        return super().eventFilter(obj, event)

    def keyPressEvent(self,event):
        if event.key() == Qt.Key_Space and not event.isAutoRepeat():
            self.canvas.space = True
            self.canvas.refresh_cursor()
            self.canvas.update()
        else:
            super().keyPressEvent(event)

    def keyReleaseEvent(self,event):
        if event.key() == Qt.Key_Space and not event.isAutoRepeat():
            self.canvas.space = False
            self.canvas.refresh_cursor()
            self.canvas.update()
        else:
            super().keyReleaseEvent(event)


def application():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps)
    app = QApplication(sys.argv)
    app.setApplicationName('dotmoth')
    app.setApplicationVersion('1.3')
    app.setDesktopFileName('dotmoth')
    app.setStyle('Fusion')
    font = QFont('DejaVu Sans')
    font.setPixelSize(13)
    app.setFont(font)
    palette = app.style().standardPalette()
    for role, value in ((QPalette.Window,PAPER), (QPalette.Base,'#ffffff'),
                        (QPalette.WindowText,INK), (QPalette.Text,INK),
                        (QPalette.ButtonText,INK), (QPalette.Button,PAPER),
                        (QPalette.Highlight,ACCENT), (QPalette.HighlightedText,'#ffffff')):
        palette.setColor(role,QColor(value))
    app.setPalette(palette)
    return app


def main():
    app = application()
    window = Dotmoth()
    window.show()
    if len(sys.argv) > 1:
        window.load(sys.argv[1])
    return app.exec_()


if __name__ == '__main__':
    sys.exit(main())
