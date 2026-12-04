# Builder

You know what you want a tool to do. You can describe its rules, what someone should see when they use it, and a case you can work out by hand. A coding agent can turn that description into a working tool, but how do you check its work when it writes code faster than you can read it?

Builder is a setting for building browser tools and games with a coding agent. It gives the agent a project template, instructions for where to put its code, and tests that check those instructions as it builds. You describe the tool, read the plan and try the result. The agent builds it and records the decisions it makes along the way.

![Builder's three layers and their checks](docs/img/architecture.svg)

## Build your first tool

You don't need to write code to start.

```bash
git clone https://github.com/sgilson7/builder-setting.git
cd builder-setting
claude          # or another coding agent that reads CLAUDE.md or AGENTS.md
```

Describe what you want to build, who'll use it and what it has to get right. The agent copies the template into a new folder beside Builder, writes a brief from your description and opens a design journal. Read its plan before it builds. When you try the tool, give it a case you've already worked out by hand. You can ask for later changes in the same way you described the tool.

If you want the agent to publish it, name the repository and give it permission. Start later sessions in the new project's folder so the agent reads that project's instructions.

- [Start from a description](prompts/start-from-description.md) is the procedure the agent follows.
- [Start in a folder](prompts/start-in-a-folder.md) is the opening prompt if you already have an empty project folder. It points the agent to [earlier projects](docs/house-styles.md) it can learn from.

### Start from the template

You can also set up the project yourself.

```bash
git clone https://github.com/sgilson7/builder-setting.git
cp -R builder-setting/template my-tool
cd my-tool && git init
./scripts/setup.sh     # once: Playwright and three browser engines
./scripts/check.sh     # check the template before changing it
```

Write `BRIEF.md` and start your coding agent in the folder. `CLAUDE.md` and `AGENTS.md` direct it to the brief, `BUILDER-SPEC.md` and `GLOSSARY.md`.

You'll need Python 3, Rust with the `wasm32-unknown-unknown` target (pinned by `rust-toolchain.toml`), and the matching `wasm-bindgen-cli`. For the current template:

```bash
cargo install wasm-bindgen-cli --version 0.2.127 --locked
```

The art tools also need `pdflatex` and Poppler's `pdftocairo`.

### Use another coding agent

Any agent that follows `AGENTS.md` can use the setting. The instructions and checks are ordinary files and scripts. When a prompt names `CLAUDE.md`, use `AGENTS.md` instead.

Outside Claude Code, you'll need to handle three parts of its workflow yourself. Rewrite `STATE.md` at each milestone and before ending a long session (rule 21), then read it first in the next session (rule 24). Record in `HANDOFF.md` that Claude Code's transcript-based token measurements aren't available (rule 23). Follow the journal instructions in rules 13–16 and 26 and the forms in `tools/journal/ENTRIES.md`. You can copy answers from the journal back into any agent.

## How Builder constrains the agent

Suppose you're making a game where you can buy and sell a barrel. If the code that draws its price calculates that price again, you can end up with two prices for the same barrel. This happened in one of the seven tools that preceded Builder, because the WebAssembly shim had grown into a second place for rules to live.

Builder gives each part of the program a job. The Rust core works out what happens, the shim passes values between the core and the browser, and the page draws what comes back. The tests check that the code stays in those places.

### The core holds the rules

Scoring, collisions, turns, allowed actions and error messages live in a Rust library. The library has no input or output, so you can test its rules with `cargo test` without opening the browser. When a test fails, the agent gets the input, the assertion and its location in the code. It can rerun the suite after changing a rule.

The reference core uses deterministic computation. Time arrives as ticks, randomness as a seed. Floats, hash maps, clocks and random sources are prohibited in the core's source. This is useful for testing, and it also means that replays and rollback multiplayer can work from the same inputs. The 3D games use Q16.16 fixed-point physics so peers can reproduce a collision.

Actions enter through `act(name, value)`, for example `screen.show`. The core also returns the error text and the view model, `ui`, that describes the screen.

### The shim passes values

Each export in the `wasm-bindgen` crate converts its input, calls the core once and converts the output. A boundary test rejects `if`, `else`, `match`, `for`, `while`, `loop` and `?` in the shim. If the agent needs to change a rule, it has to put the change in the core where the tests can reach it.

### The page draws the result

The page uses HTML, CSS and JavaScript. It reads strings from `data/` and uses the core's view model to build the screen. For canvas and WebGL, the core can return a list of drawing instructions through the [canvas kit](kits/canvas/). Peter's games were the basis for both approaches.

The reference page's JavaScript is restricted to the rendering and binding work. Its checks reject arithmetic, numeric literals other than 0 and 1, numeric parsing, networking APIs, automatic navigation and automation-specific behavior. Shaders in `data/shaders/` receive their tuning values from the core and follow the same numeric-literal rule. The page needs no framework, bundler or package manager.

Read [Architecture](docs/architecture.md) and the [full specification](BUILDER-SPEC.md) for the rules and their scope.

## How you check the build

Instructions can get lost as an agent's context fills. A failing test still fails. Builder pairs architectural rules with checks that run as the agent works. The agent isn't allowed to loosen a check to finish a feature. If a rule gets in the way, it records the conflict and the options in `SECOND-ORDER.md` for you to decide.

```bash
./scripts/check.sh
```

In a project, the command runs formatting and lint, core and boundary tests, copy and storage checks, the release build, checksum and cache-busting checks, the WebAssembly import audit, art and journal checks, and browser checks. Builder's own repository also checks the template against its example, links, style-pack placement and whether its planted defects are caught.

The boundary checks read the source for prohibited APIs, core dependencies, shim decisions, rules in page files, shader numbers, off-origin references and missing Content-Security-Policy declarations. The import audit follows the compiled module's imports through the generated JavaScript glue to check for network APIs.

### Does a test catch the bug?

`scripts/prove-checks.sh` introduces defects in the minimal example and requires the corresponding check to fail for the right reason. The documented suite plants 177 defects. Writing the script exposed a gap in browser auditing. A CSP can block a fetch before a request is made, so the browser check now records CSP violations too.

Within a project, `scripts/break_tests.py` plants the defects described in `tests/breaks.json`, runs the relevant tests and restores the code. It fails if the list is empty or the code it was meant to break has moved. Long Time Comin' ran 132 such breaks and found tests that still passed when a second line preserved the behavior. `scripts/mutants.sh` samples changes across the core to measure which changes the tests detect. The share caught measures test sensitivity to those changes. It doesn't measure the rate of bugs.

A pass covers the cases and browser paths the checks ran. A rule can still be hidden in a page in a form a source scan misses, and a test can encode the wrong expected value. You need to check that the plan matches your description and try the tool on a case you know the answer to.

[Checks and their limits](docs/checks.md) explains what each check establishes.

## What happens to the user's data?

The default project builds to static files you can host on GitHub Pages. You can open a gradebook export and work with it in your browser without sending it to a server. The default CSP and browser audit check the load-and-idle path for off-origin traffic. The audit runs in Chromium, Firefox and WebKit, can use a phone profile, and can be run again on the deployed page. Internal URLs carry content hashes so a cached module doesn't survive a new release.

Some projects need networking. If you're making a multiplayer game, declare that in the brief. The [online kit](kits/online/) vendors its transport with a SHA-256 checksum, lists the permitted relays in a config matched against the CSP, and starts the transport when you host or join. For other departures from the default, read [Adopting Builder](docs/adoption.md) and record the decision in the project specification.

## The build procedure

The agent starts a design journal before it writes the plan. You read its understanding of the rules, answer its questions and correct anything it got wrong. The decisions that need to hold throughout the project go into its instructions and tests.

| Stage | Who | File or output |
| --- | --- | --- |
| 0. Opening entry | Agent, then you | Design journal |
| 1. Brief | You, or agent from your description | `BRIEF.md`, `GLOSSARY.md` |
| 2. Plan | Agent | `PLAN.md` |
| 3. Read the plan | You, unless approved in advance | `PLAN.md` |
| 4. Measure | Agent | `MEASUREMENTS.md` |
| 5. Build with tests | Agent | Code, tests, `tests/breaks.json` |
| 6. Second-order notebook | Agent | `SECOND-ORDER.md` |
| 7. Use and triage | You | `TRIAGE.md` |
| 8. Publish and check | You, or agent with permission | `scripts/publish.sh`, live browser check |
| 9. Handoff | Agent | `HANDOFF.md` |

The journal stays beside the project and is never pushed by default. You can opt out in the brief. Each decision, visible change, divergence, mockup comparison and deploy gets an entry linked to the notebook and triage rows. The Live now page records what's deployed. `scripts/journal_check.py` checks those links and the journal's structure. Later requests get numbered triage rows, and the commits cite them.

[Procedure](docs/procedure.md) · [Design journal](docs/journal.md)

### Keep the agent's context small

`tools/ask.py` retrieves the relevant rules, spec rows, functions and tests as cards. `--start` supplies the opening entry in about 2.5k tokens. Reading the documents previously took 13–20k. `STATE.md` holds what the session learned in two pages, project digests summarize earlier work and `tools/tokens.py` measures rereading in Claude Code. [Context](docs/context.md) describes the method.

### Use the same words throughout the tool

Put the visible strings in `data/`. Define each term in `GLOSSARY.md`, including the words that shouldn't be used for it on a `Not:` line. Use `{placeholder}` for a quantity the core calculates. The page can show the definition when you hover the term, an idea from Peter's Mandible. The `Not:` convention came from Slushline, where the agent called a spout a nozzle and a tap.

`TONE.md` holds the writing rules. `crates/core/tests/copy.rs` checks strings, definitions and README text for forbidden wording and checks that glossary numbers come from the rules. See [Glossary and tone](docs/glossary.md).

## Why this setup?

The compiler catches mistakes before the agent runs a test. The same Rust code is tested natively and compiled to WebAssembly for the page. The module's imports can be audited, and the 3D games run physics, collision and camera math in the core at 60 ticks a second. With a pinned toolchain and an allowlist of dependencies, there's less for an agent to install and maintain. Agents appear to work well with Rust's compiler messages, though we haven't compared this with another language.

[BUILDER-SPEC.md](BUILDER-SPEC.md) distinguishes requirements R1–R9, reference defaults D1–D31 and decisions that belong to the project. If you need to change a default, record it in the specification's table.

## Kits and examples

Copy a kit when your project needs it. Each kit names the defaults it changes.

| Kit | What it's for |
| --- | --- |
| [Canvas](kits/canvas/) | Draw lists and in-game screenshots |
| [Online](kits/online/) | Peer-to-peer multiplayer |
| [Realtime](kits/realtime/) | Pointer lock, input between ticks and frame-rate probes |
| [Mobile](kits/mobile/) | Mobile interaction |
| [Privacy](kits/privacy/) | Working with files in the browser |

For 2D art, `template/tools/art/` renders TikZ to PNG using a project's style pack. If you don't supply one, the pipeline uses `template/styles/default/`. A check keeps the fallback pack's name and colors in that directory. [Art](docs/art.md) explains the pipeline.

- [Minimal example](examples/minimal/) is a bounded counter with a core, shim, page and complete check.
- [Manim Calc's journal](examples/manim-calc-journal/) shows a build from a one-line description. [Open the journal](https://sgilson7.github.io/builder-setting/journal/).
- [Feedback Drafts prompt set](prompts/sets/C-feedback-drafts.md) shows how a teacher's description became a tool in a fresh agent session.
- [All prompts](prompts/) and [kit documentation](kits/README.md).

## Projects built with Builder

Builder was published on 7 October 2026. In the first six days I built thirteen projects, most from descriptions a friend who doesn't write code gave me. Peter (ptonkle) built Mandible and Ape Race independently from the public repository and went on to co-design Builder.

This catalog tracks the games, teaching tools, research tools and other projects we know have used Builder, including projects from other developers. A project can be a prototype, private or retired. Its presence in the table doesn't mean we've run the current Builder checks on it. Entries marked for confirmation still need their relationship to Builder checked.

<!-- BEGIN BUILDER PROJECT CATALOG -->
| Project | Kind | What it does | Built by | Builder use | Status |
| --- | --- | --- | --- | --- | --- |
| [BT Lab](https://sgilson7.github.io/vagrancy/bt-lab.html) | Classroom tool | Trace behavior tree execution | Sam Gilson | To confirm | Public |
| [Circus Math Lab](https://sgilson7.github.io/food-truck-circus/lab.html) | Classroom tool | Explore math through games | Sam Gilson | Documented | Public |
| [CIS 110 Game Lab](https://sgilson7.github.io/cis110-game-lab/) | Classroom tool | Assignment page for a game design project | Sam Gilson | Documented | Public |
| [Feedback Drafts](https://github.com/sgilson7/feedback-drafts) | Classroom tool | Draft rubric-based feedback | Sam Gilson | Documented | Public |
| [Formula Builder](https://sgilson7.github.io/formula-builder/) | Classroom tool | Make interactive formulas | Sam Gilson | Documented | Public |
| [Packet Alley](https://sgilson7.github.io/packet-alley/) | Classroom tool | Teach TCP/IP through interaction | Sam Gilson | Documented | Public |
| [Practice Results](https://sgilson7.github.io/practice-results/) | Classroom tool | Aggregate practice results by topic | Sam Gilson | Documented | Public |
| [Research Discovery Lab](https://sgilson7.github.io/research-discovery-lab/) | Classroom tool | Set up research discovery tools | Sam Gilson | To confirm | Public |
| [Warm-ups and Exit Tickets](https://sgilson7.github.io/warmups-exit-tickets/) | Classroom tool | Build questions from a bank | Sam Gilson | Documented | Public |
| [Status Trends](https://sgilson7.github.io/status-trends/) | Data tool | Compare status counts over time | Sam Gilson | Documented | Public |
| [PDF Signature Adder](https://sgilson7.github.io/pdf-signature-adder/) | Document tool | Sign PDFs in the browser | Sam Gilson | Documented | Public |
| [Ape Race](https://ptonkle.github.io/ape-race/) | Game | Vine-swinging racer | Peter (ptonkle) | Documented | Public |
| [Backbeat Pizza](https://sgilson7.github.io/backbeat-pizza/) | Game | Pizza-order deduction | Sam Gilson | Documented | Public |
| [Choomstar](https://sgilson7.github.io/projects/choomstar/) | Game | Movement shooter missions | Sam Gilson | Documented | Public |
| [CHUM MAY CRY](https://sgilson7.github.io/chum-and-slash/) | Game | Third-person action game | Sam Gilson | Documented | Public |
| [Chum Scare](https://sgilson7.github.io/chum-scare/) | Game | First-person horror game | Sam Gilson | Documented | Public |
| [Chumontillado](https://sgilson7.github.io/projects/chumontillado/) | Game | Multiplayer movement shooter | Sam Gilson | Documented | Public |
| [CHUMWORLD](https://sgilson7.github.io/projects/chumworld/) | Game | Open-world sword fighting | Sam Gilson | Documented | Public |
| [Chumworld Arena](https://sgilson7.github.io/projects/chumworld-arena/) | Game | First-person sword duels | Sam Gilson | Documented | Public |
| [Countless Days](https://sgilson7.github.io/projects/countless-days/) | Game | Rhythm game | Sam Gilson | Documented | Public |
| [Crabble](https://ptonkle.github.io/crabble/) | Game | Game with headless AI playtests | Peter (ptonkle) | Documented | Public |
| [Cube Circles](https://sgilson7.github.io/cube-circles/) | Game | Simulated economy | Sam Gilson | Documented | Public |
| [Espiochum](https://sgilson7.github.io/espiochum/) | Game | Third-person stealth game | Sam Gilson | Documented | Public |
| [Extremely Lifelike Fishing](https://sgilson7.github.io/el-fishing/) | Game | Kayak and fishing simulation | Sam Gilson | Documented | Public |
| [Fleeced](https://ptonkle.github.io/fleeced/) | Game | Sheepdogs and hidden wolves | Peter (ptonkle) | Documented | Public |
| [Floodline](https://sgilson7.github.io/floodline/) | Game | Medieval city building | Sam Gilson | Documented | Prototype |
| [Food Truck Circus](https://sgilson7.github.io/food-truck-circus/) | Game | Trampoline game | Sam Gilson | Documented | Public |
| [Galactic Survivors](https://sgilson7.github.io/galactic-survivors/) | Game | Survival and ability builds | Sam Gilson | Documented | Public |
| [Gatecrasher](https://sgilson7.github.io/gatecrasher/) | Game | 3D stealth game | Sam Gilson | Documented | Public |
| [Gear Master](https://sgilson7.github.io/gear-master/) | Game | Equipment building and auto battles | Sam Gilson | Documented | Prototype |
| [Gear Master 2D](https://sgilson7.github.io/gear-master-2d/) | Game | Tile exploration and auto battles | Sam Gilson | Documented | Prototype |
| [Graftwood](https://sgilson7.github.io/graftwood/) | Game | Creature-building auto battler | Sam Gilson | Documented | Public |
| [Honey Hole](https://ptonkle.github.io/honey-hole/) | Game | Game | Peter (ptonkle) | Documented | Public |
| [Idle Game](https://sgilson7.github.io/idle-game/) | Game | Idle skill progression | Sam Gilson | Documented | Public |
| [Iron Vector](https://sgilson7.github.io/iron-vector/) | Game | Mech construction and flight | Sam Gilson | Documented | Public |
| [Level Twenty](https://sgilson7.github.io/level-twenty/) | Game | Team auto battler | Sam Gilson | Documented | Public |
| [Long Time Comin'](https://sgilson7.github.io/long-time-comin/) | Game | 3D bullet hell | Sam Gilson | Documented | Public |
| [Lowballer](https://sgilson7.github.io/lowballer/) | Game | Marketplace bargaining | Sam Gilson | Documented | Public |
| [Mage Tower Battle](https://sgilson7.github.io/mage-tower-battle/) | Game | Spellcraft and tower battles | Sam Gilson | Documented | Public |
| [Mandible](https://ptonkle.github.io/mandible/) | Game | Ant strategy game | Peter (ptonkle) | Documented | Public |
| [Protection of the Spheres](https://sgilson7.github.io/pots/) | Game | Team arena battles | Sam Gilson | Documented | Public |
| [Pursuer](https://sgilson7.github.io/pursuer/) | Game | Survival driving | Sam Gilson | Documented | Public |
| [Raiders of the Lost Mart](https://sgilson7.github.io/raiders-of-the-lost-mart/) | Game | Co-op extraction shooter | Sam Gilson | Documented | Public |
| [Ravnica Digest](https://sgilson7.github.io/mtg-hand-of-fate/) | Game | Card-battle adventure | Sam Gilson | Documented | Public |
| [Ribbit King](https://sgilson7.github.io/ribbit-king/) | Game | Frog golf | Sam Gilson | Documented | Public |
| [Slushline](https://sgilson7.github.io/slushline/) | Game | Slush-drink production | Sam Gilson | Documented | Public |
| [Spins](https://sgilson7.github.io/spins/) | Game | Game with three views | Sam Gilson | Documented | Public |
| [Surfs Up!](https://sgilson7.github.io/surfs-up/) | Game | Source-style surfing | Sam Gilson | Documented | Public |
| [Vagrancy](https://sgilson7.github.io/vagrancy/) | Game | Physics sword fighting | Sam Gilson | Documented | Public |
| [MP4 to Transcript](https://sgilson7.github.io/mp4-to-transcript/) | Media tool | Transcribe recordings | Sam Gilson | Documented | Public |
| [YouTube to MP3](https://sgilson7.github.io/youtube-to-mp3/) | Media tool | Extract audio from video | Sam Gilson | Documented | Public |
| [PDF Redactor](https://sgilson7.github.io/pdf-redactor/) | Research tool | Review and redact PDFs | Sam Gilson | Documented | Public |
| [Perturbation Workbench](https://sgilson7.github.io/perturbation-workbench/) | Research tool | Record assignment and chatbot trials | Sam Gilson | Documented | Public |
| [Manim Calc](https://sgilson7.github.io/builder-setting/journal/) | Teaching tool | Math animation tool | Sam Gilson | Documented | Public |
| [Tran4Vert](https://tran4code.github.io/tran4vert/) | Training tool | Jump-training sessions and working weights | Keith (tran4code) | Documented | Public |
<!-- END BUILDER PROJECT CATALOG -->

If you've built something using Builder, you can submit an addition or correction to the [project catalog](docs/builder-projects.json). Include the project name, what it does, who built it (if they want to be named), and a public link or other evidence of its use of Builder. [How the catalog is maintained](docs/project-catalog.md).

## Documentation

[Architecture](docs/architecture.md) · [Procedure](docs/procedure.md) · [Design journal](docs/journal.md) · [Context](docs/context.md) · [Checks](docs/checks.md) · [Glossary and tone](docs/glossary.md) · [Art](docs/art.md) · [Online play](docs/online.md) · [Adoption](docs/adoption.md) · [Mapping to the paper](docs/paper-mapping.md) · [Releases](docs/release.md)

## Credits

Builder is designed by Sam Gilson with Peter (ptonkle). Peter built from a clean copy of the setting and contributed the view model, action dispatch, draw-list renderer, glossary, online transport design, design journal and quick check from his games.

## Citation

Cite the version you used. See [`CITATION.cff`](CITATION.cff) and [`CITATION.bib`](CITATION.bib). A paper describing Builder is under review.

## License

MIT. See [`LICENSE`](LICENSE).
