"""Regression checks for custom sizes, patterned materials and the new controls."""
import base64
import io
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageSequence
from PyQt5.QtCore import Qt, QPoint, QSettings, QTimer, QSize, QPointF, QEvent
from PyQt5.QtGui import QMouseEvent, QImage, QColor
from PyQt5.QtWidgets import QApplication
from PyQt5.QtTest import QTest

import dotmoth as m

prefs = tempfile.TemporaryDirectory()
QSettings.setPath(QSettings.NativeFormat, QSettings.UserScope, prefs.name)
app = QApplication.instance() or m.application()
a, b = '#451670', '#33e0c6'


def box(w=153, h=97):
    image, tags = m.blank(w,h), m.plain_tags(w,h)
    path = [(18,17), (w-19,17), (w-19,h-18), (18,h-18), (18,17)]
    for x,y in zip(path,path[1:]):
        m.pen_line(image,x,y,'#000000',1)
    return image,tags


class Materials(unittest.TestCase):
    def test_sizes_and_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'canvas.png'
            for w,h in ((1,1),(1,55),(17,1),(2,27),(103,59),(1920,1080)):
                art, tags = m.blank(w,h), m.plain_tags(w,h)
                spec = m.describe('Radial',a,b,3,28,(0,0),(w-1,h-1))
                m.paint_region(art,tags,m.connected(art,0,0),spec)
                m.write_png(art,path,tags)
                rgb,alpha,restored = m.read_png(path,True)
                self.assertEqual(rgb,art)
                self.assertFalse(alpha)
                self.assertEqual(m.recipes(restored),[spec])
                np.testing.assert_array_equal(m.words(tags),m.words(restored))
                with Image.open(path) as img:
                    self.assertEqual(img.size,(w,h))
                if min(w,h)<3:
                    loop = m.Wiggle(art,tags)
                    with Image.open(io.BytesIO(loop.encode())) as img:
                        self.assertEqual(img.size,(w,h))
        for w,h in ((0,12),(3,-2),(200000,200000)):
            with self.assertRaises(ValueError):
                m.check_size(w,h)
        with self.assertRaises(ValueError):
            m.check_size(65536,1,True)

    def test_levels_and_directions(self):
        y,x = np.ogrid[:128,:256]
        for n in (2,3,5,9,17,33,65):
            spec=m.describe('Linear',a,b,1,n,(16,0),(224,0))
            data=m.foreground(spec,x,y)
            self.assertTrue(data[:,:17].all())
            self.assertFalse(data[:,224:].any())
            bands=np.rint(np.clip((224-np.arange(256))/208,0,1)*(n-1))/(n-1)
            np.testing.assert_array_equal(data,np.tile(m.BAYER,(16,32))<np.rint(bands*64))
        # The short drag reaches solid secondary sooner.
        short=m.describe('Linear',a,b,1,65,(16,0),(72,0))
        self.assertFalse(m.foreground(short,x,y)[:,72:].any())
        rev=m.describe('Linear',a,b,1,65,(0,90),(0,20))
        data=m.foreground(rev,x,y)
        self.assertTrue(data[90:,:].all())
        self.assertFalse(data[:21,:].any())
        radial=m.describe('Radial',a,b,1,65,(64,64),(105,64))
        data=m.foreground(radial,x,y)
        self.assertTrue(data[64,64])
        self.assertFalse(data[(x-64)**2+(y-64)**2>=41**2].any())

    def test_dot_size_and_all_patterns(self):
        y,x = np.ogrid[:180,:240]
        patterns=set()
        for kind in m.PATTERNS+('Linear','Radial','Dither'):
            spec=m.describe(kind,a,b,3,33,(30,34),(128,98))
            data=m.foreground(spec,x,y)
            self.assertEqual(data.shape,(180,240))
            self.assertTrue(data.any() and not data.all())
            np.testing.assert_array_equal(data,data[::3,::3].repeat(3,0).repeat(3,1))
            patterns.add(data.tobytes())
        self.assertEqual(len(patterns),19)

    def test_animation_respects_texture_at_moving_edges(self):
        for kind in ('Linear','Radial','Dither')+m.PATTERNS:
            art,tags=box()
            spec=m.describe(kind,a,b,2,3 if kind=='Dither' else 33,(60,50),(110,64))
            m.paint_region(art,tags,m.connected(art,62,52),spec)
            self.assertEqual(art.pixelColor(0,0),QColor('white'))
            self.assertEqual(art.pixelColor(18,34),QColor('black'))
            engine=m.Wiggle(art,tags)
            engine.configure(5,1,79)
            palette=np.array(engine.table,dtype=np.uint32)&0xffffff
            y,x=np.ogrid[:97,:153]
            texture=m.color_field(spec,x,y)
            first=(m.words(art)&0xffffff)
            changed=False
            for n in (0,2,17,25,30,39):
                frame=palette[engine.frame(n)]
                inside=(frame==spec[1])|(frame==spec[2])
                changed |= bool((inside & (first==0)).any())
                self.assertTrue(inside[33:62,36:112].all())
                np.testing.assert_array_equal(frame[inside],texture[inside])
                outside=frame==0xffffff
                for p,q in ((inside,outside),(outside,inside)):
                    self.assertFalse((p[:-1]&q[1:]).any())
                    self.assertFalse((p[:,:-1]&q[:,1:]).any())
            self.assertTrue(changed,kind)

    def test_resize_anchor_and_legacy_png(self):
        art,tags = box()
        m.flood(art,30,30,a,b,1,tags)
        old=m.pixel_hash(art)+zlib.compress(m.words(tags).astype('<u4').tobytes())
        restored=m.restore_tags(art,base64.b64encode(old).decode('ascii'))
        np.testing.assert_array_equal(m.words(restored),m.words(tags))
        for anchor in range(9):
            larger,marks=m.resize_art(art,restored,159,107,anchor)
            x,y=3*(anchor%3),5*(anchor//3)
            self.assertEqual(art,larger.copy(x,y,153,97))
            loop=m.Wiggle(larger,marks)
            palette=np.array(loop.table,dtype=np.uint32)
            for n in (0,13,23):
                result=palette[loop.frame(n)]
                inside=(result==QColor(a).rgb())|(result==QColor(b).rgb())
                v,u=np.nonzero(inside)
                expected=np.where(((u-x)%2==0)&((v-y)%2==0),QColor(a).rgb(),QColor(b).rgb())
                np.testing.assert_array_equal(result[inside],expected)

    def test_translated_gradient_and_gif(self):
        art,tags=box()
        spec=m.describe('Radial',a,b,2,46,(51,34),(120,37))
        m.paint_region(art,tags,m.connected(art,52,34),spec)
        art,tags=m.resize_art(art,tags,156,100,8)
        expected=m.describe('Radial',a,b,2,46,(54,37),(123,40),(3,3))
        self.assertEqual(m.recipes(tags),[expected])
        engine=m.Wiggle(art,tags)
        with Image.open(io.BytesIO(engine.encode())) as gif:
            self.assertEqual((gif.size,gif.n_frames,gif.info['loop']),((156,100),40,0))
            duration=0
            for n,frame in enumerate(ImageSequence.Iterator(gif)):
                duration+=frame.info['duration']
                pixels=np.asarray(frame.convert('RGB'))
                np.testing.assert_array_equal(pixels,engine.palette[engine.frame(n)])
            self.assertEqual(duration,4000)

    def test_cancel_export_is_atomic(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'keep.gif'
            path.write_bytes(b'previous')
            engine=m.Wiggle(*box())
            with self.assertRaises(InterruptedError):
                engine.save(path,lambda n:n<5)
            self.assertEqual(path.read_bytes(),b'previous')

    def test_perfect_corner_and_wiggle(self):
        def stroke(points,perfect=False,amount=0):
            im,tags=m.blank(164,65),m.plain_tags(164,65)
            m.flood(im,10,10,a,b,2,tags)
            with patch.object(m.random,'random',return_value=.75):
                pen=m.Stroke(points[0],'#000000',1,amount,perfect)
            pen.apply(im,tags)
            for pt in points[1:]:
                pen.apply(im,tags,pt)
            pen.apply(im,tags,finish=True)
            ink=m.words(im)==0xff000000
            np.testing.assert_array_equal(ink,m.words(tags)==0)
            return ink
        elbow=[(10,10),(11,10),(11,11)]
        self.assertEqual(stroke(elbow).sum(),3)
        clean=stroke(elbow,True)
        self.assertEqual(clean.sum(),2)
        self.assertFalse(clean[10,11])
        wave=stroke([(6,32),(154,32)],True,8)
        self.assertGreater(np.ptp(np.where(wave)[0]),5)
        self.assertTrue(wave[:,8:145].any(axis=0).all())
        np.testing.assert_array_equal(wave,stroke([(6,32),(56,32),(98,32),(154,32)],True,8))


class Editor(unittest.TestCase):
    def setUp(self):
        self.settings=QSettings('dotmoth','dotmoth')
        self.settings.clear()
        self.start()

    def start(self):
        self.w=w=m.Dotmoth()
        self.c=w.canvas
        w.resize(986,805)
        w.show()
        QTest.qWait(20)

    def stop(self):
        self.c.mark_saved()
        self.w.close()
        self.w.deleteLater()
        app.processEvents()

    def tearDown(self):
        self.stop()
        self.settings.clear()
        self.settings.sync()

    def size_dialog(self,w,h,remember,resize=False,anchor=4):
        def choose():
            d=app.activeModalWidget()
            d.inputs[0].setValue(w)
            d.inputs[1].setValue(h)
            d.remember.setChecked(remember)
            if resize:
                d.anchors.button(anchor).click()
            d.apply.click()
        QTimer.singleShot(20,choose)
        (self.w.resize_btn if resize else self.w.new_btn).click()
        # The offscreen plugin has no window manager to reactivate the editor.
        self.w.activateWindow()
        app.processEvents()

    def test_defaults_across_windows(self):
        self.assertFalse(m.DARK)
        self.assertEqual(self.c.image,m.blank())
        self.size_dialog(535,347,True)
        self.w.theme_btn.click()
        self.assertTrue(m.DARK)
        self.assertEqual(self.c.image,m.blank(535,347))
        self.assertFalse(self.c.dirty())
        self.stop()
        self.start()
        self.assertTrue(m.DARK)
        self.assertEqual(self.c.image,m.blank(535,347))
        self.size_dialog(104,211,False)
        self.assertEqual(self.c.image.size(),QSize(104,211))
        self.assertEqual(m.default_canvas(self.w.settings),(535,347))
        self.size_dialog(400,230,True,True)
        self.w.theme_btn.click()
        self.stop()
        self.start()
        self.assertFalse(m.DARK)
        self.assertEqual(self.c.image,m.blank(400,230))

    def test_resize_undo_and_fit(self):
        c=self.c
        QTest.mouseClick(c,Qt.LeftButton,pos=c.origin()+QPoint(2,2))
        before=c.snapshot()
        self.size_dialog(122,240,False,True,8)
        self.assertEqual(c.image,m.blank(122,240))
        c.undo()
        self.assertEqual(c.snapshot(),before)
        c.undo(True)
        self.assertEqual(c.image.size(),QSize(122,240))
        self.size_dialog(1440,720,False,True,0)
        self.assertLess(c.zoom,1)
        self.assertTrue(c.rect().contains(c.origin()))
        self.assertTrue(c.rect().contains(c.origin()+QPoint(c.paper_size().width()-1,c.paper_size().height()-1)))
        c.set_zoom(1)
        self.assertEqual(c.paper_size(),QSize(1440,720))

    def test_hue_and_tools(self):
        w,c=self.w,self.c
        QTest.mouseClick(w.hue,Qt.LeftButton,pos=QPoint(80,5))
        QTest.mouseClick(w.hue,Qt.RightButton,pos=QPoint(178,7))
        first,second=c.colors
        self.assertGreater(QColor(first).green(),220)
        self.assertGreater(QColor(second).blue(),220)
        w.scheme.setCurrentIndex(15)
        self.assertEqual(c.colors,[first,second])
        w.pixel_perfect.click()
        w.wiggle_spin.setValue(8)
        self.assertTrue(c.perfect)
        self.assertEqual(c.wobble,8)
        QTest.keyClick(c,Qt.Key_T)
        self.assertEqual(c.tool,'Pattern')
        w.buttons_pattern.button(5).click()
        w.cell_sliders[2].setValue(3)
        self.assertTrue(all(s.value()==3 for s in w.cell_sliders))
        QTest.mouseClick(c,Qt.LeftButton,pos=c.origin()+QPoint(100,120))
        self.assertEqual(m.recipes(c.tags)[0][0],'Waves')
        earlier=c.snapshot()
        w.theme_btn.click()
        self.assertEqual(c.snapshot(),earlier)

    def test_preview_cancel_and_reverse(self):
        c,w=self.c,self.w
        self.size_dialog(298,139,False)
        QTest.keyClick(c,Qt.Key_G)
        self.assertEqual(c.tool,'Gradient')
        w.gradient_buttons.button(1).click()
        self.assertEqual(c.gradient_mode,'Radial')
        w.level_spin.setValue(19)
        p,q=c.origin()+QPoint(45,50),c.origin()+QPoint(150,51)
        QTest.mousePress(c,Qt.LeftButton,pos=p)
        app.sendEvent(c,QMouseEvent(QEvent.MouseMove,QPointF(q),Qt.NoButton,Qt.LeftButton,Qt.NoModifier))
        self.assertNotEqual(c.image,m.blank(298,139))
        self.assertFalse(m.recipes(c.tags))
        QTest.keyClick(c,Qt.Key_Escape)
        QTest.mouseRelease(c,Qt.LeftButton,pos=q)
        self.assertEqual(c.image,m.blank(298,139))
        self.assertFalse(c.undo_items)
        QTest.mousePress(c,Qt.RightButton,pos=p)
        QTest.mouseRelease(c,Qt.RightButton,pos=q)
        spec=m.recipes(c.tags)[0]
        self.assertEqual(spec[:5],['Radial',0xffffff,0,1,19])
        self.assertEqual(len(c.undo_items),1)
        self.assertEqual(c.image.pixelColor(45,50),QColor('white'))
        self.assertEqual(c.image.pixelColor(297,138),QColor('black'))
        c.undo()
        self.assertEqual(c.image,m.blank(298,139))


if __name__=='__main__':
    unittest.main(verbosity=2)
