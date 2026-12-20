# pixelcut

**Cut images into parts and edit them without changing the pixels you keep: put the parts back together and you get the original back, exactly.**

![license](https://img.shields.io/badge/license-MIT-blue) ![python](https://img.shields.io/badge/python-3.9%2B-informational) ![lossless](https://img.shields.io/badge/pixels-unchanged-brightgreen) ![tests](https://github.com/CalyieX/pixelcut/actions/workflows/ci.yml/badge.svg)

[![Support on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/kkwonderland)

*Working with 3D models? Sister tool: [meshcut](https://github.com/CalyieX/meshcut), the same idea for STL/OBJ/3MF meshes.*

**English** | [Deutsch](README.de.md)

![Heart removed, diamond put in its place](examples/swap_showcase.png)

**Tell your AI: "Swap the heart for a diamond."** pixelcut runs the command (`swap`) and leaves shading, the strand of hair and the shadow where they were.

## Quick start

```bash
pip install pixelcut
pixelcut swap image.png diamond.png --at 196,154 --shape diamond
pixelcut split image.png parts --gap 0 --edge 0 && pixelcut join parts rebuilt.png && pixelcut compare image.png rebuilt.png
```

**[Try it in your browser – nothing is uploaded: https://calyiex.github.io/pixelcut/](https://calyiex.github.io/pixelcut/)**

## Why pixelcut

- **Lossless:** parts put back together over white = the original (at most 1/255 deviation, 0 for photos).
- **Zig-zag instead of a line:** wedges around a centre with free angles and straight or zig-zag edges; also grids, strips and any shape from a label map.
- **Real transparency (colour-to-alpha):** a white background is removed cleanly, soft edges included.
- **Hit-area polygons:** `parts.json` holds a polygon per part, ready for touch menus.
- **Measurable:** `compare` reports SSIM and pixel deviation, for the results of other tools too.
- **AI-agent friendly:** `pixelcut tools` prints every command as a JSON-schema tool definition, and `pixelcut regions` numbers the elements of a picture so an assistant can pick one by id.

![Drawing cut into parts](examples/split_preview.png)

---

## The idea in three sentences

Most "recreate this image" tools redraw, trace or upscale. The result only looks *similar*.
pixelcut does the opposite: it keeps the original pixels and only decides **which part each pixel belongs to**.
Put the parts back together and the original comes back, pixel for pixel, and the tool measures that itself (`--verify`, `compare`).

**Condition:** this holds for 8-bit images and with `--gap 0 --edge 0`. The defaults (`--gap 2.6 --edge 3.2`) cut a visible gap with an ink edge so you can see the parts. The result then differs on purpose; `--verify` shows both numbers. Transparent images are placed over white (except for `trace` and `upscale`: there transparency is kept, and only targets without transparency such as JPG and BMP get white, with a notice), and 16-bit images are reduced to 8 bits, both with a notice.

---

## Download (no Python needed)

Ready-made programs for Windows, Linux (x64 and ARM) and Mac (Apple Silicon and Intel) are on the [Releases](https://github.com/CalyieX/pixelcut/releases/latest) page. Each program was checked with a round-trip test on its own system before upload.

```bash
# Linux / Mac: make it executable once, then run it
chmod +x pixelcut-linux-x64        # or pixelcut-macos-arm64
./pixelcut-linux-x64 --help

# Windows (PowerShell)
.\pixelcut-windows-x64.exe --help
```

Mac: on first start macOS may report an "unidentified developer". Then click "Open Anyway" under "Privacy & Security" in System Settings, or run `xattr -d com.apple.quarantine pixelcut-macos-arm64`. The programs are not signed.

---

## In the browser (iPhone, iPad, Android, any computer)

**[calyiex.github.io/pixelcut](https://calyiex.github.io/pixelcut/)** – the same engine runs directly in the browser (Pyodide/WebAssembly). Nothing is uploaded, nothing has to be installed. Pick an image, enter the angles, save the parts as a ZIP; to put them back together, select all parts plus `parts.json` again. On iPhone/iPad in Safari from iOS 16; the first visit loads about 40 MB, after that it is cached. Not included: `trace`, `upscale`, `compare`, `key` (only `split`, `join`, `alpha`).

On every commit the CI checks the page in **WebKit (the engine of Safari/iPhone), Chromium and Firefox**: split an image, put it back together, the deviation must be 0. That is the Safari engine on a Mac, not a real iPhone.

---

## Installation

Easiest from PyPI (Windows, Mac, Linux, Python 3.9 or newer); afterwards the `pixelcut` command is available:

```bash
pip install pixelcut
pixelcut --version
```

Or from source:

```bash
git clone https://github.com/CalyieX/pixelcut
cd pixelcut
pip install -r requirements.txt     # numpy, opencv, Pillow, scikit-image, vtracer
python pixelcut.py -h
```

Everything is in `requirements.txt`, including `trace` (vtracer) and `compare` (SSIM). For `upscale` the tool downloads the official Real-ESRGAN build by itself on first use (about 50 MB, once, into `~/.cache/pixelcut`). You do not need to set up anything else. If Real-ESRGAN does not run on the machine (ARM Linux or no Vulkan graphics card), the tool scales with Lanczos instead and says so.

Tested on every commit on GitHub Actions: Windows, Linux (x64 and ARM) and macOS (Apple Silicon and Intel), each with Python 3.9, 3.12 and 3.13. The badge at the top shows the current state. Only `upscale` with Real-ESRGAN needs a Vulkan-capable graphics card and x86-64; otherwise the tool scales with Lanczos and says so.

---

## Using it from Python

```python
import pixelcut

info = pixelcut.split("image.png", "parts", angles=[0, 120, 240], gap=0, edge=0, opaque=True)
pixelcut.join("parts", "restored.png")
print(pixelcut.compare("image.png", "restored.png"))   # {'ssim': 1.0, 'mean_diff': 0.0, 'max_diff': 0.0}
```

Functions: `alpha`, `split`, `labels`, `join`, `key`, `compare`, `trace`, `upscale`, `batch`. Options have the same names as the command-line flags, with underscores instead of hyphens (`only_inside=True`). Same checks and defaults as on the command line, nothing is printed, errors become `pixelcut.PixelcutError`. Notices you must not miss (for example a leftover backup) arrive as `UserWarning`.

Caveats: during a call the API redirects the output of the whole process, so using it from several threads at once swallows other threads' `print` lines. `verify` has no effect through the API (the numbers are not printed); use `compare`.

**Two runs in the same folder:** `split` and `key` put a hidden lock file `.pixelcut_lock` into the output folder. A second run in the same folder stops with a clear message instead of destroying the results of the first; `join` also stops and asks you to try again later while that folder is being written (and never returns a mix of the old and new set). The file may stay; it holds nothing when no run is active. Where the file system does not support locks (some network drives), pixelcut does not touch other runs' backup folders and says so. After a hard abort (power failure, killed process) the next run cleans up a half-finished replacement by itself; leftover work folders (`.pixelcut_xxxx`) can safely be deleted by hand when no run is active.

---

## Commands

### 1. `alpha`: make a white background transparent, exactly

```bash
python pixelcut.py alpha image.png image_alpha.png --verify
```

The standard *colour-to-alpha* method against white: every colour value is split into colour + opacity so that the image **over white gives exactly the original again** (measured: at most 0.5 of 255 deviation). Soft edges and semi-transparent rims stay correct too. No magic-wand cutting, no edge leftovers.

### 2. `split`: cut into wedges or a grid, with zig-zags and hit areas

```bash
python pixelcut.py split image.png out --angles 32,148,214,327 --tooth 18 --depth 9 --only-inside --verify
```

- **Wedges around a centre.** The centre can be chosen freely (`--centre x,y`) or is found automatically (centroid of the non-white area).
- **Free angles.** `--angles` gives the dividing lines (0 = right, 90 = down). They may be **uneven and slanted**, so not quarters but, for example, an X whose arms are not evenly spaced.
- **Straight or zig-zag.** `--depth 0` = straight line. With `--depth` and `--tooth` the line becomes a zig-zag with sharp teeth.
- **Gap and ink edge.** `--gap` leaves a narrow gap between the parts, `--edge` draws a thin dark line along the cut (comic look). Both can be set to 0.
- **Cut only the main shape.** `--only-inside` cuts only the largest connected area. Clouds, stars and dots around it stay whole and each belongs to a single part (the one that holds most of its area).
- **Hit areas.** `parts.json` contains per part `polygon` (largest outer contour), `polygons` (all separate areas with their holes) and the thickest point (a good place for an icon). Use it to build touch menus, click areas and hotspots. In the original project: Android `Path` + `Region`.
- **Grids and strips.** `--grid 4x3` cuts into 4 columns by 3 rows instead of wedges, `--grid 1x5` into five horizontal strips, `--grid 5x1` into five vertical strips. Every pixel belongs to exactly one cell, there is neither gap nor ink edge, and the round trip is exact. `parts.json` names the cell of each part (`cell`: column, row). At most 1024 cells, and each needs at least one pixel.
- **Label map (pixel level).** `pixelcut labels image.png labels.png --grid 8x6` writes ONE image in which every pixel carries the number of its part (grey value, 8 or 16 bit). `split image.png parts --from-labels labels.png` cuts exactly along such a map, for any shape: puzzles, outlines, masks from an AI selection. The numbers do not have to be consecutive, the image must be the same size, at most 1024 parts. The round trip stays exact. From Python: `pixelcut.labels(...)` and `split(..., from_labels=...)`.
- **Photos.** `--opaque` keeps every pixel fully opaque so bright areas of the image are not touched.

Output: `part_0.png … part_N.png` (RGBA, same size as the original, only the pixels of that part are visible) and `parts.json`.

### 3. `join`: put the parts back together

```bash
python pixelcut.py join out rebuilt.png
```

Stacks all `part_*.png` over white. This is the exact "rebuild". If the parts were cut with `--gap 0 --edge 0`, the result is the original.

### 4. `compare`: measure instead of believing

```bash
python pixelcut.py compare original.png rebuilt.png
# SSIM 1.0000   mean |diff| 0.000   max |diff| 0
```

Similarity (SSIM, 1.0 = identical), mean and largest pixel deviation. Works for any pair of images, including results of other tools. Memory: about 55 bytes per pixel, so at 99 MP more than 5 GB of free RAM; with less, `compare` says so clearly without changing anything. For comparison: `split` needs about 3.7 GB at 99 MP, `join` about 5.2 GB (measured).

### 5. `key`: lift an element out, shrink it, centre it

```bash
python pixelcut.py key image.png out --box 172,170,428,310 --scale 0.55
```

Lifts an element (for example a word) out of a flat area **with the original pixels**, shrinks it and puts it in the middle. The hole is filled with the colour of the area. Output: `base.png` (image without the element), `element.png` (element on a transparent background), `preview.png`.
Requirement: the border of the box (`--box`) lies on a **single-coloured area**, otherwise the fill colour is wrong.

### 6. `trace` and `upscale` (for comparison only)

```bash
python pixelcut.py trace image.png image.svg --render image_trace.png    # vtracer
python pixelcut.py upscale image.png large.png    # fetches Real-ESRGAN by itself the first time
```

Two third-party methods, so you can measure for yourself how far they drift from the original. Both **change pixels** and are no longer exact.

Limits of `upscale`: input at most 150 MP, result at most 600 MP, `--scale` 1 to 8. The AI always works at 4x and is then brought to the requested factor; for factors other than 4 the 4x intermediate image is held in memory once (about 0.11 GB per megapixel of input, up to 0.17 GB with TIF/BMP as target; a 12 MP photo needs about 1.3 to 2 GB). If that gets too large, the tool uses Lanczos and says so. `join` only works with 8-bit parts, as `split` writes them. For images with transparency, `upscale` fills the colour under fully transparent pixels with the colour of their neighbours before running the AI (the alpha channel stays unchanged); otherwise the AI pulls black into the edge and a dark ring appears.

### 7. `batch`: one command over a whole folder

```bash
python pixelcut.py batch alpha  photos/ cutout/
python pixelcut.py batch upscale photos/ large/ --scale=2 --no-ai
python pixelcut.py batch split  photos/ parts/ --grid 4x3 --opaque
python pixelcut.py batch --recursive --overwrite trace logos/ svg/
```

`batch` runs `alpha`, `labels`, `trace`, `upscale`, `split` or `key` for every image in a folder. Everything after the folder names is passed as options to the command.

- Each image runs on its own: a broken file does not stop the others; it is reported by name at the end (exit code 1).
- Existing outputs are **not** replaced but skipped, unless you pass `--overwrite`. `--recursive` includes subfolders and keeps the folder structure. The batch options `--recursive` and `--overwrite` go **before** the command name.
- `split` and `key` create one subfolder per image (`parts/photo1/part_0.png …`).
- Clashing output names (`a.png` and `a.jpg`) are reported as an error instead of being silently overwritten.
- Hidden files and folders (name starts with `.`) and folders that are links or junctions are skipped.
- A half-finished output folder (for example after Ctrl+C during `split`) does not count as done and is redone on the next run.
- Notices from the individual runs (such as the switch to Lanczos in `upscale`) are listed under the image.
- `--render` is not allowed with `batch trace`, because every image would overwrite the same file.

From Python: `pixelcut.batch("upscale", "photos", "large", scale=2, no_ai=True)`.

### 8. `swap`: take an element out or replace it with a shape, with shadow

```bash
python pixelcut.py swap image.png removed.png  --at 196,154                    # element gone, area healed
python pixelcut.py swap image.png diamond.png  --at 196,154 --shape diamond    # new shape with automatic shadow
python pixelcut.py swap image.png diamond.png  --at "196,154;204,154" --shape star --colour "#ffcc00" --cut heart.png
```

One point on the element is enough (`--at x,y`): pixelcut takes the connected area of that colour (`--tolerance`, and `--grow` for the soft rim), heals the spot from its surroundings and, if asked, puts a new shape there (`diamond`, `square`, `circle`, `heart`, `star`).

- **Shadow:** pixelcut computes the shadow itself from the shape: a tight contact shadow plus a soft one, light from the top left, multiplicative so the ground keeps its colour and texture (`--shadow 0` turns it off).
- **Several points** (`x,y;x,y`) pick up several areas, for example a darker part over hair.
- **Analysis first:** before any change pixelcut analyses the image and reports it in the `analysis:` line: flat 2D or a 3D surface with shading, and the depth layers, i.e. what lies in front of the element (a strand of hair over the heart stays in front, both when removing and when inserting).
- **Curved surfaces:** if the element sits on a curved surface (cheek, sphere, fold), pixelcut detects this on every call by itself, without a hint: from the brightness of the surroundings it measures tilt and curvature and bends the new shape accordingly (compression towards the far side, edge distortion). On a flat surface the shape stays flat. The output names the result (`surface: flat` or `surface: curved ...`); `--flat-surface` turns this off.
- `--cut file.png` saves the removed element with its original pixels.

Limits: healing fills from the surroundings (smooth, no redrawing of patterns). If the element covers something important, what lies underneath is unknown and only estimated.

**One sentence of intent instead of numbers:** `pixelcut regions image.png folder` numbers the elements; after that, `pixelcut swap image.png removed.png --region 3 --regions-dir folder` is enough, without coordinates and without a tolerance (pixelcut finds it itself). The last output line is the honest verdict, `verdict: ok` or `verdict: uncertain - <reason>`; with `--strict` the call ends with exit code 3 on "uncertain", so a script or an AI notices.

**Where the limits are (measured, `bench/`):**
- Synthetic cases (shape + strand of hair on a gradient, drawing, photo imitation): 51 of 72 within the strict thresholds (95% interval 0.59-0.80). That is no more than "good, with room to improve".
- Real photos (12 photos from scikit-image/scikit-learn, including grass, gravel, coffee, bricks; blind set, fixed in advance in `bench/BLIND_URTEIL.md`): only 23 of 96 cases within the thresholds (95% interval 0.17-0.33). The fill there is mostly usable but not pixel-exact; pixelcut reports this honestly in 91 of 96 cases (0.88-0.98), 5 failures go unreported (in 1.9.15: 10).
- Since 1.9.17 `swap` recognises photos by their lack of exactly single-coloured areas (before that, almost every photo was treated as a drawing), and after removal it only puts the shadow of a strand of hair onto the ground if the image shows that shadow there next to the strand.
- Since 1.9.16 the verdict also reports when a line or edge (joint, vein, petal edge) that ran under the element breaks off at the rim after healing. What the verdict still does not detect: a strand of hair that loses its shape against a dark ground, and small colour deviations in fine texture (fur, gravel, retina).
- If the element covers large, important parts, what lies underneath is invented. The verdict then says `uncertain`, but it cannot repair it.

---

## What pixelcut can NOT do

Please read this first, it saves time.

1. **It does not create an image from nothing.** It needs the original. There is no text-to-image function, no "draw me something like this".
2. **It does not recreate an image without a source.** If you want to "rebuild" an image without any deviation, you need the original as the source. An image that is meant to be indistinguishable from the original **is** the original. Everything that redraws (by hand, AI, tracer) deviates. The numbers below show by how much.
3. **It does not make images larger without inventing pixels.** More resolution only comes from computation. `upscale` uses Real-ESRGAN for that, which invents new pixels. The result is sharper but no longer exact.
4. **No shape recognition, no objects.** It cuts by geometry (angles around a centre), not by content. It does not recognise people, objects or text.
5. **Free shapes only via a map.** `split` cuts wedges, a grid (`--grid`) or along a ready-made label map (`--from-labels`). pixelcut does not draw the map itself; for that you need a graphics program or an AI selection. Also 2D only: it does not change 3D objects, but a rendered image of one can be cut up.
6. **`key` is simply built.** It treats "everything that differs from the background colour" as the element. With a gradient, pattern or photo as the background it gets it wrong. The hole is filled with a smooth area (no texture, no inpainting).
7. **`alpha` is for white backgrounds only.** Other background colours, or photos with a white sky, are not cut out cleanly (use `--opaque` for photos).
8. **No animation, no video, no vector graphics.** Raster images only (PNG, JPEG, etc.). Output is PNG with an alpha channel.
9. **With gap and ink edge the result is no longer bit-identical.** Using `--gap` and `--edge` deliberately cuts pixels away and paints an edge. That is a design tool. Exact reassembly works with `--gap 0 --edge 0`.
10. **No colour management.** It works on sRGB values; ICC profiles are ignored.
11. **No graphical interface.** Command line, Python API and the browser version.

---

## Guiding idea

pixelcut is an AI tool with a harness, not an image editor to click through yourself. Nobody should spend hours retouching edges and rebuilding shading Photoshop-style: the assistant names the goal, pixelcut measures against the original, decides by itself and delivers a result in which you cannot see a difference. Every new feature follows this: one command per task, good defaults instead of parameter lists, a check line at the end.

Built by K&K AI. It started with a phone app: a comic image was to become a menu (a speech bubble in four parts, zig-zag instead of a line, the word in the middle as a button), and it was **not allowed to look any different from the original**.

## Using it with AI assistants

pixelcut is built to be driven by an AI assistant (Claude, ChatGPT, Codex and others): one command per task, clear error lines, results as files. Say, for example:

> "Take the heart on the cheek out of the picture and put a diamond with a shadow there."
> "Cut the photo into six zig-zag wedges, put them back together, then check that it is identical."
> "Turn all images in this folder into transparent PNGs."

The assistant picks the command (`swap`, `split` + `join` + `compare`, `batch alpha`), and pixelcut carries it out exactly. pixelcut itself does not understand sentences; it is the reliable execution behind them. Hours of Photoshop-style retouching go away: the assistant says what it wants, and pixelcut handles selection, healing, shading and shadow by itself.

The tooling for assistants (harness):

- `pixelcut regions image.png out` numbers the recognisable elements (`regions.png` with numbers, `regions.json` with point, bounding box, colour). The assistant looks at the image and names the number, without guessing pixels; the region's point goes straight to `swap --at`.
- `pixelcut tools` prints all commands as a tool definition (JSON schema) that any agent can register as is. It is generated from the argument parser, so it is always up to date.
- `swap` measures on the original how the element is shaded, what outline it has and what shadow it casts, and gives that to the replacement shape; it picks the tolerance itself. At the end there is a check line: how many pixels changed and that the rest is identical. The assistant does not need to supply any parameters.

---

## Measurements

### Photo test

Photo (cat, CC0, 451 × 300): each rebuilt and measured against the original with `compare`.

| Method | SSIM | Mean deviation | Max deviation |
|---|---|---|---|
| **pixelcut** (`split` + `join`) | **1.0000** | **0.000** | **0** |
| Bicubic 4x up and back down | 0.9956 | 0.661 | 15 |
| Real-ESRGAN 4x up and back down | 0.9513 | 3.438 | 93 |
| vtracer (redrawn as vector) | 0.8686 | 5.263 | 151 |

![Comparison](examples/photo_compare.png)

Crop enlarged 3x. Only pixelcut is indistinguishable from the original.

### Drawing (comic image)

| Method | SSIM |
|---|---|
| [vtracer](https://github.com/visioncortex/vtracer) (tracing, the tool's default settings) | 0.96 |
| Colour quantisation + contours ([image-to-svg](https://github.com/oaustegard/claude-skills)) | 0.78 |
| **pixelcut** (original pixels) | ≈ 1.00 with `--gap 0 --edge 0` (at most 0.5 of 255 for the drawing, 0.00 for the photo) |

---

## Examples

| Drawing (demo) | Cut up, parts over white | Photo (CC0, scikit-image), cut up |
|---|---|---|
| ![demo](examples/demo.png) | ![split](examples/split_preview.png) | ![photo](examples/photo_split_preview.png) |

`key` on the demo (word shrunk and centred, hole filled):

![key](examples/key_preview.png)

---

## Tests

```bash
pip install -e ".[test]"
pytest -q
```

243 tests. They check the saved files: the split + join round trip is exact (drawing, photo, straight and zig-zag), the parts do not overlap, polygons, angles, centre, size and thickest point match the parts, `compare`, `key` and `alpha` compute correctly, `join` refuses missing or wrongly sized parts, `split` does not touch other files, and bad input gives a clear error line. Deliberately injected bugs (mutations) are caught.

---

## How it works in detail

- **Colour-to-alpha:** `alpha = 1 − min(R, G, B)`, colour = `(pixel − (1 − alpha)) / alpha`. Composited over white, this gives the pixel value again.
- **Wedges:** for every pixel the angle to the centre is computed. The wedge follows from the sorted dividing angles.
- **Zig-zag:** for each dividing line, the pixel's distance from the line is compared with a triangle wave. Pixels to the left of the shifted line belong to one wedge, pixels to the right to the other. That way both parts share the same zig-zag edge with no gap (apart from the intended one).
- **Hit areas:** the outer contour is extracted from each part's mask and simplified. The thickest point comes from the distance transform.
- **Key:** background colour = median of the box border. Everything further than `--threshold` from it belongs to the element. Holes inside it are filled, and the hole left behind is then softly blended with the area colour.

---

## License

MIT. The photo is from `skimage.data` (CC0). The demo graphic is self-made (`make_demo.py`).

Built with Claude Code by K&K AI.

---

Like pixelcut? A coffee helps keep it going: [ko-fi.com/kkwonderland](https://ko-fi.com/kkwonderland)
