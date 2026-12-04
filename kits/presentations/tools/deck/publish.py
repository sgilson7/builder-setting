#!/usr/bin/env python3
"""Copy the built deck, and only what its slides use, into the clone that serves it.

The usual path for a deck: a private review copy first, then, on the person's
word, its own GitHub Pages repository, linked from their site. This script
writes that repository's files; the commit and push are done by hand.

Into TARGET (a git clone) it copies the page, deck.txt, the styles and scripts
the page links, the fonts with their licences, every figure the slides show,
and for each Manim slide its scene file cut to the fields the player reads and
its media. Everything else in the clone except .git is removed first, so
nothing left from an earlier copy stays. Before anything is written, every text
file is searched for the strings in BANNED (one per line; a file kept outside
the repository when it holds names), and a single hit stops the copy.

After the author's Cube Circles publish.py (copy only what the slides use; the
scene fields the Manim kit's publish.py keeps, after the CSC 226 animations
repository had to be recreated when course-source lines were pushed) and the
Qwen/Kokoro voice deck's public.py (private strings asserted absent).

    python3 tools/deck/publish.py TARGET [--banned FILE] [--deck DIR]
"""
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCENE_KEEP = ("id", "title", "width", "height", "steps")
FONTS = ("fonts/PublicSans-wght.ttf", "fonts/JetBrainsMono-wght.ttf", "fonts/PublicSans-OFL.txt",
         "fonts/JetBrainsMono-OFL.txt", "fonts/SHA256SUMS")
TEXT = (".html", ".txt", ".css", ".js", ".json", ".svg", ".md")


def plan(deck):
    """{published path: bytes} for everything the page uses."""
    page = (deck / "index.html").read_text()
    used = {"index.html", "deck.txt", *FONTS}
    used |= set(re.findall(r'<link rel="stylesheet" href="([^"]+)"', page))
    used |= set(re.findall(r'<script src="([^"]+)"', page))
    used |= set(re.findall(r'<img src="([^"]+)"', page))
    out = {rel: (deck / rel).read_bytes() for rel in sorted(used)}
    for sid in re.findall(r'data-manim="([\w-]+)"', page):
        scene = json.loads((deck / "scenes" / f"{sid}.json").read_text())
        out[f"scenes/{sid}.json"] = (json.dumps({k: scene[k] for k in SCENE_KEEP if k in scene}, indent=1) + "\n").encode()
        for f in sorted((deck / "media" / sid).rglob("*")):
            if f.is_file():
                out[f.relative_to(deck).as_posix()] = f.read_bytes()
    out[".nojekyll"] = b""
    return out


def leaks(files, banned):
    """(path, string) for every banned string in a text file, case ignored."""
    hits = []
    for rel, data in files.items():
        if rel.endswith(TEXT):
            text = data.decode("utf-8", "replace").lower()
            hits += [(rel, b) for b in banned if b.lower() in text]
    return hits


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    if len(args) < 1:
        raise SystemExit(__doc__)
    deck = Path(argv[argv.index("--deck") + 1]) if "--deck" in argv else ROOT / "deck"
    args = [a for a in args if a != str(deck)]
    target = Path(args[0]).resolve()
    banned = []
    if "--banned" in argv:
        bfile = Path(argv[argv.index("--banned") + 1])
        banned = [l.strip() for l in bfile.read_text().splitlines() if l.strip() and not l.startswith("#")]
        args = [a for a in args if a != str(bfile)]
    if not (target / ".git").exists():
        print(f"FAIL {target} is not a git clone")
        return 1
    files = plan(deck)
    hits = leaks(files, banned)
    if hits:
        for rel, b in hits:
            print(f"FAIL {rel} contains a banned string ({b[:2]}…)")
        print("nothing copied")
        return 1
    for p in target.iterdir():
        if p.name != ".git":
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    for rel, data in files.items():
        (target / rel).parent.mkdir(parents=True, exist_ok=True)
        (target / rel).write_bytes(data)
    size = sum(len(d) for d in files.values())
    print(f"copied {len(files)} files, {size / 1e6:.1f} MB, into {target}; checked against {len(banned)} banned strings")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
