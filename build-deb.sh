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
Comment=Draw with a square pen, dither fills and looping GIFs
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
dotmoth 1.1

Start from your applications menu or run dotmoth in a terminal.
Use dotmoth followed by a PNG filename to open an existing 400 by 400 drawing.
Press F1 for controls and keyboard shortcuts.

The pen is an opaque square, 1 to 32 pixels wide. White can erase any mark.
Left-click sets or uses primary paint. Right-click or Shift-click sets or uses
secondary paint. X swaps the two colors. Clicking the hexadecimal color values
opens a custom color picker.

Switching schemes updates the swatches and the little scene. Sample any part of
the scene just like a swatch. The scheme selector leaves existing artwork alone.
The Dither tool fills a connected area with a repeating two-by-two pattern.
The percentage is how many pixels will have the primary color. Right-click
reverses the two colors. To try another pattern use Ctrl+Z and fill again.

The canvas and saved RGB PNGs are always 400 by 400 pixels. If you open a PNG
with an alpha channel, dotmoth places it over white and asks for a filename on
the first save. Save PNG always lets you choose the destination. Ctrl+S updates
a drawing you have already saved. Undo history only lasts for the open drawing.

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
to move. A PNG saved in version 1.1 includes the fill information in a text
chunk. For older or third-party PNGs, dotmoth recognizes repeating dither
patterns where it can. Small, isolated patches may be ambiguous.

Save the PNG as well to continue editing later. A GIF can have up to 256
colors in this editor. If necessary, the preview and GIF share one reduced
palette so colors stay consistent throughout the loop.

The complete program is in /usr/share/dotmoth/dotmoth.py.
It uses the system Python 3, PyQt5, NumPy and Pillow. No online services are used.
DOC
cat > "$base/DEBIAN/control" <<EOF
Package: dotmoth
Version: 1.1-1
Architecture: all
Section: graphics
Priority: optional
Maintainer: dotmoth <dotmoth@localhost>
Depends: python3 (>= 3.8), python3-pyqt5 (>= 5.12), python3-numpy (>= 1.17), python3-pil (>= 7.0), fonts-dejavu-core
Installed-Size: $(du -sk "$base/usr" | cut -f1)
Description: Small pixel art editor with color schemes and dither fills
 Draw on a fixed 400 by 400 white canvas with a hard square pen. Choose
 from twelve palettes, fill with solid or two-color patterns, and save
 as a PNG. Preview animated outlines with a stationary dither grid and
 save a four-second looping GIF. Includes pixel-accurate zoom and undo.
EOF
(cd "$base" && find usr -type f -print0 | LC_ALL=C sort -z | xargs -0 md5sum > DEBIAN/md5sums)
package="build/dotmoth_1.1-1_all.deb"
dpkg-deb --root-owner-group -Zxz --build "$base" "$package"
dpkg-deb --info "$package"
