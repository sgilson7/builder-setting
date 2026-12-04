//! The kit's sample scene: a ground, a few shapes, a see-through ring and a
//! camera that circles them. A project starts from this file and replaces the
//! scene with its own; `kits/3d/README.md` shows the shim and the page that
//! draw it. The camera's circling is motion the reader can turn off
//! (`display.reduced_motion`), and the core, not the page, keeps the time.

use crate::fx::{self, ONE};
use crate::geom::{deg, facing, int, v3, Affine, V3};
use crate::mesh::Mesh;
use crate::render3d::{
    boxed, frame, layout, standing, Batch, Camera, Display, Frame, Look, STYLE_GLOW, STYLE_LIT,
};
use serde_json::Value;

/// Microseconds for the camera to circle once.
pub const CIRCLE_US: i64 = 12_000_000;
/// The sky: red, green, blue, opacity in Q16.
pub const SKY: [i32; 4] = [ONE * 11 / 20, ONE * 3 / 4, ONE * 9 / 10, ONE];

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Sample3d {
    pub display: Display,
    pub look: Look,
    /// the camera's heading, `fx::TURN` units
    pub yaw: i32,
    last_us: Option<i64>,
}

impl Default for Sample3d {
    fn default() -> Self {
        Self::new()
    }
}

impl Sample3d {
    pub fn new() -> Sample3d {
        Sample3d {
            display: Display::default(),
            look: Look::default(),
            yaw: 0,
            last_us: None,
        }
    }

    /// The layout the page reads once (`render3d::layout`).
    pub fn layout(&self) -> Value {
        layout()
    }

    /// Time passes: the camera circles, unless the reader asked for less
    /// motion. The first call only sets the clock.
    pub fn advance(&mut self, now_us: i64) {
        let since = self.last_us.map_or(0, |t| (now_us - t).clamp(0, 1_000_000));
        self.last_us = Some(now_us);
        let turn = (since * fx::TURN as i64 / CIRCLE_US) as i32;
        self.yaw = (self.yaw + self.display.motion(turn)).rem_euclid(fx::TURN);
    }

    /// A display setting from the page (`render3d::Display::act`); the
    /// drawing buffer's size comes back.
    pub fn act(&mut self, name: &str, value: &str) -> Result<(i32, i32), String> {
        self.display.act(name, value)
    }

    /// `act` for the shim: `{"ok": [width, height]}` or `{"error": "..."}`.
    pub fn act_json(&mut self, name: &str, value: &str) -> String {
        match self.act(name, value) {
            Ok((w, h)) => serde_json::json!({"ok": [w, h]}).to_string(),
            Err(e) => serde_json::json!({ "error": e }).to_string(),
        }
    }

    pub fn camera(&self) -> Camera {
        let dist = int(9);
        let pitch = -deg(20);
        let fwd = facing(self.yaw, pitch);
        Camera {
            eye: v3(0, int(1), 0).sub(fwd.scale(dist)),
            fwd,
            fov: deg(55),
            near: ONE / 10,
            far: int(200),
        }
    }

    pub fn frame(&self) -> Frame {
        let mut b = Batch::new();
        let grass = [ONE * 2 / 5, ONE * 3 / 5, ONE / 4];
        b.plain(
            Mesh::Ground,
            &boxed(V3::ZERO, v3(int(16), ONE, int(16))),
            grass,
            STYLE_LIT,
        );
        let shapes = [
            (Mesh::Cube, v3(-int(2), 0, 0), [ONE * 9 / 10, ONE / 2, ONE / 4]),
            (Mesh::Sphere, v3(int(2), 0, 0), [ONE / 4, ONE / 2, ONE * 9 / 10]),
            (
                Mesh::Cone,
                v3(0, 0, -int(2)),
                [ONE * 9 / 10, ONE * 4 / 5, ONE / 5],
            ),
            (Mesh::Cyl, v3(0, 0, int(2)), [ONE * 3 / 5, ONE / 3, ONE * 4 / 5]),
        ];
        for (mesh, at, rgb) in shapes {
            b.ink(mesh, &standing(at, v3(ONE, ONE, ONE)), rgb, STYLE_LIT);
        }
        let lamp = Affine::translate(v3(0, int(2), 0)).then(&Affine::scale(v3(ONE / 2, ONE / 2, ONE / 2)));
        b.ink(Mesh::Octa, &lamp, [ONE, ONE * 9 / 10, ONE / 2], STYLE_GLOW);
        let ring = boxed(v3(0, ONE / 20, 0), v3(int(6), ONE / 10, int(6)));
        b.tint(Mesh::Ring, &ring, [ONE, ONE, ONE], ONE / 3);
        frame(b, &self.camera(), &self.display, &self.look)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::render3d::{Pass, DRAW_VALUES, INSTANCE_VALUES};

    #[test]
    fn the_sample_draws_seven_shapes_in_three_passes() {
        let f = Sample3d::new().frame();
        // ground, four shapes, the lamp and the ring
        assert_eq!(f.instances.len(), 7 * INSTANCE_VALUES);
        let passes: Vec<u32> = f.draws.chunks(DRAW_VALUES).map(|d| d[3]).collect();
        // fills: ground and five inked meshes; outlines: the five; the ring last
        assert_eq!(passes.iter().filter(|&&p| p == Pass::Solid as u32).count(), 6);
        assert_eq!(passes.iter().filter(|&&p| p == Pass::Ink as u32).count(), 5);
        assert_eq!(passes.last(), Some(&(Pass::Tint as u32)));
    }

    #[test]
    fn the_camera_circles_once_in_twelve_seconds() {
        let mut s = Sample3d::new();
        s.advance(0);
        s.advance(1_000_000);
        // one second of twelve: a twelfth of 65 536 is 5461
        assert_eq!(s.yaw, 5461);
        s.advance(1_000_000);
        assert_eq!(s.yaw, 5461, "no time, no turn");
    }

    #[test]
    fn under_reduced_motion_the_camera_holds_still() {
        let mut s = Sample3d::new();
        s.act("display.reduced_motion", "true").unwrap();
        s.advance(0);
        s.advance(1_000_000);
        assert_eq!(s.yaw, 0);
    }

    #[test]
    fn a_long_pause_turns_the_camera_by_at_most_a_second() {
        let mut s = Sample3d::new();
        s.advance(0);
        s.advance(60_000_000);
        assert_eq!(s.yaw, 5461);
    }

    #[test]
    fn the_lamp_is_in_view_from_every_heading() {
        let mut s = Sample3d::new();
        for yaw in [0, deg(90), deg(180), deg(270)] {
            s.yaw = yaw;
            let (x, y) = s.camera().screen(s.display.aspect(), v3(0, int(2), 0)).unwrap();
            assert!(
                (0..int(100)).contains(&x) && (0..int(100)).contains(&y),
                "{yaw}: {x} {y}"
            );
        }
    }
}
