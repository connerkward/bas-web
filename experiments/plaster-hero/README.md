# Plaster hero (prototype, CEN-312)

Conner Ward via Opus 5.6 2026

A white plaster wall. The BAS runner rises out of it near the pointer, moves through her stride, and sinks back.
Open `index.html` directly; no build step, no server, nothing loaded from the network. The live site is not touched.

## What is on the wall

| scroll | form | source |
|---|---|---|
| 0 | five moments of one stride, passing | profile runner, 16 consecutive frames (169-184) of `BAS-ONE-BYOB/input_videos/runside_1080p.mp4` |
| 1 | one body broken across depth: five vertical slabs, each a later moment at another height; two carry step-down tool paths, the joints carry mold flash | same 16 moments; tool paths and seams are made in the shader |
| 2 | the runner turned to face you, repeated behind herself | frontal runner, frames 96-111 of `runat.mp4` |
| 3 | nine consecutive moments, low and close (Marey) | profile runner |

Both clips carry a Veo watermark, so they are generated footage; the watermark is outside the figure and not in the relief.
The clips in `~/dev/bas` are Git LFS pointers; they were fetched into a scratch clone.

## How it works

- `tools/infer.py`: silhouette (BiRefNet), depth (Depth-Anything-V2-Large), surface normals (Marigold), all local.
- `tools/bake.py`: slopes from the normals are compressed as in carved bas-relief and solved into a height field, with
  the depth map deciding which limb passes in front. Adds a signed distance field (the edge) and optical flow (RAFT)
  between neighbouring moments. `bake.py WORK OUT pack` redoes only the packing.
- `tools/build.py TEXDIR`: puts textures, fonts and `poster.jpg` into `tools/index.src.html` and writes `index.html`.
- In the page: figures are drawn into one height texture (highest wins), then one full-screen pass lights it:
  raking key, soft self-shadow, occlusion from the blurred height, plaster grain. No mesh.
- Poses are warped along the flow and then blended, so a limb travels instead of cross-fading.
  Profile to frontal has no such correspondence: that change sinks into the wall and comes back.

`infer.py` and `bake.py` have scratch paths from this session (`/tmp/plaster`) and need the venv in
`BAS-TWO-TIAT/extrusion-lookdev/pipeline/.venv`.

## Tuning

Edit `T` at the top of the script in `tools/index.src.html`, then rebuild; or change `__plaster.T` live in the console.

| key | effect |
|---|---|
| `relief`, `round`, `carve` | depth of the relief, how far limbs round off, depth of muscles and folds |
| `elev`, `light`, `key`, `shadow`, `ao` | the light; lower `elev` rakes harder |
| `grain`, `wall` | plaster surface and colour |
| `tint` | red trace where a form is breaking through; 0 removes it |
| `decay`, `idlePhase`, `scrollPhase` | how long a form stays up, how fast she runs alone and with scroll |

Positions, sizes and moments of every figure are in `stages()`, with a separate phone layout.
URL switches: `?q=0..4` locks the resolution step, `?nogl` shows the fallback image, `?manual` stops the clock (used for captures).

## Behaviour

Full rate while something moves, every other frame when only the slow drift is left, stopped when the tab is hidden or the
wall is off screen. Resolution drops in steps (100, 85, 70, 58, 46 %) when the GPU needs more than 13.5 ms (or, without a
GPU timer, when frames take over 21 ms). With reduced motion the
runner holds still. Without WebGL 2, or with JavaScript off, `poster.jpg` stays.

## Measured

Download: `index.html` is 2.43 MB, everything inlined; no other request.

Frame rate and time to first frame: **not measured yet**. The machine was busy with another GPU job; a blank page got
21 frames a second. A probe of 24 frames under that load, M1 Max, Chrome, Metal, 2880x1800 pixels: GPU time 2.4 to 7.1 ms
(median about 5), first frame 136 ms after navigation from local disk. Treat these as provisional.

On an idle machine: `node tools/measure.mjs` (1440x900 at 2x) and `node tools/measure.mjs 390 844 3`. It prints the renderer,
frame intervals and GPU time per scroll position, and the idle rate. `node tools/capture.mjs OUT.mp4` renders 14 s at
60 fps with a fixed time step. Both use `playwright-core` from `~/dev/skeuo-ui`.

## Known faults of the current textures, and the rebake

In the profile runner the top of the head is cut flat in some moments, feet touch the lower edge, and fast hands and feet
break up between moments (optical flow was limited to 96 px; the largest is 166 px). `bake.py` now has a wider crop and a
170 px range; its output has not been seen yet.

    python3 tools/build.py /tmp/plaster/work/tex2          # try it: takes the 170 px range from bake.py
    cp /tmp/plaster/work/tex2/*.{png,webp} tools/textures/ && echo 170.0 > tools/textures/fmax.txt    # keep it
    git checkout -- index.html tools/textures              # go back (before committing)

The range must match the textures: `tools/textures/fmax.txt` carries it. In the wider crop figures come out about 5 %
(profile) and 8 % (frontal) smaller; raise the size argument in `stages()` if that matters. Then remake `poster.jpg`.
