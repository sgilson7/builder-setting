//! What the page draws in 3D, in what order, and with what GL state.
//!
//! The core builds a frame: one instance array (16 whole numbers a shape: a
//! 3×4 transform, a colour and a style, all Q16) and a draw list (mesh, byte
//! offset, count, pass). The page uploads the instances and replays the
//! draws; it names no pass and holds no number, because the layout, the pass
//! states and every uniform come from here. Positions stay whole numbers all
//! the way into the shader (integer attributes), which subtracts the eye
//! before scaling: camera-relative drawing, so a shape far from the origin
//! does not shake by a pixel as the view turns.
//!
//! Ported from the author's games: the batch and camera from zoombinipizza's
//! `render.rs`, the camera-relative matrix and the pass states from
//! CHUMWORLD's, the pixel size decided in the core from CHUMWORLD's `game.rs`.
//! Reduced motion is new here: no game had it.

use crate::fx::{self, ONE};
use crate::geom::{v3, Affine, Mat4, V3};
use crate::mesh::{self, Mesh};
use serde_json::{json, Value};

pub type Rgb = [i32; 3];

pub const INSTANCE_VALUES: usize = 16;
/// mesh, byte offset into the instance array, count, pass
pub const DRAW_VALUES: usize = 4;
pub const BYTES_PER_VALUE: usize = 4;

/// The order passes are drawn in, and their ids.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Pass {
    /// filled and lit
    Solid = 0,
    /// the outline: the shape grown a little, its front faces culled
    Ink = 1,
    /// see-through, drawn last without writing depth
    Tint = 2,
}

impl Pass {
    pub const ORDER: [Pass; 3] = [Pass::Solid, Pass::Ink, Pass::Tint];
}

/// Styles the fragment shader knows (data/shaders/scene3d.frag).
pub const STYLE_LIT: i32 = 0;
pub const STYLE_GLOW: i32 = 1;

const INKED: usize = 0;
const PLAIN: usize = 1;
const TINT: usize = 2;
const LAYERS: usize = 3;

fn slot(layer: usize, mesh: Mesh) -> usize {
    layer * Mesh::ALL.len() + mesh as usize
}

/// One shape's 16 values: the three columns with the translation in each
/// fourth place, then the colour and the style (or, for a tint, opacity).
pub fn instance(a: &Affine, rgb: Rgb, style: i32) -> [i32; INSTANCE_VALUES] {
    [
        a.c0.x, a.c0.y, a.c0.z, a.t.x, a.c1.x, a.c1.y, a.c1.z, a.t.y, a.c2.x, a.c2.y, a.c2.z, a.t.z, rgb[0],
        rgb[1], rgb[2], style,
    ]
}

/// The shapes of one frame, grouped by layer and mesh.
#[derive(Debug, Clone)]
pub struct Batch {
    lists: Vec<Vec<i32>>,
}

impl Default for Batch {
    fn default() -> Self {
        Self::new()
    }
}

impl Batch {
    pub fn new() -> Batch {
        Batch {
            lists: vec![Vec::new(); LAYERS * Mesh::ALL.len()],
        }
    }

    /// A filled shape with an outline. `style` is `STYLE_LIT` or `STYLE_GLOW`.
    pub fn ink(&mut self, mesh: Mesh, a: &Affine, rgb: Rgb, style: i32) {
        self.lists[slot(INKED, mesh)].extend_from_slice(&instance(a, rgb, fx::from_int(style)));
    }

    /// A filled shape with no outline: ground, walls, water.
    pub fn plain(&mut self, mesh: Mesh, a: &Affine, rgb: Rgb, style: i32) {
        self.lists[slot(PLAIN, mesh)].extend_from_slice(&instance(a, rgb, fx::from_int(style)));
    }

    /// A see-through shape; `alpha` in Q16.
    pub fn tint(&mut self, mesh: Mesh, a: &Affine, rgb: Rgb, alpha: i32) {
        self.lists[slot(TINT, mesh)].extend_from_slice(&instance(a, rgb, alpha));
    }

    pub fn count(&self) -> usize {
        self.lists.iter().map(|l| l.len() / INSTANCE_VALUES).sum()
    }

    /// The instance values and the draws: every fill, then every outline,
    /// then every see-through shape. One draw per mesh and pass.
    pub fn finish(self) -> (Vec<i32>, Vec<u32>) {
        let mut values = Vec::new();
        let mut runs = Vec::new();
        for layer in 0..LAYERS {
            for m in Mesh::ALL {
                let v = &self.lists[slot(layer, m)];
                if v.is_empty() {
                    continue;
                }
                let offset = (values.len() * BYTES_PER_VALUE) as u32;
                runs.push((layer, m as u32, offset, (v.len() / INSTANCE_VALUES) as u32));
                values.extend_from_slice(v);
            }
        }
        let mut draws = Vec::new();
        for (pass, pick) in [
            (Pass::Solid, [INKED, PLAIN]),
            (Pass::Ink, [INKED, INKED]),
            (Pass::Tint, [TINT, TINT]),
        ] {
            for &(layer, m, offset, count) in &runs {
                if pick.contains(&layer) {
                    draws.extend_from_slice(&[m, offset, count, pass as u32]);
                }
            }
        }
        (values, draws)
    }
}

/// A box centred on `at` of a size.
pub fn boxed(at: V3, size: V3) -> Affine {
    Affine::translate(at).then(&Affine::scale(size))
}

/// A box standing on `at` (the middle of its foot).
pub fn standing(at: V3, size: V3) -> Affine {
    boxed(at.add(v3(0, size.y / 2, 0)), size)
}

/// A camera: where it is, where it looks, its vertical field of view, and
/// its near and far planes, all Q16 (angles in `fx::TURN` units).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Camera {
    pub eye: V3,
    pub fwd: V3,
    pub fov: i32,
    pub near: i32,
    pub far: i32,
}

impl Camera {
    /// The projection times the camera's turn, with no translation: the
    /// shader subtracts the eye from each position first. A matrix that also
    /// carried the translation is rounded to Q16 entry by entry, and that
    /// rounding times a position hundreds of metres out moved a shape a pixel
    /// back and forth while the view turned (CHUMWORLD, its R2.8).
    pub fn matrix(&self, aspect: i32) -> Mat4 {
        Mat4::perspective(self.fov, aspect, self.near, self.far).mul(&Mat4::look(V3::ZERO, self.fwd, V3::UP))
    }

    /// Where a world point lands, in percent (Q16) from the left and from the
    /// top of the screen; `None` behind the camera.
    pub fn screen(&self, aspect: i32, p: V3) -> Option<(i32, i32)> {
        let [x, y, _, w] = self.matrix(aspect).project(p.sub(self.eye));
        if w <= ONE / 100 {
            return None;
        }
        Some(((fx::div(x, w) + ONE) * 50, (ONE - fx::div(y, w)) * 50))
    }
}

/// Pixels the drawing buffer may hold at most; a 4K screen at twice the
/// density would otherwise ask for 33 million.
pub const MAX_PIXELS: i64 = 4_096_000;
/// A browser drawing with its CPU (data/display.json names them) draws this
/// share of the pixels each way.
pub const SOFTWARE_SCALE_PCT: i32 = 50;

/// What the screen is and how the reader wants it drawn. The page reports
/// the facts (`display.size`, `display.software`, `display.reduced_motion`);
/// the core decides what follows from them.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Display {
    pub css: (i32, i32),
    pub dpr_pct: i32,
    pub software: bool,
    pub reduced_motion: bool,
    pub pixels: (i32, i32),
}

impl Default for Display {
    fn default() -> Self {
        Display {
            css: (1, 1),
            dpr_pct: 100,
            software: false,
            reduced_motion: false,
            pixels: (1, 1),
        }
    }
}

impl Display {
    /// The CSS size and the device pixel ratio (percent) in; the drawing
    /// buffer's size out.
    pub fn resize(&mut self, css_w: i32, css_h: i32, dpr_pct: i32) -> (i32, i32) {
        self.css = (css_w.max(1), css_h.max(1));
        self.dpr_pct = dpr_pct.clamp(25, 400);
        self.fit()
    }

    fn fit(&mut self) -> (i32, i32) {
        let scale = if self.software {
            self.dpr_pct * SOFTWARE_SCALE_PCT / 100
        } else {
            self.dpr_pct
        };
        let mut w = self.css.0 as i64 * scale as i64 / 100;
        let mut h = self.css.1 as i64 * scale as i64 / 100;
        if w * h > MAX_PIXELS {
            let k = crate::geom::isqrt_u64((MAX_PIXELS * 1_000_000 / (w * h)) as u64) as i64;
            w = w * k / 1000;
            h = h * k / 1000;
        }
        self.pixels = (w.max(1) as i32, h.max(1) as i32);
        self.pixels
    }

    /// Width over height, Q16.
    pub fn aspect(&self) -> i32 {
        fx::ratio(self.css.0, self.css.1)
    }

    /// A camera shake, knock or sway of `amount`, or none for a reader who
    /// asked for less motion.
    pub fn motion(&self, amount: i32) -> i32 {
        if self.reduced_motion {
            0
        } else {
            amount
        }
    }

    /// `display.software` and `display.reduced_motion` with `true` or
    /// `false`; `display.size` with "width height dpr-percent".
    pub fn act(&mut self, name: &str, value: &str) -> Result<(i32, i32), String> {
        let flag = || match value {
            "true" => Ok(true),
            "false" => Ok(false),
            _ => Err(format!("{name} takes true or false, not {value:?}")),
        };
        match name {
            "display.software" => {
                self.software = flag()?;
                Ok(self.fit())
            }
            "display.reduced_motion" => {
                self.reduced_motion = flag()?;
                Ok(self.pixels)
            }
            "display.size" => {
                let n: Vec<i32> = value.split_whitespace().filter_map(|s| s.parse().ok()).collect();
                match n[..] {
                    [w, h, d] => Ok(self.resize(w, h, d)),
                    _ => Err(format!(
                        "display.size takes width, height and dpr percent, not {value:?}"
                    )),
                }
            }
            _ => Err(format!("{name} is not a display setting")),
        }
    }
}

/// The light and the ink, Q16. Presentation, so a project may read these
/// from data/ through the core instead.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Look {
    /// the direction the light comes from (a unit vector)
    pub light_dir: V3,
    pub light: Rgb,
    pub ambient: Rgb,
    pub ink: Rgb,
    /// the outline's least width, its growth per metre of the shape, its
    /// greatest width (metres, Q16)
    pub ink_size: [i32; 3],
}

impl Default for Look {
    fn default() -> Self {
        Look {
            light_dir: v3(ONE / 3, ONE * 5 / 6, ONE / 2).norm(),
            light: [ONE * 3 / 4; 3],
            ambient: [ONE * 2 / 5; 3],
            ink: [ONE / 10; 3],
            ink_size: [ONE / 50, ONE / 40, ONE / 8],
        }
    }
}

/// The GL state each pass needs. GL names are strings the page looks up on
/// its context, so the page knows no pass by name.
pub fn pass_states() -> Value {
    let state = |p: Pass| {
        let (blend, write, cull): (Value, bool, &str) = match p {
            Pass::Solid => (Value::Null, true, "BACK"),
            Pass::Ink => (Value::Null, true, "FRONT"),
            Pass::Tint => (json!(["SRC_ALPHA", "ONE_MINUS_SRC_ALPHA"]), false, "BACK"),
        };
        json!({"id": p as u32, "blend": blend, "depth_write": write, "depth_test": true, "cull": cull})
    };
    Value::Array(Pass::ORDER.iter().map(|&p| state(p)).collect())
}

/// Everything the page needs to lay out buffers, set once: sizes in bytes,
/// attribute names and offsets, the pass states, and each mesh's vertex
/// count. With this the page's renderer holds no number of its own.
pub fn layout() -> Value {
    let vertex_bytes = mesh::VERTEX_VALUES * BYTES_PER_VALUE;
    let instance_bytes = INSTANCE_VALUES * BYTES_PER_VALUE;
    let attr = |name: &str, size: usize, at: usize, stride: usize, per_instance: bool| json!({"name": name, "size": size, "offset": at * BYTES_PER_VALUE, "stride": stride, "per_instance": per_instance});
    json!({
        "draw_values": DRAW_VALUES,
        "mesh_attributes": [attr("aPos", 3, 0, vertex_bytes, false), attr("aNormal", 3, 3, vertex_bytes, false)],
        "instance_attributes": [
            attr("iA", 4, 0, instance_bytes, true), attr("iB", 4, 4, instance_bytes, true),
            attr("iC", 4, 8, instance_bytes, true), attr("iD", 4, 12, instance_bytes, true),
        ],
        "vertex_counts": Mesh::ALL.iter().map(|&m| mesh::vertices(m).len() / mesh::VERTEX_VALUES).collect::<Vec<_>>(),
        "passes": pass_states(),
        "pass_uniform": "uPass",
    })
}

/// The vertex values of the mesh at `index` in `Mesh::ALL`, or none.
pub fn mesh_values(index: usize) -> Vec<i32> {
    Mesh::ALL.get(index).map_or(Vec::new(), |&m| mesh::vertices(m))
}

/// A shader uniform: its name, the WebGL call that sets it, its whole-number
/// values. The shader turns Q16 into numbers with `uOne`.
fn uniform(name: &str, call: &str, values: &[i32]) -> Value {
    json!({"name": name, "call": call, "values": values})
}

/// One frame for the page: the uniforms, the instances and the draws.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Frame {
    pub uniforms: Value,
    pub instances: Vec<i32>,
    pub draws: Vec<u32>,
}

/// Builds the frame from the shapes, the camera, the display and the look.
pub fn frame(batch: Batch, cam: &Camera, display: &Display, look: &Look) -> Frame {
    let m = cam.matrix(display.aspect()).0;
    let (instances, draws) = batch.finish();
    let v = |p: V3| [p.x, p.y, p.z];
    let uniforms = json!([
        uniform("uOne", "uniform1iv", &[ONE]),
        uniform("uVP0", "uniform4iv", &m[0..4]),
        uniform("uVP1", "uniform4iv", &m[4..8]),
        uniform("uVP2", "uniform4iv", &m[8..12]),
        uniform("uVP3", "uniform4iv", &m[12..16]),
        uniform("uEye", "uniform3iv", &v(cam.eye)),
        uniform("uLightDir", "uniform3iv", &v(look.light_dir)),
        uniform("uLight", "uniform3iv", &look.light),
        uniform("uAmbient", "uniform3iv", &look.ambient),
        uniform("uInk", "uniform3iv", &look.ink),
        uniform("uInkSize", "uniform3iv", &look.ink_size),
        uniform("uViewport", "uniform2iv", &[display.pixels.0, display.pixels.1]),
    ]);
    Frame {
        uniforms,
        instances,
        draws,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::geom::{deg, facing, int};

    fn cam(eye: V3) -> Camera {
        Camera {
            eye,
            fwd: facing(0, 0),
            fov: deg(60),
            near: ONE / 10,
            far: int(300),
        }
    }

    #[test]
    fn fills_come_first_then_outlines_then_tints() {
        let mut b = Batch::new();
        let a = boxed(V3::ZERO, v3(ONE, ONE, ONE));
        b.tint(Mesh::Cone, &a, [ONE; 3], ONE / 2);
        b.plain(Mesh::Ground, &a, [ONE; 3], STYLE_LIT);
        b.ink(Mesh::Cube, &a, [ONE; 3], STYLE_LIT);
        let (values, d) = b.finish();
        assert_eq!(values.len(), 3 * INSTANCE_VALUES);
        let passes: Vec<u32> = d.chunks(DRAW_VALUES).map(|c| c[3]).collect();
        let meshes: Vec<u32> = d.chunks(DRAW_VALUES).map(|c| c[0]).collect();
        assert_eq!(passes, vec![0, 0, 1, 2]);
        assert_eq!(
            meshes,
            vec![
                Mesh::Cube as u32,
                Mesh::Ground as u32,
                Mesh::Cube as u32,
                Mesh::Cone as u32
            ]
        );
    }

    #[test]
    fn one_draw_per_mesh_and_pass_with_byte_offsets() {
        let mut b = Batch::new();
        let a = boxed(V3::ZERO, v3(ONE, ONE, ONE));
        for _ in 0..3 {
            b.plain(Mesh::Cube, &a, [ONE; 3], STYLE_LIT);
        }
        b.plain(Mesh::Sphere, &a, [ONE; 3], STYLE_LIT);
        let (values, d) = b.finish();
        // three cubes then a sphere: the sphere's run starts 3 × 16 × 4 = 192 bytes in
        assert_eq!(values.len(), 4 * INSTANCE_VALUES);
        assert_eq!(
            d,
            vec![Mesh::Cube as u32, 0, 3, 0, Mesh::Sphere as u32, 192, 1, 0]
        );
    }

    #[test]
    fn a_frame_of_a_hundred_boxes_is_two_draws_and_sixteen_hundred_values() {
        // through frame(), so a frame that stopped batching would fail here
        let mut b = Batch::new();
        for i in 0..100 {
            b.ink(
                Mesh::Cube,
                &standing(v3(int(i), 0, 0), v3(ONE, ONE, ONE)),
                [ONE; 3],
                STYLE_LIT,
            );
        }
        let f = frame(b, &cam(V3::ZERO), &Display::default(), &Look::default());
        assert_eq!(f.instances.len(), 1600);
        assert_eq!(
            f.draws,
            vec![Mesh::Cube as u32, 0, 100, 0, Mesh::Cube as u32, 0, 100, 1]
        );
    }

    #[test]
    fn a_point_ahead_lands_mid_screen_and_one_behind_lands_nowhere() {
        let c = cam(v3(0, int(2), 0));
        let (x, y) = c.screen(ONE, v3(0, int(2), -int(10))).unwrap();
        assert!((x - int(50)).abs() < ONE && (y - int(50)).abs() < ONE, "{x} {y}");
        assert!(c.screen(ONE, v3(0, int(2), int(10))).is_none());
    }

    #[test]
    fn the_camera_matrix_carries_no_translation_so_a_far_scene_lands_where_a_near_one_does() {
        let far_eye = v3(int(3000), int(2), int(3000));
        let m = cam(far_eye).matrix(ONE).0;
        assert_eq!(&m[12..15], &[0, 0, m[14]][..3], "x and y translation are zero");
        assert_eq!((m[12], m[13]), (0, 0));
        // the same offset from the eye lands on the same spot, 3 km out or at home
        let near = cam(V3::ZERO).screen(ONE, v3(int(1), int(1), -int(5)));
        let far = cam(far_eye).screen(ONE, far_eye.add(v3(int(1), int(1), -int(5))));
        assert_eq!(near, far);
    }

    #[test]
    fn every_pass_has_a_state_and_only_the_tint_leaves_depth_alone() {
        let states = pass_states();
        let list = states.as_array().unwrap();
        assert_eq!(list.len(), Pass::ORDER.len());
        for (s, p) in list.iter().zip(Pass::ORDER) {
            assert_eq!(s["id"], p as u32);
            assert_eq!(s["depth_write"], p != Pass::Tint, "{p:?}");
            assert_eq!(s["blend"].is_null(), p != Pass::Tint, "{p:?}");
        }
        assert_eq!(list[Pass::Ink as usize]["cull"], "FRONT", "the inverted hull");
    }

    #[test]
    fn a_software_renderer_draws_half_as_many_pixels_each_way() {
        let mut d = Display::default();
        // 3840 × 2160 is 8 294 400 pixels; capped to 4 096 000 by
        // √(4 096 000 / 8 294 400) = 0.702 each way: 2695 × 1516
        assert_eq!(d.resize(1920, 1080, 200), (2695, 1516));
        assert_eq!(d.act("display.software", "true"), Ok((1920, 1080)));
        assert_eq!(d.act("display.software", "false"), Ok((2695, 1516)));
        assert_eq!(d.resize(1280, 720, 100), (1280, 720));
    }

    #[test]
    fn reduced_motion_stills_the_camera_shake_and_nothing_else() {
        let mut d = Display::default();
        assert_eq!(d.motion(ONE / 4), ONE / 4);
        d.act("display.reduced_motion", "true").unwrap();
        assert_eq!(d.motion(ONE / 4), 0);
        assert_eq!(
            d.resize(800, 600, 100),
            (800, 600),
            "the picture itself is unchanged"
        );
    }

    #[test]
    fn a_display_setting_that_is_not_true_or_false_is_refused() {
        let mut d = Display::default();
        assert!(d.act("display.software", "yes").is_err());
        assert!(d.act("display.size", "800 600").is_err());
        assert_eq!(d.act("display.size", "800 600 100"), Ok((800, 600)));
    }

    #[test]
    fn the_layout_counts_every_mesh_and_matches_the_value_sizes() {
        let l = layout();
        assert_eq!(l["vertex_counts"].as_array().unwrap().len(), Mesh::ALL.len());
        // a cube is 12 triangles, 36 vertices
        assert_eq!(l["vertex_counts"][Mesh::Cube as usize], 36);
        assert_eq!(l["instance_attributes"][3]["offset"], 48);
        assert_eq!(l["instance_attributes"][0]["stride"], 64);
        assert_eq!(l["mesh_attributes"][1]["offset"], 12);
    }
}
