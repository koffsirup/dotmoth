import ast
import random
import tempfile
import unittest
from pathlib import Path
from collections import deque, Counter
from unittest.mock import patch
from PyQt5.QtCore import Qt, QPoint, QTimer, QEvent, QPointF
from PyQt5.QtGui import QMouseEvent, QImage, QColor, QWheelEvent
from PyQt5.QtWidgets import QApplication, QMessageBox, QFileDialog, QLineEdit
from PyQt5.QtTest import QTest as T
from PIL import Image
import dotmoth as m

# Keep the tests independent of real user preferences.
prefs = tempfile.TemporaryDirectory()
m.QSettings.setPath(m.QSettings.NativeFormat, m.QSettings.UserScope, prefs.name)
app = QApplication.instance() or m.application()

left, right = Qt.LeftButton, Qt.RightButton
class Basics(unittest.TestCase):
    def test_source(self):
        ast.parse(Path(m.__file__).read_text(),feature_version=(3,8))
    def test_pattern(self):
        for density,expected in [(1,40000),(2,80000),(3,120000)]:
            for c,d in [('#ffffff','#322baa'), ('#322baa','#ffffff'), ('#a7c704','#833ab3')]:
                a=m.blank()
                m.flood(a,399,399,c,d,density)
                buf=a.constBits();buf.setsize(a.byteCount())
                counts=Counter(memoryview(buf).cast('I'))
                self.assertEqual(counts,{QColor(c).rgb(): expected,QColor(d).rgb():160000-expected})
                if density==2:
                    self.assertEqual(a.pixelColor(0,0).name(),c)
                    self.assertEqual(a.pixelColor(0,1).name(),d)
                    self.assertEqual(a.pixelColor(1,0).name(),d)
                    self.assertEqual(a.pixelColor(1,1).name(),c)
    def test_fill_matches_independent_bfs(self):
        random.seed(123)
        for _ in range(80):
            w,h=random.randint(1,48),random.randint(1,48)
            im=QImage(w,h,QImage.Format_RGB32)
            prob=random.random()
            old=[random.random()<prob for _ in range(w*h)]
            for n,white in enumerate(old):
                im.setPixelColor(n%w,n//w,QColor('white' if white else 'black'))
            x,y=random.randrange(w),random.randrange(h)
            q=deque([(x,y)])
            target=old[y*w+x]
            expected=im.copy()
            visited=set()
            while q:
                a,b=q.popleft()
                if ((a,b) in visited or a<0 or a>=w or b<0 or b>=h or
                    old[b*w+a]!=target):
                    continue
                expected.setPixelColor(a,b,QColor('black' if (a+b)%2 else '#111eee'))
                visited.add((a,b))
                q.extend([(a+1,b),(a-1,b),(a,b+1),(a,b-1)])
            m.flood(im,x,y,'#111eee','#000000',2)
            self.assertEqual(expected,im)
    def test_ink(self):
        for end in [(0,0),(0,150),(285,0),(100,300),(220,264),(399,250),(399,399),(275,60),(200,200)]:
            a=m.blank()
            m.pen_line(a,(200,200),end,'#0328a7',1)
            buf=a.constBits();buf.setsize(a.byteCount())
            counts=Counter(memoryview(buf).cast('I'))
            self.assertEqual(len(counts),2)
            self.assertEqual(counts[QColor('#0328a7').rgb()],max(abs(end[0]-200),abs(end[1]-200))+1)
        for width in (2,3,8,11,23,32):
            a=m.blank()
            m.pen_line(a,(150,150),(150,150),'#000000',width)
            buf=a.constBits();buf.setsize(a.byteCount())
            counts=Counter(memoryview(buf).cast('I'))
            self.assertEqual(counts[QColor('black').rgb()],width*width)
    def test_png(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'rgb.png'
            a=m.blank()
            m.flood(a,110,99,'#223366','#04fa19',2)
            m.write_png(a,path)
            with Image.open(path) as im:
                self.assertEqual((im.size,im.mode,im.format),((400,400),'RGB','PNG'))
                self.assertEqual(set(im.getcolors()),{(80000,(34,51,102)),(80000,(4,250,25))})
            self.assertEqual(m.read_png(path),(a,False))
            trans=Image.new('RGBA',(400,400),(255,0,0,0))
            trans.putpixel((399,399),(128,63,73,255))
            trans.save(path)
            loaded,alpha=m.read_png(path)
            self.assertTrue(alpha)
            self.assertEqual(loaded.pixelColor(0,0).name(),'#ffffff')
            self.assertEqual(loaded.pixelColor(399,399).name(),'#803f49')
            Image.new('RGB',(50,80)).save(path)
            self.assertEqual(m.read_png(path)[0].size(),m.QSize(50,80))
            path.write_bytes(b'not a PNG image')
            with self.assertRaises(ValueError): m.read_png(path)
            with self.assertRaises(OSError): m.write_png(loaded,Path(tmp)/'missing'/'n.png')
    def test_palettes(self):
        self.assertEqual(len(m.SCHEMES),18)
        for name,colors in m.SCHEMES:
            self.assertEqual(len(set(colors)),24)
            self.assertEqual((colors[0],colors[18]),('#000000','#ffffff'))
            self.assertTrue(all(QColor(col).isValid() for col in colors))
            scene=m.landscape(colors)
            self.assertTrue(all(scene.pixelColor(x,y).name() in colors for y in range(40) for x in range(136)))

class Interactions(unittest.TestCase):
    def setUp(self):
        self.w=w=m.Dotmoth()
        w.resize(876,678)
        w.show()
        self.c=w.canvas
        T.qWait(20)
    def tearDown(self):
        self.c.mark_saved()
        self.w.close()
        self.w.deleteLater()
        app.processEvents()
    def key(self,k,modifier=Qt.NoModifier):
        T.keyClick(app.focusWidget() or self.w,k,modifier)
        app.processEvents()
    def click(self,widget,pos=None,which=left,mod=Qt.NoModifier):
        T.mouseClick(widget,which,mod,pos if pos is not None else widget.rect().center())
        app.processEvents()
    def swatch(self,n,which=left):
        self.click(self.w.swatches,self.w.swatches.cell(n).center(),which)
    def pos(self,x,y):
        return self.c.origin()+QPoint(x*self.c.zoom,y*self.c.zoom)
    def draw(self,x,y,which=left,mod=Qt.NoModifier):
        self.click(self.c,self.pos(x,y),which,mod)
    def drag(self,a,b,which=left):
        T.mousePress(self.c,which,pos=self.pos(*a))
        app.sendEvent(self.c,QMouseEvent(QEvent.MouseMove,QPointF(self.pos(*b)),Qt.NoButton,which,Qt.NoModifier))
        T.mouseRelease(self.c,which,pos=self.pos(*b))
        app.processEvents()
    def assertPixel(self,x,y,c):
        self.assertEqual(self.c.image.pixelColor(x,y).name(),c)
    def test_start(self):
        self.assertEqual(self.c.image,m.blank())
        self.assertEqual(self.c.tool,"Pen")
        self.assertEqual(self.c.size_px,1)
        self.assertLessEqual(self.w.minimumSizeHint().height(),570)
        self.assertFalse(self.w.back.isEnabled())
        self.assertTrue(self.c.rect().contains(self.pos(0,0)))
        self.assertTrue(self.c.rect().contains(self.pos(399,399)))
        self.assertEqual(self.c.colors,['#000000','#ffffff'])
    def test_fill_barrier_and_history(self):
        self.drag((95,0),(95,399))
        self.swatch(10)
        self.swatch(23,right)
        p,s=self.c.colors
        self.click(self.w.buttons['Fill'])
        self.draw(50,70)
        self.assertPixel(0,0,p)
        self.assertPixel(94,399,p)
        self.assertPixel(95,399,'#000000')
        self.assertPixel(96,399,'#ffffff')
        self.key(Qt.Key_D)
        self.draw(399,399)
        self.assertPixel(96,399,s)
        self.assertPixel(96,398,p)
        self.assertPixel(399,399,p)
        self.assertEqual(len(self.c.undo_items),3)
        self.key(Qt.Key_Z,Qt.ControlModifier)
        self.assertPixel(399,399,'#ffffff')
        self.key(Qt.Key_Z,Qt.ControlModifier|Qt.ShiftModifier)
        self.assertPixel(399,399,p)
        self.click(self.w.back)
        self.click(self.w.mix_buttons.button(1))
        self.draw(399,399,right)
        self.assertPixel(96,398,s)
        self.assertPixel(399,399,p)
        self.assertFalse(self.w.forward.isEnabled())
        self.key(Qt.Key_P)
        self.draw(75,75,right)
        self.assertPixel(75,75,s)
        self.key(Qt.Key_I)
        self.draw(75,75)
        self.assertEqual(self.c.colors,[s,s])
        self.assertEqual(self.c.tool,'Pen')
        self.draw(95,30,right,Qt.ControlModifier)
        self.assertEqual(self.c.colors,[s,'#000000'])
        self.key(Qt.Key_X)
        self.assertEqual(self.c.colors,['#000000',s])
    def test_scheme_and_preview(self):
        w,c=self.w,self.c
        self.swatch(2)
        self.swatch(22,right)
        self.draw(11,12)
        self.click(w.next_scheme)
        self.assertEqual(w.scheme_index,1)
        self.assertEqual(c.colors,[m.SCHEMES[1][1][i] for i in (2,22)])
        self.assertPixel(11,12,m.SCHEMES[0][1][2])
        self.click(w.preview,QPoint(96,30),right)
        self.assertEqual(c.colors[1],w.preview.scene.pixelColor(48,15).name())
        self.click(w.prev_scheme)
        self.click(w.prev_scheme)
        self.assertEqual(w.scheme_index,len(m.SCHEMES)-1)
        with patch.object(m.QColorDialog,'getColor',return_value=QColor('#135792')):
            self.click(w.inks[1])
        self.click(w.next_scheme)
        self.assertEqual(c.colors[1],'#135792')
        self.click(w.swatches,w.swatches.cell(7).center(),left,Qt.ShiftModifier)
        self.assertEqual(c.colors[1],w.swatches.colors[7])
    def test_pen_undo_and_drag(self):
        self.w.spin.setValue(5)
        self.assertEqual(self.c.size_px,5)
        self.key(Qt.Key_BracketRight)
        self.assertEqual(self.c.size_px,6)
        self.key(Qt.Key_BracketLeft)
        self.drag((0,0),(399,399))
        self.assertPixel(18,19,'#000000')
        self.assertPixel(18,23,'#ffffff')
        self.assertEqual(len(self.c.undo_items),1)
        self.click(self.w.back)
        self.assertEqual(self.c.image,m.blank())
        self.click(self.w.forward)
        self.assertPixel(199,199,'#000000')
        self.drag((11,330),(-80,330))
        self.assertPixel(0,330,'#000000')
        self.assertPixel(0,329,'#000000')
        self.assertPixel(399,329,'#ffffff')
        T.mousePress(self.c,left,pos=self.pos(22,44))
        self.key(Qt.Key_Escape)
        T.mouseRelease(self.c,left,pos=self.pos(22,44))
        self.assertPixel(22,44,'#ffffff')
    def test_zoom_and_pan(self):
        w,c=self.w,self.c
        self.click(w.plus)
        self.assertEqual(c.zoom,2)
        self.swatch(12)
        self.draw(205,195)
        self.assertPixel(205,195,c.colors[0])
        original=QImage(c.image)
        previous=c.origin()
        T.keyPress(app.focusWidget(),Qt.Key_Space)
        self.assertTrue(c.space)
        self.drag((200,200),(220,220))
        T.keyRelease(app.focusWidget(),Qt.Key_Space)
        self.assertEqual(previous+QPoint(40,40), c.origin())
        self.assertEqual(original,c.image)
        anchor=self.pos(165,200)
        prev=c.image_pos(anchor)
        wheel=QWheelEvent(QPointF(anchor),QPointF(c.mapToGlobal(anchor)),QPoint(0,0),QPoint(0,120),Qt.NoButton,Qt.NoModifier,Qt.ScrollUpdate,False)
        app.sendEvent(c,wheel)
        self.assertEqual(c.zoom,3)
        self.assertEqual(prev,c.image_pos(anchor))
        self.key(Qt.Key_1)
        self.assertEqual(c.zoom,1)
        self.assertEqual(c.offset,QPoint())
        self.assertEqual(original,c.image)
    def test_save_open_gui(self):
        w,c=self.w,self.c
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)/'art ąę.png'
            self.swatch(10)
            self.swatch(23,right)
            self.key(Qt.Key_D)
            self.draw(10,10)
            self.click(w.plus)
            self.assertTrue(w.windowTitle().startswith('*'))
            w.last_dir=tmp
            def choose_path():
                dialog=app.activeModalWidget()
                dialog.findChild(QLineEdit,'fileNameEdit').setText(target.stem)
                T.keyClick(dialog.findChild(QLineEdit,'fileNameEdit'), Qt.Key_Return)
            QTimer.singleShot(60,choose_path)
            self.click(w.save_btn)
            self.assertTrue(target.is_file())
            self.assertFalse(w.windowTitle().startswith('*'))
            self.assertEqual(m.read_png(target)[0],c.image)
            self.key(Qt.Key_P)
            self.draw(191,194)
            self.key(Qt.Key_S, Qt.ControlModifier)
            expected=QImage(c.image)
            self.assertEqual(m.read_png(target)[0],expected)
            QTimer.singleShot(40,lambda: app.activeModalWidget().accept())
            self.click(w.new_btn)
            self.assertEqual(c.image,m.blank())
            def choose_open():
                dialog=app.activeModalWidget()
                dialog.findChild(QLineEdit,'fileNameEdit').setText(str(target))
                T.keyClick(dialog.findChild(QLineEdit,'fileNameEdit'), Qt.Key_Return)
            QTimer.singleShot(60,choose_open)
            self.click(w.open_btn)
            self.assertEqual(c.image,expected)
            self.draw(0,3)
            QTimer.singleShot(25,lambda: app.activeModalWidget().accept())
            QTimer.singleShot(90,lambda: app.activeModalWidget().button(QMessageBox.Cancel).click())
            w.new()
            self.assertNotEqual(c.image,m.blank())
            QTimer.singleShot(25,lambda: app.activeModalWidget().accept())
            QTimer.singleShot(90,lambda: app.activeModalWidget().button(QMessageBox.Discard).click())
            w.new()
            self.assertEqual(c.image,m.blank())

if __name__=='__main__':
    unittest.main(verbosity=2)
