import io
import unittest
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageSequence
from PyQt5.QtCore import Qt, QTimer, QPoint
from PyQt5.QtTest import QTest as T
from PyQt5.QtWidgets import QApplication, QLineEdit
import dotmoth as m

# Keep the tests independent of real user preferences.
prefs = tempfile.TemporaryDirectory()
m.QSettings.setPath(m.QSettings.NativeFormat, m.QSettings.UserScope, prefs.name)
app = QApplication.instance() or m.application()

def filled_shape(density,reverse=False):
    im,tags=m.blank(),m.plain_tags()
    pts = [(35,200),(200,35),(365,200),(200,365)]
    for a,b in zip(pts,pts[1:]+pts[:1]):
        m.pen_line(im,a,b,'#08080a',1)
    fg,bg = ('#970055','#ffffff')
    if reverse:fg,bg=bg,fg
    m.flood(im,200,200,fg,bg,density,tags)
    m.flood(im,1,1,'#223344',None,2,tags)
    return im,tags

class Engine(unittest.TestCase):
    def test_precision_reversal_and_borders(self):
        for density in [1,2,3]:
            for reverse in [False,True]:
                im,t=filled_shape(density,reverse)
                w=m.Wiggle(im,t)
                w.configure(6,0,103)
                original=m.words(im)&0xffffff
                by_color=np.array(w.table,dtype=np.uint32)&0xffffff
                base=original[198:200,198:200]
                valid=np.tile(base,(200,200))
                self.assertEqual(set(w.table),set(m.words(im).ravel()))
                seen=[]
                for n in range(40):
                    a=by_color[w.frame(n)]
                    inside=(a==0xffffff)|(a==0x970055)
                    outside=a==0x223344
                    boundary=a==0x08080a
                    self.assertFalse((inside & (a!=valid)).any())
                    self.assertTrue((a[140:260,140:260]==original[140:260,140:260]).all())
                    for p,q in ((inside,outside),(outside,inside)):
                        self.assertFalse((p[:-1]&q[1:]).any())
                        self.assertFalse((p[:,:-1]&q[:,1:]).any())
                    self.assertTrue(outside[:,0].all() and outside[-1].all())
                    self.assertTrue(boundary.any())
                    seen.append(a.tobytes())
                self.assertEqual(len(set(seen)),40)
                self.assertTrue(np.array_equal(w.frame(0),w.frame(40)))
                self.assertTrue(np.array_equal(w.source_map(40),w.source_map(0)))
                self.assertFalse(np.array_equal(w.frame(0),w.frame(39)))
    def test_round_trip_normal_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'drawing.png'
            for n in range(1,4):
                im,tags=filled_shape(n)
                m.write_png(im,path,tags)
                read,alpha,read_tags=m.read_png(path,True)
                self.assertEqual((read,alpha,read_tags),(im,False,tags))
                with Image.open(path) as raw:
                    self.assertEqual((raw.mode,raw.size),('RGB',(400,400)))
                    self.assertTrue(m.TAG_KEY in raw.info)
                    rgba=m.words(im)
                    rgb=np.stack([(rgba>>p)&255 for p in (16,8,0)],axis=2).astype('uint8')
                    self.assertTrue(np.array_equal(np.asarray(raw),rgb))
    def test_legacy_and_bad_metadata(self):
        for density in (1,2,3):
            im,t=filled_shape(density)
            old=m.guess_tags(im)
            np.testing.assert_array_equal(m.words(t)[149:250,149:250],m.words(old)[149:250,149:250])
            self.assertEqual(m.restore_tags(im,'not-valid-base64'),old)
            self.assertEqual(m.restore_tags(m.blank(),m.pack_tags(im,t)),m.plain_tags())
            flat=m.blank()
            tags=m.plain_tags()
            m.flood(flat,0,0,'#845944','#ff4023',density,tags)
            self.assertEqual(m.guess_tags(flat),tags)
    def test_uniform_gif_is_four_seconds(self):
        b=m.blank()
        t=m.plain_tags()
        m.flood(b,20,45,'#112233','#ee99bb',2,t)
        w=m.Wiggle(b,t)
        with Image.open(io.BytesIO(w.encode())) as g:
            self.assertEqual(g.info['loop'],0)
            self.assertEqual(g.n_frames,1)
            self.assertEqual(g.info['duration'],4000)
            self.assertEqual(g.size,(400,400))
            self.assertTrue(np.array_equal(np.asarray(g.convert('RGB')),w.palette[w.frame(0)]))
    def test_palette_and_export(self):
        for mode in [0,1]:
            im,tags=filled_shape(3)
            w=m.Wiggle(im,tags)
            w.configure(3,mode,114)
            data=w.encode()
            self.assertEqual(data,w.encode())
            with Image.open(io.BytesIO(data)) as gif:
                self.assertEqual(gif.n_frames,40)
                self.assertEqual(gif.info['loop'],0)
                for ix,frame in enumerate(ImageSequence.Iterator(gif)):
                    self.assertEqual(frame.info['duration'],100)
                    self.assertEqual(frame.size,(400,400))
                    np.testing.assert_array_equal(w.palette[w.frame(ix)],np.asarray(frame.convert('RGB')))
                    q=w.preview(ix)
                    for x,y in ((50,20),(199,285),(345,198),(0,1)):
                        self.assertEqual(q.pixel(x,y),w.table[w.frame(ix)[y,x]])
                self.assertTrue(np.array_equal(w.frame(0),w.frame(40)))
            with tempfile.TemporaryDirectory() as tmp:
                with self.assertRaises(OSError):w.save(Path(tmp)/'nonexistent'/'test.gif')
    def test_many_colors(self):
        # A flat input PNG with 1024 colors still gets a stable shared palette.
        im=m.blank()
        for i in range(1024):
            m.pen_line(im,(i%32*10,i//32*10),(i%32*10+9,i//32*10),'#%06x'%(i*15431),8)
        w=m.Wiggle(im,m.plain_tags())
        self.assertTrue(w.reduced)
        self.assertLessEqual(len(w.table),256)
        with Image.open(io.BytesIO(w.encode())) as gif:
            for i,p in enumerate(ImageSequence.Iterator(gif)):
                np.testing.assert_array_equal(w.palette[w.frame(i)],np.asarray(p.convert('RGB')))
    def test_single_pixel_ink(self):
        im=m.blank()
        m.pen_line(im,(250,210),(250,210),'#000000',1)
        w=m.Wiggle(im,m.plain_tags())
        w.configure(6,0,57)
        for n in range(40):
            a=w.frame(n)
            self.assertTrue((a[204:217,244:257]==0).any())

class UserInterface(unittest.TestCase):
    def setUp(self):
        self.ed=m.Dotmoth()
        self.ed.show()
        self.cv=self.ed.canvas
        T.qWait(30)
    def tearDown(self):
        for d in self.ed.findChildren(m.WiggleDialog):
            d.reject()
        self.cv.mark_saved()
        self.ed.close()
        self.ed.deleteLater()
        app.processEvents()
    def test_map_edits_history_and_cancel(self):
        w,c=self.ed,self.cv
        pt=c.origin()+QPoint(90,91)
        w.buttons['Dither'].click()
        w.choose(22,1)
        T.mouseClick(c,Qt.RightButton,pos=pt)
        self.assertNotEqual(c.tags,m.plain_tags())
        im,t=c.snapshot()
        w.buttons['Pen'].click()
        T.mousePress(c,Qt.LeftButton,pos=pt)
        w.escape()
        T.mouseRelease(c,Qt.LeftButton,pos=pt)
        self.assertEqual(c.snapshot(),(im,t))
        # A pen stroke using the current dot's own color clears its fill data.
        w.sample(im.pixelColor(90,91).name(),0)
        T.mouseClick(c,Qt.LeftButton,pos=pt)
        self.assertEqual(c.tags.pixel(90,91),0)
        self.assertEqual(c.image,im)
        self.assertNotEqual(c.tags,t)
        c.undo()
        self.assertEqual(c.snapshot(),(im,t))
        c.undo()
        self.assertEqual(c.tags,m.plain_tags())
        self.assertFalse(c.dirty())
        c.undo(True)
        self.assertEqual(c.snapshot(),(im,t))
        w.buttons['Fill'].click()
        w.choose(13,0)
        T.mouseClick(c,Qt.LeftButton,pos=pt)
        self.assertEqual(c.tags.pixel(90,91),0)
        self.assertNotEqual(c.tags.pixel(89,91),0)
    def test_gif_only_untouched_project(self):
        w,c=self.ed,self.cv
        c.replace(*filled_shape(1))
        T.mouseClick(c,Qt.LeftButton,pos=c.origin()+QPoint(17,17))
        self.assertTrue(c.dirty())
        snapshot=c.snapshot()
        undo_count=len(c.undo_items)
        with tempfile.TemporaryDirectory() as tmp:
            w.last_dir=tmp
            d=m.WiggleDialog(w)
            d.show()
            T.qWait(245)
            self.assertTrue(d.playing)
            self.assertGreaterEqual(d.position,1)
            T.mouseClick(d.play,Qt.LeftButton)
            self.assertFalse(d.playing)
            d.timeline.setValue(27)
            self.assertEqual(d.position,27)
            d.modes.button(1).click()
            d.power.setValue(5)
            d.vary.click()
            self.assertEqual(d.loop.settings,(5,1,104,'Off',20))
            QTimer.singleShot(60,lambda:app.activeModalWidget().reject())
            d.save_gif()
            self.assertFalse(d.playing)
            self.assertTrue(d.isVisible())
            d.toggle()
            def name_file():
                q=app.activeModalWidget().findChild(QLineEdit,'fileNameEdit')
                q.setText('wiggly')
                T.keyClick(q,Qt.Key_Return)
            QTimer.singleShot(70,name_file)
            d.export.click()
            self.assertFalse(d.isVisible())
            path=Path(tmp)/'wiggly.gif'
            self.assertTrue(path.exists())
            with Image.open(path) as g:
                self.assertEqual(g.n_frames,80)
                self.assertEqual(g.info['loop'],0)
                self.assertEqual(sum(f.info['duration'] for f in ImageSequence.Iterator(g)),4000)
            self.assertEqual(snapshot,c.snapshot())
            self.assertEqual(len(c.undo_items),undo_count)
            self.assertTrue(c.dirty())
            self.assertIsNone(w.path)
    def test_preview_shortcuts(self):
        w,c=self.ed,self.cv
        c.replace(*filled_shape(1))
        observed=[]
        def inspect():
            d=app.activeModalWidget()
            if isinstance(d,m.WiggleDialog):
                d.seek(0)
                T.keyClick(d,Qt.Key_Left)
                observed.append(d.position)
                T.keyClick(d,Qt.Key_Right)
                observed.append(d.position)
                T.keyClick(d,Qt.Key_Space)
                observed.append(d.playing)
                d.reject()
        QTimer.singleShot(180,inspect)
        T.keyClick(c,Qt.Key_G,Qt.ControlModifier)
        self.assertEqual(observed,[79,0,True])
        self.assertFalse(c.dirty())

if __name__=='__main__':unittest.main(verbosity=2)
