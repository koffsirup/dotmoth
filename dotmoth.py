#!/usr/bin/python3
"""dotmoth — a small, offline 400 by 400 pixel editor for Linux.

Run with /usr/bin/python3 dotmoth.py. On Pop!_OS, Ubuntu or Debian use
sudo apt install python3-pyqt5 python3-numpy python3-pil
"""
import base64
import hashlib
import io
import os
import zlib
import sys
from array import array
from pathlib import Path

try:
    import numpy as np
    from PIL import Image
    from PyQt5.QtCore import (QTimer, QElapsedTimer, Qt, QPoint, QPointF, QRect, QRectF, QSize, QEvent,
                              QIODevice, QSaveFile, QStandardPaths, pyqtSignal)
    from PyQt5.QtGui import (QColor, QFont, QIcon, QImage, QImageReader,
                             QKeySequence, QPainter, QPainterPath, QPalette,
                             QPen, QPixmap, QPolygon)
    from PyQt5.QtWidgets import (QApplication, QButtonGroup, QColorDialog,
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
ZOOMS = (1, 2, 3, 4, 6, 8, 12, 16, 24, 32)
INK, MUTED = '#2b273d', '#655f79'
PAPER, LINE = '#fcfbff', '#d8d4e4'
ACCENT, LILAC = '#6544ce', '#ede7ff'
TOOLS = ('Pen', 'Fill', 'Dither', 'Pick')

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
        ffffff c7c7c7 d2d2d2 dddddd e8e8e8 f3f3f3''')
]
SCHEMES = [(name, ['#' + code for code in colors.split()]) for name, colors in SCHEMES]


def blank():
    image = QImage(SIDE, SIDE, QImage.Format_RGB32)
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


# A second image records the two-color material at each drawing pixel.
# The high byte is the foreground mask of a 2 x 2 tile, in reading order.
# The other 24 bits hold the XOR of its two RGB values, so either visible
# pixel is enough to reconstruct both inks. A zero word is ordinary paint.
TILES = (0, 1, 9, 11)
TAG_KEY = 'dotmoth-fill-v1'
PIXELS = SIDE * SIDE
NFRAMES, FRAME_MS = 40, 100


def plain_tags():
    tags = QImage(SIDE, SIDE, QImage.Format_ARGB32)
    tags.fill(0)
    return tags


def words(image):
    """Return a read-only view. Keep the corresponding QImage alive."""
    return np.frombuffer(image.constBits().asstring(PIXELS*4),
                         dtype=np.uint32).reshape(SIDE, SIDE)


def phase_map():
    y, x = np.ogrid[:SIDE, :SIDE]
    return (((y & 1) << 1) | (x & 1)).astype(np.uint8)


def tile_colors(rgb, tags):
    """The four possible output colors of each source pixel."""
    mask = tags >> 24
    other = tags & 0xffffff
    first = (mask >> phase_map()) & 1
    return np.stack([rgb ^ (other * (first ^ ((mask >> i) & 1)))
                     for i in range(4)]).astype(np.uint32)


def guess_tags(image):
    """Recover repeated Dotmoth tiles in a flat PNG with no paint data.

    Require repetitions two pixels apart to avoid treating a corner or
    isolated dot as a dither. Use overlapping windows to cover edges.
    """
    rgb = words(image) & 0xffffff
    tags = np.zeros_like(rgb)
    # At every window align colors to the document's even/even origin.
    y, x = np.mgrid[:SIDE-1, :SIDE-1]
    a, b, c, d = [rgb[y+((y^(i>>1))&1), x+((x^i)&1)] for i in range(4)]
    mask = np.zeros_like(a)
    mask[(a != b) & (b == c) & (c == d)] = 1
    mask[(a == d) & (b == c) & (a != b)] = 9
    mask[(a == b) & (b == d) & (a != c)] = 11
    if not np.any(mask):
        return plain_tags()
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
            part = tags[dy:dy+SIDE-1, dx:dx+SIDE-1]
            np.copyto(part, code, where=same)
    # Complete partial tiles on curved or diagonal edges, only where the
    # actual pixel matches the candidate ink at its fixed screen position.
    for _ in range(2):
        missing = tags == 0
        n = tags.copy()
        bit = ((n >> 24) >> phase_map()) & 1
        for dy, dx in ((1,0),(-1,0),(0,1),(0,-1)):
            near = np.roll(n,(dy,dx),(0,1))
            expected = np.roll(rgb ^ (bit * (n & 0xffffff)), (dy,dx), (0,1))
            expected ^= (((near >> 24) >> phase_map()) & 1) * (near & 0xffffff)
            ok = missing & (near != 0) & (expected == rgb)
            if dy:
                ok[0 if dy > 0 else -1] = False
            if dx:
                ok[:, 0 if dx > 0 else -1] = False
            tags[ok] = near[ok]
            missing[ok] = False
    return QImage(tags.data,SIDE,SIDE,SIDE*4,QImage.Format_ARGB32).copy()


def pixel_hash(image):
    return hashlib.sha256(words(image).astype('<u4', copy=False).tobytes()).digest()


def pack_tags(image, tags):
    data = words(tags).astype('<u4', copy=False).tobytes()
    raw = pixel_hash(image) + zlib.compress(data, 6)
    return base64.b64encode(raw).decode('ascii')


def restore_tags(image, text):
    # Third-party editors sometimes preserve metadata after modifying pixels.
    # Validate both the bitmap fingerprint and the decompressed size.
    if text and len(text) < 900000:
        try:
            raw = base64.b64decode(text, validate=True)
            if raw[:32] == pixel_hash(image):
                inflater = zlib.decompressobj()
                data = inflater.decompress(raw[32:], PIXELS*4+1)
                if len(data) == PIXELS*4 and inflater.eof:
                    tags = np.frombuffer(data,dtype='<u4').astype(np.uint32)
                    if np.all(np.isin(tags >> 24, TILES)):
                        return QImage(tags.data, SIDE, SIDE, SIDE*4, QImage.Format_ARGB32).copy()
        except (ValueError, zlib.error):
            pass
    return guess_tags(image)


def flood(image, x, y, primary, secondary=None, density=2, tags=None):
    """Replace only the four-connected region under the pointer.

    Track visits separately so the old paint may be one of the dither colors.
    A run goes into the stack once, already painted, even on a solid background.
    """
    w, h = image.width(), image.height()
    if not (0 <= x < w and 0 <= y < h):
        return
    a = QColor(primary).rgb()
    b = QColor(secondary).rgb() if secondary is not None else a
    old = image.pixel(x, y)
    if old == a == b and tags is None:
        return
    rows = [memoryview(array('I', pair) * ((w+1)//2)) for pair in pattern(a, b, density)]
    ptr = image.bits()
    ptr.setsize(image.byteCount())
    pixels = memoryview(ptr).cast('I')
    if tags is not None:
        tag_ptr = tags.bits()
        tag_ptr.setsize(tags.byteCount())
        tag_pixels = memoryview(tag_ptr).cast('I')
        code = ((TILES[density] << 24) | (a ^ b)) if a != b else 0
        tag_row = memoryview(array('I', [code]) * w)
    seen = bytearray(w * h)
    stack = []

    def run(i, row):
        base = row * w
        lo, hi = i, i+1
        while lo > base and not seen[lo-1] and pixels[lo-1] == old:
            lo -= 1
        while hi < base+w and not seen[hi] and pixels[hi] == old:
            hi += 1
        seen[lo:hi] = b'\1' * (hi-lo)
        pixels[lo:hi] = rows[row & 1][lo-base:hi-base]
        if tags is not None:
            tag_pixels[lo:hi] = tag_row[:hi-lo]
        stack.append((row, lo-base, hi-base))
        return hi

    run(y*w+x, y)
    while stack:
        row, lo, hi = stack.pop()
        for neighbor in (row-1, row+1):
            if 0 <= neighbor < h:
                i, limit = neighbor*w+lo, neighbor*w+hi
                while i < limit:
                    if not seen[i] and pixels[i] == old:
                        i = run(i, neighbor)
                    else:
                        i += 1


def write_png(image, path, tags=None):
    """Write atomically so a failed export leaves an existing file intact."""
    output = QSaveFile(str(path))
    if not output.open(QIODevice.WriteOnly):
        raise OSError(output.errorString())
    if tags is not None:
        image = QImage(image)
        image.setText(TAG_KEY, pack_tags(image, tags))
    if not image.save(output, 'PNG'):
        output.cancelWriting()
        raise OSError('Could not encode the PNG.')
    if not output.commit():
        raise OSError(output.errorString())


def read_png(path, with_tags=False):
    reader = QImageReader(str(path), b'png')
    reader.setAutoDetectImageFormat(False)
    if not reader.canRead():
        raise ValueError('Choose a valid PNG file.')
    if reader.size() != QSize(SIDE, SIDE):
        raise ValueError('Please choose a 400 × 400 PNG. This canvas has a fixed size.')
    original = reader.read()
    if original.isNull():
        raise ValueError(reader.errorString())
    original.setDevicePixelRatio(1)
    image = blank()
    painter = QPainter(image)
    painter.drawImage(0, 0, original)
    painter.end()
    if with_tags:
        return image, original.hasAlphaChannel(), restore_tags(image, original.text(TAG_KEY))
    return image, original.hasAlphaChannel()


class Wiggle:
    """A cyclic, pixel-aligned animation of a single immutable drawing.

    Geometry is sampled from one shared motion field. Color is resolved
    separately, using the destination's parity for a patterned material.
    No frame is derived from a previous frame, so motion cannot accumulate.
    """
    def __init__(self, image, tags):
        rgb = words(image) & 0xffffff
        material = words(tags)
        tiles = tile_colors(rgb, material)
        # Quantize at most once. Preview and export use the same indexed data.
        colors, inverse = np.unique(tiles, return_inverse=True)
        self.reduced = colors.size > 256
        if not self.reduced:
            self.palette = np.column_stack([(colors >> bit) & 255 for bit in (16,8,0)]).astype(np.uint8)
            self.inks = inverse.astype(np.uint8).reshape(4, PIXELS)
        else:
            samples = tiles.reshape(4*SIDE, SIDE)
            triplets = np.stack([(samples >> bit) & 255 for bit in (16,8,0)], axis=2)
            quantized = Image.fromarray(triplets.astype(np.uint8)).quantize(256,method=0,dither=0)
            self.inks = np.asarray(quantized).reshape(4, PIXELS)
            self.palette = np.array(quantized.getpalette(),dtype=np.uint8).reshape(-1,3)
        self.table = [0xff000000 | (int(r)<<16) | (int(g)<<8) | int(b)
                      for r,g,b in self.palette]
        self.phase = phase_map().ravel().astype(np.int32) * PIXELS
        self.grid = np.arange(PIXELS,dtype=np.int32)
        self.fixed = bool(np.all(tiles == tiles[:,0:1,0:1]))
        self._trace_fine_lines(rgb, material)
        # One label per material, regardless of which dot is visible.
        self.materials = (tiles[0].astype(np.uint64) | (material.astype(np.uint64)<<24)).ravel()
        self.interior = np.zeros((SIDE,SIDE),dtype=bool)
        lab = self.materials.reshape(SIDE,SIDE)
        mid = lab[1:-1,1:-1]
        # A pixel qualifies for isolated-fill cleanup only if it was
        # part of a solid 3 x 3 patch. Never prune slender diagonal ink.
        patch = np.ones_like(mid,dtype=bool)
        for y in range(3):
            for x in range(3):
                patch &= lab[y:y+SIDE-2,x:x+SIDE-2] == mid
        for y in range(3):
            for x in range(3):
                self.interior[y:y+SIDE-2,x:x+SIDE-2] |= patch
        self.interior = self.interior.ravel()
        # Include tips a step or two from a solid patch, but only when
        # the tip has become completely surrounded by one other color.
        near = self.interior.reshape(SIDE,SIDE).copy()
        for _ in range(2):
            grown = near.copy()
            for y,x in ((1,0),(0,1),(1,2),(2,1)):
                view = np.s_[y:y+SIDE-2,x:x+SIDE-2]
                grown[1:-1,1:-1] |= near[view] & (lab[view]==mid)
            near = grown
        self.tips = near.ravel()
        self.frames = {}
        self.settings = None
        self.configure()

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
        if len(ids) > PIXELS//2:
            ids = np.empty(0,dtype=np.int32)
        self.fine = ids
        self.py, self.px = [d.astype(np.float32) for d in np.divmod(ids,SIDE)]
        if len(ids) == 0:
            return
        which = np.full(PIXELS,-1,dtype=np.int32)
        which[ids] = np.arange(len(ids),dtype=np.int32)
        a,b = [],[]
        for dx,dy in ((1,0),(-1,1),(0,1),(1,1)):
            ix = np.flatnonzero((self.px+dx>=0) & (self.px+dx<SIDE) &
                                (self.py+dy<SIDE)).astype(np.int32)
            j = ids[ix]+dx+dy*SIDE
            ok = (which[j]>=0) & (rgb.ravel()[j] == rgb.ravel()[ids[ix]])
            a.append(ix[ok])
            b.append(which[j[ok]])
        self.link_a = np.concatenate(a)
        self.link_b = np.concatenate(b)

    def configure(self, amount=3, style=0, seed=103):
        settings = (amount,style,seed)
        if self.settings == settings:
            return
        self.settings = settings
        self.frames.clear()
        self.amount = amount
        # Every frequency completes an integer number of cycles over 4 s.
        # The last frame is one time step before the first, with no hold.
        freq = (2,4,5,7,9,12,15) if style == 0 else (1,2,3,4)
        t = 2*np.pi*np.arange(NFRAMES)[:,None]*np.array(freq)[None,:]/NFRAMES
        self.weights = (np.concatenate([np.cos(t),np.sin(t)],axis=1)/np.sqrt(len(freq))).astype(np.float32)
        rng = np.random.default_rng(seed)
        self.layers = []
        for pitch, weight in ((34+amount*2,.75),(9+amount*2,.54),(4+amount*1.35,.14)):
            n = int(round(SIDE/pitch))
            self.layers.append(rng.standard_normal((2*len(freq),2,n,n)).astype(np.float32)*weight)
        # Pin only the component normal to the paper edge. This also prevents
        # outside colors from being introduced along a filled canvas border.
        t = np.arange(SIDE,dtype=np.float32)
        self.pin = np.minimum(1,np.minimum(t,t[::-1])/(2*amount+3))
        self.pin = (self.pin*amount).astype(np.float32)

    def displacement(self, frame):
        out = np.zeros((2,SIDE,SIDE),dtype=np.float32)
        weights = self.weights[frame % NFRAMES]
        for layer in self.layers:
            # Smooth the motion, never the artwork. PIL mode F keeps subpixel
            # precision until the final sampling of the original pixel grid.
            small = np.einsum('i,ijkl->jkl',weights,layer)
            for axis in (0,1):
                out[axis] += np.asarray(Image.fromarray(small[axis]).resize((SIDE,SIDE),resample=3))
        out *= .73
        np.tanh(out,out=out)
        out[0] *= self.pin[None,:]
        out[1] *= self.pin[:,None]
        return out.reshape(2,-1)

    def source_map(self, frame):
        dx,dy = self.displacement(frame)
        src = self.grid - np.rint(dx).astype(np.int32) - np.rint(dy).astype(np.int32)*SIDE
        if self.fine.size:
            # Invert the continuous sampling field at the original ink
            # centers. Do not round inside the iteration, as that can
            # oscillate by one pixel on either side of a diagonal.
            u,v = self.px,self.py
            for _ in range(5):
                ix = np.minimum(u.astype(np.int32),SIDE-2)
                iy = np.minimum(v.astype(np.int32),SIDE-2)
                a,b = u-ix.astype(np.float32), v-iy.astype(np.float32)
                idx = ix+iy*SIDE
                def at(f):
                    upper = f[idx]*(1-a)+f[idx+1]*a
                    lower = f[idx+SIDE]*(1-a)+f[idx+SIDE+1]*a
                    return upper*(1-b)+lower*b
                u = np.clip(self.px + at(dx),0,SIDE-1)
                v = np.clip(self.py + at(dy),0,SIDE-1)
            x = np.rint(u).astype(np.int32)
            y = np.rint(v).astype(np.int32)
            src[x + SIDE*y] = self.fine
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
                    src[ix+SIDE*iy] = self.fine[u]
        # At a sharp bend, independent X and Y rounding can strand a
        # single fill pixel on the other side of the pen. Correct only
        # artifacts from broad areas, leaving intended dots and thin lines.
        flat = self.materials[src]
        lab = flat.reshape(SIDE,SIDE)
        mid = lab[1:-1,1:-1]
        y,x = np.nonzero((mid!=lab[:-2,1:-1]) & (mid!=lab[2:,1:-1]) &
                         (mid!=lab[1:-1,:-2]) & (mid!=lab[1:-1,2:]))
        candidates = (y+1)*SIDE+x+1
        top = flat[candidates-SIDE]
        surrounded = ((top == flat[candidates+SIDE]) & (top == flat[candidates-1]) &
                      (top == flat[candidates+1]))
        ids = candidates[self.interior[src[candidates]] | (surrounded & self.tips[src[candidates]])]
        if len(ids):
            # Use a repeated neighboring material if one exists.
            left,up,right,down = ids-1,ids-SIDE,ids+1,ids+SIDE
            a,b,c,d = flat[left],flat[up],flat[right],flat[down]
            choice = np.where((a==b)|(a==c)|(a==d),left,
                         np.where((b==c)|(b==d),up,np.where(c==d,right,ids)))
            src[ids] = src[choice]
        return src

    def frame(self, number):
        """Return the exact palette indices displayed and written to the GIF."""
        i = 0 if self.fixed else number % NFRAMES
        if i not in self.frames:
            src = self.grid if self.fixed else self.source_map(i)
            self.frames[i] = self.inks.ravel()[src + self.phase].reshape(SIDE,SIDE)
        return self.frames[i]

    def preview(self, number):
        pixels = self.frame(number)
        image = QImage(pixels.data, SIDE, SIDE, SIDE, QImage.Format_Indexed8).copy()
        image.setColorTable(self.table)
        return image

    def encode(self):
        # All images share a palette. Collapse repeats explicitly to keep the
        # full four seconds even on older Pillow versions or a static picture.
        images, durations = [], []
        colors = self.palette.tobytes()
        previous = None
        for i in range(NFRAMES):
            indices = self.frame(i).tobytes()
            if previous == indices:
                durations[-1] += FRAME_MS
            else:
                frame = Image.frombytes('P',(SIDE,SIDE),indices)
                frame.putpalette(colors)
                images.append(frame)
                durations.append(FRAME_MS)
            previous = indices
        data = io.BytesIO()
        images[0].save(data,format='GIF',save_all=True,append_images=images[1:],loop=0,
                       duration=durations if len(durations)>1 else durations[0],
                       optimize=False,disposal=1)
        return data.getvalue()

    def save(self, path):
        data = self.encode()
        output = QSaveFile(str(path))
        if not output.open(QIODevice.WriteOnly):
            raise OSError(output.errorString())
        if output.write(data) != len(data):
            output.cancelWriting()
            raise OSError(output.errorString())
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


class Canvas(QWidget):
    """A pan/zoom view. Pointer coordinates are converted to document pixels once."""
    changed = pyqtSignal()
    picked = pyqtSignal(str, int)
    coords = pyqtSignal(str)
    zoomed = pyqtSignal(int)

    def __init__(self):
        super().__init__()
        self.setMinimumSize(436, 424)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.ClickFocus)
        self.setAccessibleName('Drawing canvas, 400 by 400 pixels')
        self.image = blank()
        self.tags = plain_tags()
        self.mark_saved()
        self.undo_items, self.redo_items = [], []
        self.zoom = 1
        self.offset = QPoint()
        self.tool, self.size_px, self.density = 'Pen', 1, 2
        self.colors = ['#000000', '#ffffff']
        self.cursor_pos = self.pan_start = self.previous = None
        self.space = False
        self.before = None
        self.stroke_button = self.pan_button = None
        self.pattern = QPixmap(16,16)
        self.pattern.fill(QColor('#e9e7f1'))
        p = QPainter(self.pattern)
        p.fillRect(7,7,2,2,QColor('#dbd8e7'))
        p.end()

    def snapshot(self):
        return QImage(self.image), QImage(self.tags)

    def mark_saved(self):
        self.saved, self.saved_tags = self.snapshot()

    def dirty(self):
        return self.image != self.saved or self.tags != self.saved_tags

    def replace(self, image, tags=None):
        self.finish()
        self.image = image
        self.tags = tags if tags is not None else guess_tags(image)
        self.mark_saved()
        self.undo_items.clear()
        self.redo_items.clear()
        self.offset = QPoint()
        self.set_zoom(1)
        self.changed.emit()
        self.update()

    def commit(self, before):
        if before[0] != self.image or before[1] != self.tags:
            self.undo_items.append(before)
            if len(self.undo_items) > HISTORY:
                del self.undo_items[0]
            self.redo_items.clear()
            self.changed.emit()
            self.update()

    def finish(self, cancel=False):
        if self.before is not None:
            before, self.before = self.before, None
            self.stroke_button = self.previous = None
            if cancel:
                self.image, self.tags = before
                self.update()
            else:
                self.commit(before)
        self.pan_start = self.pan_button = None
        self.refresh_cursor()

    def undo(self, redo=False):
        self.finish()
        src, dst = ((self.redo_items, self.undo_items) if redo else
                    (self.undo_items, self.redo_items))
        if src:
            dst.append(self.snapshot())
            self.image, self.tags = src.pop()
            self.changed.emit()
            self.update()

    def home(self):
        return QPoint((self.width()-SIDE*self.zoom)//2,
                      (self.height()-SIDE*self.zoom)//2)

    def origin(self):
        return self.home() + self.offset

    def image_pos(self, pos):
        rel = pos-self.origin()
        return rel.x()//self.zoom, rel.y()//self.zoom

    def constrain(self):
        def limit(v, span):
            max_move = max(0, (self.zoom*SIDE - span)//2 + 16)
            return min(max(v, -max_move), max_move)
        self.offset = QPoint(limit(self.offset.x(), self.width()),
                             limit(self.offset.y(), self.height()))

    def resizeEvent(self, event):
        self.constrain()
        self.refresh_cursor()

    def set_zoom(self, value, anchor=None):
        if self.before is not None or self.pan_start is not None:
            return
        if anchor is None:
            anchor = self.rect().center()
        old = self.zoom
        rel = anchor - self.origin()
        self.zoom = value
        self.offset = anchor - self.home() - QPoint(
            round(rel.x()*value/old), round(rel.y()*value/old))
        self.constrain()
        self.zoomed.emit(self.zoom)
        self.refresh_cursor()
        self.update()

    def step(self, delta, anchor=None):
        idx = ZOOMS.index(self.zoom)
        self.set_zoom(ZOOMS[max(0, min(len(ZOOMS)-1, idx+delta))], anchor)

    def wheelEvent(self, event):
        dy = event.angleDelta().y()
        if dy:
            self.step(1 if dy > 0 else -1, event.pos())
        event.accept()

    def refresh_cursor(self):
        inside = False
        coord_text = '— , —'
        if self.cursor_pos is not None:
            x, y = self.image_pos(self.cursor_pos)
            inside = 0 <= x < SIDE and 0 <= y < SIDE
            if inside:
                coord_text = f'{x}, {y}'
        if self.pan_start is not None:
            cursor = Qt.ClosedHandCursor
        elif self.space:
            cursor = Qt.OpenHandCursor
        elif inside or self.before is not None:
            cursor = Qt.CrossCursor
        else:
            cursor = Qt.ArrowCursor
        if self.cursor().shape() != cursor:
            self.setCursor(cursor)
        self.coords.emit(coord_text)

    def mousePressEvent(self, event):
        button = event.button()
        if self.before is not None or self.pan_start is not None:
            return
        self.cursor_pos = event.pos()
        if button == Qt.MiddleButton or self.space:
            self.pan_start = event.pos() - self.offset
            self.pan_button = button
            self.refresh_cursor()
            self.update()
            return
        x, y = self.image_pos(event.pos())
        if not (0 <= x < SIDE and 0 <= y < SIDE and button in (Qt.LeftButton, Qt.RightButton)):
            return
        which = int(button == Qt.RightButton or bool(event.modifiers() & Qt.ShiftModifier))
        if self.tool == 'Pick' or event.modifiers() & Qt.ControlModifier:
            self.picked.emit(self.image.pixelColor(x, y).name(), which)
        elif self.tool in ('Fill','Dither'):
            before = self.snapshot()
            flood(self.image, x, y, self.colors[which],
                  self.colors[1-which] if self.tool == 'Dither' else None,
                  self.density, self.tags)
            self.commit(before)
        else:
            self.before = self.snapshot()
            self.previous = (x,y)
            self.stroke_button = button
            self.stroke_ink, self.stroke_size = self.colors[which], self.size_px
            self.stroke((x,y))
        self.refresh_cursor()
        self.update()

    def stroke(self, point):
        pen_line(self.image, self.previous, point, self.stroke_ink, self.stroke_size)
        pen_line(self.tags, self.previous, point, Qt.transparent, self.stroke_size)
        self.previous = point

    def extend(self, pos):
        point = self.image_pos(pos)
        if point != self.previous:
            self.stroke(point)

    def mouseMoveEvent(self, event):
        self.cursor_pos = event.pos()
        if self.pan_start is not None:
            self.offset = event.pos()-self.pan_start
            self.constrain()
        elif self.before is not None:
            self.extend(event.pos())
        self.refresh_cursor()
        self.update()

    def mouseReleaseEvent(self, event):
        self.cursor_pos = event.pos() if self.rect().contains(event.pos()) else None
        if self.before is not None and event.button() == self.stroke_button:
            self.extend(event.pos())
            self.finish()
        elif self.pan_start is not None and event.button() == self.pan_button:
            self.finish()
        self.refresh_cursor()
        self.update()

    def leaveEvent(self, event):
        self.cursor_pos = None
        self.refresh_cursor()
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.drawTiledPixmap(self.rect(), self.pattern)
        square = QRect(self.origin(), QSize(SIDE*self.zoom, SIDE*self.zoom))
        p.fillRect(square.adjusted(-1,-1,1,1).translated(3,4), QColor('#d0ccdf'))
        p.fillRect(square.adjusted(-1,-1,1,1), QColor('#a6a1b9'))
        p.setRenderHint(QPainter.SmoothPixmapTransform, False)
        p.drawImage(square, self.image)
        if (self.cursor_pos is not None and self.tool == 'Pen' and
                not self.space and self.pan_start is None):
            x, y = self.image_pos(self.cursor_pos)
            if 0 <= x < SIDE and 0 <= y < SIDE:
                n = self.size_px if self.before is None else self.stroke_size
                z = self.zoom
                if n*z >= 4:
                    tip = QRect(self.origin()+QPoint((x-n//2)*z,(y-n//2)*z),
                                QSize(n*z, n*z))
                    p.setClipRect(square)
                    p.setPen(QPen(Qt.white, 1))
                    p.drawRect(tip.adjusted(-2,-2,1,1))
                    p.setPen(QPen(Qt.black, 1))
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
        self.setFixedSize(64, 62)
        self.setCursor(Qt.PointingHandCursor)
        self.setCheckable(True)
        self.setFocusPolicy(Qt.TabFocus)
        self.icons = [glyph(tool,c,24) for c in (INK,ACCENT)]

    def paintEvent(self,event):
        p = QPainter(self)
        on = self.isChecked()
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(ACCENT if on or self.hasFocus() else LINE), 1.5 if on else 1))
        p.setBrush(QColor(LILAC if on else '#f1eef9' if self.underMouse() else '#ffffff'))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(1,1,-1,-1),7,7)
        p.drawPixmap(20,9,self.icons[int(on)])
        p.setPen(QColor(ACCENT if on else INK))
        font = p.font()
        font.setPixelSize(13)
        font.setBold(True)
        p.setFont(font)
        p.drawText(QRect(0,33,64,23),Qt.AlignCenter,self.tool)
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
        p.setPen(QPen(QColor(ACCENT if self.hasFocus() or self.underMouse() else '#c6c0d7'),1))
        p.setBrush(QColor('#ffffff'))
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
                p.setBrush(QColor('#ffffff' if j==0 else INK))
                p.setPen(QPen(QColor(INK if j==0 else '#ffffff'),1))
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
        self.setMaxVisibleItems(len(SCHEMES))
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
        p.setBrush(QColor('#ffffff'))
        p.setPen(QPen(QColor(ACCENT if self.underMouse() or self.hasFocus() else '#cac5db'),1))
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
        p.setBrush(QColor(LILAC if self.isChecked() else '#ffffff'))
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
        self.picture.setFixedSize(SIDE+2,SIDE+2)
        self.picture.setAlignment(Qt.AlignCenter)
        self.picture.setAccessibleName('Animated preview')
        stage_layout.addWidget(self.picture,0,Qt.AlignCenter)
        controls = row(10)
        self.play = button('pause','Pause preview  ·  Space',self.toggle,
                           name='outlined',width=34,height=30,size=18)
        controls.addWidget(self.play)
        self.timeline = QSlider(Qt.Horizontal)
        self.timeline.setRange(0,NFRAMES-1)
        self.timeline.setFocusPolicy(Qt.NoFocus)
        self.timeline.setAccessibleName('Preview frame')
        self.timeline.setToolTip('Drag to inspect a frame  ·  Left and right arrows step through frames')
        self.timeline.sliderPressed.connect(self.pause)
        self.timeline.valueChanged.connect(self.seek)
        controls.addWidget(self.timeline,1)
        self.timecode = label('0.0 / 4.0 s','coordinates')
        self.timecode.setFixedWidth(85)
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
        opts.setContentsMargins(20,21,20,18)
        title = row(9)
        wiggle = label('')
        wiggle.setPixmap(glyph('wiggle', ACCENT, 24))
        title.addWidget(wiggle)
        title.addWidget(label('Wiggle vision','movieTitle'))
        title.addStretch()
        opts.addLayout(title)
        opts.addSpacing(8)
        opts.addWidget(label('4-second loop   ·   400 × 400 px','hint'))
        opts.addSpacing(18)
        opts.addWidget(divider())
        opts.addSpacing(18)
        opts.addWidget(label('Motion','field'))
        opts.addSpacing(8)
        self.modes = QButtonGroup(self)
        motion = row(8)
        for i,title in enumerate(('Sketch','Flow')):
            opt = button(None, ('Hand-drawn wobble','Smooth rolling motion')[i],
                         self.refresh, title,'outlined',108,34)
            opt.setCheckable(True)
            self.modes.addButton(opt,i)
            opt.setChecked(i==style)
            motion.addWidget(opt)
        opts.addLayout(motion)
        opts.addSpacing(7)
        self.description = label('','hint')
        opts.addWidget(self.description)
        opts.addSpacing(20)
        strength = row()
        strength.addWidget(label('Strength','field'))
        strength.addStretch()
        self.amount_text = label('', 'caption')
        strength.addWidget(self.amount_text)
        opts.addLayout(strength)
        opts.addSpacing(7)
        self.power = QSlider(Qt.Horizontal)
        self.power.setRange(1,6)
        self.power.setValue(amount)
        self.power.setFocusPolicy(Qt.TabFocus)
        self.power.setAccessibleName('Wiggle strength in pixels')
        self.power.setToolTip('Maximum shift along each axis')
        self.power.valueChanged.connect(self.refresh)
        opts.addWidget(self.power)
        opts.addSpacing(17)
        self.vary = button('shuffle','Try a different movement with the same settings',
                           self.remix,'New variation','outlined',224,33,18)
        opts.addWidget(self.vary)
        opts.addSpacing(16)
        opts.addWidget(divider())
        opts.addSpacing(12)
        if self.loop.fixed:
            note = 'A uniform fill stays still. Draw a line or shape to see it wiggle.'
        elif self.loop.reduced:
            note = 'This image has over 256 colors. Preview and GIF use the same reduced palette.'
        else:
            note = 'Dither dots stay in place while the outlines and fills move together.'
        self.note = label(note,'hint')
        self.note.setWordWrap(True)
        self.note.setFixedWidth(224)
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
        self.amount_text.setText(f'{amount} px')
        self.description.setText(('Quick, irregular redraws.','Smooth, continuous movement.')[mode])
        self.editor.motion = (amount,mode,self.seed)
        self.loop.configure(*self.editor.motion)
        self.show_frame(self.position)

    def remix(self):
        self.seed += 1
        self.refresh()

    def show_frame(self, number):
        self.position = number % NFRAMES
        self.picture.setPixmap(QPixmap.fromImage(self.loop.preview(self.position)))
        self.timeline.blockSignals(True)
        self.timeline.setValue(self.position)
        self.timeline.blockSignals(False)
        self.timecode.setText(f'{self.position*FRAME_MS/1000:.1f} / 4.0 s')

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
        self.timer.start(FRAME_MS)

    def tick(self):
        number = (self.start_frame + (self.clock.elapsed()+2)//FRAME_MS) % NFRAMES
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
            QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                self.loop.save(path)
            finally:
                QApplication.restoreOverrideCursor()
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
        self.canvas = Canvas()
        self.scheme_index = 0
        self.motion = (3,0,103)
        self.slots = [0, 18]
        self.previous_tool = 'Pen'
        self.setWindowIcon(QIcon(pixels(MOTH,MOTH_INK,6)))
        self.setStyleSheet(STYLE)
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
        body.addWidget(self.sidebar())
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
        self.resize(min(876,screen.width()-12), min(678,screen.height()-36))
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
        title.setPixmap(wordmark())
        head.addWidget(icon)
        head.addSpacing(3)
        head.addWidget(title)
        head.addSpacing(17)
        head.addWidget(divider(True))
        head.addSpacing(6)
        self.new_btn = button('new','New drawing  ·  Ctrl+N',self.new,'New',width=72)
        self.open_btn = button('open','Open a 400 × 400 PNG  ·  Ctrl+O',self.open_dialog,'Open',width=80)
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
            b.setText('' if width < 826 else txt)
            b.setFixedWidth(34 if width < 826 else wide)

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
        line.addWidget(symbol('bounds',17))
        line.addSpacing(4)
        line.addWidget(label('400 × 400 px','caption'))
        line.addSpacing(12)
        line.addWidget(divider(True))
        line.addSpacing(12)
        line.addWidget(symbol('cross',17))
        line.addSpacing(4)
        self.position = label('— , —','coordinates')
        self.position.setMinimumWidth(72)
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
        self.factor.setText(f'{scale*100}%')
        self.minus.setEnabled(scale > ZOOMS[0])
        self.plus.setEnabled(scale < ZOOMS[-1])
        self.pan_hint.setText('Space + drag to pan' if scale > 1 and self.width() >= 852 else '')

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
        tool_row = row()
        self.buttons = {}
        self.tools = QButtonGroup(self)
        tips = ('Solid square pen  ·  P', 'Solid flood fill  ·  F',
                'Two-color dither fill  ·  D', 'Pick a canvas color  ·  I')
        for index, tool in enumerate(TOOLS):
            b = ToolButton(tool, tips[index])
            self.buttons[tool] = b
            self.tools.addButton(b,index)
            b.clicked.connect(lambda checked, t=tool: self.select_tool(t))
            if index:
                tool_row.addStretch()
            tool_row.addWidget(b)
        col.addLayout(tool_row)
        gap(12)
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
        gap(18)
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

    def tool_options(self):
        options = QStackedWidget()
        options.setFixedSize(272,36)
        pen = QWidget()
        line = row(11)
        pen.setLayout(line)
        line.addWidget(label('Pen size','field'))
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(1,32)
        self.slider.setFocusPolicy(Qt.TabFocus)
        self.slider.setAccessibleName('Pen size in pixels')
        self.slider.setToolTip('Square pen width  ·  [ or ]')
        self.spin = QSpinBox()
        self.spin.setObjectName('size')
        self.spin.setFixedSize(57,32)
        self.spin.setButtonSymbols(QSpinBox.NoButtons)
        self.spin.setSuffix(' px')
        self.spin.setAlignment(Qt.AlignCenter)
        self.spin.setRange(1,32)
        self.spin.setAccessibleName('Pen size in pixels')
        self.spin.setKeyboardTracking(False)
        self.spin.lineEdit().returnPressed.connect(self.canvas.setFocus)
        self.spin.valueChanged.connect(self.slider.setValue)
        self.slider.valueChanged.connect(self.spin.setValue)
        self.slider.valueChanged.connect(self.set_size)
        line.addWidget(self.slider,1)
        line.addWidget(self.spin)
        options.addWidget(pen)
        options.addWidget(label('Fill a connected area with one color.','hint'))
        mix = QWidget()
        mix_row = row()
        mix.setLayout(mix_row)
        self.mix_buttons = QButtonGroup(self)
        for n in range(1,4):
            b = MixButton(n, self.canvas)
            self.mix_buttons.addButton(b,n)
            b.setChecked(n == 2)
            b.clicked.connect(lambda checked, amount=n: self.set_mix(amount))
            if n > 1:
                mix_row.addStretch()
            mix_row.addWidget(b)
        options.addWidget(mix)
        options.addWidget(label('Click a canvas pixel to sample its color.','hint'))
        self.options = options
        return options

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
        self.buttons[tool].setChecked(True)
        self.options.setCurrentIndex(TOOLS.index(tool))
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
        except OSError as exc:
            QMessageBox.critical(self, 'Could not save PNG', str(exc))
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
        if self.confirm():
            self.path = None
            self.canvas.replace(blank(), plain_tags())
            self.select_tool('Pen')

    def load(self, path):
        try:
            image, transparent, tags = read_png(path, with_tags=True)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self,'Could not open PNG',str(exc))
            return False
        if not self.confirm():
            return False
        # Re-read when the user saved changes back to the requested file.
        if self.path and os.path.realpath(path) == os.path.realpath(self.path):
            try:
                image, transparent, tags = read_png(path, with_tags=True)
            except (OSError, ValueError) as exc:
                QMessageBox.warning(self, 'Could not open PNG', str(exc))
                return False
        # Alpha is flattened onto white. Ask for a fresh destination on save.
        self.path = None if transparent else str(path)
        self.last_dir = str(Path(path).parent)
        self.canvas.replace(image, tags)
        self.select_tool('Pen')
        return True

    def open_dialog(self):
        path, _ = QFileDialog.getOpenFileName(self,'Open 400 × 400 PNG', self.last_dir,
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
        layout.setSpacing(10)
        layout.setContentsMargins(24,20,24,20)
        title = row(12)
        logo = label('')
        logo.setPixmap(pixels(MOTH,MOTH_INK,2))
        title.addWidget(logo)
        title.addWidget(label('Drawing in dotmoth', 'field'))
        title.addStretch()
        layout.addLayout(title)
        layout.addWidget(divider())
        text = label(
            '<p>Left-click a swatch to set your primary color. Right-click or<br>'
            'Shift-click for secondary. Use the same buttons on the canvas.<br>'
            'Click either hex value for a custom color. Use white to erase.</p>'
            '<p>Dither fills a solid area with both colors. The percentage is<br>'
            'the primary share. Right-click to reverse the pattern.<br>'
            'To change a dithered fill, undo it first and fill again.</p>'
            '<p>Switch schemes to change the swatches and their preview.<br>'
            'Paint already on the canvas stays the same. The landscape<br>'
            'is a color picker and stays out of the saved PNG.</p>')
        layout.addWidget(text)
        layout.addWidget(divider())
        for keys, use in (
            ('P   F   D   I','Pen, fill, dither, pick'),
            ('[   ]   /   X','Pen size  /  Swap colors'),
            ('Ctrl + click','Sample from your drawing'),
            ('Wheel or − / +','Zoom  ·  Press 1 for actual size'),
            ('Space + drag','Pan  ·  Middle-drag also works'),
            ('Ctrl + Z   /   Ctrl + Shift + Z','Undo  /  Redo'),
            ('Ctrl + N   /   Ctrl + O','New  /  Open 400 × 400 PNG'),
            ('Ctrl + S   /   Ctrl + Shift + S','Save  /  Save as PNG'),
            ('Ctrl + G','Preview and save a 4-second GIF'),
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

    def hotkeys(self):
        self.keys = []
        for key, action in (
            ('Ctrl+N', self.new), ('Ctrl+O', self.open_dialog), ('Ctrl+S', self.save),
            ('Ctrl+Shift+S', lambda: self.save(True)), ('Ctrl+Z', self.canvas.undo),
            ('Ctrl+Shift+Z', lambda: self.canvas.undo(True)),
            ('Ctrl+Y', lambda: self.canvas.undo(True)), ('Ctrl+Q', self.close),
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
