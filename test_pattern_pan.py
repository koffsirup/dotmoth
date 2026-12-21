"""Checks for all repeat sizes, pattern boundaries, color protection and GIF playback."""
import io
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image, ImageSequence
from PyQt5.QtCore import QSettings, Qt, QPoint
from PyQt5.QtTest import QTest as T
from PyQt5.QtWidgets import QApplication

import dotmoth as m

prefs=tempfile.TemporaryDirectory()
QSettings.setPath(QSettings.NativeFormat,QSettings.UserScope,prefs.name)
app=QApplication.instance() or m.application()

INKS=('#3b275b','#ff7f69')
STEPS={'Left':(-1,0),'Right':(1,0),'Up':(0,-1),'Down':(0,1)}


def fill(kind='Ghosts',cell=2,w=81,h=67):
    image,tags=m.blank(w,h),m.plain_tags(w,h)
    spec=m.describe(kind,*INKS,cell)
    m.paint_region(image,tags,(0,0,w,h,None),spec)
    return image,tags


def gallery():
    image,tags=m.blank(286,217),m.plain_tags(286,217)
    for i,name in enumerate(m.PATTERNS):
        x,y=5+i%4*70,4+i//4*53
        spec=m.describe(name,*INKS,1+i%3)
        m.paint_region(image,tags,(x,y,x+65,y+48,None),spec)
    return image,tags


def decode(loop):
    data=io.BytesIO(loop.encode())
    with Image.open(data) as gif:
        assert gif.size==(loop.w,loop.h)
        assert gif.info['loop']==0
        elapsed=0
        for i,frame in enumerate(ImageSequence.Iterator(gif)):
            rgba=np.asarray(frame.convert('RGBA'))
            assert (rgba[:,:,3]==255).all()
            np.testing.assert_array_equal(rgba[:,:,:3],loop.palette[loop.frame(i)])
            elapsed+=frame.info['duration']
        assert elapsed==4000
        return i+1


class PatternMotion(unittest.TestCase):
    def test_periods_and_seam(self):
        self.assertEqual(len(m.PATTERNS),16)
        y,x=np.ogrid[-41:48,-50:51]
        for kind in m.PATTERNS:
            for cell in (1,3,16):
                spec=m.describe(kind,*INKS,cell,offset=(17,-9))
                for name,(dx,dy) in STEPS.items():
                    for n in (40,80):
                        offsets=[m.pan_shift(spec,name,i,n) for i in range(n+1)]
                        self.assertEqual(offsets[0],(0,0))
                        endx,endy=offsets[-1]
                        self.assertEqual(endx*dy+endy*dx,0)
                        self.assertGreater(endx*dx+endy*dy,0)
                        period=m.PERIODS[kind][int(dy!=0)]*cell
                        self.assertEqual((endx*dx+endy*dy)%period,0)
                        steps=np.diff([sx*dx+sy*dy for sx,sy in offsets])
                        self.assertGreaterEqual(steps.min(),0)
                        self.assertLessEqual(np.ptp(steps),1)
                        np.testing.assert_array_equal(m.foreground(spec,x,y),
                                                      m.foreground(spec,x-endx,y-endy))
                        # The final-to-first transition is one regular step.
                        sx,sy=offsets[-2]
                        np.testing.assert_array_equal(m.foreground(spec,x-sx,y-sy),
                                                      m.foreground(spec,x+steps[-1]*dx,y+steps[-1]*dy))

    def test_full_canvas_and_all_directions(self):
        for kind in m.PATTERNS:
            im,tags=fill(kind)
            engine=m.Wiggle(im,tags)
            self.assertTrue(engine.fixed)
            self.assertEqual(decode(engine),1)
            for direction,(dx,dy) in STEPS.items():
                engine.configure(3,1,8,direction,20)
                self.assertFalse(engine.fixed)
                first,second=engine.frame(0),engine.frame(1)
                self.assertFalse(np.array_equal(first,second))
                np.testing.assert_array_equal(second[3:-3,3:-3],
                    first[3-dy:-3-dy,3-dx:-3-dx])
                np.testing.assert_array_equal(engine.frame(80),first)
                np.testing.assert_array_equal(engine.frame(-1),engine.frame(79))

    def test_one_direction_for_all_fills_after_png_and_crop(self):
        im,tags=gallery()
        im,tags=m.resize_art(im,tags,281,224,8)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'sample.png'
            m.write_png(im,p,tags)
            read,_,restored=m.read_png(p,True)
            engine=m.Wiggle(read,restored)
            engine.configure(0,1,103,'Left',20)
            self.assertEqual(len(engine.patterns),16)
            self.assertEqual(decode(engine),80)
            original=m.words(read)&0xffffff
            codes=m.words(restored)
            by_color=np.asarray(engine.table,dtype=np.uint32)&0xffffff
            np.testing.assert_array_equal(by_color[engine.frame(0)],original)
            for n in (1,17,39,65,79):
                result=by_color[engine.frame(n)]
                np.testing.assert_array_equal(result[codes==0],original[codes==0])
                for code,spec in engine.patterns.items():
                    y,x=np.nonzero(codes==code)
                    dx,dy=m.pan_shift(spec,'Left',n,80)
                    np.testing.assert_array_equal(result[y,x],m.color_field(spec,x-dx,y-dy))
            engine.configure(0,1,103,'Off',20)
            self.assertTrue(engine.fixed)
            np.testing.assert_array_equal(by_color[engine.frame(5)],original)

    def test_moving_boundary_protects_ink_and_dither(self):
        w,h=155,105
        image,tags=m.blank(w,h),m.plain_tags(w,h)
        for x in (34,103):
            m.pen_line(image,(x,0),(x,h-1),'#010102',1)
        m.flood(image,1,2,'#ddd120','#05090a',2,tags)
        m.flood(image,44,3,*INKS,2,tags,3,'Stars')
        s=m.describe('Linear','#772211','#fffdda',2,18,(104,20),(150,99))
        m.paint_region(image,tags,m.connected(image,130,10),s)
        still=m.Wiggle(image,tags)
        moving=m.Wiggle(image,tags)
        by_color=np.asarray(moving.table,dtype=np.uint32)&0xffffff
        for style in (0,1):
            still.configure(5,style,124,'Off',20)
            moving.configure(5,style,124,'Up',20)
            code,spec=next(iter(moving.patterns.items()))
            entered=0
            for i in (0,1,3,8,20,31,42,60,72,79):
                marks=moving.codes[moving.source_map(i)].reshape(h,w)
                inside=marks==code
                a,b=by_color[still.frame(i)],by_color[moving.frame(i)]
                np.testing.assert_array_equal(a[~inside],b[~inside])
                y,x=np.nonzero(inside)
                dx,dy=m.pan_shift(spec,'Up',i,80)
                np.testing.assert_array_equal(b[inside],m.color_field(spec,x-dx,y-dy))
                entered+=np.count_nonzero(inside & (m.words(tags)!=code))
            self.assertGreater(entered,0)

    def test_timing_does_not_change_the_motion(self):
        for style in (0,1):
            im,tags=gallery()
            fast,slow=m.Wiggle(im,tags),m.Wiggle(im,tags)
            fast.configure(3,style,42,'Down',20)
            slow.configure(3,style,42,'Down',10)
            for i in range(40):
                np.testing.assert_array_equal(fast.frame(i*2),slow.frame(i))
            self.assertEqual(decode(slow),40)

    def test_palette_with_imported_photo_and_pattern(self):
        im,tags=fill('Flowers',2,157,110)
        noise=np.random.default_rng(4).integers(0,0xffffff,size=(110,73),dtype=np.uint32)
        m.writable(im)[:,:73]=noise|np.uint32(0xff000000)
        m.writable(tags)[:,:73]=0
        loop=m.Wiggle(im,tags)
        self.assertTrue(loop.reduced)
        self.assertLessEqual(len(loop.table),256)
        loop.configure(0,1,103,'Right',20)
        for n in (0,2,12,46,72):
            rgb=np.array(loop.table)[loop.frame(n)]
            self.assertEqual(set(np.unique(rgb[:,73:])),{m.QColor(c).rgb() for c in INKS})
        self.assertEqual(decode(loop),80)

    def test_256_colors_delta_frames_and_one_pixel_changes(self):
        im=m.blank(75,59)
        tags=m.plain_tags(75,59)
        m.writable(im)[:16,:16]=np.arange(256,dtype=np.uint32).reshape(16,16)|np.uint32(0xff000000)
        m.writable(im)[15,15]=0xffffffff
        engine=m.Wiggle(im,tags)
        self.assertEqual(len(engine.table),256)
        self.assertEqual(decode(engine),40)
        im,tags=fill('Ghosts',16,75,59)
        engine=m.Wiggle(im,tags)
        engine.configure(0,0,103,'Left',20)
        self.assertEqual(decode(engine),80)

    def test_sparse_change_uses_small_frame_without_smearing(self):
        im=m.blank(150,120)
        m.pen_line(im,(50,48),(54,50),'#fed929',1)
        w=m.Wiggle(im,m.plain_tags(150,120))
        w.configure(3,1,31,'Off',20)
        self.assertEqual(decode(w),80)
        with Image.open(io.BytesIO(w.encode())) as gif:
            gif.seek(1)
            left,top,right,bottom=gif.tile[0][1]
            self.assertLess((right-left)*(bottom-top),200)

    def test_no_pan_on_dither_or_gradient(self):
        for kind in ('Dither','Radial','Linear'):
            im=m.blank(103,77)
            tags=m.plain_tags(103,77)
            spec=m.describe(kind,*INKS,3,2 if kind=='Dither' else 12,(20,19),(55,66))
            m.paint_region(im,tags,(0,0,103,77,None),spec)
            loop=m.Wiggle(im,tags)
            loop.configure(3,1,103,'Right',20)
            self.assertEqual(loop.pan,'Off')
            self.assertTrue(loop.fixed)
            self.assertEqual(decode(loop),1)


class Controls(unittest.TestCase):
    def setUp(self):
        self.w=w=m.Dotmoth()
        self.c=w.canvas
        w.show()
        T.qWait(25)

    def tearDown(self):
        self.c.mark_saved()
        self.w.close()
        self.w.deleteLater()
        app.processEvents()

    def test_pan_preview_rate_and_off(self):
        self.c.replace(*gallery())
        original=self.c.snapshot()
        d=m.WiggleDialog(self.w)
        d.show()
        d.pause()
        self.assertEqual(d.loop.pan,'Off')
        self.assertEqual(d.loop.fps,20)
        self.assertEqual(d.timeline.maximum(),79)
        d.seek(28)
        d.power.setValue(0)
        d.pan_buttons.button(4).click()
        self.assertEqual(d.loop.pan,'Down')
        self.assertFalse(d.loop.fixed)
        initial=d.loop.frame(28).copy()
        d.rates.button(10).click()
        self.assertEqual(d.position,14)
        self.assertEqual(d.timeline.maximum(),39)
        self.assertFalse(d.playing)
        np.testing.assert_array_equal(d.loop.frame(14),initial)
        d.rates.button(20).click()
        d.toggle()
        d.pan_buttons.button(1).click()
        self.assertTrue(d.playing)
        d.reject()
        self.assertEqual(self.w.pattern_pan,'Left')
        self.assertEqual(self.c.snapshot(),original)
        self.c.replace(m.blank(),m.plain_tags())
        e=m.WiggleDialog(self.w)
        self.assertEqual(e.loop.pan,'Off')
        self.assertFalse(e.pan_buttons.button(2).isEnabled())
        e.reject()

    def test_all_pattern_buttons(self):
        w=self.w
        w.select_tool('Pattern')
        self.assertEqual(len(w.buttons_pattern.buttons()),16)
        for i,kind in enumerate(m.PATTERNS):
            btn=w.buttons_pattern.button(i)
            self.assertTrue(btn.isVisible())
            T.mouseClick(btn,Qt.LeftButton)
            self.assertEqual(self.c.texture,kind)
            T.mouseClick(self.c,Qt.LeftButton,pos=self.c.origin()+QPoint(8,9))
            self.assertEqual(m.recipes(self.c.tags)[0][0],kind)
            self.c.undo()


if __name__=='__main__':
    unittest.main(verbosity=2)
