// The page's part of the controllers kit: it reports what is pressed and
// plays the rumbles the core asks for. What a button does, the dead zone, the
// device's button names and which rumble wins are the core's
// (crates/core/src/controls.rs).
//
// After the author's Chum May Cry. The controller is polled each frame, with
// no wait for `gamepadconnected`, so a scripted controller in the browser
// check takes the same path as a real one.

// Keys and mouse buttons, reported as they go down and up. A held key's
// repeats are not new presses. `shim` has key(code, down).
export function listenKeys(shim, target) {
  window.addEventListener("keydown", (e) => {
    if (!e.repeat) shim.key(e.code, true);
  });
  window.addEventListener("keyup", (e) => shim.key(e.code, false));
  target.addEventListener("mousedown", (e) => shim.key("Mouse" + e.button, true));
  window.addEventListener("mouseup", (e) => shim.key("Mouse" + e.button, false));
  // a key held while the tab loses focus would otherwise stay down
  window.addEventListener("blur", () => shim.release());
}

// The first standard-mapped controller, reported to the core; call once each
// display frame. Returns the controller, or null when none is connected.
// `shim` has pad(buttons, axes, id).
export function pollPad(shim) {
  const pads = navigator.getGamepads ? Array.from(navigator.getGamepads()).filter((p) => p && p.mapping === "standard") : [];
  const [pad] = pads;
  if (!pad) return null;
  shim.pad(Uint8Array.from(pad.buttons, (b) => (b.pressed ? 1 : 0)), Float32Array.from(pad.axes), pad.id);
  return pad;
}

// Plays the rumble `name` from data/haptics.json on `pad`. A controller or
// browser with no motors offers no vibrationActuator; then nothing happens
// and nothing is said.
export function rumble(pad, haptics, name) {
  const h = haptics[name];
  const act = pad && pad.vibrationActuator;
  if (!h || !act || !act.playEffect) return;
  act.playEffect("dual-rumble", { startDelay: 0, duration: h.duration, strongMagnitude: h.strong, weakMagnitude: h.weak })
    .catch(() => {});
}
