# The 3D sample's browser interactions: call run() from the project's
# tests/browser/interactions.py. The canvas draws at the size the core chose,
# the page says nothing is wrong, and the camera moves between two frames.
def shot(page):
    # a clip of the page, with the caret left alone, injects the least; WebKit
    # still gets a <style> (see run)
    return page.screenshot(clip=page.locator("#scene").bounding_box(), caret="initial")


def run(page, check, engine):
    check(page.eval_on_selector("#message", "e => e.textContent") == "", "no message to the reader")
    size = page.eval_on_selector("#scene", "c => [c.width, c.height]")
    check(size[0] >= 200 and size[1] >= 200, f"the drawing buffer is the size the core chose: {size}")
    if engine == "webkit":
        # Playwright's screenshots inject a <style> in WebKit, which the CSP
        # refuses and the check reports; the size and message above still ran
        return
    first = shot(page)
    page.wait_for_timeout(1500)
    check(shot(page) != first, "the camera moved between two frames")
