//! The controllers kit's sample: a prompt that names the button for the
//! device in use, and two buttons that rumble. A project starts from this
//! file and replaces it with its own game's use of `controls::Pad`.

use crate::controls::{rumble_specs, Controls, Input, Pad, RumbleSpec};
use serde::Deserialize;
use std::collections::BTreeMap;

#[derive(Debug, Clone, Deserialize, PartialEq, Eq)]
pub struct Words {
    /// the prompt, with `{use}` and `{jump}` for the device's button names
    pub prompt: String,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ControlsSample {
    pub pad: Pad,
    rumbles: BTreeMap<String, RumbleSpec>,
    words: Words,
    tick: u32,
    prev: u32,
    events: Vec<String>,
    /// how many times the bell has rung
    pub rings: u32,
}

impl ControlsSample {
    /// From the texts of data/controls.json, data/haptics.json and
    /// data/controls_sample.json.
    pub fn new(controls: &str, haptics: &str, words: &str) -> Result<ControlsSample, String> {
        let c: Controls = serde_json::from_str(controls).map_err(|e| format!("data/controls.json: {e}"))?;
        let w: Words = serde_json::from_str(words).map_err(|e| format!("data/controls_sample.json: {e}"))?;
        Ok(ControlsSample {
            pad: Pad::new(c),
            rumbles: rumble_specs(haptics)?,
            words: w,
            tick: 0,
            prev: 0,
            events: Vec::new(),
            rings: 0,
        })
    }

    /// One tick: "use" rings the bell with a bump, "jump" with a boom.
    pub fn step(&mut self) -> Input {
        let input = self.pad.input();
        let pressed = input.bits & !self.prev;
        self.prev = input.bits;
        for (action, rumble) in [("use", "bump"), ("jump", "boom")] {
            if pressed & self.pad.bit(action) != 0 {
                self.rings += 1;
                if let Some(spec) = self.rumbles.get(rumble).copied() {
                    if let Some(name) = self.pad.rumble(spec, rumble, self.tick) {
                        self.events.push(name);
                    }
                }
            }
        }
        self.tick += 1;
        self.pad.ticked();
        input
    }

    /// The prompt with the device's own button names.
    pub fn prompt(&self) -> String {
        self.words
            .prompt
            .replace("{use}", &self.pad.prompt("use"))
            .replace("{jump}", &self.pad.prompt("jump"))
    }

    /// The rumbles asked for since the page last asked.
    pub fn take_events(&mut self) -> Vec<String> {
        std::mem::take(&mut self.events)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample() -> ControlsSample {
        ControlsSample::new(
            include_str!("../../../data/controls.json"),
            include_str!("../../../data/haptics.json"),
            include_str!("../../../data/controls_sample.json"),
        )
        .unwrap()
    }

    fn pressed(i: usize) -> Vec<bool> {
        let mut b = vec![false; 17];
        b[i] = true;
        b
    }

    #[test]
    fn the_prompt_names_the_button_on_the_device_in_use() {
        let mut s = sample();
        assert_eq!(s.prompt(), "Press E to ring the bell, or Space for a big ring.");
        s.pad.pad(pressed(2), vec![0; 4], "054c DualSense");
        assert_eq!(
            s.prompt(),
            "Press Square to ring the bell, or Cross for a big ring."
        );
        s.pad.pad(pressed(2), vec![0; 4], "Xbox Wireless Controller");
        assert_eq!(s.prompt(), "Press X to ring the bell, or A for a big ring.");
    }

    #[test]
    fn square_rings_once_with_a_bump_however_long_it_is_held() {
        let mut s = sample();
        s.pad.pad(pressed(2), vec![0; 4], "054c DualSense");
        s.step();
        s.pad.pad(pressed(2), vec![0; 4], "054c DualSense");
        s.step();
        assert_eq!(s.rings, 1);
        assert_eq!(s.take_events(), vec!["bump".to_string()]);
        assert!(s.take_events().is_empty());
    }

    #[test]
    fn a_boom_is_not_cut_short_by_a_bump() {
        let mut s = sample();
        s.pad.pad(pressed(0), vec![0; 4], "xbox");
        s.step();
        s.pad.pad(pressed(2), vec![0; 4], "xbox");
        s.step();
        assert_eq!(s.rings, 2, "both rang");
        assert_eq!(s.take_events(), vec!["boom".to_string()], "only the boom rumbled");
    }
}
