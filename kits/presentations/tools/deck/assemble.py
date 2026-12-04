#!/usr/bin/env python3
"""Copy into a project's deck/ the files a deck reads from Builder's other kits:
the theme and fonts from kits/manim, the engine from kits/flowscene, and the
FlowScene words from the template's journal. Run once after copying this kit;
again only to take a newer version of those files.

    python3 tools/deck/assemble.py BUILDER DECK     (BUILDER: the builder-setting folder)
"""
import shutil
import sys
from pathlib import Path

FILES = {
    "kits/manim/deck/manim/theme.css": "manim/theme.css",
    "kits/manim/deck/fonts/PublicSans-wght.ttf": "fonts/PublicSans-wght.ttf",
    "kits/manim/deck/fonts/JetBrainsMono-wght.ttf": "fonts/JetBrainsMono-wght.ttf",
    "kits/manim/deck/fonts/PublicSans-OFL.txt": "fonts/PublicSans-OFL.txt",
    "kits/manim/deck/fonts/JetBrainsMono-OFL.txt": "fonts/JetBrainsMono-OFL.txt",
    "kits/manim/deck/fonts/SHA256SUMS": "fonts/SHA256SUMS",
    "kits/flowscene/deck/flowscene/engine.js": "flowscene/engine.js",
    "kits/flowscene/deck/flowscene/engine.css": "flowscene/engine.css",
    "template/tools/journal/flowscene/labels.json": "flowscene/labels.json",
}
# A deck with Manim slides also needs the player (README: Manim).
MANIM = {"kits/manim/deck/manim/player.js": "manim/player.js", "kits/manim/deck/manim/player.css": "manim/player.css"}


def main(builder, deck, manim=False):
    builder, deck = Path(builder), Path(deck)
    for src, dst in {**FILES, **(MANIM if manim else {})}.items():
        (deck / dst).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(builder / src, deck / dst)
    print(f"copied {len(FILES) + (len(MANIM) if manim else 0)} files into {deck}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        raise SystemExit(__doc__)
    main(*args, manim="--manim" in sys.argv)
