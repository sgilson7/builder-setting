//! Keys, mouse buttons and game controllers, turned into the same actions.
//!
//! The page reports what is pressed: a key's code, a mouse button, and each
//! display frame the first standard-mapped controller's buttons and sticks.
//! It never says what they do. `data/controls.json` maps each to an action by
//! name, and the core turns actions into input bits, sticks into movement
//! with a dead zone, and the last device used into the button names prompts
//! show. Rumbles are asked for by name and ranked, so a weak one never cuts a
//! strong one short; the page plays them from `data/haptics.json`.
//!
//! Ported from the author's Chum May Cry (`game.rs`: `pad`, `bits`, `input`,
//! `pad_kind`, `nav_step`; `world.rs`: `rumble`), which a scripted DualSense
//! plays through in its browser check. Builds on the realtime kit's `fx.rs`
//! and its fixed tick: call `ticked()` once a frame has run its ticks.

use crate::fx::{self, ONE};
use serde::Deserialize;
use std::collections::{BTreeMap, BTreeSet};

/// What `data/controls.json` holds.
#[derive(Debug, Clone, Deserialize, PartialEq, Eq)]
pub struct Controls {
    /// the game's actions, in bit order: the first is bit 0
    pub actions: Vec<String>,
    /// a key's `code` (`KeyW`, `Space`) or `Mouse0`..`Mouse2`, to an action
    pub keys: BTreeMap<String, String>,
    /// a standard-mapping button index ("0" is A or Cross), to an action
    pub pad: BTreeMap<String, String>,
    /// a stick nearer the middle than this, in percent, counts as still
    pub dead_zone_pct: i32,
    /// degrees the right stick turns the view each tick when pushed fully
    pub stick_look_deg: i32,
    /// the button names prompts show, by device: "keyboard", "xbox", "playstation"
    pub glyphs: BTreeMap<String, BTreeMap<String, String>>,
}

/// A rumble's place and length (`data/haptics.json`'s `rank` and `ticks`;
/// the page reads the envelope, its duration and magnitudes, itself).
#[derive(Debug, Clone, Copy, Deserialize, PartialEq, Eq)]
pub struct RumbleSpec {
    pub rank: u32,
    pub ticks: u32,
}

/// The rumbles in `data/haptics.json`, by name; keys starting `_` are notes.
pub fn rumble_specs(json: &str) -> Result<BTreeMap<String, RumbleSpec>, String> {
    let all: BTreeMap<String, serde_json::Value> =
        serde_json::from_str(json).map_err(|e| format!("data/haptics.json: {e}"))?;
    all.into_iter()
        .filter(|(k, _)| !k.starts_with('_'))
        .map(|(k, v)| {
            serde_json::from_value(v)
                .map(|s| (k.clone(), s))
                .map_err(|e| format!("data/haptics.json: {k}: {e}"))
        })
        .collect()
}

/// Which kind of controller an id names: Sony's vendor id or name means the
/// PlayStation buttons; any other standard-mapped pad gets Xbox's.
pub fn pad_kind(id: &str) -> &'static str {
    let l = id.to_ascii_lowercase();
    if l.contains("054c") || l.contains("dualsense") || l.contains("dualshock") || l.contains("playstation") {
        "playstation"
    } else {
        "xbox"
    }
}

/// One frame's input for the game: the action bits, the left stick as
/// movement and the right stick as a turn of the view, all after the dead
/// zone. Q16; x right, z forward, a positive yaw turns left.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct Input {
    pub bits: u32,
    pub move_x: i32,
    pub move_z: i32,
    pub look_yaw: i32,
    pub look_pitch: i32,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Pad {
    pub controls: Controls,
    keys: BTreeSet<String>,
    tapped: BTreeSet<String>,
    buttons: Vec<bool>,
    pad_tapped: Vec<bool>,
    axes: Vec<i32>,
    /// the device last used: "keyboard", "xbox" or "playstation"
    pub device: &'static str,
    rumble_until: u32,
    rumble_rank: u32,
    menu_stick: i32,
}

impl Pad {
    pub fn new(controls: Controls) -> Pad {
        Pad {
            controls,
            keys: BTreeSet::new(),
            tapped: BTreeSet::new(),
            buttons: Vec::new(),
            pad_tapped: Vec::new(),
            axes: Vec::new(),
            device: "keyboard",
            rumble_until: 0,
            rumble_rank: 0,
            menu_stick: 0,
        }
    }

    /// The bit of an action, or 0 for a name the game doesn't have.
    pub fn bit(&self, action: &str) -> u32 {
        self.controls
            .actions
            .iter()
            .position(|a| a == action)
            .map_or(0, |i| 1 << i)
    }

    /// A key or mouse button went down or up. A press released before the
    /// next tick still counts once (it stays tapped until `ticked`).
    pub fn key(&mut self, code: &str, down: bool) {
        if down {
            self.keys.insert(code.to_string());
            self.tapped.insert(code.to_string());
            self.device = "keyboard";
        } else {
            self.keys.remove(code);
        }
    }

    /// Every key and mouse button up: the tab lost focus, so their key-ups
    /// will never come.
    pub fn release_all(&mut self) {
        self.keys.clear();
    }

    /// A standard-mapped controller's buttons (pressed or not) and axes (Q16,
    /// −1 to 1). The device changes only when something on it is used, so a
    /// controller left on the desk doesn't take the prompts from the keyboard.
    pub fn pad(&mut self, buttons: Vec<bool>, axes: Vec<i32>, id: &str) {
        if buttons.iter().any(|b| *b) || axes.iter().any(|a| a.abs() > ONE / 2) {
            self.device = pad_kind(id);
        }
        let n = buttons.len().max(self.pad_tapped.len());
        let mut tapped = vec![false; n];
        for (i, b) in buttons.iter().enumerate() {
            let was = self.buttons.get(i).copied().unwrap_or(false);
            tapped[i] = (*b && !was) || self.pad_tapped.get(i).copied().unwrap_or(false);
        }
        self.pad_tapped = tapped;
        self.buttons = buttons;
        self.axes = axes;
    }

    /// Call once a frame has run at least one tick: the taps are spent.
    pub fn ticked(&mut self) {
        self.tapped.clear();
        self.pad_tapped.clear();
    }

    fn dead(&self, v: i32) -> i32 {
        if v.abs() < ONE * self.controls.dead_zone_pct / 100 {
            0
        } else {
            v
        }
    }

    fn axis(&self, i: usize) -> i32 {
        self.dead(self.axes.get(i).copied().unwrap_or(0))
    }

    /// The action bits held or tapped since the last tick, from every device.
    pub fn bits(&self) -> u32 {
        let mut b = 0;
        for k in self.keys.iter().chain(self.tapped.iter()) {
            if let Some(a) = self.controls.keys.get(k) {
                b |= self.bit(a);
            }
        }
        for (i, on) in self.buttons.iter().enumerate() {
            if *on || self.pad_tapped.get(i).copied().unwrap_or(false) {
                if let Some(a) = self.controls.pad.get(&i.to_string()) {
                    b |= self.bit(a);
                }
            }
        }
        b
    }

    /// The frame's input. Standard mapping: axes 0 and 1 are the left stick
    /// (down is +1, so forward is −axis 1), 2 and 3 the right.
    pub fn input(&self) -> Input {
        let look = self.controls.stick_look_deg * fx::TURN / 360;
        Input {
            bits: self.bits(),
            move_x: self.axis(0),
            move_z: -self.axis(1),
            look_yaw: -fx::mul(self.axis(2), look),
            look_pitch: -fx::mul(self.axis(3), look),
        }
    }

    /// The name a prompt shows for an action on the device in use: "Square"
    /// on a DualSense, "X" on an Xbox pad, "Left click" on a keyboard.
    pub fn prompt(&self, action: &str) -> String {
        self.controls
            .glyphs
            .get(self.device)
            .and_then(|g| g.get(action))
            .cloned()
            .unwrap_or_else(|| action.to_string())
    }

    /// A move through a menu by d-pad, arrow keys or the left stick: −1 up or
    /// left, 1 down or right, 0 none. A stick counts once each time it
    /// crosses half way, so holding it doesn't race through the list.
    /// `back` and `on` are the bits that step back and forward.
    pub fn nav_step(&mut self, pressed: u32, back: u32, on: u32) -> i32 {
        let half = ONE / 2;
        let (x, z) = (self.axis(0), -self.axis(1));
        let dir = if z > half || x < -half {
            -1
        } else if z < -half || x > half {
            1
        } else {
            0
        };
        let pushed = if dir != 0 && dir != self.menu_stick {
            dir
        } else {
            0
        };
        self.menu_stick = dir;
        if pressed & back != 0 || pushed < 0 {
            -1
        } else if pressed & on != 0 || pushed > 0 {
            1
        } else {
            0
        }
    }

    /// Asks for a rumble at `tick`. It plays unless a stronger one is still
    /// running; the name comes back for the page's events, or `None`.
    pub fn rumble(&mut self, spec: RumbleSpec, name: &str, tick: u32) -> Option<String> {
        if tick < self.rumble_until && spec.rank < self.rumble_rank {
            return None;
        }
        self.rumble_rank = spec.rank;
        self.rumble_until = tick + spec.ticks;
        Some(name.to_string())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn controls() -> Controls {
        let c = r#"{
          "actions": ["jump", "light", "heavy", "back", "on"],
          "keys": {"Space": "jump", "Mouse0": "light", "KeyK": "heavy", "ArrowUp": "back", "ArrowDown": "on"},
          "pad": {"0": "jump", "2": "light", "3": "heavy", "12": "back", "13": "on"},
          "dead_zone_pct": 18,
          "stick_look_deg": 3,
          "glyphs": {"keyboard": {"light": "Left click"}, "xbox": {"light": "X"}, "playstation": {"light": "Square"}}
        }"#;
        serde_json::from_str(c).unwrap()
    }

    fn press(i: usize) -> Vec<bool> {
        let mut b = vec![false; 17];
        b[i] = true;
        b
    }

    #[test]
    fn the_kit_data_files_load() {
        let c: Controls = serde_json::from_str(include_str!("../../../data/controls.json")).unwrap();
        let p = Pad::new(c);
        // every mapped action is one the game has
        for a in p.controls.keys.values().chain(p.controls.pad.values()) {
            assert_ne!(p.bit(a), 0, "{a} is mapped and not in actions");
        }
        let r = rumble_specs(include_str!("../../../data/haptics.json")).unwrap();
        assert_eq!(r["boom"], RumbleSpec { rank: 3, ticks: 14 });
        assert!(!r.contains_key("_about"));
    }

    #[test]
    fn a_pad_is_known_by_its_id() {
        assert_eq!(pad_kind("054c-0ce6-DualSense Wireless Controller"), "playstation");
        assert_eq!(
            pad_kind("Xbox Wireless Controller (STANDARD GAMEPAD Vendor: 045e)"),
            "xbox"
        );
        assert_eq!(
            pad_kind("8BitDo Pro 2"),
            "xbox",
            "an unknown pad gets Xbox's names"
        );
    }

    #[test]
    fn pad_buttons_and_keys_set_the_same_actions() {
        let mut p = Pad::new(controls());
        p.pad(press(2), vec![0; 4], "054c DualSense");
        assert_eq!(p.bits(), p.bit("light"));
        assert_eq!(p.device, "playstation");
        let mut k = Pad::new(controls());
        k.key("Mouse0", true);
        assert_eq!(k.bits(), p.bits());
        assert_eq!(p.bit("teleport"), 0, "an action the game lacks sets nothing");
    }

    #[test]
    fn a_tap_between_ticks_counts_once() {
        let mut p = Pad::new(controls());
        // pressed and let go before a tick ran: two pad reports in one frame
        p.pad(press(0), vec![0; 4], "xbox");
        p.pad(vec![false; 17], vec![0; 4], "xbox");
        assert_eq!(p.bits(), p.bit("jump"), "the tap survives the release");
        p.ticked();
        assert_eq!(p.bits(), 0, "and is spent once a tick runs");
        p.key("Space", true);
        p.key("Space", false);
        assert_eq!(p.bits(), p.bit("jump"));
    }

    #[test]
    fn keys_held_when_the_tab_loses_focus_are_let_go() {
        let mut p = Pad::new(controls());
        p.key("KeyK", true);
        p.ticked();
        assert_eq!(p.bits(), p.bit("heavy"));
        p.release_all();
        assert_eq!(p.bits(), 0);
    }

    #[test]
    fn a_stick_inside_the_dead_zone_is_still() {
        let mut p = Pad::new(controls());
        // 18 % of 65 536 is 11 796: 11 000 is inside, 12 000 outside
        p.pad(vec![false; 17], vec![11_000, -12_000, 0, 0], "xbox");
        let i = p.input();
        assert_eq!((i.move_x, i.move_z), (0, 12_000), "up on the stick is forward");
    }

    #[test]
    fn the_right_stick_turns_the_view_by_its_degrees_a_tick() {
        let mut p = Pad::new(controls());
        // fully right: 3° of 65 536 to a turn is 546, a turn to the right is negative yaw
        p.pad(vec![false; 17], vec![0, 0, ONE, 0], "xbox");
        assert_eq!(p.input().look_yaw, -546);
    }

    #[test]
    fn a_pad_left_on_the_desk_does_not_take_the_prompts() {
        let mut p = Pad::new(controls());
        p.key("Mouse0", true);
        p.pad(vec![false; 17], vec![ONE / 10, 0, 0, 0], "054c DualSense");
        assert_eq!(p.device, "keyboard");
        assert_eq!(p.prompt("light"), "Left click");
        p.pad(press(3), vec![0; 4], "054c DualSense");
        assert_eq!(p.prompt("light"), "Square");
        assert_eq!(p.prompt("unnamed"), "unnamed");
    }

    #[test]
    fn holding_the_stick_moves_through_a_menu_once() {
        let mut p = Pad::new(controls());
        let (back, on) = (p.bit("back"), p.bit("on"));
        p.pad(vec![false; 17], vec![0, ONE, 0, 0], "xbox"); // pushed down
        assert_eq!(p.nav_step(0, back, on), 1);
        assert_eq!(p.nav_step(0, back, on), 0, "still held: no second move");
        p.pad(vec![false; 17], vec![0, 0, 0, 0], "xbox");
        assert_eq!(p.nav_step(0, back, on), 0);
        p.pad(vec![false; 17], vec![0, -ONE, 0, 0], "xbox"); // pushed up
        assert_eq!(p.nav_step(0, back, on), -1);
        assert_eq!(p.nav_step(back, back, on), -1, "the d-pad steps too");
    }

    #[test]
    fn a_weak_rumble_never_cuts_a_strong_one_short() {
        let mut p = Pad::new(controls());
        let (light, heavy) = (
            RumbleSpec { rank: 1, ticks: 4 },
            RumbleSpec { rank: 3, ticks: 14 },
        );
        assert_eq!(p.rumble(heavy, "launcher_hit", 100), Some("launcher_hit".into()));
        assert_eq!(
            p.rumble(light, "light_hit", 105),
            None,
            "the strong one runs to tick 114"
        );
        assert_eq!(p.rumble(light, "light_hit", 114), Some("light_hit".into()));
        assert_eq!(
            p.rumble(heavy, "launcher_hit", 115),
            Some("launcher_hit".into()),
            "stronger cuts in"
        );
    }
}
