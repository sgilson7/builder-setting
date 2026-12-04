# Kits

A kit is a set of files a project copies on purpose when its brief needs something the template leaves out. The template does not include any kit, and a project that never copies one is a complete Builder project. Which kits exist, and what each changes, is the table under "The kits".

Each kit says three things in its README:

- which reference default it changes, if any, and how;
- which files to copy and where they go;
- which tests come with it, and what each one was seen to catch.

A kit never changes a Builder requirement. When a project copies a kit that changes a reference default, it records the change in the table at the end of its own `BUILDER-SPEC.md` ("Changes to the defaults in this project") and in `SECOND-ORDER.md`. A kit's README gives the row to paste.

## Kit index

Which kits exist, one line per kit: its tier and the first of the words a person uses for it. What each kit changes is in the table under "The kits". At the start of a project, `python3 tools/kits.py --match` reads the brief's description against every kit's `kit.json` and proposes candidates; the agent reads each one's card and keeps or drops it with a reason, and the opening entry of the journal shows the result (see "Choosing kits at the start" below).

<!-- KIT INDEX: tools/kits.py --write-index -->
Tier: 0 light, 1 changes a default, 2 heavy, 3 off-origin or copyleft. Each kit's `kit.json` has all its words.

- `3d/` · 0 · 3d, three dimensional, 3-d, first person, camera, fly around
- `canvas/` · 0 · draw, drawing, sprite, canvas, pixel, tile
- `codebase-guide/` · 0 · codebase, repository, repo, existing code, how this code works, explain the code
- `controllers/` · 0 · controller, gamepad, game pad, joystick, xbox, playstation
- `flowscene/` · 0 · request, server, service, microservice, data flow, flows through
- `manim/` · 2 · manim, math animation, animate the math, animated proof, geometry animation, shapes that change
- `mobile/` · 1 · phone, tablet, ipad, iphone, touch, touchscreen
- `office-intake/` · 0 · word document, powerpoint, excel, spreadsheet, design document, pitch
- `online/` · 3 · online, multiplayer, play with friends, play with a friend, other computer, different computers
- `presentations/` · 0 · slides, slide deck, slideshow, presentation, talk, lecture
- `privacy/` · 1 · my own file, my file, private, privacy, stays on my computer, never leaves
- `realtime/` · 0 · platformer, jump, arcade, racing, shooter, dodge
- `saves/` · 1 · save, saved, progress, come back later, pick up where, resume
<!-- /KIT INDEX -->

## Choosing kits at the start

Each kit has a `kit.json`: what it is for, the words a person uses for it (not the tool's name), phrases that look like a match and are not, its tier, what it costs and changes, the files a copy leaves in a project, and the card that says when to use it. `tools/kits.py --check` fails when a kit has none, when one is malformed, or when the index above is out of date or longer than one card, so a new kit always reaches the start pack.

The tier decides what the agent may copy without asking:

| Tier | What puts a kit there | Copied without the person's answer when |
| --- | --- | --- |
| 0 | light, and changes no reference default | always |
| 1 | changes a reference default | Autonomy's Kits line is `defaults` or wider, the plan is approved in advance, or the brief names it |
| 2 | heavy: over 1 MB in the page, a download over 50 MB, or an install outside the project | the Kits line is `any but off-origin`, the plan is approved in advance, or the brief names it |
| 3 | reaches off the origin (R7), carries a copyleft licence, or moves what children type between devices | never: it waits for the person's answer, even when named |

The opening entry's Kits table (`tools/journal/ENTRIES.md`) puts every candidate in one of three bands, *use*, *ask* or *out*, each with a reason; a kit waiting in *ask* does not stop the build. `scripts/journal_check.py` fails an opening entry with no Kits table, a candidate in no band, a kit the brief names that is not used, a kit whose files are in the project without a *use* row, and a *use* row above tier 0 without its permission. `tests/kitqa.json` holds requests written by an agent that never saw the word lists, each with the kits it should bring up, and requests that need no kit, some using a kit's word in another sense ("save the princess"); `tools/kits.py --qa` fails on a kit not proposed or a kit proposed for a request that needs none.

## The kits

| Kit | For | Changes |
| --- | --- | --- |
| [`online/`](online/) | peer-to-peer play between browsers, introduced by a room code or by pasted codes, with a rollback session (D23) | D3 and D4 for `web/net/` only, through a fence test; uses R7's allowance for a declared off-origin feature |
| [`saves/`](saves/) | progress that survives a reload and a deploy: a versioned save, old saves loaded on every check, a file the player keeps, a playtest file to send back | D17 for `web/save/store.js` only, through a fence test |
| [`canvas/`](canvas/) | a page that draws on a 2D canvas from a draw list the core builds; screenshots of still scenes | none |
| [`realtime/`](realtime/) | games with a fixed tick: pointer lock with a fallback, taps between ticks, Q16.16 maths, seeded chance, probes, frame counting | none |
| [`mobile/`](mobile/) | touch screens: pointer events, a CSS touch baseline, a manifest, a tablet pass in the browser check | D4 (adds `manifest-src 'self'`), D7 (adds a tablet engine) |
| [`privacy/`](privacy/) | tools that handle a reader's own data and promise to keep it on the device | tightens D4 and D7; changes nothing else |
| [`office-intake/`](office-intake/) | a game designed by students in Word, PowerPoint and Excel templates, copied into a new project by an intake script that keeps students' names out | none |
| [`codebase-guide/`](codebase-guide/) | a project that explains an existing codebase: excerpts checked against it, the codebase kept read-only, measured and proposed parts kept apart | none |
| [`manim/`](manim/) | deck and journal animations rendered with Manim, played step by step, with a still for reduced motion; a set of them published as a site with a page per animation | none |
| [`flowscene/`](flowscene/) | deck animations of how code runs through a system: boxes, marks along the lines between them, and the code at each step, drawn in SVG from a scene file (the template's journal already ships the engine) | none |
| [`3d/`](3d/) | a world drawn in 3D with WebGL 2: a camera, lit and outlined shapes, see-through shapes, the pixel size and reduced motion decided in the core; needs `realtime/` | none |
| [`controllers/`](controllers/) | game controllers beside the keyboard and mouse: one set of actions from every device, a stick dead zone, button names for the device in use, menus by pad, ranked rumble; needs `realtime/` | none |
| [`presentations/`](presentations/) | web slide decks and talks: slides as data, step-through diagrams, FlowScene and Manim on slides, notes with minutes, a clicker, a short version, a rewrite round trip, a public copy | none |

For drawing, choose by how many sides the reader sees. A board, a chart or a side-on game is `canvas/`'s; a place or a solid the reader looks at from more than one side is `3d/`'s, which brings its own WebGL renderer and draws nothing with the canvas kit.

For a deck or a talk, use `presentations/`; it puts FlowScene and Manim animations on slides. The Manim kit's own deck script is a page of players, with no notes, clicker or 16:9 stage.

For animation, choose by what has to move. A system's requests, replies and events, with the code beside each step, are FlowScene's: they stay text, weigh kilobytes and change with an edit. Mathematics, shapes that turn into other shapes and many objects at once are Manim's: they are rendered to video at build time and cost megabytes. Each kit's README says more, and a deck can use both.

## Copying a kit

1. Read the kit's README to the end before copying anything.
2. Copy the files to the paths it names. Paths in a kit mirror a project's layout: `kits/online/web/net/config.js` goes to `web/net/config.js`.
3. Add the module lines it names to `crates/core/src/lib.rs`.
4. Make the edits it names to existing files. Each edit is shown in full, so a scripted edit can assert that it matched.
5. Paste its row into the project's change table, if it changes a default.
6. Add a row to `tests/breaks.json` for each kit test the project keeps, and run `scripts/break_tests.py`. Each kit test was seen failing with its behaviour broken when the kit was written; the project's copy needs the same proof.
7. Run `./scripts/check.sh`.

The reference repository runs each kit's core tests inside a copy of the minimal example (`scripts/check-kits.sh`), so a kit's code passes the project's format, lint and boundary checks as shipped.

## Where the kits come from

The kits collect patterns from games and tools built on Builder or alongside it. Peter (GitHub [ptonkle](https://github.com/ptonkle)), who co-designed Builder, wrote the online transport design, the draw-list renderer and the screenshot path in Mandible and Ape Race. The other sources are the author's own projects: Floodline and Vagrancy (the first transport lessons), Ribbit King, Level Twenty and Raiders of the Lost Mart (online play), Pursuer and Long Time Comin' (realtime input), Slushline (touch screens), Status Trends (privacy), Idle Game and CHUMWORLD (saves), the ToyTalk and SnapClass guides (codebase guides), Chum May Cry (the controllers kit), the author's slide decks from the SnapClass meeting page to the Cube Circles and ToyTalk decks (the presentations kit), the author's 3D games, from Long Time Comin' and CHUMWORLD to zoombini pizza and Chum May Cry (the 3D kit, whose WebGL renderer was written fresh because those games' renderers share Peter's skeleton), and Manim Lab, with the SnapClass guide's FlowScene and the MerryQuery deck (Manim animations, and the FlowScene kit, which carries the SnapClass guide's engine at the author's request). Each kit names what it took from which. The code in the kits was written fresh for them.
