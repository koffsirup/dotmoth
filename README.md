# dotmoth

A small, offline pixel art editor for Linux. Draw on a white 400 × 400 canvas, then turn the picture into a four-second loop. The outlines wiggle and the fills follow them, while the dither dots stay in place.

**[Download dotmoth 1.1 for Linux (.deb)](dotmoth_1.1-1_all.deb?raw=true)** · [Try the example drawing](moon-cat.png?raw=true) · [View the Python source](dotmoth.py)

![An animated ghost cat floating over a lake under a peach-colored moon. The edges wobble while the dither pattern stays still.](moon-cat-wiggle.gif)

## Get started

On Pop!_OS, Ubuntu or Debian, open the downloaded `.deb` with your software installer and choose **Install**. Launch **dotmoth** from the applications menu.

To try the animation right away, save [moon-cat.png](moon-cat.png?raw=true), open it in dotmoth and click **Wiggle GIF**. Switch between **Sketch** for a quick, uneven wobble and **Flow** for gentler movement. Adjust **Strength** or click **New variation**, then choose **Save GIF**.

## Draw something

1. Choose one of 12 color schemes. The little landscape previews the colors. You can sample colors from it just like the swatches.
2. Left-click a color to set your primary ink. Right-click or Shift-click to set your secondary ink. Press **X** to swap them.
3. Draw a closed shape with **Pen**. The square tip goes from 1 to 32 pixels. Paint with white to erase.
4. Choose **Fill** for a solid color or **Dither** for a two-color pattern. The percentage sets the share of primary ink. Right-click inside the shape to reverse the colors.
5. **Save PNG** keeps the drawing editable. Save a GIF separately whenever you want a loop.

![The dotmoth editor with the ghost cat, the Peach dusk color scheme and the three dither mixes.](dotmoth-editor.png)

## Shortcuts

| Action | Control |
| --- | --- |
| Pen, fill, dither, eyedropper | P, F, D, I |
| Change pen size | `[` and `]` |
| Sample the canvas | Ctrl + click |
| Swap inks | X |
| Undo or redo | Ctrl + Z or Ctrl + Shift + Z |
| Zoom or return to actual size | Mouse wheel or 1 |
| Pan | Space + drag |
| Open or save a PNG | Ctrl + O or Ctrl + S |
| Preview a looping GIF | Ctrl + G |
| Pause or inspect the preview | Space or the left and right arrows |
| Help | F1 |

## About the files

- The canvas is always 400 × 400 pixels. Transparent areas in imported PNGs appear on white.
- A PNG saved by dotmoth 1.1 stores its dither information in the image. For older PNGs, dotmoth looks for repeating patterns and may miss small patches.
- GIFs loop for four seconds at 10 frames per second. The preview and export share one palette of up to 256 colors. A completely uniform fill has no edges to animate.

<details>
<summary>Installation from a terminal, source code and tests</summary>

### Install the package

Run these commands in the folder containing the installer.

```sh
sudo apt install ./dotmoth_1.1-1_all.deb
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
