"""The presentations kit's own tests: the build, its refusals, the copy round
trip, the public copy, and the deck's scripts. Standard library only; the
browser check is deck_check.py.

Each test builds the sample deck in a scratch folder put together the way a
project does (tools/deck/assemble.py, then the FlowScene sample scene).

    python3 -m unittest discover -s kits/presentations/tests/presentations
"""
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

KIT = Path(__file__).resolve().parents[2]
BUILDER = Path(__import__("os").environ.get("BUILDER_HOME") or KIT.parents[1])  # prove-checks.sh tests a planted copy of the kit
sys.path.insert(0, str(KIT / "tools" / "deck"))
import build_deck  # noqa: E402
import rewrite  # noqa: E402  (not copy.py: that name shadows the standard library)
import publish  # noqa: E402
import assemble  # noqa: E402


def quiet(f, *a, **k):
    with redirect_stdout(io.StringIO()) as out:
        r = f(*a, **k)
    return r, out.getvalue()


class Sample(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        shutil.copytree(KIT / "deck", self.tmp / "deck")
        (self.tmp / "data").mkdir()
        shutil.copytree(KIT / "data" / "deck", self.tmp / "data" / "deck")
        quiet(assemble.main, BUILDER, self.tmp / "deck")
        (self.tmp / "deck" / "flows").mkdir(exist_ok=True)   # empty in the kit, so git doesn't keep it
        shutil.copy2(BUILDER / "kits" / "flowscene" / "deck" / "flows" / "sample.json", self.tmp / "deck" / "flows" / "sample.json")
        self.slides = self.tmp / "data" / "deck" / "slides.json"

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def data(self):
        return json.loads(self.slides.read_text())

    def save(self, d):
        self.slides.write_text(json.dumps(d, ensure_ascii=False))

    def build(self, *extra):
        return quiet(build_deck.main, ["--slides", str(self.slides), "--deck", str(self.tmp / "deck"), *extra])

    def slide(self, d, sid):
        return next(s for s in d["slides"] if s["id"] == sid)


class TheBuild(Sample):
    def test_the_sample_builds_and_is_then_current(self):
        self.assertEqual(self.build()[0], 0)
        r, out = self.build("--check")
        self.assertEqual(r, 0, out)
        page = (self.tmp / "deck" / "index.html").read_text()
        self.assertEqual(page.count("<section "), 7)
        self.assertIn('class="layout-talk"', page)

    def test_a_changed_slide_makes_the_page_stale(self):
        self.build()
        d = self.data()
        self.slide(d, "why")["title"] = "Why slides are data"
        self.save(d)
        r, out = self.build("--check")
        self.assertEqual(r, 1)
        self.assertIn("out of date", out)

    def test_every_step_and_note_is_in_the_text_copy(self):
        self.build()
        txt = (self.tmp / "deck" / "deck.txt").read_text()
        for s in self.data()["slides"]:
            for st in s.get("steps", []):
                self.assertIn(st["t"] if isinstance(st, dict) else st, txt)
        self.assertIn("The page sends the note as a POST request.", txt, "the FlowScene's steps too")
        self.assertIn("Slides as data, animations you can step through", txt, "and the title slide's subtitle")

    def test_a_placeholder_with_no_value_stops_the_build(self):
        d = self.data()
        del d["values"]["engines"]
        self.save(d)
        r, out = self.build()
        self.assertEqual(r, 1)
        self.assertIn("no value for {v:engines}", out)

    def test_a_step_with_no_words_stops_the_build(self):
        d = self.data()
        self.slide(d, "build")["steps"][1]["t"] = " "
        self.save(d)
        self.assertIn("step 2 has no words", self.build()[1])

    def test_a_diagram_with_no_title_stops_the_build(self):
        svg = self.tmp / "deck" / "fig" / "build.svg"
        svg.write_text(re.sub(r"<title[^<]*</title>", "", svg.read_text()))
        self.assertIn("needs role=\"img\" and a <title>", self.build()[1])

    def test_a_diagram_lighting_a_step_it_does_not_have_stops_the_build(self):
        d = self.data()
        self.slide(d, "build")["steps"].pop()
        self.save(d)
        self.assertIn("lights part 3, and there are 3 steps", self.build()[1])

    def test_a_figure_with_no_alt_stops_the_build(self):
        d = self.data()
        d["slides"].append({"id": "pic", "kind": "figure", "title": "A picture", "fig": "fig/build.svg", "alt": "",
                            "notes": "n", "minutes": 0})
        self.save(d)
        self.assertIn("a figure needs alt text", self.build()[1])

    def test_two_slides_with_one_id_stop_the_build(self):
        d = self.data()
        self.slide(d, "refs")["id"] = "why"
        self.save(d)
        self.assertIn("two slides share an id", self.build()[1])

    def test_a_talk_slide_with_no_notes_stops_the_build(self):
        d = self.data()
        del self.slide(d, "checks")["notes"]
        self.save(d)
        self.assertIn("slide checks: a talk's slides each have notes and minutes", self.build()[1])

    def test_a_talk_too_long_for_its_slot_stops_the_build(self):
        d = self.data()
        self.slide(d, "why")["minutes"] = 9
        self.save(d)
        self.assertIn("is 5 to 8", self.build()[1])

    def test_the_short_cut_must_fit_its_slot(self):
        d = self.data()
        self.slide(d, "checks")["cut"] = True
        self.save(d)
        self.assertIn("cut_minutes is 2 to 4", self.build()[1])

    def test_the_page_loads_nothing_from_another_origin_and_says_so(self):
        self.build()
        page = (self.tmp / "deck" / "index.html").read_text()
        self.assertIn("Content-Security-Policy\" content=\"default-src 'self'", page)
        for url in re.findall(r'(?:src|href)="([^"]+)"', page):
            self.assertFalse(re.match(r"(https?:)?//", url), url)
        css = "".join(p.read_text() for p in (self.tmp / "deck").rglob("*.css"))
        self.assertNotIn("fonts.googleapis", css)


class TheCopyRoundTrip(Sample):
    def edit(self, k, old, new):
        """A scripted edit of the kit that asserts it matched (CLAUDE.md rule 8)."""
        text = k.read_text()
        self.assertEqual(text.count(old), 1, old)
        k.write_text(text.replace(old, new))

    def kit(self):
        k = self.tmp / "kit.md"
        quiet(rewrite.main, ["out", str(k)], slides=self.slides)
        return k

    def test_an_unchanged_kit_comes_back_unchanged(self):
        before = self.data()
        r, _ = quiet(rewrite.main, ["in", str(self.kit())], slides=self.slides)
        self.assertEqual(r, 0)
        self.assertEqual(self.data(), before)

    def test_a_rewrite_comes_back_into_its_slide(self):
        k = self.kit()
        self.edit(k, "] Why slides as data\n", "] Why the slides are data\n")
        r, out = quiet(rewrite.main, ["in", str(k)], slides=self.slides)
        self.assertEqual(r, 0, out)
        self.assertEqual(self.slide(self.data(), "why")["title"], "Why the slides are data")

    def test_a_rewrite_that_loses_a_placeholder_is_refused(self):
        k = self.kit()
        self.edit(k, "in {v:engines} engines", "in several engines")
        before = self.slides.read_text()
        r, out = quiet(rewrite.main, ["in", str(k)], slides=self.slides)
        self.assertEqual(r, 1)
        self.assertIn("checks.cell.2.1 lost {v:engines}", out)
        self.assertEqual(self.slides.read_text(), before, "nothing written")

    def test_a_label_that_outgrows_its_room_is_refused(self):
        k = self.kit()
        self.edit(k, "[label.notes control label ≤9] Notes", "[label.notes control label ≤9] Speaker notes")
        self.assertIn("label.notes is 13 characters; it has room for 9", quiet(rewrite.main, ["in", str(k)], slides=self.slides)[1])

    def test_a_kit_with_a_missing_entry_is_refused(self):
        k = self.kit()
        k.write_text("\n".join(l for l in k.read_text().splitlines() if not l.startswith("[refs.ref.0 ")))
        self.assertIn("ids changed. missing: ['refs.ref.0']", quiet(rewrite.main, ["in", str(k)], slides=self.slides)[1])


class ThePublicCopy(Sample):
    def target(self):
        t = self.tmp / "site"
        t.mkdir()
        subprocess.run(["git", "init", "-q", str(t)], check=True)
        (t / "left-over.html").write_text("old")
        return t

    def test_it_copies_only_what_the_page_uses_and_clears_the_rest(self):
        self.build()
        t = self.target()
        (self.tmp / "deck" / "fig" / "unused.png").write_bytes(b"x")
        r, out = quiet(publish.main, [str(t), "--deck", str(self.tmp / "deck")])
        self.assertEqual(r, 0, out)
        self.assertTrue((t / "index.html").exists())
        self.assertFalse((t / "fig" / "build.svg").exists(), "a stepper's SVG is in the page, not a file")
        self.assertTrue((t / "flowscene" / "engine.js").exists() and (t / "fonts" / "PublicSans-OFL.txt").exists())
        self.assertFalse((t / "left-over.html").exists())
        self.assertFalse((t / "fig" / "unused.png").exists())

    def test_a_banned_string_stops_the_copy_and_writes_nothing(self):
        self.build()
        t = self.target()
        banned = self.tmp / "banned.txt"
        self.assertIn("Why slides as data", (self.tmp / "deck" / "index.html").read_text())
        banned.write_text("# names that must never go public\nwhy slides AS data\n")
        r, out = quiet(publish.main, [str(t), "--deck", str(self.tmp / "deck"), "--banned", str(banned)])
        self.assertEqual(r, 1)
        self.assertIn("contains a banned string", out)
        self.assertNotIn("slides as data", out.lower(), "the string itself is not printed")
        self.assertTrue((t / "left-over.html").exists(), "nothing touched")


class TheScripts(unittest.TestCase):
    """The deck's scripts hold no number but 0 and 1 (D3: numbers go in the
    labels) and never put data into the page as HTML."""

    def code(self, name):
        src = (KIT / "deck" / "talk" / name).read_text()
        src = re.sub(r"/\*.*?\*/", " ", src, flags=re.S)
        src = re.sub(r"//[^\n]*", " ", src)
        return re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|/(?:\\.|[^/\\\n])+/[gimsuy]*(?=[.;,)\s])', '""', src)

    def test_the_scripts_hold_no_number_but_0_and_1(self):
        for name in ("talk.js", "stepper.js"):
            nums = [n for n in re.findall(r"(?<![\w.$])\d+(?:\.\d+)?", self.code(name)) if n not in ("0", "1")]
            self.assertEqual(nums, [], f"{name}: {nums}")

    def test_the_scripts_set_no_html(self):
        for name in ("talk.js", "stepper.js"):
            self.assertNotIn("innerHTML", self.code(name), name)


if __name__ == "__main__":
    unittest.main()
