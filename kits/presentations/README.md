# Presentations kit

Web slide decks the way the author makes them: a talk for a projector or a deck people read alone, built from `slides.json` into one page that works opened from disk, served, or published. Slides step through hand-drawn diagrams, FlowScenes and Manim animations with every step also as text; a clicker steps a slide's animation before it moves on; speaker notes carry minutes that must fit the talk's slot; a short version is one key away; the words go out for a rewrite and come back checked; and a public copy carries only what the slides use and none of a list of private strings.

## When to use it

For a talk, a lecture, a review deck for a team, or a walkthrough people page through alone. For a game students designed in PowerPoint, the office-intake kit reads their file; this kit makes decks, it doesn't read them. For a site of Manim animations with a page each, the Manim kit's `sitepages.py` does that; a deck of them is this kit's.

It comes from the author's decks, one family in which each deck says which earlier one it copies: the SnapClass meeting and developer decks (whose one-section-at-a-time structure is rebuilt inline after WebSlides, MIT; no WebSlides file is loaded), MerryQuery's test walkthrough, Screen Time Control's feedback deck, the Game AI talk, the Qwen and Kokoro voices deck, Manim Lab, the CIS 110 flow animations, the Cube Circles talk and the ToyTalk development update.

## Reference defaults

None changed. The deck is a folder of static files with a Content-Security-Policy of `default-src 'self'`, and it loads its fonts from its own folder: eight of the ten decks it came from loaded Google Fonts from another origin, which R7 doesn't allow. A project whose only output is a deck leaves the template's core unused; record it with this row in `SECOND-ORDER.md` (the Game AI and Cube Circles talks each had to work this out):

```markdown
| R1.1 | divergence | The build is a Rust core and a page | The project is a deck (kits/presentations); its source is data/deck/slides.json and its checks are the kit's | The core is unused; check.sh runs the deck's checks | kits/presentations | done |
```

## Files

| Kit path | Goes to | What it is |
| --- | --- | --- |
| `data/deck/slides.json` | the same, then make it the deck's | the title, layout, labels, values and slides |
| `tools/deck/build_deck.py` | the same | `slides.json` → `deck/index.html` and `deck/deck.txt`; `--check` |
| `tools/deck/assemble.py` | the same | copies the theme and fonts (Manim kit) and the FlowScene engine and words into `deck/` |
| `tools/deck/rewrite.py` | the same | the rewrite round trip: `out KIT.md`, `in KIT.md` |
| `tools/deck/publish.py` | the same | the public copy: `publish.py CLONE --banned FILE` |
| `tools/deck/serve.py` | the same | a local server with byte ranges, so WebKit plays video |
| `deck/talk/talk.js`, `talk.css` | the same | the navigation, the two layouts, the notes panel, the bar |
| `deck/talk/stepper.js` | the same | the step-through diagram |
| `deck/fig/build.svg` | delete with the sample | the sample's diagram |
| `tests/presentations/test_deck.py`, `deck_check.py`, `check_sample.py` | `tests/deck/` | the kit's own tests, the browser check, and a runner that builds the sample |

Then:

```bash
python3 tools/deck/assemble.py ../builder deck      # theme, fonts and FlowScene from Builder's kits (add --manim for Manim slides)
python3 tools/deck/build_deck.py                    # writes deck/index.html and deck/deck.txt
python3 tools/deck/serve.py 8000                    # or open deck/index.html from disk
python3 tests/deck/deck_check.py --deck deck        # three engines
```

Add the build's `--check`, `test_deck.py` and `deck_check.py` to the project's `check.sh`.

## Writing slides

`slides.json` holds `title`, `layout` (`page` or `talk`), `labels` (every word and number the controls use, so the scripts hold none), optional `values` for `{v:NAME}` placeholders (a slide quoting a result writes `{v:accuracy}`, and a missing value stops the build), and `slides`. Each slide has an `id` (lowercase, hyphens; its `#id` is its link) and a `kind`:

| Kind | Fields | From |
| --- | --- | --- |
| `title` | `sub`, `byline`, `body` | every deck |
| `words` | `body`: blocks (`p`, `big`, `note`, `h`, `list`, `steps`) | every deck |
| `stepper` | `svg` (a file under `deck/` with `role="img"` and a `<title>`), `steps`: `{t, at, v}` | MerryQuery, used in four decks |
| `flow` | `flow`: a FlowScene id in `deck/flows/` | SnapClass, Game AI |
| `manim` | `manim`: a Manim kit scene id | Manim Lab, Cube Circles |
| `figure` | `fig`, `alt` | Cube Circles, Screen Time Control |
| `table` | `table`: `head`, `rows` | Cube Circles |
| `demo` | `who`, `steps`, `back`: a cue to cut to a live demo | the SnapClass lessons deck |
| `refs` | `refs` | Game AI, Cube Circles |

Any picture slide takes `side` blocks beside it; with none, the picture spans the slide. Every slide may have `notes`, `minutes`, `prov` (a small mark saying where its claim comes from) and `cut` (in the short version).

In a step-through diagram, give each part `data-s="n"` (dim until step n, lit at step n), boxes `class="box"`, lines `class="line"`, and a moving dot `class="tok"`; a step's `at` moves the dot, and its `v` sets the text of elements with `data-v`. The build refuses a diagram with no `<title>`, a step with no words, or a part lit at a step the diagram doesn't have.

## The two layouts

- **page** (the default): one slide at a time on a reflowing page, up to 1180 px wide (1400 px on a wide screen). Read alone on a laptop or a phone.
- **talk**: a 16:9 stage with every size in container units, so a projector at 1280×720 and a laptop at 1920×1080 show the same slide. Every slide needs notes and minutes, the minutes must add up to `slot_minutes`, and the short version's to `cut_minutes`. Under 700 px wide the talk falls back to the page layout. The Cube Circles talk, the only 16:9 deck, was unreadable on a phone (its R2.7).

## Keys

→, Space, Page Down, ↓ or a clicker: the next step of the slide's animation, then the next slide. ← and the like go back. Home and End go to the first and last slides. N shows the notes, C the short version, T cycles the theme. A swipe moves a slide on a phone. An animation with focus keeps ← and → for itself. `#id` opens a slide, and an old `#slide-N` link still lands.

## The rewrite round trip

`rewrite.py out kit.md` writes every word a reader sees, one per line, as `[id kind ≤N] text`, under a heading per slide. That's the file to give Astra or a person. `rewrite.py in kit.md` puts it back only if every id is still there and every number, `{placeholder}`, code span and link survived, and every short label fits its room. Otherwise it lists what to look at and writes nothing. Words inside FlowScene and Manim scene files aren't in the kit; the Cube Circles rewrite missed 74 of them (its R2.5), so rewrite those in their own files.

## Publishing

The decks it came from went out the same way: first a private review copy (a claude.ai artifact, or the folder), then, on the person's word, the deck's own GitHub Pages repository, linked from their site's materials page. A site that ships no scripts can't hold a deck itself. `publish.py CLONE --banned FILE` empties the clone (except `.git`), copies only what the page uses, cuts Manim scene files to the fields the player reads, and stops before writing anything if a text file contains a string from `FILE`. Keep that file outside the repository when it holds names. Commit and push by hand.

## Tests

- `test_deck.py` (standard library), 22 tests:
  - the sample builds and is then current, and a changed slide makes it stale;
  - every step and note is in `deck.txt`;
  - the build refuses a placeholder with no value, a step with no words, a diagram with no title or lighting a step it lacks, a figure with no alt, two slides with one id, a talk slide with no notes, and a talk or short version too long for its slot;
  - the page loads nothing from another origin and has its CSP;
  - the round trip: an unchanged kit comes back unchanged, a rewrite lands in its slide, and a kit that loses a placeholder, outgrows a label or drops an entry is refused;
  - the public copy takes only what the page uses, and a banned string stops it without printing the string;
  - the deck's scripts hold no number but 0 and 1, and set no HTML.
- `deck_check.py` (Playwright):
  - → and ← reach every slide in order, and each `#id` and an old `#slide-N` open theirs;
  - the clicker steps a diagram before leaving its slide, Play becomes Pause, and every step is listed;
  - N, T and C work;
  - at 390×844, 1366×768, 1280×720 and 1920×1080, in light and dark, nothing runs outside its slide or the window;
  - under reduced motion, diagrams open on their last step;
  - opened from disk, it works;
  - no request goes to another origin, none fails, and there's no console error.

The sample passed in Chromium, Firefox and WebKit when the kit was made. Five planted defects were each seen caught: a clicker key removed, a restart that ignored reduced motion, a table too long for the 16:9 slide, a request to another origin (refused by the CSP, which the console-error check reports), and notes that never showed. The reference repository runs `check_sample.py` in Chromium on every check, and `scripts/prove-checks.sh` plants four defects in the kit.

What the checks don't show: whether a slide says the right thing, whether the register suits the room (the MerryQuery deck came out too childish for peers), and whether a talk fits its slot when spoken; the minutes are the author's estimates. Manim slides need the deck to be served, because the player fetches its scenes.

## Credits

All from the author's own decks, listed above. The structure of one section shown at a time is WebSlides' (MIT, github.com/webslides/WebSlides), rebuilt inline in the SnapClass decks and credited there and in the Game AI deck. No WebSlides or reveal.js file is in the kit. The theme, fonts (Public Sans and JetBrains Mono, OFL) and the Manim player are the Manim kit's; the FlowScene engine is the FlowScene kit's. New here: one source for every deck kind, the talk layout's phone fallback, and the round trip working on `slides.json` instead of the page.
