# Releases

## Versions

Version 0.1.0 is the first public version of the template, the minimal example and the checks. A version is a git tag on the commit whose `./scripts/check.sh` passed in CI.

Version 0.2.0 (13 October 2026) folds in what thirteen of the author's projects and Peter's two games found:

- the description-first procedure for people who do not write code (`prompts/start-from-description.md`), and the root `CLAUDE.md` routing a described tool into a new project;
- a view model and one action function in the template's core, and a generic page renderer (from Peter's Mandible);
- `GLOSSARY.md`, `TONE.md` and the copy tests; `no_storage.rs`;
- boundary scans for nested page files, navigation, automation checks and numbers in shaders;
- cache-busting, checksum verification and `build.txt` in the build; a test profile, `rustfmt.toml` and a pinned toolchain;
- `scripts/break_tests.py`, `count-tests.sh` and `publish.sh`; a phone engine in the browser check;
- the stage files reshaped (numbered triage, a seven-part handoff, `DECISIONS.md`, `LICENSES.md`);
- the art pipeline and the default style pack, kept in `template/styles/` by a leak check;
- optional kits for online play, canvas rendering, real-time input, mobile and strict privacy;
- 27 planted defects, up from 14.

No tag is made for it; tagging is the author's action.

Unreleased, on the branch `fold-round-3-retrieval`: reading Builder through cards (`tools/ask.py`, D24), `STATE.md` and the after-compaction hook (D25), quiet runs, digests of earlier projects, and the token log (D26), with BuilderQA (60 questions) in the reference check and eight more planted defects (71 in all). See `docs/context.md`.

Unreleased, on the branch `fold-round-4-memory` (built on the one above): the work index (`tools/ask.py --mine` and `--target`) with optional hybrid ranking through a local embedding model (D27); the context warning and read advice hooks, quiet checks by default, and `STATE.md` kept current after each request (D28); editing large files in place (D29); `kits/codebase-guide`; a deck view of the journal (`tools/journal/present.py`); digests drafted from a journal alone; the trial harness's A/B pair (`harness/ab.sh`, `analyze.py --compare`) and its own test; WorkQA in the reference check; and twenty-seven more planted defects (98 in all). After the platformer A/B pair: the context warning's mark is two thirds of a compaction cap when one is set, the read advice skips binary files, and the harness counts Python writes made through a name and after a `cd`, and no longer counts `cat` of a check script as a check run. After AB-Q1 and AB-Q2: after a compaction the hook gives the work index's cards for `STATE.md`'s next step, rule 20 says to port code a digest names, the harness flags a digest whose named code was never opened, and `harness/ab.sh` sets up a third arm with a lower cap. After the 120k arm: the harness counts a compaction from Claude Code's `compact_boundary` record, since under a low cap the context after one stays above half the context before it, and a `|` inside a quoted pattern no longer splits a command into a check run.

Unreleased, on the branch `manim-kit` (built on the one above): `kits/manim`, animations for decks and journals rendered with Manim Community, with a player, a sample scene file and code scene, 29 tests that need no Manim, a browser check of its sample page, and thirty-one more planted defects (129 in all). Then a site of Manim animations with a page per animation (`sitepages.py`, `publish.py`, eight more tests and a site pass in the browser check), and `kits/flowscene`, the SnapClass guide's FlowScene engine with a scene checker, 11 tests and a browser check; and twenty-three more planted defects (152 in all).

Unreleased, on the branch `fold-round-5-plain` (built on the one above): Builder ships the plain arm of the platformer trials. The work index (`tools/ask.py --mine`, `--target`, `--all`, embeddings and `scripts/setup-embed.sh`), the read-advice hook (`before_read.py`), the cards pushed after a compaction, `tests/workqa.json` and the trial harness (`harness/`) are removed; they stay on `fold-round-4-memory`. `template/.claude/settings.json` sets a 300k compaction cap (`CLAUDE_CODE_AUTO_COMPACT_WINDOW`), so the context warning comes at 200k. Spec D27 now says how an agent gets its own work back by pointer (`STATE.md` names files and lines), and rule 24 says the same.

Unreleased, on the branch `fold-kit-matching` (from main at `f6a29ad`): kits are chosen in the open (D31, `CLAUDE.md` rule 26). Each kit has a `kit.json` (the person's words for it, look-alike phrases, a tier from 0 to 3, its cost and what it changes, the files a copy leaves); `tools/kits.py --match` proposes kits from the description; the opening entry's Kits table puts each in *use*, *ask* or *out*; and `scripts/journal_check.py` holds the table to the brief's new Kits section, its Autonomy Kits and Plan lines, and the project's files. The start pack's kit card is now a generated kit index that must fit one card (the old table card cut off its last row). KitQA (`tests/kitqa.json`): 38 requests written by an agent that never saw the word lists; the untuned lists brought up the right kits for 27 of them, and all 38 after the words were added. Thirteen more planted defects. Then, from the frog trial: Autonomy's Kits and Plan lines read a plain value too and `--match` says what it read; one stem for a word's -ing and -ion forms ("simulating", "simulation"); a *use* row may take part of a kit and name it in `data-files`; the realtime kit says when the core outgrows `act` (a `Session` the shim holds). And `kits/3d`, from the author's 3D games: Q16 geometry and projection (CHUMWORLD), unit meshes and a batch of instances and draws (zoombini pizza), camera-relative drawing and pass states described by the core (CHUMWORLD), pixel size, CPU renderers and reduced motion decided in the core, a lost graphics context handled, a WebGL 2 renderer written fresh, a sample scene drawn in Chromium, Firefox and WebKit, and a kit that needs another (`"needs"` in `kit.json`, read by `scripts/check-kits.sh`). KitQA: 8 more blind requests for the 3D kit, 7 right before tuning. Five more planted defects.

Unreleased, on the branch `controllers-kit` (from main at `bc29896`): `kits/controllers`, from Chum May Cry: keys, mouse buttons and standard-mapped controllers set the same actions (named in `data/controls.json`, in bit order), a tap between ticks counts once, a stick dead zone and a right-stick turn, the device in use read from the controller's id so prompts name its buttons, menus by d-pad or stick, rumbles ranked so a weak one never cuts a strong one, a scripted DualSense for the browser check, and a sample that rings a bell. Run with the 3D sample in Chromium, Firefox and WebKit. KitQA: 8 more blind requests, 6 right before tuning (both misses other kits'). Four more planted defects.

Unreleased, on the branch `presentations-kit` (from main at `fa33026`): `kits/presentations`, from the author's slide decks (the SnapClass meeting and developer decks through MerryQuery, Screen Time Control, Game AI, the Qwen and Kokoro voices deck, Manim Lab, Cube Circles and ToyTalk): slides as data (`data/deck/slides.json` → `deck/index.html` and `deck.txt`, with `{v:NAME}` placeholders that stop the build when unfilled), nine slide kinds including step-through diagrams, FlowScenes placed inline and Manim players, a page layout and a 16:9 talk layout that falls back to the page under 700 px, a clicker that steps an animation before the slide, notes with minutes that must fit the talk's slot, a short version, the rewrite round trip on `slides.json` (`rewrite.py`), a public copy with banned strings checked (`publish.py`), self-hosted fonts, and a deck check in three engines and from disk. Fixed on the way: Cube Circles' player-start observer looped for ever when a restart set `data-steps` again. KitQA: 8 more blind requests, 7 right before tuning (the miss canvas's). Four more planted defects.

Version 0.3.0 (2 November 2026) is the first tagged version, `v0.3.0`. Since 0.2.0 it adds:

- the reason for the second-order notebook, and how a row becomes a rule, in `docs/procedure.md`;
- a **Rule** column in `SECOND-ORDER.md` and an "Open for the person" section in `HANDOFF.md`;
- `scripts/notebook_check.py`, step 7 of a project's check: round numbers, kinds, statuses, person rows in the handoff, and no empty notebook once the plan holds decisions, with four planted defects (31 in all);
- the root `CLAUDE.md` and the description procedure tell an agent started in the reference repository to read the new project's instructions, and the person to start later sessions in the project;
- the design journal (D19): `tools/journal/` (the page, `ENTRIES.md`, `new_journal.py`), a `design-journal` skill, a Journal section in `BRIEF.md`, rules 13 to 15 and "Rules agreed for this project" in `CLAUDE.md` and `AGENTS.md`, a stage 0 opening entry in the procedure and both start prompts, `docs/journal.md`, an example journal for `examples/minimal`, and `scripts/journal_check.py`, step 8 of a project's check, with seven planted defects (38 in all);
- round two of the journal fold, from the games built since: answer chips (D20: `decisions.json`, `tools/journal/decisions.py`, saved to the page and copied as one line), the *research*, *intake* and *against* entry kinds, a Live now page, a page per planning round and republishing after every entry (`ENTRIES.md` rules 8 to 13); a References section and set forms of the deploy and subagent grants in `BRIEF.md`; `prompts/start-in-a-folder.md`; `docs/house-styles.md`; one agent by default and the quick check (D21: `scripts/quick-check.sh`, `tests/tags.toml`, `notes/check-times.md`, after Peter); several views of one core load one module (D22, in `wasm_imports.py`); rollback as the online kit's session (D23); `kits/saves/` (versioned saves, old saves loaded on every check, a playtest file); `scripts/check-kits.sh`, which runs each kit's tests inside a project; fifteen planted defects;
- `kits/office-intake/` and `prompts/start-from-submission.md`: a student team's design document, pitch and data workbook become a brief, a glossary, data and triage rows, with ten planted defects (63 in all).

## The live example

`scripts/publish-example.sh` builds `examples/minimal` and force-pushes it to the `gh-pages` branch, which GitHub Pages serves. Run it after `./scripts/check.sh` passes, then run the example's browser check against the live origin with `BUILDER_ORIGIN` set. Publishing is the person's action. A project publishes with its own `scripts/publish.sh`, which refuses uncommitted changes, runs the check, and pushes `dist/` with the message "Built from <commit>". The build stamps a content hash on every internal URL, so a returning reader gets the new module, not one GitHub Pages cached for ten minutes.

## A frozen snapshot for the paper

The paper should refer to one immutable snapshot. When the camera-ready version is due:

1. Run `./scripts/check.sh` and confirm CI passed on the commit.
2. Tag the commit with an annotated tag whose name says it is the paper's snapshot, and create a GitHub release from that tag.
3. Archive the release (for example through Zenodo's GitHub integration) so that it has a DOI.
4. Put the DOI and the tag in `CITATION.cff`, `CITATION.bib` and the paper.

Choosing the tag's name, creating the release and archiving it are the author's actions.

## An anonymous artifact for review

A venue with double-anonymous review may need an artifact that does not identify the authors. This repository is public under its author's account, so it is not anonymous, and the review version of the paper should not link to it. Instead:

1. Make an anonymised copy of a fixed commit with a service built for the purpose (such as anonymous.4open.science), or export the tree without its git history.
2. Run `scripts/anonymity-check.sh <directory>` on the export. It lists every line that names the author, the account, the institution or a personal site, and exits non-zero if it finds one.
3. Remove or neutralise each line it lists: `LICENSE`, `CITATION.cff`, `CITATION.bib`, the clone URL in `README.md`, the Feedback Drafts link, and anything else it reports.
4. Check that the anonymised copy still passes `./scripts/check.sh`.
