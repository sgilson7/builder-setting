# 3D kit

A world drawn in 3D with WebGL 2, where the core decides everything: where the camera is, what is drawn, in what order, with what GL state, and at how many pixels. The page uploads the meshes once, uploads the core's instances each frame and replays its draws; it holds no number and names no pass. It builds on the realtime kit (copy that first, for `fx.rs`'s Q16.16 maths and, for a game, its fixed tick).

## When to use it

When the reader looks at a place or an object from more than one side: a pond, a molecule, a solid in a geometry lesson, a course to run. A flat board, a chart or a side-on game is the canvas kit's. A tool that must also run where WebGL 2 is missing can project to Canvas2D in the core instead, as the Frog Escape trial did (`view.rs`, see below).

It came from the author's 3D games: Long Time Comin', CHUMWORLD and its arena, Chumontillado and Choomstar, Raiders of the Lost Mart, Mage Tower Battle, zoombini pizza, Chum May Cry and Large Flat Escape. A survey of those games found that they share one design and differ in small choices. The kit carries the shared design and picks one default for each choice.

## Reference defaults

No reference default. It is how a 3D page meets D2 (no floats in the core: positions, matrices and colours are Q16 whole numbers), D3 (no number in page JavaScript; shaders in `data/shaders/` hold none but 0 and 1 and take every value as a uniform) and D17 (nothing stored). The shaders read the core's whole numbers as integer attributes and turn them into numbers with one uniform, `uOne`, so the GPU sees the exact values the core's tests see.

## Files

| Kit path | Goes to | What it is |
| --- | --- | --- |
| `crates/core/src/geom.rs` | the same | vectors, turns, transforms, the column-major `Mat4`, `perspective`, `look`, `project` (from CHUMWORLD's `geom.rs`, after Long Time Comin' and Iron Vector) |
| `crates/core/src/mesh.rs` | the same | eleven unit meshes as (position, normal) triangle lists: cube, wedge, octahedron, ground, sphere, cylinder, cone, ring, blob, card, triangle (from zoombini pizza) |
| `crates/core/src/render3d.rs` | the same | `Batch` (shapes into instances and draws), `Camera`, `Display` (pixel size, CPU renderer, reduced motion), `Look` (light and ink), `pass_states`, `layout`, `frame` |
| `crates/core/src/sample3d.rs` | the same, then replace | the sample scene; rename and make it the project's |
| `crates/shim/scene3d.rs` | append to `crates/shim/src/lib.rs` | `Scene3d`: one forwarding method per call |
| `web/gl3d.js` | the same | the WebGL 2 renderer, written fresh for the kit |
| `web/sample3d.js` | the same | the page loop: reports the facts, draws each frame |
| `data/shaders/scene3d.vert`, `scene3d.frag` | the same | lit, outlined and see-through shapes (after zoombini pizza's) |
| `data/display.json` | the same | renderer names that mean a CPU is drawing |
| `data/sample3d.json` | the same, then rewrite | the sample's words: no WebGL 2, the graphics card stopping, the canvas's label |
| `tests/browser/sample3d.py` | `tests/browser/` | the browser interactions: call `run()` from `interactions.py` |

Add `pub mod geom; pub mod mesh; pub mod render3d; pub mod sample3d;` to `crates/core/src/lib.rs` (after the realtime kit's `pub mod fx;`). In the page: a `<canvas id="scene" role="img">` and a `<p id="message" role="status">`, then

```js
import init, { Scene3d } from "./pkg/tool_shim.js";
import { runSample3d } from "./sample3d.js";
await init();
await runSample3d(new Scene3d(), document.getElementById("scene"), (w) => { document.getElementById("message").textContent = w; });
document.body.dataset.ready = "true";
```

and give the canvas a size in CSS (`#scene { display: block; width: 100%; height: 60vh; }`): a canvas with no CSS size is one pixel, and the core will draw it one pixel big.

## How a frame is drawn

1. The page reports facts once and on change: the canvas's CSS size and the pixel ratio (`resize`), whether the renderer is a CPU (`display.software`, matched against `data/display.json`), and whether the reader asked for less motion (`display.reduced_motion`). The core answers with the drawing buffer's size.
2. Each display frame the page calls `advance(now)`. The core moves time on and builds the frame: one instance array (16 values a shape: three scaled axes with the translation in each fourth place, then colour and style) and a draw list of `[mesh, byte offset, count, pass]`, one draw per mesh and pass.
3. Every fill comes first, then every outline (the inverted hull: the shape grown a little with its front faces culled), then every see-through shape without writing depth. `pass_states()` gives each pass's blending, depth and culling as GL names, so the page knows no pass by name.
4. The view-projection matrix carries no translation. The shader subtracts the eye from each position while both are still whole numbers (camera-relative drawing). CHUMWORLD found that a matrix carrying the translation, rounded to Q16, made a shape hundreds of metres out shake by a pixel as the view turned.

Defaults chosen where the games differed: whole numbers to the GPU with `uOne`, not floats from the shim; camera-relative drawing; the core describes pass state; four values a draw; non-indexed meshes sent once; the core decides the pixel size; a lost graphics context is handled; reduced motion stops camera motion. The last two are new to most of the games: only Chumontillado and Choomstar handled a lost context, and none passed reduced motion to the core.

## For K-12 devices

School Chromebooks and old laptops often draw with the CPU. The core then draws half the pixels each way (`SOFTWARE_SCALE_PCT`) and caps the total at 4 096 000 (`MAX_PIXELS`), so a 4K screen at twice the density doesn't ask for 33 million pixels. Under the browser check, headless Chromium draws with SwiftShader, so its canvas is half the size of Firefox's and WebKit's. Nobody has measured a real Chromebook yet.

## Tests

The core's tests run inside a copy of the minimal example on every reference check (`scripts/check-kits.sh`, which copies the realtime kit's modules first because `kit.json` says `"needs": ["realtime"]`), and the page and shader scans read `gl3d.js`, `sample3d.js` and the shaders there. `scripts/prove-checks.sh` breaks four things and requires these tests to catch each: camera-relative drawing, the CPU renderer's smaller picture, reduced motion, and a number written into `gl3d.js`. The other tests were written against values worked out by hand and seen passing, not yet each seen failing.

- `geom.rs`: a point ahead of the camera lands in clip space and one behind does not; a point on the top edge of a 90° view lands at y/w = 1; a far plane 16 km out does not overflow; heading 0 faces −z; `yaw_of` inverts `facing`; `atan2` of the axes and the diagonal; `looking` points −z along its direction.
- `mesh.rs`: every face of a closed mesh points away from its centre; the cube has 12 triangles and the ground faces up; every mesh is found by its name.
- `render3d.rs`: fills, then outlines, then tints; one draw per mesh and pass, with byte offsets worked by hand; a hundred boxes through `frame()` are two draws and 1,600 values (through `frame()`, because Frog Escape's sort test re-sorted the pieces itself and would have passed with the sort removed); a point ahead lands mid-screen; the camera matrix carries no translation, so a scene 3 km out lands where one at home does; every pass has a state and only the tint leaves depth alone; a CPU renderer draws half the pixels each way (3840 × 2160 caps to 2695 × 1516); reduced motion stills camera motion and nothing else; a display setting that isn't true or false is refused; the layout counts every mesh.
- `sample3d.rs`: the sample draws seven shapes in three passes; the camera circles once in twelve seconds; under reduced motion it holds still; a long pause turns it at most a second's worth; the lamp is in view from every heading.
- `tests/browser/sample3d.py`: no message to the reader, a drawing buffer the size the core chose, and the camera moving between two frames. In WebKit the last part is skipped: Playwright's screenshots inject a `<style>` there, which the CSP refuses and the browser check reports.

What the checks don't show: whether the picture looks right. A person looks at a screenshot from each engine; the reference check proves only that `gl3d.js` and the shaders hold no numbers and that the core's frame is right. The sample was run in Chromium, Firefox and WebKit when the kit was made, in a scratch copy of the example, and drew the same scene in all three.

## Going further

Pieces some of the games have and the kit leaves to a project: a second, static instance buffer uploaded only when the core's version changes (most games); depth layers and an origin that snaps to a grid for views over a kilometre (CHUMWORLD); indexed meshes for terrain (CHUMWORLD); skinned meshes (Choomstar); a shadow-map pass (Chumontillado Horror); several viewports (Large Flat Escape, Mage Tower Battle). A Canvas2D fallback that projects in the core and draws with the canvas kit is Frog Escape's `view.rs` (a Builder trial, `frogs-3d`): camera, projection, face shading and far-to-near sorting in fixed point.

## Credits

A WebGL renderer that takes every size from the core is Peter's pattern (GitHub [ptonkle](https://github.com/ptonkle)), from Mandible and Ape Race. Every `gl.js` in the author's games shares that skeleton, so `gl3d.js` was written fresh for the kit; the games served only as a description of what it must do. The core code is the author's: `geom.rs` from CHUMWORLD (after Long Time Comin', whose projection is Iron Vector's), `mesh.rs`, the batch, the camera and the shaders from zoombini pizza, the camera-relative matrix, pass states and pixel sizing from CHUMWORLD, and the lost-context handling after Chumontillado. Reduced motion and the sample are new here.
