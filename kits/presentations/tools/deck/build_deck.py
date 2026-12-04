#!/usr/bin/env python3
"""Write a deck, deck/index.html and deck/deck.txt, from data/deck/slides.json.

After the author's Cube Circles talk (tools/talk/build_deck.py): the slides are
data, so the words can go out for a rewrite and come back (tools/deck/rewrite.py),
a public copy can be cut from them (tools/deck/publish.py), and a check can
read them. Every value a slide quotes can be a placeholder, {v:NAME}, filled
from slides.json's "values"; a placeholder with no value stops the build.

Slide kinds (each slide has "id", "kind", "title"; "notes", "minutes", "cut"
and "prov" are optional, and required notes and minutes in a talk):
  title     "sub", "byline", "body"
  words     "body": blocks
  figure    "fig" (a file under deck/), "alt", "side": blocks
  stepper   "svg" (a file under deck/ with a <title>), "steps": [{"t", "at", "v"}], "side"
  flow      "flow": a FlowScene id (deck/flows/ID.json, placed inline), "side"
  manim     "manim": a Manim kit scene id (deck/scenes/ID.json), "side"
  table     "table": {"head": [...], "rows": [[...]]}
  demo      "who", "steps": [...], "back": the words that return to the deck
  refs      "refs": [...]
Blocks: {"p"}, {"big"}, {"note"}, {"h"}, {"list": [...]}, {"steps": [...]}.

A deck with no Manim slide works opened from disk: its FlowScenes are inline
(as the journal's animate.py places them) and nothing is fetched.

    python3 tools/deck/build_deck.py            write deck/index.html and deck/deck.txt
    python3 tools/deck/build_deck.py --check    exit 1 if either is out of date or a rule fails
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLACE = re.compile(r"\{v:([^{}]+)\}")
ID = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
KINDS = {"title", "words", "figure", "stepper", "flow", "manim", "table", "demo", "refs"}
LABELS = {"prev", "prevName", "next", "nextName", "pick", "count", "notes", "notesName", "cut", "cutName", "theme",
          "auto", "light", "dark", "keys", "elapsed", "tick_ms", "swipe_px", "minutes", "st_back", "st_backName",
          "st_play", "st_pause", "st_next", "st_nextName", "st_restart", "st_now", "st_count", "step_ms",
          "everyStep", "demo"}


class Problem(Exception):
    pass


def esc(text):
    return html.escape(str(text), quote=True)


class Deck:
    def __init__(self, slides_path, deck_dir):
        self.deck = Path(deck_dir)
        self.data = json.loads(Path(slides_path).read_text())
        self.values = self.data.get("values", {})
        self.labels = self.data["labels"]
        missing = LABELS - set(self.labels)
        if missing:
            raise Problem(f"slides.json labels lack {', '.join(sorted(missing))}")
        self.text = []          # deck.txt, line by line
        self.uses = {"flow": False, "manim": False}

    def fill(self, text, where):
        def one(m):
            if m[1] not in self.values:
                raise Problem(f"{where}: no value for {{v:{m[1]}}}")
            return str(self.values[m[1]])
        return PLACE.sub(one, str(text))

    def blocks(self, items, where):
        out = []
        for b in items:
            if len(b) != 1:
                raise Problem(f"{where}: a block has one key, not {sorted(b)}")
            (kind, val), = b.items()
            if kind in ("list", "steps"):
                tag = "ol" if kind == "steps" else "ul"
                lines = [self.fill(x, where) for x in val]
                out.append(f"<{tag}>" + "".join(f"<li>{esc(x)}</li>" for x in lines) + f"</{tag}>")
                self.text += [f"  - {x}" for x in lines]
                continue
            val = self.fill(val, where)
            cls = {"p": "", "big": ' class="big"', "note": ' class="note"'}
            if kind in cls:
                out.append(f"<p{cls[kind]}>{esc(val)}</p>")
            elif kind == "h":
                out.append(f"<h3>{esc(val)}</h3>")
            else:
                raise Problem(f"{where}: unknown block {kind!r}")
            self.text.append(f"  {val}")
        return "".join(out)

    def file(self, rel, where):
        p = self.deck / rel
        if not p.is_file():
            raise Problem(f"{where}: no file deck/{rel}")
        return p

    def stepper(self, s, where):
        svg = self.file(s["svg"], where).read_text()
        if not re.search(r"<svg\b[^>]*\brole=\"img\"", svg) or "<title" not in svg:
            raise Problem(f"{where}: {s['svg']} needs role=\"img\" and a <title> that says what it shows")
        steps = s["steps"]
        if not steps:
            raise Problem(f"{where}: a stepper with no steps")
        for k, st in enumerate(steps, 1):
            st["t"] = self.fill(st.get("t", ""), where)
            if not st["t"].strip():
                raise Problem(f"{where}: step {k} has no words")
        lit = {int(n) for n in re.findall(r'data-s="(\d+)"', svg)}
        if lit and max(lit) >= len(steps):
            raise Problem(f"{where}: {s['svg']} lights part {max(lit)}, and there are {len(steps)} steps")
        items = "".join(f"<li>{esc(st['t'])}</li>" for st in steps)
        self.text += [f"  {k}. {st['t']}" for k, st in enumerate(steps, 1)]
        data = json.dumps(steps, ensure_ascii=False).replace("</", "<\\/")
        return (f'<div class="st" id="st-{s["id"]}" tabindex="0"><div class="st-stage">{svg.strip()}</div>'
                f'<p class="st-now" aria-live="polite"></p><div class="st-ctl"></div>'
                f'<details class="st-list"><summary>{esc(self.labels["everyStep"])}</summary><ol>{items}</ol></details>'
                f'<script type="application/json" class="st-data">{data}</script></div>')

    def flow(self, s, where):
        scene = json.loads(self.file(f"flows/{s['flow']}.json", where).read_text())
        self.uses["flow"] = True
        steps = [st["t"] for f in scene.get("flows", []) for st in f.get("steps", [])]
        if not steps or not all(t.strip() for t in steps):
            raise Problem(f"{where}: FlowScene {s['flow']} has a step with no words")
        self.text += [f"  {k}. {t}" for k, t in enumerate(steps, 1)]
        data = json.dumps(scene, ensure_ascii=False).replace("</", "<\\/")
        items = "".join(f"<li>{esc(t)}</li>" for t in steps)
        return (f'<div class="fx-host" data-flow="{esc(s["flow"])}"></div>'
                f'<script type="application/json" data-flow-scene="{esc(s["flow"])}">{data}</script>'
                f'<details class="st-list"><summary>{esc(self.labels["everyStep"])}</summary><ol>{items}</ol></details>')

    def manim(self, s, where):
        scene = json.loads(self.file(f"scenes/{s['manim']}.json", where).read_text())
        self.uses["manim"] = True
        steps = [st if isinstance(st, str) else st.get("t", st.get("text", "")) for st in scene.get("steps", [])]
        self.text += [f"  {k}. {t}" for k, t in enumerate(steps, 1)]
        return f'<div data-manim="{esc(s["manim"])}"></div>'

    def slide(self, s, k):
        where = f"slide {s.get('id', k)}"
        if not ID.match(s.get("id", "")):
            raise Problem(f"{where}: an id is lowercase letters, digits and hyphens")
        if s["kind"] not in KINDS:
            raise Problem(f"{where}: kind {s['kind']!r} is not one of {', '.join(sorted(KINDS))}")
        title = self.fill(s["title"], where)
        self.text += ["", f"{k}. {title}"]
        attrs = (f'id="{s["id"]}" class="slide k-{s["kind"]}" data-title="{esc(title)}"'
                 + (f' data-minutes="{s["minutes"]}"' if "minutes" in s else "") + (' data-cut=""' if s.get("cut") else ""))
        side = lambda: f'<div class="side">{self.blocks(s.get("side", []), where)}</div>'

        def staged(stage, cls="stage"):
            """The picture beside its side text, or across the slide when it has none."""
            if s.get("side"):
                return f'<div class="split"><div class="{cls}">{stage}</div>{side()}</div>'
            return f'<div class="body {cls} wide">{stage}</div>'
        head = f"<h2>{esc(title)}</h2>"
        kind = s["kind"]
        if kind == "title":
            self.text += [f"  {self.fill(s[f], where)}" for f in ("sub", "byline") if s.get(f)]
            inner = (f'<div class="titlebox"><h1>{esc(title)}</h1>'
                     + (f'<p class="sub">{esc(self.fill(s["sub"], where))}</p>' if s.get("sub") else "")
                     + (f'<p class="byline">{esc(self.fill(s["byline"], where))}</p>' if s.get("byline") else "")
                     + self.blocks(s.get("body", []), where) + "</div>")
        elif kind == "words":
            inner = head + f'<div class="body">{self.blocks(s["body"], where)}</div>'
        elif kind == "figure":
            self.file(s["fig"], where)
            alt = self.fill(s.get("alt", ""), where)
            if not alt.strip():
                raise Problem(f"{where}: a figure needs alt text")
            self.text.append(f"  [Figure: {alt}]")
            inner = head + staged(f'<img src="{esc(s["fig"])}" alt="{esc(alt)}">', "stage fig")
        elif kind == "stepper":
            inner = head + staged(self.stepper(s, where))
        elif kind == "flow":
            inner = head + staged(self.flow(s, where))
        elif kind == "manim":
            inner = head + staged(self.manim(s, where))
        elif kind == "table":
            t = s["table"]
            rows = [[self.fill(c, where) for c in r] for r in t["rows"]]
            self.text += ["  " + " | ".join(t["head"])] + ["  " + " | ".join(r) for r in rows]
            inner = head + ('<div class="body wrap"><table class="map"><thead><tr>' + "".join(f"<th>{esc(h)}</th>" for h in t["head"])
                            + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in rows)
                            + "</tbody></table></div>")
        elif kind == "demo":
            steps = [self.fill(x, where) for x in s["steps"]]
            self.text += [f"  {self.labels['demo']}: {s['who']}"] + [f"  - {x}" for x in steps] + [f"  {s['back']}"]
            inner = (head + f'<div class="body demo"><p class="demo-who">{esc(self.labels["demo"])}: {esc(s["who"])}</p><ol>'
                     + "".join(f"<li>{esc(x)}</li>" for x in steps) + f'</ol><p class="note">{esc(s["back"])}</p></div>')
        else:  # refs
            refs = [self.fill(r, where) for r in s["refs"]]
            self.text += [f"  - {r}" for r in refs]
            inner = head + '<div class="body"><ul class="refs">' + "".join(f"<li>{esc(r)}</li>" for r in refs) + "</ul></div>"
        prov = f'<span class="prov">{esc(self.fill(s["prov"], where))}</span>' if s.get("prov") else ""
        notes = ""
        if s.get("notes"):
            meta = self.labels["minutes"].replace("{m}", str(s.get("minutes", "")))
            note = self.fill(s["notes"], where)
            notes = f'<aside class="notes"><p class="nmeta">{esc(meta)}</p><p>{esc(note)}</p></aside>'
            self.text.append(f"  Notes: {note}")
        return f'<section {attrs}><div class="frame">{inner}{prov}</div>{notes}</section>'

    def talk_rules(self, slides):
        """A talk: every slide has notes and minutes, and the minutes fit the slot
        (and the cut's slot), as the Game AI and Cube Circles talks were checked."""
        if self.data.get("layout") != "talk":
            return
        for s in slides:
            if not s.get("notes") or not isinstance(s.get("minutes"), (int, float)):
                raise Problem(f"slide {s['id']}: a talk's slides each have notes and minutes")
        for key, pick in (("slot_minutes", lambda s: True), ("cut_minutes", lambda s: s.get("cut"))):
            if key in self.data:
                lo, hi = self.data[key]
                total = sum(s["minutes"] for s in slides if pick(s) and not s.get("backup"))
                if not lo <= total <= hi:
                    raise Problem(f"the slides' minutes add to {total:g}; {key} is {lo} to {hi}")

    def page(self):
        slides = self.data["slides"]
        ids = [s.get("id") for s in slides]
        if len(ids) != len(set(ids)):
            raise Problem("two slides share an id")
        self.talk_rules(slides)
        title = esc(self.fill(self.data["title"], "the title"))
        self.text = [html.unescape(title)]
        body = "\n".join(self.slide(s, k) for k, s in enumerate(slides, 1))
        L = self.labels
        layout = "talk" if self.data.get("layout") == "talk" else "page"
        css = ["manim/theme.css", "talk/talk.css"]
        js = ["talk/stepper.js"]
        extra = ""
        if self.uses["flow"]:
            css.insert(1, "flowscene/engine.css")
            js.insert(0, "flowscene/engine.js")
            extra += f'<script type="application/json" id="flow-labels">{self.file("flowscene/labels.json", "the deck").read_text().strip()}</script>\n'
        if self.uses["manim"]:
            css.insert(1, "manim/player.css")
            js.insert(0, "manim/player.js")
            extra += f'<script type="application/json" id="manim-labels">{json.dumps(self.data["manim_labels"], ensure_ascii=False)}</script>\n'
        for rel in css + js:
            self.file(rel, "the deck")
        links = "\n".join(f'<link rel="stylesheet" href="{c}">' for c in css)
        scripts = "\n".join(f'<script src="{j}"></script>' for j in js + ["talk/talk.js"])
        robots = '<meta name="robots" content="noindex">\n' if self.data.get("noindex") else ""
        return f"""<!doctype html>
<!-- Written by tools/deck/build_deck.py from data/deck/slides.json. Do not edit. -->
<html lang="{esc(self.data.get("lang", "en"))}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="default-src 'self'; connect-src 'self'; img-src 'self' data:; media-src 'self'; style-src 'self'; script-src 'self'; form-action 'none'; base-uri 'none'">
{robots}<title>{title}</title>
{links}
</head>
<body class="layout-{layout}" data-ready="false">
<main id="deck">
{body}
</main>
<nav class="bar" aria-label="{esc(L["pick"])}">
<button type="button" id="nav-prev" aria-label="{esc(L["prevName"])}">{esc(L["prev"])}</button>
<select id="nav-pick" aria-label="{esc(L["pick"])}"></select>
<span id="nav-count" class="count"></span>
<button type="button" id="nav-next" aria-label="{esc(L["nextName"])}">{esc(L["next"])}</button>
<button type="button" id="nav-notes" aria-pressed="false" title="{esc(L["notesName"])}">{esc(L["notes"])}</button>
<button type="button" id="nav-cut" aria-pressed="false" title="{esc(L["cutName"])}">{esc(L["cut"])}</button>
<label class="theme">{esc(L["theme"])} <select id="nav-theme"><option value="auto">{esc(L["auto"])}</option><option value="light">{esc(L["light"])}</option><option value="dark">{esc(L["dark"])}</option></select></label>
<span id="nav-clock" class="count" aria-live="off"></span>
<span class="keys">{esc(L["keys"])}</span>
</nav>
{extra}<script type="application/json" id="deck-labels">{json.dumps(L, ensure_ascii=False)}</script>
{scripts}
</body>
</html>
"""


def build(slides_path, deck_dir):
    d = Deck(slides_path, deck_dir)
    page = d.page()
    return page, "\n".join(d.text) + "\n"


def main(argv):
    slides = ROOT / "data" / "deck" / "slides.json"
    deck = ROOT / "deck"
    if "--slides" in argv:
        slides = Path(argv[argv.index("--slides") + 1])
    if "--deck" in argv:
        deck = Path(argv[argv.index("--deck") + 1])
    try:
        page, text = build(slides, deck)
    except Problem as e:
        print(f"FAIL {e}")
        return 1
    out, txt = deck / "index.html", deck / "deck.txt"
    if "--check" in argv:
        stale = [p.name for p, want in ((out, page), (txt, text)) if not p.exists() or p.read_text() != want]
        if stale:
            print(f"FAIL deck/{' and deck/'.join(stale)} out of date with slides.json: run python3 tools/deck/build_deck.py")
            return 1
        print(f"deck: {page.count('<section ')} slides, current with slides.json")
        return 0
    out.write_text(page)
    txt.write_text(text)
    print(f"wrote {out} and {txt.name} ({page.count('<section ')} slides)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
