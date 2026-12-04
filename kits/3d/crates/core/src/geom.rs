//! Vectors, turns, affine transforms and the projection, all in Q16.16
//! metres, on the realtime kit's `fx.rs` (copy that kit first).
//!
//! Ported from the author's CHUMWORLD `geom.rs`, which came from Long Time
//! Comin', whose projection is Iron Vector's: in i64, so a far plane
//! kilometres away does not overflow.
//!
//! Conventions:
//!
//! - y is up and the world is right-handed: x runs east, z runs south.
//! - A heading (`yaw`) of zero faces −z, as an OpenGL camera does. Positive
//!   yaw turns left (counter-clockwise seen from above); positive pitch looks
//!   up. Angles are `fx::TURN` units to a circle; `deg` makes one from degrees.

use crate::fx::{self, ONE};

/// An angle of `d` degrees in `fx::TURN` units.
pub const fn deg(d: i32) -> i32 {
    d * fx::TURN / 360
}

/// `n` whole units in Q16.
pub const fn int(n: i32) -> i32 {
    fx::from_int(n)
}

/// `a + (b − a)·t`, all Q16.
pub fn lerp(a: i32, b: i32, t: i32) -> i32 {
    a + fx::mul(b - a, t)
}

/// The square root of a whole number, rounded down (Newton's method).
pub fn isqrt_u64(n: u64) -> u64 {
    if n < 2 {
        return n;
    }
    let mut x = n;
    let mut y = x.div_ceil(2);
    while y < x {
        x = y;
        y = (x + n / x) / 2;
    }
    x
}

/// An angle wrapped into [−half a turn, half a turn).
pub fn wrap(a: i32) -> i32 {
    (a.wrapping_add(fx::HALF_TURN)).rem_euclid(fx::TURN) - fx::HALF_TURN
}

/// The angle of (x, y), in `fx::TURN` units from +x, counter-clockwise; 0 for
/// (0, 0). The octant approximation is within about a fifth of a degree.
pub fn atan2(y: i32, x: i32) -> i32 {
    if x == 0 && y == 0 {
        return 0;
    }
    let (ax, ay) = (x.unsigned_abs() as i64, y.unsigned_abs() as i64);
    let one = ONE as i64;
    // 2π in Q16 is 411 774.8; π/4 is 51 472; 0.273 is 17 891
    let two_pi = 411_775i64;
    let octant = |z: i64| -> i64 {
        let rad = (51_472 * z + (17_891 * ((z * (one - z)) >> fx::SHIFT))) >> fx::SHIFT;
        rad * fx::TURN as i64 / two_pi
    };
    let a = if ax >= ay {
        octant((ay << fx::SHIFT) / ax)
    } else {
        fx::QUARTER_TURN as i64 - octant((ax << fx::SHIFT) / ay)
    } as i32;
    let full = match (x >= 0, y >= 0) {
        (true, true) => a,
        (false, true) => fx::HALF_TURN - a,
        (false, false) => fx::HALF_TURN + a,
        (true, false) => fx::TURN - a,
    };
    full.rem_euclid(fx::TURN)
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Default, PartialOrd, Ord)]
pub struct V3 {
    pub x: i32,
    pub y: i32,
    pub z: i32,
}

pub const fn v3(x: i32, y: i32, z: i32) -> V3 {
    V3 { x, y, z }
}

// Named methods rather than operator traits: every call site reads as the
// fixed-point operation it is, and none needs a trait import.
#[allow(clippy::should_implement_trait, clippy::len_without_is_empty)]
impl V3 {
    pub const ZERO: V3 = v3(0, 0, 0);
    pub const UP: V3 = v3(0, ONE, 0);

    pub fn add(self, o: V3) -> V3 {
        v3(self.x + o.x, self.y + o.y, self.z + o.z)
    }
    pub fn sub(self, o: V3) -> V3 {
        v3(self.x - o.x, self.y - o.y, self.z - o.z)
    }
    pub fn scale(self, s: i32) -> V3 {
        v3(fx::mul(self.x, s), fx::mul(self.y, s), fx::mul(self.z, s))
    }
    pub fn neg(self) -> V3 {
        v3(-self.x, -self.y, -self.z)
    }
    pub fn dot(self, o: V3) -> i32 {
        ((self.x as i64 * o.x as i64 + self.y as i64 * o.y as i64 + self.z as i64 * o.z as i64) >> fx::SHIFT)
            as i32
    }
    pub fn cross(self, o: V3) -> V3 {
        v3(
            fx::mul(self.y, o.z) - fx::mul(self.z, o.y),
            fx::mul(self.z, o.x) - fx::mul(self.x, o.z),
            fx::mul(self.x, o.y) - fx::mul(self.y, o.x),
        )
    }
    /// The length, in u64 so any three Q16 components square and add
    /// without overflow (3 × 2⁶² is under 2⁶⁴).
    pub fn len(self) -> i32 {
        let (x, y, z) = (
            self.x.unsigned_abs() as u64,
            self.y.unsigned_abs() as u64,
            self.z.unsigned_abs() as u64,
        );
        isqrt_u64(x * x + y * y + z * z).min(i32::MAX as u64) as i32
    }
    /// The unit vector, or zero for a zero vector.
    pub fn norm(self) -> V3 {
        let l = self.len();
        if l == 0 {
            return V3::ZERO;
        }
        v3(fx::div(self.x, l), fx::div(self.y, l), fx::div(self.z, l))
    }
    pub fn lerp(self, o: V3, t: i32) -> V3 {
        v3(lerp(self.x, o.x, t), lerp(self.y, o.y, t), lerp(self.z, o.z, t))
    }
    pub fn dist(self, o: V3) -> i32 {
        self.sub(o).len()
    }
}

/// The unit vector a heading and pitch face.
pub fn facing(yaw: i32, pitch: i32) -> V3 {
    let cp = fx::cos(pitch);
    v3(
        -fx::mul(fx::sin(yaw), cp),
        fx::sin(pitch),
        -fx::mul(fx::cos(yaw), cp),
    )
}

/// The flat unit vector to the right of a heading.
pub fn right_of(yaw: i32) -> V3 {
    v3(fx::cos(yaw), 0, -fx::sin(yaw))
}

/// The heading of a flat direction (y ignored); 0 for no direction.
pub fn yaw_of(d: V3) -> i32 {
    atan2(-d.x, -d.z)
}

/// A 3×3 linear part (columns) and a translation: what one drawn shape needs.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Affine {
    pub c0: V3,
    pub c1: V3,
    pub c2: V3,
    pub t: V3,
}

impl Affine {
    pub const IDENTITY: Affine = Affine {
        c0: v3(ONE, 0, 0),
        c1: v3(0, ONE, 0),
        c2: v3(0, 0, ONE),
        t: V3::ZERO,
    };

    pub fn translate(t: V3) -> Affine {
        Affine {
            t,
            ..Affine::IDENTITY
        }
    }
    pub fn scale(s: V3) -> Affine {
        Affine {
            c0: v3(s.x, 0, 0),
            c1: v3(0, s.y, 0),
            c2: v3(0, 0, s.z),
            t: V3::ZERO,
        }
    }
    /// A turn about the vertical: what faced heading 0 faces heading `a`.
    pub fn rot_y(a: i32) -> Affine {
        let (s, c) = (fx::sin(a), fx::cos(a));
        Affine {
            c0: v3(c, 0, -s),
            c1: v3(0, ONE, 0),
            c2: v3(s, 0, c),
            t: V3::ZERO,
        }
    }
    pub fn rot_x(a: i32) -> Affine {
        let (s, c) = (fx::sin(a), fx::cos(a));
        Affine {
            c0: v3(ONE, 0, 0),
            c1: v3(0, c, s),
            c2: v3(0, -s, c),
            t: V3::ZERO,
        }
    }
    /// A basis whose −z axis points along `dir` (a unit vector), for things
    /// that face where they move.
    pub fn looking(dir: V3) -> Affine {
        let back = dir.neg();
        let helper = if back.y.abs() > ONE - ONE / 16 {
            v3(ONE, 0, 0)
        } else {
            V3::UP
        };
        let x = helper.cross(back).norm();
        let y = back.cross(x);
        Affine {
            c0: x,
            c1: y,
            c2: back,
            t: V3::ZERO,
        }
    }
    pub fn apply(&self, p: V3) -> V3 {
        self.apply_dir(p).add(self.t)
    }
    pub fn apply_dir(&self, d: V3) -> V3 {
        self.c0.scale(d.x).add(self.c1.scale(d.y)).add(self.c2.scale(d.z))
    }
    /// `self * o`: apply `o` first, then `self`.
    pub fn then(&self, o: &Affine) -> Affine {
        Affine {
            c0: self.apply_dir(o.c0),
            c1: self.apply_dir(o.c1),
            c2: self.apply_dir(o.c2),
            t: self.apply(o.t),
        }
    }
}

/// A 4×4 matrix, column-major, as WebGL reads it.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Mat4(pub [i32; 16]);

impl Mat4 {
    pub fn mul(&self, o: &Mat4) -> Mat4 {
        let mut m = [0i32; 16];
        for col in 0..4 {
            for row in 0..4 {
                let mut s: i64 = 0;
                for k in 0..4 {
                    s += self.0[k * 4 + row] as i64 * o.0[col * 4 + k] as i64;
                }
                m[col * 4 + row] = (s >> fx::SHIFT) as i32;
            }
        }
        Mat4(m)
    }

    /// Perspective projection. `fov` is the vertical field of view in angle
    /// units; `aspect` is width over height in Q16; `near` and `far` are in
    /// Q16 metres.
    pub fn perspective(fov: i32, aspect: i32, near: i32, far: i32) -> Mat4 {
        let f = fx::div(fx::cos(fov / 2), fx::sin(fov / 2));
        let mut m = [0i32; 16];
        m[0] = fx::div(f, aspect);
        m[5] = f;
        // in i64: at kilometre ranges far + near and 2·far·near overflow an i32
        let (n, fr) = (near as i64, far as i64);
        m[10] = (((fr + n) << fx::SHIFT) / (n - fr)) as i32;
        m[11] = -ONE;
        m[14] = (((2 * fr * n) >> fx::SHIFT << fx::SHIFT) / (n - fr)) as i32;
        Mat4(m)
    }

    /// The view matrix of a camera at `eye` looking along `fwd` with `up`
    /// roughly up; both unit vectors.
    pub fn look(eye: V3, fwd: V3, up: V3) -> Mat4 {
        let s = fwd.cross(up).norm();
        let u = s.cross(fwd);
        Mat4([
            s.x,
            u.x,
            -fwd.x,
            0,
            s.y,
            u.y,
            -fwd.y,
            0,
            s.z,
            u.z,
            -fwd.z,
            0,
            -s.dot(eye),
            -u.dot(eye),
            fwd.dot(eye),
            ONE,
        ])
    }

    /// Clip-space coordinates `(x, y, z, w)` of a world point.
    pub fn project(&self, p: V3) -> [i32; 4] {
        let mut out = [0i32; 4];
        for (row, o) in out.iter_mut().enumerate() {
            let s = self.0[row] as i64 * p.x as i64
                + self.0[4 + row] as i64 * p.y as i64
                + self.0[8 + row] as i64 * p.z as i64
                + ((self.0[12 + row] as i64) << fx::SHIFT);
            *o = (s >> fx::SHIFT) as i32;
        }
        out
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn near(a: V3, b: V3, tol: i32) -> bool {
        (a.x - b.x).abs() <= tol && (a.y - b.y).abs() <= tol && (a.z - b.z).abs() <= tol
    }

    #[test]
    fn heading_zero_faces_minus_z_and_right_is_plus_x() {
        assert!(near(facing(0, 0), v3(0, 0, -ONE), 2));
        assert!(near(right_of(0), v3(ONE, 0, 0), 2));
        // a quarter turn left faces −x
        assert!(near(facing(fx::QUARTER_TURN, 0), v3(-ONE, 0, 0), 2));
        // right is forward × up
        let f = facing(deg(37), 0);
        assert!(near(f.cross(V3::UP), right_of(deg(37)), 4));
    }

    #[test]
    fn rotation_about_y_turns_forward_the_way_facing_does() {
        let r = Affine::rot_y(deg(70));
        assert!(near(r.apply_dir(v3(0, 0, -ONE)), facing(deg(70), 0), 3));
        let p = Affine::rot_x(deg(20));
        assert!(near(p.apply_dir(v3(0, 0, -ONE)), facing(0, deg(20)), 3));
    }

    #[test]
    fn yaw_of_inverts_facing() {
        for y in [deg(10), deg(100), deg(200), deg(300)] {
            let back = yaw_of(facing(y, 0));
            assert!(wrap(back - y).abs() <= deg(1) / 2, "{y} {back}");
        }
    }

    #[test]
    fn atan2_of_the_axes_and_the_diagonal() {
        assert_eq!(atan2(0, ONE), 0);
        assert_eq!(atan2(ONE, 0), fx::QUARTER_TURN);
        assert_eq!(atan2(0, -ONE), fx::HALF_TURN);
        // 45° is an eighth of a turn, 8192; the octant formula gives π/4 exactly
        assert!((atan2(ONE, ONE) - fx::TURN / 8).abs() <= 2, "{}", atan2(ONE, ONE));
    }

    #[test]
    fn a_point_ahead_of_the_camera_lands_in_the_clip_volume_and_one_behind_does_not() {
        let eye = v3(int(10), int(5), int(20));
        let fwd = facing(deg(30), 0);
        let vp = Mat4::perspective(deg(60), fx::ratio(16, 9), ONE * 2 / 5, int(128)).mul(&Mat4::look(
            eye,
            fwd,
            V3::UP,
        ));
        let ahead = eye.add(fwd.scale(int(50)));
        let [x, y, z, w] = vp.project(ahead);
        assert!(
            w > 0 && x.abs() < w / 64 && y.abs() < w / 64 && z.abs() < w,
            "{x} {y} {z} {w}"
        );
        let behind = eye.sub(fwd.scale(int(50)));
        assert!(vp.project(behind)[3] < 0);
    }

    #[test]
    fn a_point_at_the_top_edge_of_the_view_lands_at_the_top_of_clip_space() {
        // fov 90°: half of it is 45°, so a point 10 m ahead and 10 m up sits on
        // the top edge, where y / w = 1
        let vp = Mat4::perspective(deg(90), ONE, ONE / 10, int(100)).mul(&Mat4::look(
            V3::ZERO,
            v3(0, 0, -ONE),
            V3::UP,
        ));
        let [_, y, _, w] = vp.project(v3(0, int(10), -int(10)));
        assert!((fx::div(y, w) - ONE).abs() < ONE / 100, "{y} {w}");
    }

    #[test]
    fn a_far_plane_sixteen_kilometres_away_does_not_overflow() {
        let p = Mat4::perspective(deg(60), ONE, ONE * 2 / 5, int(16_000));
        // (far + near) / (near − far) = −16 000.4 / 15 999.6 = −1.000 05, and
        // 2·far·near / (near − far) = −12 800 / 15 999.6 = −0.800 02
        assert!((p.0[10] + ONE).abs() < 16, "{}", p.0[10]);
        assert!((p.0[14] + ONE * 4 / 5).abs() < 16, "{}", p.0[14]);
    }

    #[test]
    fn looking_points_minus_z_along_the_direction() {
        let d = v3(ONE / 2, ONE / 2, -46_341).norm();
        let b = Affine::looking(d);
        assert!(near(b.apply_dir(v3(0, 0, -ONE)), d, 8));
        let up = Affine::looking(V3::UP);
        assert!(near(up.apply_dir(v3(0, 0, -ONE)), V3::UP, 8));
    }

    #[test]
    fn the_square_root_of_a_square_is_exact() {
        assert_eq!(isqrt_u64(0), 0);
        assert_eq!(isqrt_u64(144), 12);
        assert_eq!(isqrt_u64(145), 12);
        // 3-4-5 in metres
        assert_eq!(v3(int(3), int(4), 0).len(), int(5));
    }
}
