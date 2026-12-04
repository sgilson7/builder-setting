// Append to crates/shim/src/lib.rs, inside the struct that holds the game
// (here `inner` holds a `controls_sample::ControlsSample`; a game holds its
// `controls::Pad` and forwards the same calls). The page's floats in -1..1
// become Q16, its 0 and 1 become false and true; nothing else happens here.

    pub fn key(&mut self, code: &str, down: bool) {
        self.inner.pad.key(code, down)
    }

    pub fn release(&mut self) {
        self.inner.pad.release_all()
    }

    pub fn pad(&mut self, buttons: Vec<u8>, axes: Vec<f32>, id: &str) {
        let one = tool_core::fx::ONE as f32;
        self.inner.pad.pad(
            buttons.into_iter().map(|b| b != 0).collect(),
            axes.into_iter().map(|a| (a * one) as i32).collect(),
            id,
        )
    }
