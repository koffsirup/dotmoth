# dotmoth

A small, offline pixel art editor for Linux. Draw with a square pen, shade with two inks and turn a still picture into a four-second looping GIF. Wiggle the outlines, slide patterns inside them, or do both at once.

**[Download dotmoth 1.3 for Linux (.deb)](dotmoth_1.3-1_all.deb?raw=true)** · [Try the example PNG](moon-cat.png?raw=true) · [View the Python source](dotmoth.py)

![A black cat peeks over a teacup. The stars, ghost print and houndstooth tablecloth scroll left, while the moon keeps its dithered shading.](moon-cat-wiggle.gif)

## Get started

On Pop!_OS, Ubuntu or Debian, close any running copy of dotmoth, download the package and open it with your software installer. Choose **Install** or **Update**, then launch **dotmoth** from the applications menu. Version 1.3 upgrades the existing package.

## New in 1.3

- **16 pattern fills.** Scales, honeycomb, houndstooth, spirals, stars, hearts, flowers and ghosts join slant, weave, dots, crosses, bricks, waves, zigzag and speckle.
- **Pattern pan.** Choose one direction for all areas painted with the Pattern tool. Each texture travels a whole number of repeats so it wraps smoothly. Pan starts off. Dither and gradient dots stay anchored.
- **Still outlines.** Move **Wiggle strength** to zero to animate only the textures. This also works on a pattern covering the entire canvas.
- **Smoother loops.** The default 20 fps gives you 80 frames over four seconds. The 10 fps option gives you 40 frames and usually a smaller file. At either rate, the exporter preserves the pixel grid and can store only the parts of the picture that changed.

## Try the moving patterns

1. Save [the cat drawing](moon-cat.png?raw=true) and open it in dotmoth.
2. Click **Wiggle GIF** and choose **Flow**. Set **Wiggle strength** to 2 px.
3. Under **Pattern pan**, click the left arrow. Watch the stars, cup and tablecloth. Drag the strength slider to zero to see the prints move on their own.
4. Pick **20 fps** and click **Save GIF**. Save your drawings as PNGs as well to keep the pattern information.

![Wiggle GIF with Flow, strength 2 px, leftward pattern pan and 20 fps selected.](dotmoth-wiggle.png)

For a new drawing, make a closed shape and fill it with **Pattern** first. The pan arrows become available when the picture contains a pattern. They also work with patterns saved in dotmoth 1.2 PNGs. A flat image from another editor can look patterned without containing any of the information dotmoth needs to move the print.

## Drawing tools

- **Custom canvas sizes.** Start with **New** or click the dimensions at bottom left to resize a drawing. Pick an anchor to control which part stays in place. Extra space is white. Undo restores cropped pixels. Check **Remember this size as the default** to use it next time. The initial default is 400 × 400.
- **Linear and radial gradients.** Drag inside a solid area to preview the fade. The first point gets the primary ink. The last gets the secondary ink. In radial mode the drag starts at the center. Drag farther for a longer fade, raise **Levels** for smoother shading or increase **Dot size** for a chunkier texture. Right-drag to reverse the colors. Press **Esc** to cancel.
- **Pattern size.** Hover over a tile to see its name. Use **Cell size** to enlarge its features. This setting is shared with Dither and Gradient.
- **Pen controls.** Increase **Wiggle** for a wavy line as you draw. Set it to zero for a steady pen. **Pixel perfect** removes extra corner pixels on diagonal strokes.
- **More colors.** There are now 18 palettes. Drag on the rainbow strip to set a hue. Click either hex value to choose any color using HSV, RGB or a hex code.
- **Dark mode.** Click the moon or sun in the toolbar. The editor remembers your choice and keeps the canvas and exported colors unchanged.

![The dark editor showing the 16 pattern swatches and a kitten in a teacup on a 480 × 360 canvas.](dotmoth-editor.png)

## Try a two-color fill

1. Choose a scheme. The little landscape previews the palette. You can pick colors from it just like the swatches.
2. Left-click for primary ink and right-click or Shift-click for secondary. Press **X** to swap them.
3. Draw a closed shape with **Pen**. The square tip goes from 1 to 32 pixels. Paint with white to erase.
4. Click inside with **Fill**, **Dither** or **Pattern**, or drag with **Gradient**. Dither gives the primary ink a 25%, 50% or 75% share. The tools work on connected pixels of one color. Undo before trying another fill on the same area.
5. **Save PNG** preserves the fill information for later animation. Save a separate GIF when you want a loop.

## Shortcuts

| Action | Control |
| --- | --- |
| Pen, fill, dither, eyedropper | P, F, D, I |
| Gradient or pattern | G or T |
| Change pen size | `[` and `]` |
| Sample the canvas | Ctrl + click |
| Swap inks | X |
| Cancel a stroke or gradient | Esc |
| Undo or redo | Ctrl + Z or Ctrl + Shift + Z |
| Zoom | Mouse wheel or + and − |
| Fit to window or actual pixels | 0 or 1 |
| Pan | Space + drag or middle-drag |
| New drawing | Ctrl + N |
| Resize canvas | Ctrl + Alt + C |
| Open or save a PNG | Ctrl + O or Ctrl + S |
| Save as PNG | Ctrl + Shift + S |
| Preview a looping GIF | Ctrl + G |
| Pause or inspect the preview | Space or the left and right arrows |
| Help | F1 |

## About the files

- The PNG and GIF use the drawing’s actual dimensions. Very large drawings need more memory, especially for animation. GIF dimensions are limited to 65,535 pixels per side. Zooming out only reduces the on-screen preview.
- Imported PNG transparency appears on white. The first save asks for a new file name.
- The PNG includes dotmoth’s fill data. Version 1.1 dither data still works. If another program removes that information, dotmoth can recognize some simple repeating dither patterns. Keep the original PNG for reliable animation.
- Preview and export share one palette of up to 256 colors. For drawings with more colors, dotmoth reserves room for the inks used in patterned fills before reducing the other colors.

<details>
<summary>Installation from a terminal, source code and tests</summary>

### Install the package

Run these commands in the folder containing the installer.

```sh
sudo apt install ./dotmoth_1.3-1_all.deb
dotmoth
```

### Run from source

The application is a single Python file. On Debian-based systems, install the dependencies and run it from the project folder.

```sh
sudo apt install python3-pyqt5 python3-numpy python3-pil fonts-dejavu-core
/usr/bin/python3 dotmoth.py
```

### Run the tests

```sh
QT_QPA_PLATFORM=offscreen /usr/bin/python3 -m unittest discover -v
```

### Build the installer

With the Python dependencies installed, the build script uses `dpkg-deb` and `desktop-file-validate`. It writes a fresh package to the `build` directory.

```sh
sudo apt install dpkg desktop-file-utils
bash build-deb.sh
```

</details>
