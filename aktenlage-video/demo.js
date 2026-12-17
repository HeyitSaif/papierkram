/**
 * Aktenlage pitch: short slides (the need, why cloud AI is out, how it is delivered), then the recorded walk through
 * the working app (demo/demo.mp4, laid over the frame by render.mjs at window.DEMO), then two technical slides on
 * what MongoDB does in it, then the close. Slide times come from timing.js (timing.py), so picture and voice stay in
 * step whichever voice is rendered. Every person, firm and file shown is invented test data.
 */
const at = (k) => window.VO[k].at, end = (k) => window.VO[k].at + window.VO[k].dur;

UserDemos.define({
  duration: window.VO_TOTAL,
  build(t) {
    const OUT = t.EASE.out, SNAP = t.EASE.snap;
    const rise = (sel, a, stagger = 0, dur = 0.55, dy = 16) =>
      t.add(sel, [{ opacity: 0, transform: `translateY(${dy}px)` }, { opacity: 1, transform: "translateY(0)" }], a, dur, OUT, stagger);
    const pop = (sel, a, stagger = 0, dur = 0.5) =>
      t.add(sel, [{ opacity: 0, transform: "scale(0.9) translateY(10px)" }, { opacity: 1, transform: "scale(1) translateY(0)" }], a, dur, SNAP, stagger);
    const fadeIn = (sel, a, dur = 0.4) => t.add(sel, [{ opacity: 0 }, { opacity: 1 }], a, dur, "linear");
    const fadeOut = (sel, a, dur = 0.3) => t.add(sel, [{ opacity: 1 }, { opacity: 0 }], a, dur, "linear");
    const stamp = (sel, a, rot) =>
      t.add(sel, [{ opacity: 0, transform: `scale(1.8) rotate(${rot}deg)` }, { opacity: 1, transform: `scale(1) rotate(${rot}deg)` }], a, 0.45, SNAP);
    const caption = (n, a, until) => { rise(`[data-cap="${n}"]`, a); fadeOut(`[data-cap="${n}"]`, until); };
    const D = (k, f) => at(k) + window.VO[k].dur * f; // a point f of the way through line k

    // ---- Intro | s0 ----
    pop(".intro__logo", 0.1, 0, 0.6);
    rise(".intro__brand", 0.25, 0, 0.5, 10);
    rise(".intro h1 span", 0.4, 0.07, 0.55, 26);
    rise(".intro__sub", D("s0", 0.45), 0, 0.5, 10);
    t.add(".intro h1 span", [{ opacity: 1, transform: "none" }, { opacity: 0, transform: "translateY(-24px)" }], at("s1") - 0.45, 0.3, OUT, 0.02);
    fadeOut(".intro__logo, .intro__brand, .intro__sub", at("s1") - 0.45, 0.3);

    // ---- The need | s1 ----
    caption("p1", at("s1"), end("s1") + 0.3);
    pop('[data-person="jh"]', at("s1") + 0.1, 0, 0.6);
    t.add(".pg", [{ opacity: 0, transform: "translateY(-40px) rotate(-6deg)" }, { opacity: 1, transform: "none" }], D("s1", 0.28), 0.5, SNAP, 0.16);
    [0.72, 0.82, 0.92].forEach((f, i) => stamp(`[data-risk="${i}"]`, D("s1", f) - 0.25, -2));
    fadeOut('[data-person="jh"], .pg, .risk', at("s2") - 0.4, 0.3);

    // ---- Why cloud AI is out | s2 ----
    caption("p2", at("s2"), end("s2") + 0.2);
    pop(".chat", at("s2") + 0.05, 0, 0.55);
    pop(".chat__msg--img", at("s2") + 0.5);
    pop(".chat__msg--txt", at("s2") + 0.9);
    fadeIn(".law:not(.law--b)", D("s2", 0.35), 0.01);
    stamp(".law:not(.law--b) .law__stamp", D("s2", 0.35), -4);
    rise(".law:not(.law--b) .law__para, .law:not(.law--b) .law__txt", D("s2", 0.35) + 0.5, 0.12);
    fadeOut(".chat, .law:not(.law--b)", at("s3") - 0.35, 0.3);

    // ---- The same wall in medicine | s3 ----
    caption("p3", at("s3"), end("s3") + 0.2);
    pop('[data-person="ak"]', at("s3") + 0.1, 0, 0.6);
    fadeIn(".law--b", D("s3", 0.55), 0.01);
    stamp(".law--b .law__stamp", D("s3", 0.55), -4);
    rise(".law--b .law__para, .law--b .law__txt", D("s3", 0.55) + 0.5, 0.12);
    fadeOut('[data-person="ak"], .law--b', at("s4") - 0.35, 0.3);

    // ---- How it is delivered | s4 ----
    caption("p4", at("s4"), end("s4") + 0.4);
    pop(".srv__box", at("s4") + 0.2, 0, 0.55);
    rise(".srv__part", D("s4", 0.2), 0.4);
    fadeIn(".dl__or", D("s4", 0.6), 0.3);
    pop(".dl__atlas", D("s4", 0.66));
    stamp(".srv__zero", end("s4") - 0.4, -3);
    fadeOut(".srv__box, .dl__or, .dl__atlas, .srv__zero", window.DEMO.at - 0.3, 0.3);

    // ---- (the recorded walk-through plays here: render.mjs lays demo/demo.mp4 over the frame) ----

    // ---- Under the hood 1 | t1 ----
    { const A = at("t1");
      fadeIn(".how2 .kicker", A - 0.4, 0.4);
      rise(".how2__title", A - 0.3, 0, 0.6, 20);
      // GridFS, Vector Search, Search, graph: in the order the line names them; streams and audit in t2's opening
      [0.22, 0.42, 0.55, 0.8].forEach((f, i) => rise(`[data-feat="${i}"]`, D("t1", f) - 0.2, 0, 0.55, 18));
      rise('[data-feat="4"]', at("t2") - 0.3, 0, 0.55, 18);
      rise('[data-feat="5"]', D("t2", 0.2), 0, 0.55, 18);
      fadeOut(".how2 .kicker, .how2__title, .feat", D("t2", 0.42), 0.35); }

    // ---- Under the hood 2 | t2 ----
    { const B = D("t2", 0.42) + 0.3;
      fadeIn(".flow .kicker", B, 0.4);
      rise(".flow__title", B + 0.05, 0, 0.6, 20);
      rise(".node", B + 0.4, 0.22, 0.45, 14);
      rise(".use", B + 2.0, 0.25, 0.5, 14);
      rise(".flow__deploy", D("t2", 0.82), 0, 0.5, 14);
      fadeOut(".flow .kicker, .flow__title, .node, .use, .flow__deploy", at("end") - 0.5, 0.35); }

    // ---- Close | end ----
    { const C = at("end") - 0.2;
      pop(".outro__logo", C, 0, 0.6);
      rise(".outro h2", C + 0.15, 0, 0.55, 20);
      rise(".outro__line", C + 1.0, 0, 0.5, 14);
      pop(".outro__cta", C + 1.7, 0, 0.5);
      fadeIn(".outro__event", C + 2.1, 0.5); }
  },
});
