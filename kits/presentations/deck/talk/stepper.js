/* The step-through diagram: a hand-drawn SVG that lights one part per step,
   with its words beside it and every step as text. After the author's Game AI
   deck, whose stepper came from the MerryQuery deck and was used in four decks.

   Markup (tools/deck/build_deck.py writes it): a .st with the SVG in .st-stage,
   a .st-now line, an empty .st-ctl, a .st-list of every step (written into the
   page, so it reads without this script) and the steps as JSON in .st-data:
     [{"t": "words", "at": [x, y], "v": {"name": "text"}}, ...]
   SVG children with data-s="n" are dimmed until step n and lit at step n; a
   .tok moves to "at"; elements with data-v="name" take the step's text.
   Under reduced motion it opens on the last step and Play steps without moving.
   Holds no number but 0 and 1: the time per step and every word come from the
   page's deck-labels. */
(function () {
  "use strict";
  const labels = JSON.parse(document.getElementById("deck-labels").textContent);
  const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const all = [];

  function button(ctl, act, text, name) {
    const b = document.createElement("button");
    b.type = "button";
    b.dataset.act = act;
    b.textContent = text;
    if (name) b.setAttribute("aria-label", name);
    ctl.appendChild(b);
    return b;
  }

  function stepper(root) {
    const steps = JSON.parse(root.querySelector(".st-data").textContent);
    const svg = root.querySelector(".st-stage svg"), tok = svg.querySelector(".tok");
    const ctl = root.querySelector(".st-ctl"), now = root.querySelector(".st-now");
    const items = [...root.querySelectorAll(".st-list li")];
    button(ctl, "back", labels.st_back, labels.st_backName);
    const play = button(ctl, "play", labels.st_play);
    button(ctl, "next", labels.st_next, labels.st_nextName);
    button(ctl, "restart", labels.st_restart);
    const count = document.createElement("span");
    count.className = "st-count";
    ctl.appendChild(count);
    const last = steps.length - 1;
    let i = 0, timer = null;

    function draw() {
      svg.querySelectorAll("[data-s]").forEach(g => {
        const n = Number(g.dataset.s);
        g.classList.toggle("later", n > i);
        g.classList.toggle("lit", n === i);
      });
      const s = steps[i];
      if (tok) {
        tok.classList.toggle("off", !s.at);
        if (s.at) tok.setAttribute("transform", "translate(" + s.at.join(" ") + ")");
      }
      for (const k in (s.v || {})) svg.querySelectorAll('[data-v="' + k + '"]').forEach(e => { e.textContent = s.v[k]; });
      now.textContent = labels.st_now.replace("{n}", String(i + 1)).replace("{t}", s.t);
      count.textContent = labels.st_count.replace("{n}", String(i + 1)).replace("{of}", String(steps.length));
      root.dataset.step = String(i + 1);
      root.dataset.steps = String(steps.length);
      items.forEach((li, k) => li.classList.toggle("on", k === i));
    }
    function stop() { clearInterval(timer); timer = null; play.textContent = labels.st_play; }
    function go(k) { i = k < 0 ? 0 : (k > last ? last : k); draw(); }
    ctl.querySelector('[data-act="back"]').addEventListener("click", () => { stop(); go(i - 1); });
    ctl.querySelector('[data-act="next"]').addEventListener("click", () => { stop(); go(i + 1); });
    ctl.querySelector('[data-act="restart"]').addEventListener("click", () => { stop(); go(reduce ? last : 0); });
    play.addEventListener("click", () => {
      if (timer) { stop(); return; }
      if (i >= last) go(0);
      play.textContent = labels.st_pause;
      timer = setInterval(() => { if (i >= last) stop(); else go(i + 1); }, labels.step_ms);
    });
    root.addEventListener("keydown", e => {
      if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
      e.preventDefault();
      ctl.querySelector(e.key === "ArrowRight" ? '[data-act="next"]' : '[data-act="back"]').click();
    });
    go(reduce ? last : 0);
    return { stop };
  }

  document.querySelectorAll(".st").forEach(root => all.push(stepper(root)));
  window.Steppers = { stopAll() { all.forEach(s => s.stop()); } };
})();
