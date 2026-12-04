// The sample scene's page part: it reads the facts the core needs (the
// canvas's size, the pixel ratio, a CPU renderer, reduced motion), hands them
// over, and each display frame draws what the core built. It decides nothing.
// Replace the scene in crates/core/src/sample3d.rs; keep this loop.
import { renderer3d, softwareRenderer } from "./gl3d.js";

async function text(path) {
  return (await fetch(path)).text();
}

// `scene` is the shim's Scene3d; `say` shows a sentence to the reader.
// Resolves true once the first frame is drawn, false with no WebGL 2.
export async function runSample3d(scene, canvas, say) {
  const [vert, frag, displayText, wordsText] = await Promise.all([
    text("data/shaders/scene3d.vert"),
    text("data/shaders/scene3d.frag"),
    text("data/display.json"),
    text("data/sample3d.json"),
  ]);
  const display = JSON.parse(displayText);
  const words = JSON.parse(wordsText);
  canvas.setAttribute("aria-label", words.label);
  const layout = JSON.parse(scene.layout());
  const meshes = layout.vertex_counts.map((_, i) => scene.mesh(i));
  const r = renderer3d(canvas, layout, meshes, { vert, frag },
    () => say(words.context_lost), () => say(""));
  if (!r) {
    say(words.no_webgl);
    return false;
  }
  const apply = (out) => {
    const result = JSON.parse(out);
    if (result.ok) r.size(...result.ok);
    else say(result.error);
  };
  apply(scene.act("display.software", String(softwareRenderer(canvas, display.software))));
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  apply(scene.act("display.reduced_motion", String(motion.matches)));
  motion.addEventListener("change", () => apply(scene.act("display.reduced_motion", String(motion.matches))));
  const fit = () => apply(scene.resize(canvas.clientWidth, canvas.clientHeight, devicePixelRatio));
  new ResizeObserver(fit).observe(canvas);
  fit();
  return new Promise((done) => {
    let first = true;
    const tick = (now) => {
      scene.advance(now);
      r.draw({ uniforms: JSON.parse(scene.uniforms()), instances: scene.instances(), draws: scene.draws() },
        scene.clear());
      if (first) {
        first = false;
        done(true);
      }
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  });
}
