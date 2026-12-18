#!/bin/bash
# Build the Linux package from the neighboring source file without installing it.
set -euo pipefail
cd -- "$(dirname -- "$0")"
mkdir -p build
stage="$(mktemp -d "$PWD/build/dotmoth-XXXXXXXX")"
trap 'rm -rf -- "$stage"' EXIT
base="$stage/package"
export QT_QPA_PLATFORM=offscreen
export XDG_RUNTIME_DIR="$stage"
export PYTHONDONTWRITEBYTECODE=1
install -d -m755 "$base/DEBIAN" "$base/usr/bin" "$base/usr/share/dotmoth" \
                       "$base/usr/share/applications" "$base/usr/share/doc/dotmoth" \
                       "$base/usr/share/icons/hicolor/128x128/apps" "$base/usr/share/icons/hicolor/48x48/apps"
install -m755 dotmoth.py "$base/usr/share/dotmoth/dotmoth.py"
ln -sfn ../share/dotmoth/dotmoth.py "$base/usr/bin/dotmoth"
cat > "$base/usr/share/applications/dotmoth.desktop" <<'DESKTOP'
[Desktop Entry]
Type=Application
Version=1.0
Name=dotmoth
GenericName=Pixel Art Editor
Comment=Draw pixel art with dithered gradients and make looping GIFs
Exec=/usr/bin/dotmoth %f
TryExec=/usr/bin/dotmoth
Icon=dotmoth
Terminal=false
Categories=Graphics;2DGraphics;RasterGraphics;Qt;
Keywords=Paint;Drawing;Dither;Palette;Pixel;PNG;GIF;Animation;
StartupWMClass=dotmoth
DESKTOP
desktop-file-validate "$base/usr/share/applications/dotmoth.desktop"
/usr/bin/python3 - "$base" <<'PY'
import sys
from dotmoth import application, QImage, Qt, QPainter, QColor, QRectF, pixels, MOTH, MOTH_INK
a=application()
for size,scale in [(128,5),(48,2)]:
    img=QImage(size,size,QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    logo=pixels(MOTH,MOTH_INK,scale)
    p=QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor('#f3edff'))
    p.drawRoundedRect(QRectF(1,1,size-2,size-2),size//5,size//5)
    p.drawPixmap((size-logo.width())//2,(size-logo.height())//2,logo)
    p.end()
    icon_path = f'{sys.argv[1]}/usr/share/icons/hicolor/{size}x{size}/apps/dotmoth.png'
    if not img.save(icon_path, 'PNG'):
        raise SystemExit('Could not save the application icon.')
PY
cat > "$base/usr/share/doc/dotmoth/README" <<'DOC'
dotmoth 1.2

Launch dotmoth from your applications menu. You can also run dotmoth followed
by a PNG filename. Press F1 to see the controls. The app runs offline.

Canvas and appearance
---------------------
New creates a white drawing. Enter any supported width and height in pixels.
Click the dimensions at the bottom left to crop or extend an existing drawing.
The eight arrows and center position choose where the drawing stays anchored.
Extra space is white. Undo restores any cropped pixels. Check “Remember this
size as the default” to start future drawings at those dimensions. The initial
default is 400 by 400. The sun or moon switches the interface theme. Both
preferences are kept in your user configuration directory.

Drawing
-------
Choose a swatch, a color in the landscape, or a hue on the rainbow strip.
Left-click sets primary ink. Right-click or Shift-click sets secondary ink.
Click a hex value to edit HSV, RGB or HTML color values. X swaps the inks.
The pen paints hard squares from 1 to 32 pixels wide. White erases a mark.
Wiggle adds waves to a stroke. Pixel perfect skips redundant corner pixels.

Fill paints a solid connected region. Dither sets the primary ink percentage.
Pattern provides eight two-color textures. For Gradient, drag from the first
ink to the second. Drag from the center outward in Radial mode. A longer drag
spreads the fade out. Increase Levels for a smoother transition or Dot size
for coarser texture. Right-drag to reverse the inks. Esc cancels a drag.
To try a different fill, undo the first one with Ctrl+Z.

Use the mouse wheel to zoom, Space and drag to pan, 0 to fit and 1 to see
actual pixels. Save PNG asks for a destination. Ctrl+S updates a saved file.
Imported transparency is placed on white and the first save asks for a new
name. Undo history lasts only for the current drawing.

Wiggle vision
-------------
Click Wiggle GIF or press Ctrl+G. A preview plays at 10 frames per second.
Sketch looks like repeated hand drawing. Flow moves more smoothly. Strength
sets the maximum movement per axis, from one to six pixels. New variation
chooses another movement. Space toggles playback. Drag the time slider or
use the arrow keys to inspect individual frames. Choose Save GIF to export
an endlessly repeating four-second animation. The GIF export only uses the
drawing. It leaves the original PNG and undo history alone.

Both the outlines and their fills follow the same movement. Dithered shapes
move while the dots stay fixed on the canvas. A uniform fill has no edges
to move. The PNG stores fill data, including gradients and patterns.
Version 1.1 dither information is still supported. For third-party PNGs
dotmoth can recognize some repeated two-by-two dither patterns.

Save the PNG as well to continue editing later. A GIF can have up to 256
colors in this editor. If necessary, the preview and GIF share one reduced
palette so colors stay consistent throughout the loop.

The complete program is in /usr/share/dotmoth/dotmoth.py.
It uses the system Python 3, PyQt5, NumPy and Pillow. No online services are used.
DOC
cat > "$base/DEBIAN/control" <<EOF
Package: dotmoth
Version: 1.2-1
Architecture: all
Section: graphics
Priority: optional
Maintainer: dotmoth <dotmoth@localhost>
Depends: python3 (>= 3.8), python3-pyqt5 (>= 5.12), python3-numpy (>= 1.17), python3-pil (>= 7.0), fonts-dejavu-core
Installed-Size: $(du -sk "$base/usr" | cut -f1)
Description: Pixel art editor with dithered gradients and looping GIFs
 Draw with a hard square pen, pixel-perfect strokes and adjustable wiggle.
 Choose from eighteen color schemes or mix custom colors. Paint with solid
 fills, patterns and two-color gradients. Save PNGs and four-second GIFs.
 Includes custom canvas sizes, zoom, undo and a light or dark interface.
EOF
(cd "$base" && find usr -type f -print0 | LC_ALL=C sort -z | xargs -0 md5sum > DEBIAN/md5sums)
package="build/dotmoth_1.2-1_all.deb"
dpkg-deb --root-owner-group -Zxz --build "$base" "$package"
dpkg-deb --info "$package"
