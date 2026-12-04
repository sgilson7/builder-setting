#!/usr/bin/env python3
"""Build the kit's sample deck in a scratch folder, put together as a project
would (tools/deck/assemble.py), and run deck_check.py on it. The reference
repository's check runs this in Chromium; set DECK_ENGINES for all three.

    python3 kits/presentations/tests/presentations/check_sample.py [--builder DIR]
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]


def main(argv):
    builder = Path(argv[argv.index("--builder") + 1]) if "--builder" in argv else KIT.parents[1]
    tmp = Path(tempfile.mkdtemp())
    try:
        shutil.copytree(KIT / "deck", tmp / "deck")
        shutil.copytree(KIT / "tools", tmp / "tools")
        (tmp / "data").mkdir()
        shutil.copytree(KIT / "data" / "deck", tmp / "data" / "deck")
        py = sys.executable
        subprocess.run([py, str(tmp / "tools/deck/assemble.py"), str(builder), str(tmp / "deck")], check=True, stdout=subprocess.DEVNULL)
        (tmp / "deck" / "flows").mkdir(exist_ok=True)   # empty in the kit, so git doesn't keep it
        shutil.copy2(builder / "kits/flowscene/deck/flows/sample.json", tmp / "deck/flows/sample.json")
        subprocess.run([py, str(tmp / "tools/deck/build_deck.py")], check=True, stdout=subprocess.DEVNULL)
        env = {**os.environ, "DECK_ENGINES": os.environ.get("DECK_ENGINES", "chromium")}
        return subprocess.run([py, str(KIT / "tests/presentations/deck_check.py"), "--deck", str(tmp / "deck")], env=env).returncode
    finally:
        shutil.rmtree(tmp)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
