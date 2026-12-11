/**
 * Papierkram pitch (about 100 s), in the style of the 40 s demo next door:
 * intro, problem (Tom, the letters, the cloud chatbot, doctors and lawyers),
 * the product (the demo's 7 steps with the same window, camera, spots, toasts
 * and cursor), how it works, technologies, close.
 * Every time below follows the narration: render.mjs places assets/vo/v*.wav at
 * the times in its `place` map (see SCRIPT.md); scene starts are the same here.
 * Window 864x540 at stage (168, 112); 1920x1200 shots at x0.45, tiles at x0.3.
 */

// The 1..16 counter in the letters scene, built before the timeline reads the DOM.
(() => {
  const n = document.querySelector(".count__num");
  for (let k = 1; k <= 16; k++) { const s = document.createElement("span"); s.textContent = k; s.dataset.n = k; n.appendChild(s); }
})();

UserDemos.define({
  duration: 100,
  build(t) {
    const OUT = t.EASE.out, SNAP = t.EASE.snap, DRIFT = "cubic-bezier(0.4, 0, 0.3, 1)";
    const VW = 864, VH = 540;
    const rise = (sel, at, stagger = 0, dur = 0.55, dy = 16) =>
      t.add(sel, [{ opacity: 0, transform: `translateY(${dy}px)` }, { opacity: 1, transform: "translateY(0)" }], at, dur, OUT, stagger);
    const pop = (sel, at, stagger = 0, dur = 0.5) =>
      t.add(sel, [{ opacity: 0, transform: "scale(0.9) translateY(10px)" }, { opacity: 1, transform: "scale(1) translateY(0)" }], at, dur, SNAP, stagger);
    const fadeIn = (sel, at, dur = 0.4) => t.add(sel, [{ opacity: 0 }, { opacity: 1 }], at, dur, "linear");
    const fadeOut = (sel, at, dur = 0.3) => t.add(sel, [{ opacity: 1 }, { opacity: 0 }], at, dur, "linear");
    const stamp = (sel, at, rot) =>
      t.add(sel, [{ opacity: 0, transform: `scale(1.8) rotate(${rot}deg)` }, { opacity: 1, transform: `scale(1) rotate(${rot}deg)` }], at, 0.45, SNAP);
    const frame = (cx, cy, s) => ({ s,
      tx: Math.min(0, Math.max(VW - VW * s, VW / 2 - s * cx)),
      ty: Math.min(0, Math.max(VH - VH * s, VH / 2 - s * cy)) });
    const WIDE = { s: 1, tx: 0, ty: 0 };
    const camera = (at, dur, f, ease = DRIFT) =>
      t.add(".cam", [{ transform: `translate(${f.tx}px, ${f.ty}px) scale(${f.s})` }], at, dur, ease);
    const park = (at, y = 300) => t.cursor(VW + 60, y, at, 0.7);
    const FROM = { zoom: "scale(1.04)", up: "translateY(26px)", right: "translateX(40px)", left: "translateX(-40px)" };
    const cut = (from, to, at, dir = "zoom") => {
      camera(at, 0.45, WIDE, OUT);
      fadeOut(`[data-shot="${from}"]`, at, 0.3);
      t.add(`[data-shot="${to}"]`, [{ opacity: 0, transform: FROM[dir] }, { opacity: 1, transform: "none" }], at + 0.1, 0.7, OUT);
    };
    const caption = (n, at, until) => { rise(`[data-cap="${n}"]`, at); fadeOut(`[data-cap="${n}"]`, until); };

    // ---- Intro (0 to 3.7) | v0 at 0.3 ----
    pop(".intro__logo", 0.1, 0, 0.6);
    rise(".intro__brand", 0.25, 0, 0.5, 10);
    rise(".intro h1 span", 0.4, 0.07, 0.55, 26);
    t.add(".intro h1 span", [{ opacity: 1, transform: "none" }, { opacity: 0, transform: "translateY(-24px)" }], 3.4, 0.3, OUT, 0.02);
    fadeOut(".intro__logo, .intro__brand", 3.4, 0.3);

    // ---- Problem 1: Tom (3.7 to 9.3) | v1 at 3.9 ----
    caption("p1", 3.75, 9.15);
    pop(".tom__card", 3.95, 0, 0.6);
    fadeIn(".route__pin--a", 5.4, 0.3); rise(".route__city--a", 5.4);
    rise(".route__date", 7.2, 0, 0.5, 10);
    t.add(".route__arc", [{ strokeDashoffset: 1 }, { strokeDashoffset: 0 }], 7.35, 1.5, DRIFT);
    {
      // Red dot along the arc, sampled by arc length so it stays on the drawn line's tip.
      const P = [[60, 150], [200, -10], [400, -10], [540, 150]];
      const bz = (u) => [0, 1].map((k) => (1 - u) ** 3 * P[0][k] + 3 * (1 - u) ** 2 * u * P[1][k] + 3 * (1 - u) * u ** 2 * P[2][k] + u ** 3 * P[3][k]);
      const pts = [], len = [0];
      for (let i = 0; i <= 400; i++) { pts.push(bz(i / 400)); if (i) len.push(len[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])); }
      const total = len[400], kf = [];
      for (let j = 0, i = 0; j <= 30; j++) {
        const want = (j / 30) * total; while (i < 400 && len[i] < want) i++;
        kf.push({ transform: `translate(${pts[i][0].toFixed(1)}px, ${pts[i][1].toFixed(1)}px)` });
      }
      t.add(".route__dot", kf, 7.35, 1.5, DRIFT);
    }
    fadeIn(".route__dot", 7.35, 0.2);
    fadeIn(".route__pin--b", 8.6, 0.2); rise(".route__city--b", 8.5);
    t.add(".route__pin--b", [{ transform: "scale(1)" }, { transform: "scale(1.7)" }, { transform: "scale(1)" }], 8.85, 0.5, OUT);
    fadeOut(".tom", 9.15, 0.3);

    // ---- Problem 2: 16 letters (9.3 to 15.2) | v2 at 9.45 ----
    caption("p2", 9.35, 15.1);
    const SLOT = [[500, 128, -4], [700, 128, 3], [900, 128, -2], [500, 388, 5], [700, 388, -3], [900, 388, 2]];
    const STACK = [700, 258], STACK_ROT = [-10, 6, -4, 12, -7, 3];
    SLOT.forEach(([x, y, r], i) => {
      const el = `.lt[data-lt="${i}"]`;
      document.querySelector(el).style.left = `${x}px`; document.querySelector(el).style.top = `${y}px`;
      const dx = STACK[0] - x, dy = STACK[1] - y;
      t.add(el, [{ opacity: 0, transform: `translate(${dx}px, ${dy - 320}px) rotate(${STACK_ROT[i] - 14}deg)` },
                 { opacity: 1, transform: `translate(${dx}px, ${dy}px) rotate(${STACK_ROT[i]}deg)` }], 9.5 + i * 0.22, 0.5, OUT);
      t.add(el, [{ transform: `translate(${dx}px, ${dy}px) rotate(${STACK_ROT[i]}deg)` }, { transform: `rotate(${r}deg)` }], 11.05 + i * 0.05, 0.8, DRIFT);
    });
    for (let k = 1; k <= 16; k++) {
      const at = 9.5 + (k - 1) * 0.11, el = `.count__num span[data-n="${k}"]`;
      t.add(el, [{ opacity: 0 }, { opacity: 1 }], at, 0.001, "linear");
      if (k < 16) t.add(el, [{ opacity: 1 }, { opacity: 0 }], at + 0.11, 0.001, "linear");
    }
    rise(".count__label", 10.0, 0, 0.55, 14);
    rise(".lt figcaption", 11.75, 0.08, 0.45, 8);
    t.add(".lt i", [{ opacity: 0, transform: "scale(2.2)" }, { opacity: 1, transform: "scale(1)" }], 13.4, 0.35, SNAP, 0.1);
    fadeOut(".count, .letters", 15.1, 0.3);

    // ---- Problem 3: cloud chatbot (15.3 to 22.3) | v3 at 15.4 ----
    caption("p3", 15.3, 22.2);
    rise(".chat", 15.4, 0, 0.6, 22);
    t.add(".chat__msg--img", [{ opacity: 0, transform: "translateY(-40px) rotate(-6deg)" }, { opacity: 1, transform: "none" }], 15.9, 0.55, OUT);
    pop(".chat__msg--txt", 16.5);
    rise(".server", 16.9, 0, 0.6, 22);
    [18.15, 18.75, 19.9, 20.45].forEach((at, i) =>
      t.add(`.chip[data-chip="${i}"]`, [{ opacity: 0, transform: "translateX(-130px) scale(0.9)" }, { opacity: 1, transform: "none" }], at, 0.6, OUT));
    t.add(".server__box", [{ boxShadow: "0 0 0 0 rgba(215,38,43,0), 0 20px 40px rgba(26,23,20,.14)" },
      { boxShadow: "0 0 0 6px rgba(215,38,43,1), 0 20px 40px rgba(26,23,20,.14)" }], 21.0, 0.4, OUT);
    fadeOut(".chat, .leak, .server", 22.2, 0.3);

    // ---- Problem 4: doctors and lawyers (22.4 to 25.4) | v4 at 22.55 ----
    caption("p4", 22.4, 25.3);
    pop(".pro", 22.5, 0.15, 0.55);
    stamp(".pros__stamp", 23.5, -7);
    fadeIn(".pros__law", 23.9, 0.4);
    fadeOut(".pros", 25.3, 0.3);

    // ---- Bridge into the product (25.4 to 28.4) | v5 at 25.55 ----
    caption("p5", 25.45, 28.3);
    t.add("[data-win]", [{ opacity: 0, transform: "translateY(60px) scale(0.92)" }, { opacity: 1, transform: "none" }], 25.6, 0.8, SNAP);

    // ---- 1. Drop (28.4 to 32.5) | v6 at 28.5 ----
    const D = 28.4;
    caption(1, D + 0.05, 32.45);
    t.cursor(40, VH + 40, D, 0.001);
    t.add("[data-drag]", [{ opacity: 0, transform: "translate(-10px, 560px) rotate(-8deg)" }, { opacity: 1, transform: "translate(-10px, 430px) rotate(-8deg)" }], D + 0.1, 0.45, OUT);
    t.cursor(40, 470, D + 0.1, 0.45);
    t.click(D + 0.6);
    t.add("[data-drag]", [{ transform: "translate(-10px, 430px) rotate(-8deg)" }, { transform: "translate(512px, 80px) rotate(4deg) scale(1.05)" }], D + 0.75, 1.1, DRIFT);
    t.cursor(562, 120, D + 0.75, 1.1);
    fadeIn('[data-spot="reading"]', 0, 0.001); fadeOut('[data-spot="reading"]', 0.002, 0.001);
    t.click(D + 1.85);
    t.add("[data-drag]", [{ opacity: 1, transform: "translate(512px, 80px) rotate(4deg) scale(1.05)" }, { opacity: 0, transform: "translate(526px, 100px) rotate(0deg) scale(0.4)" }], D + 1.9, 0.35, OUT);
    fadeOut('[data-shot="before"]', D + 2.0, 0.25);
    fadeIn('[data-shot="reading"]', D + 2.0, 0.25);
    park(D + 2.2);
    camera(D + 2.2, 0.9, frame(560, 206, 1.45));
    fadeIn('[data-spot="reading"]', D + 2.6, 0.4);

    // ---- 2. Filed (32.5 to 35.7) | v7 at 32.65 ----
    const F = 32.5;
    fadeOut('[data-spot="reading"]', F - 0.1, 0.25);
    cut("reading", "card", F, "up");
    caption(2, F + 0.1, 35.55);
    fadeIn('[data-spot="filed"]', F + 0.6, 0.4);
    pop('[data-toast="filed"]', F + 0.8);
    pop('[data-toast="local"]', F + 1.25);
    fadeOut('[data-spot="filed"], [data-toast="filed"], [data-toast="local"]', 35.4);

    // ---- 3. Payment (35.7 to 38.7) | v8 at 35.8 ----
    const Pm = 35.7;
    caption(3, Pm + 0.05, 38.6);
    camera(Pm, 1.0, frame(420, 400, 1.65));
    fadeIn('[data-spot="amount"]', Pm + 0.7, 0.45);
    t.cursor(VW + 40, 380, Pm, 0.001);
    t.cursor(560, 430, Pm + 0.8, 0.6);
    pop('[data-toast="checked"]', Pm + 1.4);
    park(Pm + 2.2, 200);
    fadeOut('[data-spot="amount"], [data-toast="checked"]', 38.5);

    // ---- 4. Appointment (38.7 to 41.85) | v9 at 38.8 ----
    const A = 38.7;
    cut("card", "check", A, "right");
    caption(4, A + 0.1, 41.75);
    camera(A + 0.45, 0.9, frame(420, 150, 1.55));
    fadeIn('[data-spot="appt"]', A + 0.85, 0.4);
    camera(A + 1.45, 1.4, frame(420, 330, 1.55));
    fadeOut('[data-spot="appt"]', 41.6);

    // ---- 5. Reply (41.85 to 46.75) | v10 at 42.0 ----
    const R = 41.85;
    cut("check", "letter", R, "left");
    caption(5, R + 0.1, 46.6);
    camera(R + 0.45, 1.0, frame(700, 420, 1.75));
    fadeIn('[data-spot="letter"]', R + 1.2, 0.4);
    camera(R + 2.0, 2.2, frame(700, 470, 1.8));
    fadeOut('[data-spot="letter"]', 46.45);

    // ---- 6. Glance (46.75 to 49.85) | v11 at 46.9 ----
    const G = 46.75;
    cut("letter", "tiles", G, "zoom");
    caption(6, G + 0.1, 49.75);
    camera(G + 0.9, 1.0, frame(420, 330, 1.45));
    fadeIn('[data-spot="due"]', G + 1.5, 0.4);
    fadeOut('[data-spot="due"]', 49.6);

    // ---- 7. Ask (49.85 to 54.7) | v12 at 50.0 ----
    const K = 49.85;
    camera(K, 0.6, WIDE, OUT);
    caption(7, K + 0.15, 54.55);
    t.add('[data-bird="listen"]', [{ opacity: 0, transform: "translateY(30px) scale(0.95)" }, { opacity: 1, transform: "none" }], K + 0.15, 0.55, SNAP);
    t.cursor(VW + 40, 420, K, 0.001);
    t.cursor(758, 196, K + 0.5, 0.7);
    t.click(K + 1.3);
    t.add('[data-bird="listen"]', [{ opacity: 1 }, { opacity: 0, transform: "translateY(-20px)" }], K + 2.4, 0.35, OUT);
    t.add('[data-bird="answer"]', [{ opacity: 0, transform: "translateY(30px) scale(0.96)" }, { opacity: 1, transform: "none" }], K + 2.5, 0.55, SNAP);
    park(K + 2.6, 420);
    t.add("[data-win]", [{ opacity: 1, transform: "none" }, { opacity: 0, transform: "translateY(30px) scale(0.94)" }], 54.6, 0.5, OUT);

    // ---- How it works (55.0 to 75.2) | v13 at 55.3, v14 at 70.6 ----
    rise(".how .kicker", 55.0, 0, 0.5, 10);
    rise(".how__title", 55.15, 0, 0.6, 20);
    // Read, Understand, File, Connect, Act: where each word starts in v13.
    const STEP = [57.67, 58.84, 62.57, 63.76, 67.2];
    const DESC = [57.95, 60.05, 62.85, 64.8, 67.5];
    STEP.forEach((s, i) => {
      const st = `.step[data-step="${i}"]`;
      t.add(`${st} .step__line`, [{ transform: "scaleX(0)", color: "#D7262B" }, { transform: "scaleX(1)", color: "#D7262B" }], s - 0.15, 0.55, OUT);
      rise(`${st} .step__num, ${st} .step__name`, s - 0.05, 0.06, 0.5, 14);
      rise(`${st} .step__desc`, DESC[i], 0, 0.5, 10);
    });
    STEP.forEach((s, i) => t.add(`.step[data-step="${i}"] .step__line`, [{ color: "#D7262B" }, { color: "#1A1714" }], i < 4 ? STEP[i + 1] : 70.5, 0.4, "linear"));
    pop(".how__token", 57.45, 0, 0.45);
    STEP.slice(1).forEach((s, i) => t.add(".how__token", [{ transform: `translateX(${(i + 1) * 214}px)` }], s - 0.3, 0.6, DRIFT));
    t.add(".how__token", [{ opacity: 1 }, { opacity: 0, transform: `translateX(${4 * 214}px) scale(0.5)` }], 67.75, 0.35, OUT);
    [68.15, 69.3, 69.9].forEach((at, i) => pop(`.step__acts span:nth-child(${i + 1})`, at, 0, 0.45));
    t.add(".how__rule", [{ transform: "scaleX(0)" }, { transform: "scaleX(1)" }], 70.3, 0.7, OUT);
    rise(".how__check", 70.6, 0, 0.55, 14);
    stamp(".how__stamp", 73.05, -4);
    fadeOut(".how", 74.9, 0.4);

    // ---- Technologies (75.3 to 94.6) | v15 at 75.6, v16 at 85.85 ----
    rise(".tech .kicker", 75.3, 0, 0.5, 10);
    rise(".tech__title", 75.45, 0, 0.6, 20);
    t.add(".row[data-row='0'], .row[data-row='1'], .row[data-row='2'], .row[data-row='3']",
      [{ opacity: 0, transform: "translateX(-24px)" }, { opacity: 0.32, transform: "none" }], 76.6, 0.5, OUT, 0.15);
    stamp(".tech__mem", 78.85, 0);
    // Two Qwen models, EmbeddingGemma, Moonshine: as they are named in v15.
    [80.74, 81.2, 82.98, 84.57].forEach((at, i) => {
      t.add(`.row[data-row="${i}"]`, [{ opacity: 0.32 }, { opacity: 1 }], at, 0.35, "linear");
      pop(`.row[data-row="${i}"] .row__num`, at + 0.3, 0, 0.45);
    });
    t.add(".row[data-row='4']", [{ opacity: 0, transform: "translateX(-24px)" }, { opacity: 1, transform: "none" }], 85.85, 0.5, OUT);
    fadeIn(".tech__rule", 86.0, 0.4);
    [86.69, 88.49, 90.32].forEach((at, i) => fadeIn(`.row[data-row="4"] [data-part="${i}"]`, at, 0.35));
    pop(".row[data-row='4'] .row__num", 90.9, 0, 0.45);
    rise(".tech__banner", 91.85, 0, 0.6, 18);
    fadeIn(".tech__note", 92.4, 0.5);
    fadeOut(".tech", 94.55, 0.4);

    // ---- Close (94.9 to 100) | v17 at 95.0 ----
    pop(".outro__logo", 94.9, 0, 0.6);
    rise(".outro h2", 95.05, 0, 0.55, 20);
    rise(".outro__line", 95.85, 0, 0.5, 14);
    pop(".outro__cta", 96.7, 0, 0.5);
    fadeIn(".outro__event", 97.1, 0.5);
  },
});
