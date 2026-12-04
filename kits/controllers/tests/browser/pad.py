"""The controllers kit in the browser check: a scripted controller.

`install(page)` gives the page a standard-mapped DualSense that it polls the
way it polls a real one (the kit's pad.js never waits for `gamepadconnected`,
so nothing here is a test-only branch), and records the rumbles the page asks
for. `press(page, i, on)` presses button `i` (0 Cross, 2 Square ...).

`run()` drives the controllers sample: the prompt names the DualSense's
buttons once Square is pressed, Square rings the bell and rumbles, and the
keyboard's E rings it too and takes the prompt back. Call it from the
project's tests/browser/interactions.py; replace it with the project's own.

After the author's Chum May Cry (its FAKE_PAD).
"""

FAKE_PAD = """
(() => {
  const buttons = Array.from({length: 17}, () => ({pressed: false, value: 0}));
  window.__rumbles = [];
  window.__pad = {
    id: 'DualSense Wireless Controller (STANDARD GAMEPAD Vendor: 054c Product: 0ce6)',
    index: 0, connected: true, mapping: 'standard', timestamp: 0,
    axes: [0, 0, 0, 0], buttons,
    vibrationActuator: {type: 'dual-rumble', playEffect: (kind, p) => { window.__rumbles.push(kind); return Promise.resolve('complete'); }},
  };
  window.__press = (i, on) => { buttons[i].pressed = on; buttons[i].value = on ? 1 : 0; };
  navigator.getGamepads = () => [window.__pad];
})();
"""


def install(page):
    page.evaluate(FAKE_PAD)


def press(page, i, on):
    page.evaluate(f"window.__press({i}, {'true' if on else 'false'})")


def frames(page, n=3):
    for _ in range(n):
        page.evaluate("() => new Promise(r => requestAnimationFrame(r))")


def rings(page):
    return int(page.get_attribute("body", "data-rings") or "0")


def run(page, check, engine):
    install(page)
    before = rings(page)
    press(page, 2, True)
    frames(page)
    press(page, 2, False)
    frames(page)
    check(rings(page) == before + 1, "Square on the controller rings the bell once")
    check("Square" in page.inner_text("#prompt"), "the prompt names the controller's button")
    check("dual-rumble" in page.evaluate("window.__rumbles"), "the ring asked the controller to rumble")
    page.keyboard.down("KeyE")
    frames(page)
    page.keyboard.up("KeyE")
    frames(page)
    check(rings(page) == before + 2, "E on the keyboard rings it too")
    check(" E " in page.inner_text("#prompt"), "and the prompt goes back to the keyboard's key")
