// Append to crates/shim/src/lib.rs. Each method forwards one call into the
// core; the only work here is turning the page's numbers (CSS pixels, a pixel
// ratio, milliseconds) into the core's whole units and the sky's Q16 into the
// floats WebGL's clear colour takes. Rename Sample3d to the project's scene.

#[wasm_bindgen]
pub struct Scene3d {
    inner: tool_core::sample3d::Sample3d,
    frame: tool_core::render3d::Frame,
}

#[wasm_bindgen]
impl Scene3d {
    // named `create`, not `new`, so clippy asks for no `impl Default for`,
    // which the shim scan would read as a loop
    #[wasm_bindgen(constructor)]
    pub fn create() -> Scene3d {
        let inner = tool_core::sample3d::Sample3d::new();
        Scene3d {
            frame: inner.frame(),
            inner,
        }
    }

    pub fn layout(&self) -> String {
        self.inner.layout().to_string()
    }

    pub fn mesh(&self, index: usize) -> Vec<i32> {
        tool_core::render3d::mesh_values(index)
    }

    pub fn act(&mut self, name: &str, value: &str) -> String {
        self.inner.act_json(name, value)
    }

    /// CSS pixels and the device pixel ratio in; the core works in whole
    /// pixels and percent.
    pub fn resize(&mut self, css_w: f64, css_h: f64, dpr: f64) -> String {
        let size = format!("{} {} {}", css_w as i32, css_h as i32, (dpr * 100.0) as i32);
        self.inner.act_json("display.size", &size)
    }

    /// The page's clock is milliseconds; the core counts microseconds.
    pub fn advance(&mut self, now_ms: f64) {
        self.inner.advance((now_ms * 1000.0) as i64);
        self.frame = self.inner.frame();
    }

    pub fn uniforms(&self) -> String {
        self.frame.uniforms.to_string()
    }

    pub fn instances(&self) -> Vec<i32> {
        self.frame.instances.clone()
    }

    pub fn draws(&self) -> Vec<u32> {
        self.frame.draws.clone()
    }

    pub fn clear(&self) -> Vec<f32> {
        let one = tool_core::fx::ONE as f32;
        tool_core::sample3d::SKY.iter().map(|&v| v as f32 / one).collect()
    }
}
