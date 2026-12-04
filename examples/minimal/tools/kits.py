#!/usr/bin/env python3
"""Which of Builder's kits a request may need, and what each one needs before it is copied.

Every kit has a kits/<name>/kit.json: what it is for, the words a person uses
for it (not the tool's name), phrases that look like a match and are not, its
tier, what it costs and changes, the files a copy leaves in a project, and the
card that says when to use it. This script proposes; the agent decides, kit by
kit, and the opening entry of the journal shows the result in three bands:
will use, with your permission, left out (CLAUDE.md rule 26).

Tiers, and when a kit may be copied without asking:
  0  light, changes no reference default              on the default
  1  changes a reference default (D1-D30)              when Autonomy's Kits line is `defaults` or wider
  2  heavy: over 1 MB in the page, a download over 50 MB, or an install outside the project
                                                       when the Kits line is `any but off-origin`
  3  reaches off the origin (R7), copyleft, or moves what children type between devices
                                                       only after the person answers, even when named
A plan approved in advance (Autonomy's Plan line) lets tiers 0 to 2 go ahead.
A kit named in the brief's ## Kits section is permitted up to tier 2.

    python3 tools/kits.py --match [BRIEF.md]     candidates for the brief's description
    python3 tools/kits.py --match --text "..."   candidates for any text
    python3 tools/kits.py --index                the kit index, one line per kit
    python3 tools/kits.py --write-index          rewrite the index in kits/README.md
    python3 tools/kits.py --check                manifests well formed, index current and small enough
    python3 tools/kits.py --qa FILE              KitQA: each case's expected kits are proposed
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ask  # noqa: E402

TIERS = {0: "light", 1: "changes a default", 2: "heavy", 3: "off-origin, copyleft or children's data"}
KITS_LINE = {"ask": 0, "defaults": 1, "any but off-origin": 2}
FIELDS = {"name": str, "for": str, "words": list, "not": list, "tier": int, "page_bytes": int,
          "download": str, "changes": list, "files": list, "card": str}
INDEX_START, INDEX_END = "<!-- KIT INDEX: tools/kits.py --write-index -->", "<!-- /KIT INDEX -->"
INDEX_WORDS = 6


def home():
    h = ask.builder_home()
    if h is None:
        raise SystemExit("kits: Builder not found; set BUILDER_HOME to the Builder folder")
    return h


def manifests(h=None):
    h = h or home()
    out = {}
    for p in sorted((h / "kits").glob("*/kit.json")):
        out[p.parent.name] = json.loads(p.read_text())
    return out


def stem(w):
    """One stem for a word's common forms: phones/phone, saving/saved/save, simulating/simulation."""
    for suf, n in (("ches", 2), ("shes", 2), ("sses", 2), ("xes", 2), ("ies", 3), ("ions", 4), ("ion", 3),
                   ("ing", 3), ("ed", 2), ("s", 1)):
        if w.endswith(suf) and len(w) > len(suf) + 2 and not w.endswith("ss"):
            w = w[:-n] + ("y" if suf == "ies" else "")
            break
    return w[:-1] if w.endswith("e") and len(w) > 3 else w


def tokens(s):
    return [stem(w) for w in re.findall(r"[a-z0-9]+", s.lower().replace("-", " "))]


def found(phrase, text):
    """Whole-word match of a phrase in already-tokenised text (' a b c ')."""
    return f" {' '.join(tokens(phrase))} " in text


def match(desc, kits):
    """[(kit, words matched, look-alike phrases found)], most words first."""
    text = f" {' '.join(tokens(desc))} "
    out = []
    for name, k in kits.items():
        hits = [w for w in k["words"] if found(w, text)]
        if not hits:
            continue
        nots = [w for w in k["not"] if found(w, text)]
        # a word that only ever appears inside a look-alike phrase is not a hit
        if nots and all(any(found(h, f" {' '.join(tokens(n))} ") for n in nots) for h in hits):
            continue
        out.append((name, hits, nots))
    return sorted(out, key=lambda c: (-len(c[1]), c[0]))


def section(text, heading):
    out, inside = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            if inside:
                break
            inside = line[3:].strip().lower().startswith(heading)
            continue
        if inside:
            out.append(line)
    return out if inside else None


def description(brief):
    for line in brief.splitlines():
        if line.startswith("## ") and "word for word" in line.lower():
            body = section(brief, line[3:].strip().lower()) or []
            return " ".join(l.lstrip(">").strip() for l in body if l.startswith(">"))
    return ""


def first_value(line):
    """The first backticked value on a line, or, written plainly, the words after the colon."""
    m = re.search(r"`([^`]+)`", line)
    if m:
        return m.group(1).strip().lower()
    plain = line.split(":", 1)[1] if ":" in line else ""
    return re.split(r"[(.;]", plain, 1)[0].strip().lower()


def named(brief):
    """'choose', 'none', or the list of kit names in the brief's ## Kits section."""
    body = section(brief, "kits")
    if not body:
        return "choose"
    first = next((l for l in body if "`" in l), "")   # the value line; the explanation follows it
    vals = re.findall(r"`([^`]+)`", first)
    if not vals or vals[0].strip().lower() == "choose":
        return "choose"
    if vals[0].strip().lower() == "none":
        return "none"
    return [v.strip().strip("/").lower() for v in vals]


def autonomy_line(brief, label):
    for line in section(brief, "autonomy") or []:
        if line.lstrip("- ").lower().startswith(label.lower() + ":"):
            return first_value(line)
    return ""


def allowed_tier(brief):
    """The highest tier the agent may copy without the person's answer."""
    tier = KITS_LINE.get(autonomy_line(brief, "Kits"), 0)
    if autonomy_line(brief, "Plan") == "approved in advance":
        tier = max(tier, 2)
    return tier


def needs(kit, brief):
    """What copying this kit needs: 'nothing', 'named', 'autonomy' or 'your answer'."""
    t, names = kit["tier"], named(brief)
    if t == 0:
        return "nothing"
    if t < 3 and isinstance(names, list) and kit["name"] in names:
        return "named"
    if t < 3 and t <= allowed_tier(brief):
        return "autonomy"
    return "your answer"


def copied(root, kit):
    return [f for f in kit["files"] if (Path(root) / f).exists()]


def index_lines(kits):
    lines = ["Tier: 0 light, 1 changes a default, 2 heavy, 3 off-origin or copyleft. Each kit's `kit.json` has all its words.", ""]
    for name, k in kits.items():
        lines.append(f"- `{name}/` · {k.get('tier', '?')} · {', '.join((k.get('words') or [])[:INDEX_WORDS])}")
    return lines


def readme_index(text):
    if INDEX_START not in text or INDEX_END not in text:
        return None
    return text.split(INDEX_START, 1)[1].split(INDEX_END, 1)[0].strip("\n").splitlines()


def check(h=None):
    h = h or home()
    problems = []
    for d in sorted(p for p in (h / "kits").iterdir() if p.is_dir() and (p / "README.md").exists()):
        if not (d / "kit.json").exists():
            problems.append(f"kits/{d.name}/ has no kit.json")
    kits = {}
    for p in sorted((h / "kits").glob("*/kit.json")):
        try:
            k = json.loads(p.read_text())
        except ValueError as e:
            problems.append(f"{p.parent.name}/kit.json: {e}")
            continue
        for f, typ in FIELDS.items():
            if not isinstance(k.get(f), typ) or isinstance(k.get(f), bool):
                problems.append(f"{p.parent.name}/kit.json: {f!r} is missing or not a {typ.__name__}")
        if k.get("name") != p.parent.name:
            problems.append(f"{p.parent.name}/kit.json: name is {k.get('name')!r}")
        if not k.get("words"):
            problems.append(f"{p.parent.name}/kit.json: no words; a kit nobody can ask for is never proposed")
        if k.get("tier") not in TIERS:
            problems.append(f"{p.parent.name}/kit.json: tier {k.get('tier')!r} is not 0 to 3")
        if k.get("tier") == 0 and (k.get("changes") or k.get("page_bytes", 0) > 1_000_000 or k.get("download")):
            problems.append(f"{p.parent.name}/kit.json: tier 0, but it changes a default or is heavy")
        if isinstance(k.get("card"), str) and ask.unknown_citations(f"card:{k['card']}"):
            problems.append(f"{p.parent.name}/kit.json: card {k['card']} does not exist")
        kits[p.parent.name] = k
    readme = (h / "kits" / "README.md").read_text()
    have = readme_index(readme)
    if have is None:
        problems.append("kits/README.md has no kit index between its markers")
    elif have != index_lines(kits):
        problems.append("kits/README.md's kit index is out of date with the kit.json files: run tools/kits.py --write-index")
    elif not ask.unknown_citations("card:kits.readme.kit-index.p2"):
        problems.append(f"the kit index no longer fits one card ({ask.LIMIT} characters), so the start pack would "
                        "cut off its last kits: shorten the lines or INDEX_WORDS")
    return problems


def qa(path, h=None):
    kits = manifests(h)
    cases = json.loads(Path(path).read_text())["cases"]
    misses = []
    for c in cases:
        got = [n for n, _, _ in match(c["q"], kits)]
        wrong = [n for n in c.get("not", []) if n in got]
        if wrong:
            misses.append(f"MISS {c['q']!r}: {', '.join(wrong)} must not be proposed; proposed {', '.join(got)}")
            continue
        if c["expect"]:
            lost = [e for e in c["expect"] if e not in got]
            if lost:
                misses.append(f"MISS {c['q']!r}: expected {', '.join(lost)}; proposed {', '.join(got) or 'nothing'}")
        else:
            if got:
                misses.append(f"MISS {c['q']!r}: needs no kit, and {', '.join(got)} was proposed")
    return len(cases), misses


def main(argv):
    if "--check" in argv:
        problems = check()
        for p in problems:
            print(f"FAIL {p}")
        if not problems:
            print(f"kits: {len(manifests())} kit.json files well formed, the kit index current and within one card")
        return 1 if problems else 0
    if "--index" in argv:
        print("\n".join(index_lines(manifests())))
        return 0
    if "--write-index" in argv:
        p = home() / "kits" / "README.md"
        s = p.read_text()
        assert INDEX_START in s and INDEX_END in s, "kits/README.md has no index markers"
        head, rest = s.split(INDEX_START, 1)
        tail = rest.split(INDEX_END, 1)[1]
        p.write_text(head + INDEX_START + "\n" + "\n".join(index_lines(manifests())) + "\n" + INDEX_END + tail)
        print(f"kit index written to {p}")
        return 0
    if "--qa" in argv:
        n, misses = qa(argv[argv.index("--qa") + 1])
        for m in misses:
            print(m)
        print(f"KitQA: {n - len(misses)} of {n} cases right")
        return 1 if misses else 0
    if "--match" in argv:
        kits = manifests()
        if "--text" in argv:
            desc, brief = argv[argv.index("--text") + 1], ""
        else:
            rest = [a for a in argv if not a.startswith("--")]
            bpath = Path(rest[0]) if rest else Path("BRIEF.md")
            brief = bpath.read_text()
            desc = description(brief)
        names = named(brief) if brief else "choose"
        print(f"Read from the brief: Kits section {names if isinstance(names, str) else ', '.join(names)}; "
              f"Autonomy Kits line {autonomy_line(brief, 'Kits') or '(none: ask)'}; "
              f"Plan line {autonomy_line(brief, 'Plan') or '(none: read first)'}")
        print(f"So kits up to tier {allowed_tier(brief) if brief else 0} may be copied without asking.")
        for label, known in (("Kits", KITS_LINE), ("Plan", ("read first", "approved in advance"))):
            v = autonomy_line(brief, label) if brief else ""
            if v and v not in known:
                print(f"WARNING: Autonomy's {label} line says {v!r}, which is not one of {', '.join(known)}; it counts as the default")
        cands = match(desc, kits)
        if isinstance(names, list):
            cands += [(n, ["named in the brief"], []) for n in names if n in kits and n not in [c[0] for c in cands]]
        if not cands:
            print("No kit's words appear in the description. Say in the opening entry's Kits section that none was proposed.")
        for name, hits, nots in cands:
            k = kits[name]
            need = needs(k, brief) if brief else ("nothing" if k["tier"] == 0 else "your answer")
            print(f"\n{name}/  tier {k['tier']} ({TIERS[k['tier']]})  needs: {need}")
            print(f"  for: {k['for']}")
            print(f"  matched: {', '.join(hits)}" + (f"   look-alikes found: {', '.join(nots)}" if nots else ""))
            if k["changes"]:
                print(f"  changes: {', '.join(k['changes'])}")
            if k["page_bytes"] or k["download"]:
                print(f"  cost: {k['page_bytes'] // 1000} KB in the page" + (f"; {k['download']}" if k["download"] else ""))
            print(f"  read first: card:{k['card']}")
        print("\nThese are candidates, not decisions: read each card, then keep or drop each kit with a reason (rule 26).")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
