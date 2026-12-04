#!/usr/bin/env python3
"""A deck in the browser, the way a person presents and reads it.

Serves deck/ (with byte ranges, tools/deck/serve.py) and opens it in Chromium,
Firefox and WebKit, then opens it again from disk. It fails on:
- a slide the arrow keys don't reach, in order, from the first to the last
  and back, or one its #id (or an old #slide-N link) doesn't open;
- a console error, a failed request or an HTTP status of 400 or more
  (cancelled loads aside: Firefox reports a load it cancelled as failed), or
  any request to another origin;
- at phone (390x844), laptop (1366x768) and projector (1280x720, 1920x1080)
  sizes in light and dark: a page wider than the window, or in the talk layout
  a heading, line or table cell outside the slide;
- a step-through diagram that doesn't step (Play, Step, the clicker stepping it
  before the slide moves on) or, under reduced motion, doesn't open on its
  last step;
- N that doesn't show the notes, T that doesn't change the background, C that
  doesn't keep to the short version's slides;
- a deck with no Manim slide that doesn't work opened from disk.

After the author's Game AI deck's deck_check.py (sizes, themes, notes, the
stepper's controls) and the Cube Circles talk's (three engines, other origins,
the slide frame, the clicker, N and C).

    python3 kits/presentations/tests/presentations/deck_check.py [--deck DIR]
    DECK_ENGINES=chromium python3 .../deck_check.py      one engine
"""
import os
import sys
import threading
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

KIT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KIT / "tools" / "deck"))
import serve  # noqa: E402

SIZES = [(390, 844), (1366, 768), (1280, 720), (1920, 1080)]
failures = []


def check(ok, what):
    print(("  PASS " if ok else "  FAIL ") + what)
    if not ok:
        failures.append(what)


def watch(page, origin, seen):
    def on_request(r):
        u = urlparse(r.url)
        if u.scheme in ("http", "https") and f"{u.scheme}://{u.netloc}" != origin:
            seen["foreign"].append(r.url)

    def on_failed(r):
        if "cancel" not in (r.failure or "").lower() and "aborted" not in (r.failure or "").lower():
            seen["failed"].append(f"{r.url} {r.failure}")

    page.on("request", on_request)
    page.on("requestfailed", on_failed)
    page.on("response", lambda r: r.status >= 400 and seen["failed"].append(f"{r.url} {r.status}"))
    page.on("console", lambda m: m.type == "error" and seen["errors"].append(m.text))
    page.on("pageerror", lambda e: seen["errors"].append(str(e)))


def ready(page):
    page.wait_for_selector("body[data-ready='true']", state="attached", timeout=20000)


def ids(page):
    return page.eval_on_selector_all("#deck > section", "s => s.map(x => x.id)")


def state(page):
    return page.evaluate("""() => {
      const s = document.querySelector('#deck > section.cur');
      const st = s && s.querySelector('.st[data-steps]');
      return {id: s && s.id, count: document.getElementById('nav-count').textContent,
              step: st ? Number(st.dataset.step) : null, steps: st ? Number(st.dataset.steps) : null};
    }""")


def outside(page):
    """Text in the talk layout's 16:9 slide that runs outside it, and a page wider
    than the window."""
    return page.evaluate("""() => {
      const out = [];
      if (document.documentElement.scrollWidth > innerWidth + 1) out.push('page ' + document.documentElement.scrollWidth + ' wide');
      const s = document.querySelector('#deck > section.cur');
      const talk = document.body.classList.contains('layout-talk') && getComputedStyle(s).aspectRatio !== 'auto';
      if (!talk) return out;
      const box = s.getBoundingClientRect();
      s.querySelectorAll('.frame h1, .frame h2, .frame h3, .frame p, .frame li, .frame td, .frame th').forEach(e => {
        if (e.closest('details:not([open]), .notes')) return;
        const r = e.getBoundingClientRect();
        if (r.width && (r.right > box.right + 1 || r.bottom > box.bottom + 1 || r.left < box.left - 1))
          out.push(s.id + ' ' + e.tagName.toLowerCase() + ' "' + e.textContent.trim().slice(0, 30) + '"');
      });
      return out;
    }""")


def walk(page, slides):
    page.goto(page.url.split("#")[0] + "#" + slides[0])
    page.wait_for_timeout(200)
    seen = [state(page)["id"]]
    for _ in range(len(slides) * 12):
        if seen[-1] == slides[-1]:
            break
        page.keyboard.press("ArrowRight")
        now = state(page)["id"]
        if now != seen[-1]:
            seen.append(now)
    check(seen == slides, f"→ reaches every slide in order ({len(seen)} of {len(slides)})")
    back = [seen[-1]]
    for _ in range(len(slides) * 12):
        if back[-1] == slides[0]:
            break
        page.keyboard.press("ArrowLeft")
        now = state(page)["id"]
        if now != back[-1]:
            back.append(now)
    check(back == slides[::-1], "← comes back through every slide")


def run(p, engine, base, file_url):
    print(f"[{engine}]")
    b = getattr(p, engine).launch()
    origin = base.rstrip("/")
    seen = {"foreign": [], "failed": [], "errors": []}
    ctx = b.new_context(viewport={"width": 1280, "height": 720})
    page = ctx.new_page()
    watch(page, origin, seen)
    page.goto(base)
    ready(page)
    slides = ids(page)
    walk(page, slides)
    for k, sid in enumerate(slides, 1):
        page.goto(f"{base}#{sid}")
        page.wait_for_timeout(50)
        if state(page)["id"] != sid:
            check(False, f"#{sid} opens its slide")
    check(True, f"each of the {len(slides)} slides opens by its #id")
    page.goto(f"{base}#slide-2")
    page.wait_for_timeout(100)
    check(state(page)["id"] == slides[1], "an old #slide-2 link opens the second slide")

    # the clicker steps a diagram first, then moves on; Play and Step work
    for sid in slides:
        page.goto(f"{base}#{sid}")
        page.wait_for_timeout(100)
        s = state(page)
        if s["steps"] is None:
            continue
        check(s["step"] == 1, f"{sid}: the diagram opens on step 1")
        page.keyboard.press("ArrowRight")
        check(state(page)["step"] == 2 and state(page)["id"] == sid, f"{sid}: the clicker steps the diagram before leaving the slide")
        play = page.locator(f"#{sid} .st-ctl [data-act='play']")
        before = play.inner_text()
        play.click()
        check(play.inner_text() != before, f"{sid}: Play becomes Pause")
        play.click()
        check(play.inner_text() == before, f"{sid}: and back")
        n = page.locator(f"#{sid} .st-list li").count()
        check(n == s["steps"], f"{sid}: every step is in the list as text ({n})")

    # N, T, C
    page.goto(f"{base}#{slides[0]}")
    page.keyboard.press("n")
    shown = page.evaluate("""() => { const n = document.querySelector('#deck > section.cur .notes');
        return !!n && getComputedStyle(n).display !== 'none' && n.getBoundingClientRect().height > 0; }""")
    check(shown, "N shows the notes")
    page.keyboard.press("n")
    bg = page.evaluate("getComputedStyle(document.body).backgroundColor")
    page.keyboard.press("t")
    page.keyboard.press("t")
    check(page.evaluate("getComputedStyle(document.body).backgroundColor") != bg, "T changes the theme")
    cut = page.eval_on_selector_all("#deck > section[data-cut]", "s => s.length")
    if cut:
        page.keyboard.press("c")
        total = page.inner_text("#nav-count").split("/")[-1].strip()
        check(total == str(cut), f"C keeps to the {cut} short-version slides (count says {total})")
    ctx.close()

    # sizes and themes
    for scheme in ("light", "dark"):
        for w, h in SIZES:
            ctx = b.new_context(viewport={"width": w, "height": h}, color_scheme=scheme)
            pg = ctx.new_page()
            watch(pg, origin, seen)
            pg.goto(base)
            ready(pg)
            bad = []
            for sid in slides:
                pg.evaluate(f"location.hash = '{sid}'")
                pg.wait_for_timeout(60)
                bad += outside(pg)
            check(not bad, f"{w}x{h} {scheme}: nothing outside its slide or the window {bad[:3]}")
            ctx.close()

    # reduced motion: diagrams open on their last step
    ctx = b.new_context(viewport={"width": 1280, "height": 720}, reduced_motion="reduce")
    pg = ctx.new_page()
    pg.goto(base)
    ready(pg)
    for sid in slides:
        pg.goto(f"{base}#{sid}")
        pg.wait_for_timeout(60)
        s = state(pg)
        if s["steps"] is not None:
            check(s["step"] == s["steps"], f"{sid}: under reduced motion the diagram opens on its last step")
    ctx.close()

    # opened from disk
    if file_url:
        ctx = b.new_context(viewport={"width": 1280, "height": 720})
        pg = ctx.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(file_url)
        ready(pg)
        pg.evaluate(f"location.hash = '{slides[-1]}'")
        pg.wait_for_timeout(100)
        check(state(pg)["id"] == slides[-1] and not errs, f"opened from disk, it works {errs[:2]}")
        ctx.close()

    check(not seen["foreign"], f"no request to another origin {seen['foreign'][:3]}")
    check(not seen["failed"], f"no failed request {seen['failed'][:3]}")
    check(not seen["errors"], f"no console error {seen['errors'][:3]}")
    b.close()


def main(argv):
    deck = Path(argv[argv.index("--deck") + 1]) if "--deck" in argv else KIT.parents[1] / "deck"
    deck = deck.resolve()
    s = serve.server(deck)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{s.server_address[1]}/"
    manim = "data-manim=" in (deck / "index.html").read_text()
    file_url = None if manim else (deck / "index.html").as_uri()
    engines = os.environ.get("DECK_ENGINES", "chromium,firefox,webkit").split(",")
    with sync_playwright() as p:
        for e in engines:
            run(p, e, base, file_url)
    s.shutdown()
    print(f"\nDECK CHECK {'PASSED' if not failures else 'FAILED: ' + str(len(failures)) + ' problem(s)'}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
