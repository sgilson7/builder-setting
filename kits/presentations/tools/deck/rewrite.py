#!/usr/bin/env python3
"""A deck's words, out to a kit for rewriting (by Astra or a person) and back in.

    python3 tools/deck/rewrite.py out KIT.md     write every string in slides.json, one per line
    python3 tools/deck/rewrite.py in KIT.md      put a rewritten kit back into slides.json, after checking it

Each entry is one line, "[id kind ≤N] text", under a "## Slide id" heading; ≤N
is the room a short label has. `in` refuses a kit whose ids changed, and lists
every entry that lost a number, a placeholder ({v:NAME}, {n}), a code span or a
link, that outgrew its room, or that came back empty; it writes nothing then.

After the author's ToyTalk deck's copy.py, which the Game AI, SnapClass and
Cube Circles decks each rebuilt in their own form. Here the words come from
slides.json, not the page, so no tags are needed. Words inside FlowScene and
Manim scene files are not in the kit; their own files hold them.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SLIDES = ROOT / "data" / "deck" / "slides.json"
KEEP = re.compile(r"\{[a-z_]+(?::[^{}]+)?\}|\d+(?:[.,]\d+)*%?|`[^`]+`|\]\([^)]+\)")
TEXT_FIELDS = (("title", "slide title", 12), ("sub", "subtitle", None), ("byline", "byline", None),
               ("alt", "description for screen readers", None), ("prov", "source mark", 8),
               ("who", "demo: who and where", None), ("back", "demo: back to the deck", None), ("notes", "speaker notes", None))


def blocks(sid, field, items):
    for k, b in enumerate(items):
        (kind, val), = b.items()
        if kind in ("list", "steps"):
            for j, x in enumerate(val):
                yield (f"{sid}.{field}.{k}.{j}", "list item", (field, k, kind, j), x, None)
        else:
            yield (f"{sid}.{field}.{k}", {"p": "text", "big": "big line", "note": "note", "h": "heading"}[kind], (field, k, kind), val, None)


def entries(data):
    """(id, kind, path, text, room) for every string a reader sees, in reading order."""
    yield ("deck.title", "page title", ("title",), data["title"], None)
    for name, val in data["labels"].items():
        if isinstance(val, str):
            yield (f"label.{name}", "control label", ("labels", name), val, len(val) + 4)
    for si, s in enumerate(data["slides"]):
        sid = s["id"]
        for field, kind, extra in TEXT_FIELDS:
            if s.get(field):
                yield (f"{sid}.{field}", kind, ("slides", si, field), s[field], len(s[field]) + extra if extra else None)
        for field in ("body", "side"):
            for cid, kind, path, text, room in blocks(sid, field, s.get(field, [])):
                yield (cid, kind, ("slides", si) + path, text, room)
        if s["kind"] == "stepper":
            for j, st in enumerate(s["steps"]):
                yield (f"{sid}.step.{j}", "diagram step", ("slides", si, "steps", j, "t"), st["t"], None)
        if s["kind"] == "demo":
            for j, x in enumerate(s["steps"]):
                yield (f"{sid}.demo.{j}", "demo step", ("slides", si, "steps", j), x, None)
        if s["kind"] == "table":
            for j, h in enumerate(s["table"]["head"]):
                yield (f"{sid}.head.{j}", "table heading", ("slides", si, "table", "head", j), h, len(h) + 8)
            for r, row in enumerate(s["table"]["rows"]):
                for c, cell in enumerate(row):
                    yield (f"{sid}.cell.{r}.{c}", "table cell", ("slides", si, "table", "rows", r, c), cell, None)
        if s["kind"] == "refs":
            for j, x in enumerate(s["refs"]):
                yield (f"{sid}.ref.{j}", "reference", ("slides", si, "refs", j), x, None)


def resolve(data, path):
    """The container and key a path ends at: ("slides", 2, "body", 0, "p") is
    slides[2]["body"][0], key "p"; a list item's path ends with its index."""
    node = data
    for k in path[:-1]:
        node = node[k]
    return node, path[-1]


def get(data, path):
    node, key = resolve(data, path)
    return node[key]


def put(data, path, text):
    node, key = resolve(data, path)
    node[key] = text


def write_kit(path, rows):
    lines = ["# Words to rewrite", "",
             "Change only the text after each ]. Keep every number, {placeholder}, `code` and link; stay within ≤N characters where it says.",
             ""]
    for cid, kind, _, text, room in rows:
        if cid.endswith(".title") and cid != "deck.title":
            lines.append(f"\n## Slide {cid[:-6]}\n")
        lines.append(f"[{cid} {kind}{f' ≤{room}' if room else ''}] {text}")
    Path(path).write_text("\n".join(lines) + "\n")


def read_kit(path):
    got = {}
    for line in Path(path).read_text().splitlines():
        m = re.match(r"\[([\w.-]+) [^\]]*\] ?(.*)$", line)
        if m:
            if m[1] in got:
                raise SystemExit(f"id twice in the kit: {m[1]}")
            got[m[1]] = m[2].strip()
    return got


def check(rows, got):
    ids = [r[0] for r in rows]
    missing, extra = [i for i in ids if i not in got], [i for i in got if i not in ids]
    if missing or extra:
        return [f"ids changed. missing: {missing}; added: {extra}"]
    problems = []
    for cid, _kind, _path, text, room in rows:
        new = got[cid]
        lost = [k for k in KEEP.findall(text) if k not in new]
        if lost:
            problems.append(f"{cid} lost {', '.join(lost)}")
        if room and len(new) > room:
            problems.append(f"{cid} is {len(new)} characters; it has room for {room}")
        if not new:
            problems.append(f"{cid} is empty")
    return problems


def main(argv, slides=SLIDES):
    if len(argv) != 2 or argv[0] not in ("out", "in"):
        raise SystemExit(__doc__)
    data = json.loads(Path(slides).read_text())
    rows = list(entries(data))
    if argv[0] == "out":
        write_kit(argv[1], rows)
        print(f"wrote {len(rows)} entries to {argv[1]}")
        return 0
    got = read_kit(argv[1])
    problems = check(rows, got)
    if problems:
        print("\n".join(problems))
        print(f"{len(problems)} entries to look at; slides.json not changed")
        return 1
    for cid, _kind, path, _text, _room in rows:
        put(data, path, got[cid])
    Path(slides).write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n")
    print(f"put back {len(rows)} entries; now run python3 tools/deck/build_deck.py")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
