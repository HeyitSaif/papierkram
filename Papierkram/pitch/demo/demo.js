/**
 * Papierkram explainer in the style of the QuickBilling demo: one window, a
 * camera that pushes in on each card, a cursor, toasts and numbered captions.
 * Every screen is a real screenshot of the app on Tom's (invented) files.
 * Window 864x540 at stage (168, 112); 1920x1200 shots at x0.45, tiles at x0.3.
 * Narration (ElevenLabs, tts.py) is placed by render.mjs at: 0.3, 4.75, 9.4, 13.3,
 * 17.75, 21.15, 25.55, 29.4 and 35.1 s.
 */
UserDemos.define({
  duration: 39.5,
  build(t) {
    const OUT = t.EASE.out, SNAP = t.EASE.snap, DRIFT = "cubic-bezier(0.4, 0, 0.3, 1)";
    const VW = 864, VH = 540;
    const rise = (sel, at, stagger = 0, dur = 0.55, dy = 16) =>
      t.add(sel, [{ opacity: 0, transform: `translateY(${dy}px)` }, { opacity: 1, transform: "translateY(0)" }], at, dur, OUT, stagger);
    const pop = (sel, at, stagger = 0, dur = 0.5) =>
      t.add(sel, [{ opacity: 0, transform: "scale(0.9) translateY(10px)" }, { opacity: 1, transform: "scale(1) translateY(0)" }], at, dur, SNAP, stagger);
    const fadeIn = (sel, at, dur = 0.4) => t.add(sel, [{ opacity: 0 }, { opacity: 1 }], at, dur, "linear");
    const fadeOut = (sel, at, dur = 0.3) => t.add(sel, [{ opacity: 1 }, { opacity: 0 }], at, dur, "linear");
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

    // ---- Intro (0 to 4.5) ----
    pop(".intro__logo", 0.15, 0, 0.6);
    rise(".intro__brand", 0.35, 0, 0.5, 10);
    rise(".intro h1 span", 0.55, 0.09, 0.55, 26);
    pop(".intro__steps span", 1.6, 0.14, 0.45);
    t.add(".intro__steps span", [{ opacity: 1, transform: "none" }, { opacity: 0, transform: "translateY(-20px)" }], 4.1, 0.3, OUT, 0.03);
    t.add(".intro h1 span", [{ opacity: 1, transform: "none" }, { opacity: 0, transform: "translateY(-24px)" }], 4.05, 0.3, OUT, 0.02);
    fadeOut(".intro__logo, .intro__brand", 4.05, 0.3);

    // ---- 1. Drop (4.5 to 9.4) ----
    t.add("[data-win]", [{ opacity: 0, transform: "translateY(60px) scale(0.92)" }, { opacity: 1, transform: "none" }], 4.5, 0.8, SNAP);
    caption(1, 4.6, 9.3);
    t.cursor(40, VH + 40, 5.2, 0.001);
    t.add("[data-drag]", [{ opacity: 0, transform: "translate(-10px, 560px) rotate(-8deg)" }, { opacity: 1, transform: "translate(-10px, 430px) rotate(-8deg)" }], 5.3, 0.5, OUT);
    t.cursor(40, 470, 5.3, 0.5);
    t.click(5.9);
    t.add("[data-drag]", [{ transform: "translate(-10px, 430px) rotate(-8deg)" }, { transform: "translate(512px, 80px) rotate(4deg) scale(1.05)" }], 6.1, 1.2, DRIFT);
    t.cursor(562, 120, 6.1, 1.2);
    fadeIn('[data-spot="reading"]', 0, 0.001); fadeOut('[data-spot="reading"]', 0.002, 0.001);
    t.add("[data-drag]", [{ opacity: 1, transform: "translate(512px, 80px) rotate(4deg) scale(1.05)" }, { opacity: 0, transform: "translate(526px, 100px) rotate(0deg) scale(0.4)" }], 7.45, 0.35, OUT);
    t.click(7.4);
    fadeOut('[data-shot="before"]', 7.6, 0.25);
    fadeIn('[data-shot="reading"]', 7.6, 0.25);
    park(7.9);
    camera(7.9, 0.9, frame(560, 206, 1.45));
    fadeIn('[data-spot="reading"]', 8.3, 0.4);

    // ---- 2. Filed (9.4 to 13.0) ----
    fadeOut('[data-spot="reading"]', 9.3, 0.25);
    cut("reading", "card", 9.4, "up");
    caption(2, 9.5, 12.9);
    fadeIn('[data-spot="filed"]', 10.2, 0.4);
    pop('[data-toast="filed"]', 10.5);
    pop('[data-toast="local"]', 11.0);
    fadeOut('[data-spot="filed"], [data-toast="filed"], [data-toast="local"]', 12.7);

    // ---- 3. Payment (13.0 to 17.6) ----
    caption(3, 13.1, 17.5);
    camera(13.1, 1.0, frame(420, 400, 1.65));
    fadeIn('[data-spot="amount"]', 13.9, 0.45);
    t.cursor(VW + 40, 380, 13.1, 0.001);
    t.cursor(560, 430, 14.2, 0.7);
    pop('[data-toast="checked"]', 15.1);
    park(16.2, 200);
    fadeOut('[data-spot="amount"], [data-toast="checked"]', 17.3);

    // ---- 4. Appointment (17.6 to 21.0) ----
    cut("card", "check", 17.6, "right");
    caption(4, 17.7, 20.9);
    camera(18.1, 1.0, frame(420, 150, 1.55));
    fadeIn('[data-spot="appt"]', 18.6, 0.4);
    camera(19.2, 1.6, frame(420, 330, 1.55));
    fadeOut('[data-spot="appt"]', 20.7);

    // ---- 5. Reply (21.0 to 25.4) ----
    cut("check", "letter", 21.0, "left");
    caption(5, 21.1, 25.3);
    camera(21.5, 1.0, frame(700, 420, 1.75));
    fadeIn('[data-spot="letter"]', 22.3, 0.4);
    camera(23.1, 2.0, frame(700, 470, 1.8));
    fadeOut('[data-spot="letter"]', 25.0);

    // ---- 6. Glance (25.4 to 29.3) ----
    cut("letter", "tiles", 25.4, "zoom");
    caption(6, 25.5, 29.2);
    camera(26.6, 1.0, frame(420, 330, 1.45));
    fadeIn('[data-spot="due"]', 27.3, 0.4);
    fadeOut('[data-spot="due"]', 28.9);

    // ---- 7. Ask (29.3 to 34.4) ----
    camera(29.2, 0.6, WIDE, OUT);
    caption(7, 29.5, 34.3);
    t.add('[data-bird="listen"]', [{ opacity: 0, transform: "translateY(30px) scale(0.95)" }, { opacity: 1, transform: "none" }], 29.5, 0.55, SNAP);
    t.cursor(VW + 40, 420, 29.3, 0.001);
    t.cursor(758, 196, 29.9, 0.7);
    t.click(30.7);
    t.add('[data-bird="listen"]', [{ opacity: 1 }, { opacity: 0, transform: "translateY(-20px)" }], 32.0, 0.35, OUT);
    t.add('[data-bird="answer"]', [{ opacity: 0, transform: "translateY(30px) scale(0.96)" }, { opacity: 1, transform: "none" }], 32.1, 0.55, SNAP);
    park(32.2, 420);

    // ---- Outro (34.4 to 39.5) ----
    t.add("[data-win]", [{ opacity: 1, transform: "none" }, { opacity: 0, transform: "translateY(30px) scale(0.94)" }], 34.4, 0.5, OUT);
    pop(".outro__logo", 34.8, 0, 0.6);
    rise(".outro h2", 35.0, 0, 0.55, 20);
    rise(".outro__line", 35.3, 0, 0.5, 14);
    pop(".outro__cta", 35.7, 0, 0.5);
  },
});
