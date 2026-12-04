/* A deck's controls (the presentations kit; tools/deck/build_deck.py writes the
   page). One section of #deck at a time; the hash names it, and an old
   #slide-N link still lands. After the author's Cube Circles talk deck (which
   was after the Manim kit's deck.js and the Game AI deck's notes), with the
   Game AI deck's swipe:
   - a clicker, Space or the arrow keys step through a slide's animation
     first, then move to the next slide; an animation with focus keeps ← and →;
   - N shows the speaker notes, C shows only the slides marked for the short
     cut, T cycles the theme, Home and End go to the first and last slide;
   - the bar shows the time since the first move.
   Holds no number but 0 and 1: the clock's tick and the swipe distance come
   from the page's deck-labels, and minutes are formatted by Intl. */
(function () {
  "use strict";
  const labels = JSON.parse(document.getElementById("deck-labels").textContent);
  const all = [...document.querySelectorAll("#deck > section")];
  const pick = document.getElementById("nav-pick");
  const count = document.getElementById("nav-count");
  const clock = document.getElementById("nav-clock");
  const bNotes = document.getElementById("nav-notes");
  const bCut = document.getElementById("nav-cut");
  const theme = document.getElementById("nav-theme");
  let cur = all[0], started = null;

  const shown = () => document.body.classList.contains("cut") ? all.filter(s => s.hasAttribute("data-cut")) : all;
  function fillPick() {
    pick.textContent = "";
    shown().forEach((s, k) => {
      const o = document.createElement("option");
      o.value = s.id;
      o.textContent = (k + 1) + ". " + s.dataset.title;
      pick.appendChild(o);
    });
  }
  /* The slide's step-through animation, if it has one: a stepper (data-act
     buttons) or a Manim player (its .mp-ctl buttons: back, play, next, restart). */
  function controls(s) {
    const st = s.querySelector(".st[data-steps]");
    if (st) {
      const b = a => st.querySelector('[data-act="' + a + '"]');
      return { root: st, back: b("back"), next: b("next"), restart: b("restart") };
    }
    const root = s.querySelector("[data-manim][data-steps]");
    if (!root) return null;
    const [back, , next, restart] = root.querySelectorAll(".mp-ctl button");
    return { root, back, next, restart };
  }
  function show(s, push) {
    if (!s) return;
    cur = s;
    all.forEach(x => x.classList.toggle("cur", x === cur));
    const list = shown(), k = list.indexOf(cur);
    count.textContent = labels.count.replace("{n}", String(k + 1)).replace("{of}", String(list.length));
    pick.value = cur.id;
    if (window.ManimPlayers) window.ManimPlayers.stopAll();
    if (window.Steppers) window.Steppers.stopAll();
    const c = controls(cur);
    if (c) c.restart.click();
    if (push !== false && location.hash !== "#" + cur.id) history.replaceState(null, "", "#" + cur.id);
  }
  function step(dir) {
    if (started === null) started = Date.now();
    const list = shown(), k = list.indexOf(cur), c = controls(cur);
    if (c) {
      const at = Number(c.root.dataset.step), of = Number(c.root.dataset.steps);
      if (dir > 0 && at < of) { c.next.click(); return; }
      if (dir < 0 && at > 1) { c.back.click(); return; }
    }
    show(list[k + dir]);
  }
  function fromHash() {
    const h = location.hash.slice(1);
    const old = /^slide-(\d+)$/.exec(h);
    const s = old ? all[Number(old[1]) - 1] : all.find(x => x.id === h);
    show(s || shown()[0], false);
  }
  function toggle(button, cls) {
    const on = document.body.classList.toggle(cls);
    button.setAttribute("aria-pressed", String(on));
  }

  document.getElementById("nav-prev").addEventListener("click", () => step(-1));
  document.getElementById("nav-next").addEventListener("click", () => step(1));
  pick.addEventListener("change", () => show(all.find(s => s.id === pick.value)));
  bNotes.addEventListener("click", () => toggle(bNotes, "show-notes"));
  if (!all.some(s => s.hasAttribute("data-cut"))) bCut.hidden = true;
  bCut.addEventListener("click", () => {
    toggle(bCut, "cut");
    fillPick();
    if (!shown().includes(cur)) show(shown().find(s => all.indexOf(s) > all.indexOf(cur)) || shown()[0]);
    else show(cur);
  });
  theme.addEventListener("change", () => {
    if (theme.value === "auto") delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = theme.value;
  });
  document.addEventListener("keydown", e => {
    if (e.defaultPrevented || e.metaKey || e.ctrlKey || e.altKey || e.target.closest("select, input, textarea")) return;
    if (e.target.closest(".st, .fx, [data-manim]") && (e.key === "ArrowRight" || e.key === "ArrowLeft")) return;
    const fwd = ["ArrowRight", "PageDown", " ", "ArrowDown"], back = ["ArrowLeft", "PageUp", "ArrowUp"];
    if (fwd.includes(e.key)) { e.preventDefault(); step(1); }
    else if (back.includes(e.key)) { e.preventDefault(); step(-1); }
    else if (e.key === "Home") show(shown()[0]);
    else if (e.key === "End") show(shown()[shown().length - 1]);
    else if (e.key === "n" || e.key === "N") bNotes.click();
    else if ((e.key === "c" || e.key === "C") && !bCut.hidden) bCut.click();
    else if (e.key === "t" || e.key === "T") {
      const opts = [...theme.options], k = opts.findIndex(o => o.value === theme.value);
      theme.value = opts[(k + 1) % opts.length].value;
      theme.dispatchEvent(new Event("change"));
    }
  });
  /* A player's buttons catch ← and → while they have focus; after a click, send the
     focus back to the page so the clicker always reaches the deck. */
  document.addEventListener("click", e => { if (e.target.closest(".mp-ctl, .st-ctl")) e.target.blur(); });

  let tx = null;
  document.addEventListener("touchstart", e => { tx = e.touches[0].clientX; }, { passive: true });
  document.addEventListener("touchend", e => {
    if (tx === null || e.target.closest(".st-stage, .fx-scene, .mp-stage, .wrap, pre, table")) { tx = null; return; }
    const dx = e.changedTouches[0].clientX - tx;
    tx = null;
    if (dx > labels.swipe_px) step(-1);
    else if (-dx > labels.swipe_px) step(1);
  }, { passive: true });

  const mmss = new Intl.DateTimeFormat(undefined, { minute: "2-digit", second: "2-digit", timeZone: "UTC" });
  setInterval(() => {
    if (started !== null) clock.textContent = labels.elapsed.replace("{t}", mmss.format(new Date(Date.now() - started)));
  }, labels.tick_ms);

  addEventListener("hashchange", fromHash);
  fillPick();
  fromHash();
  document.body.dataset.ready = "true";
  /* A player that loads after its slide is shown starts its first step then.
     ("begun" holds a word, not "": an empty string is false, and a restart that
     sets data-steps again would start the player for ever.) */
  new MutationObserver(() => { const c = controls(cur); if (c && !c.root.dataset.begun) { c.root.dataset.begun = "yes"; c.restart.click(); } })
    .observe(document.getElementById("deck"), { subtree: true, attributes: true, attributeFilter: ["data-steps"] });
})();
