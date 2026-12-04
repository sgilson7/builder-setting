# Controllers kit

Game controllers beside the keyboard and mouse: an Xbox pad, a PlayStation DualSense or any other pad the browser reports with its standard mapping. The page reports what is pressed and never what it means; the core maps keys, mouse buttons and controller buttons to the same actions, keeps a stick still inside its dead zone, turns the view with the right stick, names each button the way the device in use prints it, moves through menus by d-pad or stick, and ranks rumbles so a weak one never cuts a strong one short. It builds on the realtime kit (copy that first, for `fx.rs` and the fixed tick).

## When to use it

When a game will be played from a couch or by a reader who can't use a keyboard and mouse comfortably. A controller is also an accessibility device for some readers. For touch screens, use the mobile kit; the two combine, since every device sets the same actions.

It comes from the author's Chum May Cry, whose fights, menus and story are all playable by pad and whose browser check plays a scene with a scripted DualSense.

## Reference defaults

No reference default. The page meets D3 (the button indices, the dead zone, the view's turn and the rumble envelopes are in `data/`); the core meets D2 (sticks arrive as Q16 whole numbers, converted in the shim).

## Files

| Kit path | Goes to | What it is |
| --- | --- | --- |
| `crates/core/src/controls.rs` | the same | `Controls` (the data file), `Pad` (keys, buttons, sticks, the device in use, menu steps, rumble ranking), `Input`, `pad_kind`, `rumble_specs` |
| `crates/core/src/controls_sample.rs` | the same, then replace | the sample: a prompt with the device's button names, and two buttons that ring a bell and rumble |
| `crates/shim/pad.rs` | inside the shim's game struct in `crates/shim/src/lib.rs` | `key`, `release`, `pad`: one forwarding call each |
| `web/pad.js` | the same | `listenKeys`, `pollPad`, `rumble` |
| `data/controls.json` | the same, then make it the game's | the actions in bit order, the keys, the pad buttons, the dead zone, the right stick's turn, the button names by device |
| `data/haptics.json` | the same | each rumble's rank and length for the core, and its envelope for the page |
| `data/controls_sample.json` | the same, then rewrite | the sample's prompt |
| `tests/browser/pad.py` | `tests/browser/` | a scripted DualSense and the sample's interactions: `import pad` and call `pad.run(page, check, engine)` from `interactions.py` |

Add `pub mod controls;` (and `pub mod controls_sample;` while the sample is in) to `crates/core/src/lib.rs`. In the page, once: `listenKeys(game, canvas)`; each display frame: `const pad = pollPad(game);`, then the core's frame, then `rumble(pad, haptics, name)` for each rumble the core asked for. The game calls `pad.input()` each tick for the action bits, the move and the view's turn, then `pad.ticked()` once the frame has run its ticks.

## How it works

- **The same actions from every device.** `controls.json` lists the actions in bit order (`"actions": ["fwd", "back", ...]`, the first is bit 0) and maps a key's `code`, `Mouse0` to `Mouse2` and the pad's button numbers to them. A game's rules read bits, never devices, so its tests and replays are the same for every device.
- **A press between ticks counts once.** A key or button pressed and let go before the next tick stays tapped until `ticked()`, as the realtime kit's input does.
- **Sticks.** Standard mapping: axes 0 and 1 are the left stick (down is +1, so forward is minus axis 1), 2 and 3 the right. A stick nearer the middle than `dead_zone_pct` counts as still; the right stick turns the view `stick_look_deg` a tick at full push.
- **The device in use.** A controller's id names it: Sony's vendor id `054c`, or DualSense or DualShock in the name, means PlayStation's buttons; any other standard pad gets Xbox's. The device changes only when something on it is used, so a controller left on the desk doesn't take the prompts from the keyboard. `prompt(action)` gives the name from `glyphs` ("Square", "X", "E").
- **Menus.** `nav_step` moves through a list by the d-pad, the arrow keys, or the left stick crossing half way; holding the stick moves once.
- **Rumble.** The game asks for a rumble by name and tick; it plays unless a stronger one is still running. The page plays the envelope from `haptics.json` with `vibrationActuator.playEffect("dual-rumble")`. A browser or controller with no motors offers no `vibrationActuator`, and then nothing happens and nothing is said. Which browsers drive which controllers' motors hasn't been measured for this kit.
- **Polling, not events.** `pollPad` reads `navigator.getGamepads()` each frame and never waits for `gamepadconnected`, so the scripted controller in the browser check takes the same path as a real one. A browser shows a controller only after a button on it is pressed while the page has focus.

## Tests

The core's tests run inside a copy of the minimal example on every reference check (`scripts/check-kits.sh` copies the realtime kit's modules first, because `kit.json` says `"needs": ["realtime"]`), and the page scan reads `pad.js` there.

- `controls.rs`: the kit's data files load and every mapped action exists; a pad is known by its id (an unknown pad gets Xbox's names); pad buttons and keys set the same actions; a tap between ticks counts once; keys held when the tab loses focus are let go; a stick inside the dead zone is still (18 % of 65 536 is 11 796: 11 000 inside, 12 000 outside); the right stick at full push turns the view 546 a tick (3° of a 65 536 turn); a pad left on the desk doesn't take the prompts; holding the stick moves through a menu once; a weak rumble never cuts a strong one short.
- `controls_sample.rs`: the prompt names the button on the device in use; Square rings once with a bump however long it's held; a boom isn't cut short by a bump.
- `tests/browser/pad.py`: in each engine, Square on the scripted DualSense rings the bell once, the prompt names Square, the ring asks the controller to rumble, and E on the keyboard rings it too and takes the prompt back. It was run with the 3D kit's sample in Chromium, Firefox and WebKit when the kit was made, and seen failing in four places with `pad.js` made to ignore standard-mapped pads.

`scripts/prove-checks.sh` breaks four things and requires these tests to catch each: the dead zone, a tap lost between ticks, a weak rumble cutting a strong one, and a number written into `pad.js`. The other tests were written against values worked out by hand and seen passing, not yet each seen failing.

What the checks don't show: a real controller in a real browser. Nobody has pressed a physical button on this kit's sample.

## Credits

From the author's Chum May Cry: the pad mapping, the tap kept between ticks, the dead zone and the stick's turn, the device read from the id and the button names by device, the menus by pad, the rumble ranking, the envelopes in `haptics.json`, and the scripted DualSense in the browser check. The action list in bit order, `release_all`, and the sample are new here.
