/**
 * UserDemos player, v1.
 *
 * A demo is a fixed-size stage (default 1200x675) scaled to fit its frame,
 * animated on one Web Animations timeline that is driven by a master clock,
 * so it can be played, paused, scrubbed, looped and rendered frame by frame.
 *
 * A demo calls `UserDemos.define({...})` from its demo.js:
 *
 *   UserDemos.define({
 *     duration: 12,                      // seconds, one loop
 *     width: 1200, height: 675,          // stage size in px (optional)
 *     voice: "assets/voice.mp3",         // optional narration track
 *     voiceLevel: 1,                     // 0 to 1, default 1
 *     music: { track: "ambient-horizon", level: 0.15 }, // optional catalog bed
 *     // or music: { src: "assets/music.mp3", level: 0.15 },
 *     poster: 1.5,                       // time shown under reduced motion
 *     build(t) { ... }                   // schedule animations, see below
 *   });
 *
 * `build` receives a toolkit `t` with:
 *   t.add(sel, keyframes, at, dur, ease?, stagger?)  raw WAAPI animation
 *   t.show(sel, at, dur?)   fade + rise in        t.hide(sel, at, dur?)
 *   t.cursor(x, y, at, dur?) move the .ud-cursor   t.click(at)  click ripple
 *   t.type(sel, text, at, dur)  type text into an element
 *   t.EASE.out / .snap / .move  easing strings
 * All times are absolute seconds from the start of the loop.
 *
 * URL params on the demo page: ?autoplay=0  ?loop=0  ?controls=0  ?t=12
 * Sound: ?voice_level=0.8  ?music_level=0.1  (0–1, override the demo's own levels)
 *   ?music=ambient-horizon uses a catalog bed; ?music=0 turns music off.
 * Call to action: ?cta=Start%20free%20trial&cta_url=https://...  (&cta_color=%23f0512b)
 * ends the demo on a card with the button (looping is off). A second one uses
 * cta2, cta2_url, cta2_color. A demo can carry its own in the config,
 * ctas: [{ label, url, color }], set from the editor's CTA tab; URL ones win.
 *   ?click=open  clicking the picture opens the demo in a new tab instead of
 *   toggling play/pause (for cards that embed a demo as a preview).
 *   ?unmute=0  hide the "Tap for sound" overlay. The bar mute button stays.
 *   ?poster=1  show the demo's screenshot.png with a play button instead of
 *   autoplaying; audio loads on the press, which also starts it with sound.
 *   ?play=near  start playing while the frame is still just below the fold, so
 *   the opening animation is over by the time it scrolls into view. Without it
 *   playback starts once a quarter of the frame is visible.
 * Parent pages get postMessage({ source: "userdemos", event, demo, time }).
 * A parent may post { source: "userdemos-host", event: "pause" } or "play",
 * { event: "seek", time } (the editor's CTA preview),
 * or { event: "unmute-prompt", on: true|false } to show or hide "Tap for sound".
 * Existing demos do not send that, so their playback is unchanged.
 * Renderers get window.__userdemo = { seek(t), duration, width, height }, and
 * the embed page uses __userdemo.configure({ ctas, loop }) to preview live.
 */
(function () {
  "use strict";

  const EASE = {
    out: "cubic-bezier(0.22, 1, 0.36, 1)",
    snap: "cubic-bezier(0.34, 1.56, 0.64, 1)",
    move: "cubic-bezier(0.45, 0.05, 0.25, 1)",
    linear: "linear",
  };

  const params = new URLSearchParams(location.search);
  const flag = (name, fallback) => {
    const v = params.get(name);
    return v === null ? fallback : v !== "0" && v !== "false";
  };

  function define(config) {
    const frame = document.querySelector(".ud-frame");
    const stage = document.querySelector(".ud-stage");
    if (!frame || !stage) throw new Error("UserDemos: need .ud-frame > .ud-stage in the page");

    const W = config.width || 1200;
    const H = config.height || Math.round((W * 9) / 16);
    const DURATION = config.duration;
    if (!DURATION) throw new Error("UserDemos: config.duration (seconds) is required");
    const demoName = config.name || location.pathname.split("/").filter(Boolean).pop() || "demo";

    stage.style.width = `${W}px`;
    stage.style.height = `${H}px`;
    frame.style.aspectRatio = `${W} / ${H}`;

    // ---- scale the stage to fit the frame -------------------------------
    const fit = () => {
      const r = frame.getBoundingClientRect();
      const s = Math.min(r.width / W, r.height / H) || 1;
      stage.style.transform = `translate(-50%, -50%) scale(${s})`;
    };
    new ResizeObserver(fit).observe(frame);
    fit();

    // ---- build the timeline ---------------------------------------------
    // Each entry keeps the animation's active window (seconds) so playback
    // can skip the ones that aren't changing: before its delay an animation
    // is at its start state, after its end fill:forwards holds the last frame.
    const anims = [];
    const add = (sel, frames, at, dur, ease = EASE.out, stagger = 0, composite = "replace") => {
      stage.querySelectorAll(sel).forEach((el, i) => {
        const start = at + i * stagger;
        const length = Math.max(dur, 0.001);
        const a = el.animate(frames, {
          delay: start * 1000,
          duration: length * 1000,
          easing: ease,
          fill: "forwards",
          composite,
        });
        a.pause();
        anims.push({ a, start, end: start + length });
      });
    };
    const show = (sel, at, dur = 0.35) =>
      add(sel, [{ opacity: 0, transform: "translateY(10px)" }, { opacity: 1, transform: "translateY(0)" }], at, dur);
    const hide = (sel, at, dur = 0.25) =>
      add(sel, [{ opacity: 1 }, { opacity: 0 }], at, dur, EASE.out);
    const cursor = (x, y, at, dur = 0.6) =>
      add(".ud-cursor", [{ transform: `translate(${x}px, ${y}px)` }], at, dur, EASE.move, 0, "replace");
    const click = (at) => {
      // Dip the arrow itself, not .ud-cursor: scaling the cursor would also
      // scale the translate() that positions it, jumping it toward the origin.
      add(".ud-cursor svg", [{ scale: "1" }, { scale: "0.85" }, { scale: "1" }], at, 0.18, EASE.out);
      add(".ud-cursor .ud-cursor__ring", [
        { opacity: 0.6, transform: "scale(0.4)" },
        { opacity: 0, transform: "scale(1.8)" },
      ], at, 0.45);
    };
    // Typing is stepped through the master clock rather than WAAPI.
    const typers = [];
    const type = (sel, text, at, dur) => {
      stage.querySelectorAll(sel).forEach((el) => typers.push({ el, text, at, dur }));
    };
    const cursorEl = stage.querySelector(".ud-cursor");
    if (cursorEl) {
      // Start off-stage so demos don't have to.
      add(".ud-cursor", [{ transform: `translate(${W + 40}px, ${H + 40}px)` }], 0, 0.001);
    }

    config.build({ add, show, hide, cursor, click, type, EASE, W, H });

    // ---- audio ----------------------------------------------------------
    const musicPath = (name) => `https://assets.userdemos.com/music/${name}.mp3?audio=20261026`;
    const CATALOG = {
      "acoustic-lift": musicPath("acoustic-lift"),
      "ambient-horizon": musicPath("ambient-horizon"),
      "corporate-motion": musicPath("corporate-motion"),
      "marimba-steps": musicPath("marimba-steps"),
      "motivational-rise": musicPath("motivational-rise"),
      "explainer-spark": musicPath("explainer-spark"),
      "clear-path": musicPath("clear-path"),
      "infographic-flow": musicPath("infographic-flow"),
      "playful-pop": musicPath("playful-pop"),
      "friendly-guide": musicPath("friendly-guide"),
      "tutorial-momentum": musicPath("tutorial-momentum"),
      "simple-story": musicPath("simple-story"),
      "learning-light": musicPath("learning-light"),
      "data-day": musicPath("data-day"),
      "bright-brief": musicPath("bright-brief"),
      "quick-explainer": musicPath("quick-explainer"),
      "forward-together": musicPath("forward-together"),
      "happy-trails": musicPath("happy-trails"),
      "tech-pulse": musicPath("tech-pulse"),
      "visual-steps": musicPath("visual-steps"),
      // Backward-compatible aliases for demos created with the original catalog.
      calm: musicPath("ambient-horizon"),
      bright: musicPath("explainer-spark"),
      pulse: musicPath("tech-pulse"),
      warm: musicPath("acoustic-lift"),
    };
    const asMusic = (spec) => {
      if (!spec) return null;
      if (typeof spec === "string") spec = CATALOG[spec] ? { track: spec } : { src: spec };
      const src = spec.src || CATALOG[spec.track];
      if (!src) return null;
      const n = spec.level;
      return {
        src,
        level: typeof n === "number" && n >= 0 && n <= 1 ? n : 0.15,
        loop: Boolean(!spec.src && spec.track && CATALOG[spec.track]),
      };
    };
    const qMusic = params.get("music");
    const chosen = qMusic === "0" || qMusic === "off" || qMusic === "none"
      ? null
      : asMusic(qMusic && CATALOG[qMusic]
        ? { track: qMusic, level: config.music && typeof config.music === "object" ? config.music.level : undefined }
        : config.music);
    // Previews run in a sandboxed iframe, which gives the document an opaque
    // origin. Tracks are routed through Web Audio below, so they must be
    // fetched with CORS enabled or the media elements advance while the audio
    // graph outputs silence. Music and signed demo assets are served with
    // ACAO: *.
    const audio = (src) => {
      if (!src) return null;
      const tr = new Audio();
      tr.crossOrigin = "anonymous";
      tr.src = src;
      return tr;
    };
    const voice = audio(config.voice);
    const music = audio(chosen?.src);
    // ?voice_level= / ?music_level= (0–1) override the demo's own levels.
    const level = (name, fallback) => {
      const v = Number(params.get(name));
      return params.has(name) && v >= 0 && v <= 1 ? v : fallback;
    };
    const configVoiceLevel = typeof config.voiceLevel === "number" && config.voiceLevel >= 0 && config.voiceLevel <= 1
      ? config.voiceLevel
      : 1;
    const defaultLevels = { voice: configVoiceLevel, music: chosen?.level ?? 0.15 };
    if (voice) { voice.preload = "auto"; voice.muted = true; }
    if (music) { music.preload = "auto"; music.muted = true; music.loop = Boolean(chosen.loop); }
    const tracks = [voice, music].filter(Boolean);
    const posterMode = params.get("poster") === "1" && !matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (posterMode) for (const tr of tracks) tr.preload = "none";
    const trackTime = (tr) => (tr.loop && tr.duration ? time % tr.duration : time);
    let muted = true;

    // Levels. Safari on iOS treats an audio element's volume as read-only
    // (always full), so once sound is on each track is routed through a Web
    // Audio gain node instead. The graph can only be built after a user
    // gesture, so until then the level sits on the element, which is enough
    // everywhere else. Once routed, the element's own volume stays at 1 or
    // the two would multiply on browsers that do honour it.
    const levels = new Map();
    const gains = new Map();
    let audioCtx = null;
    // The bed eases out over the last beat of the demo (and back in on a
    // loop) so a restart does not click. Voice still follows the clock.
    const MUSIC_FADE = 1.4;
    const MUSIC_FADE_IN = 0.45;
    let musicFading = false;
    let musicFadeRaf = 0;
    const writeLevel = (tr, v) => {
      const g = gains.get(tr);
      if (g && audioCtx) {
        g.gain.cancelScheduledValues(audioCtx.currentTime);
        g.gain.setValueAtTime(v, audioCtx.currentTime);
      } else {
        tr.volume = v;
      }
    };
    const setLevel = (tr, v) => {
      v = Math.min(1, Math.max(0, v));
      levels.set(tr, v);
      if (tr === music && musicFading) return;
      writeLevel(tr, v);
    };
    const musicGain = () => {
      const g = music && audioCtx ? gains.get(music) : null;
      return g ? g.gain.value : (music ? music.volume : 0);
    };
    const rampMusic = (to, dur) => {
      if (!music) return;
      cancelAnimationFrame(musicFadeRaf);
      const end = Math.min(1, Math.max(0, to));
      const g = audioCtx ? gains.get(music) : null;
      if (g && audioCtx) {
        const now = audioCtx.currentTime;
        const t = Math.max(0.05, dur);
        const from = Math.max(musicGain(), 0.0001);
        g.gain.cancelScheduledValues(now);
        g.gain.setValueAtTime(from, now);
        g.gain.linearRampToValueAtTime(Math.max(end, 0.0001), now + t);
        g.gain.setValueAtTime(end, now + t);
      } else if (dur <= 0.05) {
        music.volume = end;
      } else {
        const start = music.volume;
        const t0 = performance.now();
        const step = (now) => {
          const p = Math.min(1, (now - t0) / (dur * 1000));
          music.volume = start + (end - start) * p;
          if (p < 1) musicFadeRaf = requestAnimationFrame(step);
        };
        musicFadeRaf = requestAnimationFrame(step);
      }
    };
    const restoreMusicGain = () => {
      musicFading = false;
      cancelAnimationFrame(musicFadeRaf);
      if (music) writeLevel(music, levels.get(music) ?? defaultLevels.music);
    };
    const fadeMusicOut = (dur) => {
      if (!music || muted) return;
      musicFading = true;
      rampMusic(0, dur);
    };
    const fadeMusicIn = (dur) => {
      if (!music || muted) return;
      musicFading = false;
      rampMusic(levels.get(music) ?? defaultLevels.music, dur);
    };
    const syncMusicEnvelope = () => {
      if (!music || muted || !playing) return;
      const remain = DURATION - time;
      if (remain <= MUSIC_FADE && remain > 0 && !musicFading) fadeMusicOut(remain);
      if (remain > MUSIC_FADE && musicFading) restoreMusicGain();
    };
    const routeAudio = () => {
      try {
        const Ctx = window.AudioContext || window.webkitAudioContext;
        if (!Ctx) return;
        if (!audioCtx) {
          audioCtx = new Ctx();
          for (const tr of tracks) {
            const g = audioCtx.createGain();
            audioCtx.createMediaElementSource(tr).connect(g);
            g.connect(audioCtx.destination);
            gains.set(tr, g);
            tr.volume = 1;
            g.gain.value = levels.get(tr);
          }
        }
        if (audioCtx.state === "suspended") audioCtx.resume().catch(() => {});
      } catch (e) {
        // Leave the element volumes in place.
      }
    };
    if (voice) setLevel(voice, level("voice_level", defaultLevels.voice));
    if (music) setLevel(music, level("music_level", defaultLevels.music));

    // ---- master clock ---------------------------------------------------
    // A call to action shown at the end stops the loop: the button is the last thing seen.
    // The demo's own (config.ctas) apply when the URL sets none.
    const ownCtas = ctasFrom(config.ctas);
    let ctas = readCtas(params);
    if (!ctas.length) ctas = ownCtas;
    let wantLoop = flag("loop", config.loop !== false);
    let loop = wantLoop && !ctas.length;
    let time = 0;
    let playing = false;
    let raf = 0;
    let lastNow = 0;
    let applied = 0; // clock value the animations were last set to

    const typeAt = (ty, t) => {
      const p = Math.min(1, Math.max(0, (t - ty.at) / ty.dur));
      ty.el.textContent = ty.text.slice(0, Math.round(p * ty.text.length));
    };
    // Set every animation: used for seeks, loops and anything that moves the
    // clock backwards, where any animation may need to change.
    const applyTime = (t) => {
      for (const { a } of anims) a.currentTime = t * 1000;
      for (const ty of typers) typeAt(ty, t);
      ui.progress(t);
      applied = t;
    };
    // Playback only moves forwards a frame at a time, so only animations whose
    // window overlaps (applied, t] can differ from what is already on screen.
    // The end of the window is inclusive so a finishing animation lands
    // exactly on its last keyframe before fill:forwards holds it.
    const stepTime = (t) => {
      if (t < applied) return applyTime(t);
      for (const { a, start, end } of anims) {
        if (end >= applied && start <= t) a.currentTime = t * 1000;
      }
      for (const ty of typers) {
        if (ty.at + ty.dur >= applied && ty.at <= t) typeAt(ty, t);
      }
      ui.progress(t);
      applied = t;
    };

    const post = (event) => {
      if (window.parent !== window) {
        window.parent.postMessage({ source: "userdemos", event, demo: demoName, time }, "*");
      }
      // Same-document listeners (analytics.js) get the event too.
      try { document.dispatchEvent(new CustomEvent("userdemos", { detail: { event, demo: demoName, time } })); } catch (e) {}
    };

    const syncAudio = ({ holdMusic } = {}) => {
      for (const tr of tracks) {
        if (holdMusic && tr === music) {
          if (tr.ended) tr.currentTime = 0;
          if (playing && tr.paused) tr.play().catch(() => {});
          continue;
        }
        const want = trackTime(tr);
        if (Math.abs(tr.currentTime - want) > 0.25) tr.currentTime = want;
        if (playing && tr.paused) tr.play().catch(() => {});
        if (!playing && !tr.paused) tr.pause();
      }
    };

    const tick = (now) => {
      if (!playing) return;
      const dt = (now - lastNow) / 1000;
      lastNow = now;
      // Follow the narration when it's audible so the picture stays in sync.
      time = voice && !muted && !voice.paused ? voice.currentTime : time + dt;
      if (time >= DURATION) {
        if (loop) {
          time = 0;
          for (const tr of tracks) {
            if (tr === music) continue;
            tr.currentTime = 0;
          }
          // Keep the bed running across the loop and ease it back in. Seeking
          // it to 0 with the picture was the hard cut at the end of the demo.
          fadeMusicIn(MUSIC_FADE_IN);
          syncAudio({ holdMusic: true });
          post("loop");
        } else {
          time = DURATION;
          applyTime(time);
          pause();
          ui.ended(true);
          post("end");
          return;
        }
      } else {
        syncMusicEnvelope();
      }
      stepTime(time);
      raf = requestAnimationFrame(tick);
    };

    const play = () => {
      if (playing) return;
      if (time >= DURATION) time = 0;
      restoreMusicGain();
      ui.ended(false);
      playing = true;
      lastNow = performance.now();
      syncAudio();
      syncMusicEnvelope();
      ui.playing(true);
      post("play");
      raf = requestAnimationFrame(tick);
    };
    const pause = () => {
      if (!playing) return;
      playing = false;
      cancelAnimationFrame(raf);
      syncAudio();
      ui.playing(false);
      post("pause");
    };
    const seek = (t) => {
      time = Math.min(DURATION, Math.max(0, t));
      if (time < DURATION) ui.ended(false);
      restoreMusicGain();
      applyTime(time);
      for (const tr of tracks) tr.currentTime = trackTime(tr);
      if (playing) syncMusicEnvelope();
      post("seek");
    };
    const setMuted = (m) => {
      muted = m;
      if (!m) routeAudio(); // unmuting is always a user gesture
      for (const tr of tracks) tr.muted = m;
      ui.muted(m);
      syncAudio();
    };

    // ---- controls -------------------------------------------------------
    const ui = buildControls(frame, {
      duration: DURATION,
      width: W,
      height: H,
      hasAudio: tracks.length > 0,
      show: flag("controls", config.controls !== false),
      clickOpens: params.get("click") === "open",
      showUnmute: flag("unmute", true),
      ctas,
      onToggle: () => {
        if (playing) pause();
        else {
          if (muted && tracks.length) setMuted(false);
          play();
        }
      },
      onReplay: () => {
        if (muted && tracks.length) setMuted(false);
        seek(0);
        play();
      },
      onSeek: seek,
      onMute: () => setMuted(!muted),
    });
    ui.muted(muted);

    // ---- autoplay, visibility, reduced motion ---------------------------
    const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const start = Number(params.get("t") || 0);
    if (reduced) {
      seek(config.poster ?? Math.min(1.5, DURATION));
    } else if (posterMode) {
      seek(start);
    } else if (flag("autoplay", config.autoplay !== false)) {
      seek(start);
      // Opt-in ?play=near widens the trigger to half a viewport around the
      // frame; the default is unchanged for existing embeds.
      const near = params.get("play") === "near";
      new IntersectionObserver(
        (entries) => entries.forEach((e) => (e.isIntersecting ? play() : pause())),
        near ? { rootMargin: "50% 0px", threshold: 0 } : { threshold: 0.25 },
      ).observe(frame);
    } else {
      seek(start);
    }
    document.addEventListener("visibilitychange", () => document.hidden && pause());

    // Opt-in ?poster=1: the demo's still (screenshot.png beside it) with a
    // play button instead of autoplay. Audio is not fetched until the press,
    // and the press is a gesture inside this frame, so it starts with sound in
    // every browser. Without the flag nothing here runs.
    if (posterMode) {
      const poster = document.createElement("button");
      poster.type = "button";
      poster.className = "ud-poster";
      poster.setAttribute("aria-label", tracks.length ? "Play with sound" : "Play");
      poster.style.backgroundImage = 'url("screenshot.png")';
      const mins = `${Math.floor(DURATION / 60)}:${String(Math.floor(DURATION % 60)).padStart(2, "0")}`;
      poster.innerHTML = `<span class="ud-poster__play"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 4.5v15a1 1 0 0 0 1.5.86l12.5-7.5a1 1 0 0 0 0-1.72L8.5 3.64A1 1 0 0 0 7 4.5z"/></svg></span>`
        + `<span class="ud-poster__label">${tracks.length ? "Watch with sound" : "Watch the demo"} · ${mins}</span>`;
      ui.setUnmutePrompt(false);
      poster.addEventListener("click", (e) => {
        e.stopPropagation();
        poster.remove();
        for (const tr of tracks) tr.preload = "auto";
        ui.setUnmutePrompt(flag("unmute", true));
        if (muted && tracks.length) setMuted(false);
        play();
      });
      frame.appendChild(poster);
    }

    // ---- render hook ----------------------------------------------------
    window.__userdemo = {
      duration: DURATION,
      width: W,
      height: H,
      seek: (t) => { pause(); seek(t); },
      play,
      pause,
      // Live read of the clock, for demos that need to act on where they are
      // (chaptered tours that stop at a boundary). Read-only and additive:
      // nothing existing reads it, so no demo's behaviour changes.
      get time() { return time; },
      get playing() { return playing; },
      // What the embed page needs to offer sound controls: which tracks exist
      // and the levels the demo ships with.
      audio: { voice: Boolean(voice), music: Boolean(music), voiceLevel: defaultLevels.voice, musicLevel: defaultLevels.music },
      get levels() { return { voice: voice ? levels.get(voice) : null, music: music ? levels.get(music) : null }; },
      // Live settings for the embed page's preview: swap the calls to action,
      // looping and sound levels without reloading the demo. Additive; nothing else calls it.
      configure(opts) {
        if (Array.isArray(opts.ctas)) {
          ctas = ctasFrom(opts.ctas);
          if (!ctas.length) ctas = ownCtas;
          ui.setCtas(ctas);
        }
        if (typeof opts.loop === "boolean") wantLoop = opts.loop;
        loop = wantLoop && !ctas.length;
        if (voice && typeof opts.voiceLevel === "number") setLevel(voice, opts.voiceLevel);
        if (music && typeof opts.musicLevel === "number") setLevel(music, opts.musicLevel);
        // Sat on a card that no longer exists: carry on round.
        if (!ctas.length && !playing && time >= DURATION) { seek(0); play(); }
      },
    };

    window.addEventListener("message", (event) => {
      if (event.data?.source !== "userdemos-host") return;
      if (event.data.event === "pause") pause();
      if (event.data.event === "play") play();
      if (event.data.event === "seek" && Number.isFinite(event.data.time)) window.__userdemo.seek(event.data.time);
      if (event.data.event === "configure") window.__userdemo.configure(event.data);
      if (event.data.event === "unmute-prompt") ui.setUnmutePrompt(event.data.on !== false);
    });

    return window.__userdemo;
  }

  // Calls to action are only ever set from the URL (the embed page bakes them
  // into the snippet), so a demo without one is untouched. http(s) only: the
  // URL lands in an anchor. Up to two: cta/cta_url/cta_color and cta2_....
  function readCtas(params) {
    const ctas = [];
    for (const key of ["cta", "cta2"]) {
      const label = (params.get(key) || "").trim().slice(0, 40);
      const url = (params.get(key + "_url") || "").trim();
      if (!label || !/^https?:\/\//i.test(url)) continue;
      const color = params.get(key + "_color") || "";
      ctas.push({ label, url, color: /^#[0-9a-f]{3,8}$/i.test(color) ? color : "" });
    }
    return ctas;
  }

  // A list of { label, url, color } through the same checks as the URL.
  function ctasFrom(list) {
    const q = new URLSearchParams();
    if (!Array.isArray(list)) return [];
    list.slice(0, 2).forEach((c, i) => {
      const k = i ? "cta2" : "cta";
      q.set(k, c?.label || ""); q.set(k + "_url", c?.url || ""); q.set(k + "_color", c?.color || "");
    });
    return readCtas(q);
  }

  function buildControls(frame, o) {
    const bar = document.createElement("div");
    bar.className = "ud-player";
    bar.innerHTML = `
      <button class="ud-btn ud-toggle" type="button" aria-label="Play">
        <svg class="ud-ico-play" viewBox="0 0 24 24" width="18" height="18"><path fill="currentColor" d="M8 5v14l11-7z"/></svg>
        <svg class="ud-ico-pause" viewBox="0 0 24 24" width="18" height="18"><path fill="currentColor" d="M6 5h4v14H6zm8 0h4v14h-4z"/></svg>
      </button>
      <button class="ud-btn ud-restart" type="button" aria-label="Restart">
        <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 3-6.7"/><path d="M3 4v5h5"/></svg>
      </button>
      <div class="ud-track" role="slider" aria-label="Progress" tabindex="0"><div class="ud-fill"></div></div>
      <span class="ud-time">0:00</span>
      ${o.hasAudio ? `<button class="ud-btn ud-mute" type="button" aria-label="Unmute">
        <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M11 5 6 9H3v6h3l5 4z" fill="currentColor" stroke="none"/>
          <path class="ud-wave" d="M15.5 9.2a4 4 0 0 1 0 5.6"/><path class="ud-wave" d="M18.3 6.6a8 8 0 0 1 0 10.8"/>
          <path class="ud-x" d="m16 9 5 6m0-6-5 6"/>
        </svg></button>` : ""}
    `;
    if (!o.show) bar.hidden = true;
    // The bar is a strip beneath the picture, not an overlay, so it never covers
    // the demo. Demos only author .ud-frame, so wrap it here: .ud-player-shell
    // holds the frame and the bar as siblings and the frame squares off its
    // bottom corners to read as one unit.
    if (o.show) {
      const shell = document.createElement("div");
      shell.className = "ud-player-shell";
      frame.parentNode.insertBefore(shell, frame);
      shell.appendChild(frame);
      shell.appendChild(bar);
      // Demo CSS loads after the player and can pin the strip to the top
      // (absolute, or column-reverse). These win so the strip stays under
      // the picture, the same way it does on the homepage.
      const lock = (el, prop, value) => el.style.setProperty(prop, value, "important");
      lock(shell, "display", "flex");
      lock(shell, "flex-direction", "column");
      lock(shell, "position", "relative");
      lock(shell, "min-height", "0");
      lock(frame, "position", "relative");
      lock(frame, "inset", "auto");
      lock(frame, "min-height", "0");
      lock(frame, "width", "100%");
      lock(bar, "position", "relative");
      lock(bar, "inset", "auto");
      lock(bar, "order", "1");
      lock(bar, "display", "flex");
      lock(bar, "flex", "0 0 44px");
      lock(bar, "height", "44px");
      lock(bar, "min-height", "44px");
      lock(bar, "opacity", "1");
      lock(bar, "visibility", "visible");
      const playBtn = bar.querySelector(".ud-toggle");
      const restartBtn = bar.querySelector(".ud-restart");
      const track = bar.querySelector(".ud-track");
      const timeEl = bar.querySelector(".ud-time");
      if (playBtn) { lock(playBtn, "display", "inline-flex"); lock(playBtn, "visibility", "visible"); }
      if (restartBtn) { lock(restartBtn, "display", "inline-flex"); lock(restartBtn, "visibility", "visible"); }
      if (track) { lock(track, "display", "flex"); lock(track, "visibility", "visible"); lock(track, "flex", "1 1 auto"); }
      if (timeEl) { lock(timeEl, "visibility", "visible"); }
      // In an iframe the shell is the page. Keep the picture at the demo's
      // aspect ratio with the strip beneath it: a plain 16:9 iframe is shorter
      // than picture-plus-bar, so filling the page would letterbox the stage
      // with white at the sides. Size the shell to the largest picture+bar
      // that fits, centre it, and let the host page show through the rest.
      const host = shell.parentNode;
      if (host === document.body) {
        lock(document.documentElement, "height", "100%");
        lock(document.documentElement, "overflow", "hidden");
        lock(document.documentElement, "background", "transparent");
        lock(document.body, "height", "100%");
        lock(document.body, "margin", "0");
        lock(document.body, "overflow", "hidden");
        lock(document.body, "background", "transparent");
        lock(document.body, "display", "flex");
        lock(document.body, "align-items", "center");
        lock(document.body, "justify-content", "center");
        lock(shell, "overflow", "hidden");
        lock(shell, "border-radius", "20px");
        lock(shell, "flex", "none");
        lock(frame, "flex", "1 1 auto");
        lock(frame, "height", "auto");
        lock(frame, "border-radius", "20px 20px 0 0");
        lock(bar, "border-radius", "0 0 20px 20px");
        const size = () => {
          const r = host.getBoundingClientRect();
          const barH = bar.offsetHeight || 44;
          const w = Math.max(0, Math.min(r.width, ((r.height - barH) * o.width) / o.height));
          if (w > 0) {
            lock(shell, "width", `${w}px`);
            lock(shell, "height", `${(w * o.height) / o.width + barH}px`);
            lock(shell, "max-height", "100%");
          } else {
            shell.style.removeProperty("width");
            shell.style.removeProperty("height");
          }
        };
        new ResizeObserver(size).observe(host);
        size();
      } else {
        lock(frame, "flex", "0 1 auto");
        lock(frame, "height", "auto");
        // Size the shell so the frame keeps the demo's aspect ratio with the bar
        // beneath it: as wide as the host allows, or as wide as the remaining
        // height permits, whichever is smaller. Otherwise the frame would shrink
        // in height only and the stage would letterbox with white at the sides.
        const size = () => {
          const r = host.getBoundingClientRect();
          const h = Math.max(0, r.height - bar.offsetHeight);
          const w = Math.min(r.width, (h * o.width) / o.height);
          if (w > 0) lock(shell, "width", `${w}px`);
          else shell.style.removeProperty("width");
        };
        new ResizeObserver(size).observe(host);
        size();
      }
    } else {
      frame.appendChild(bar);
    }

    const unmute = document.createElement("button");
    unmute.type = "button";
    unmute.className = "ud-unmute";
    unmute.textContent = "Tap for sound";
    // A ?click=open preview is a thumbnail: a click opens the demo in a new
    // tab, so there is nowhere for "Tap for sound" to lead. Leave it off.
    // The editor covers the picture with a marker overlay, so the prompt
    // would look tappable and then drop a pin. ?unmute=0 starts it hidden;
    // the host can show it again with unmute-prompt.
    if (o.hasAudio && !o.clickOpens) frame.appendChild(unmute);
    let promptUnmute = o.showUnmute !== false;
    let mutedUi = true;
    unmute.hidden = !mutedUi || !promptUnmute;

    // Calls to action: an end card once the demo finishes, so the button is
    // the last thing seen.
    const button = (cta, cls) => {
      const a = document.createElement("a");
      a.className = cls;
      a.href = cta.url;
      a.target = "_blank";
      a.rel = "noopener";
      a.textContent = cta.label;
      if (cta.color) a.style.background = cta.color;
      return a;
    };
    let card = null;
    let ended = false;
    const setCtas = (ctas) => {
      if (card) card.remove();
      card = null;
      if (!ctas.length) return;
      card = document.createElement("div");
      card.className = "ud-endcard";
      card.hidden = !ended;
      ctas.forEach((c, i) => card.appendChild(button(c, i ? "ud-endcard__cta ud-endcard__cta--second" : "ud-endcard__cta")));
      const replay = document.createElement("button");
      replay.type = "button";
      replay.className = "ud-endcard__replay";
      replay.innerHTML = `<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 1 0 3-6.7"/><path d="M3 4v5h5"/></svg> Replay`;
      replay.addEventListener("click", (e) => { e.stopPropagation(); o.onReplay(); });
      card.appendChild(replay);
      card.addEventListener("click", (e) => e.stopPropagation());
      frame.appendChild(card);
    };
    setCtas(o.ctas);

    const fill = bar.querySelector(".ud-fill");
    const track = bar.querySelector(".ud-track");
    const timeEl = bar.querySelector(".ud-time");
    const fmt = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
    const total = fmt(o.duration);
    let shownTime = "";

    bar.querySelector(".ud-toggle").addEventListener("click", o.onToggle);
    bar.querySelector(".ud-restart").addEventListener("click", o.onReplay);
    const muteBtn = bar.querySelector(".ud-mute");
    if (muteBtn) muteBtn.addEventListener("click", o.onMute);
    unmute.addEventListener("click", o.onMute);

    const seekFromEvent = (e) => {
      const r = track.getBoundingClientRect();
      o.onSeek(((e.clientX - r.left) / r.width) * o.duration);
    };
    track.addEventListener("pointerdown", (e) => {
      track.setPointerCapture(e.pointerId);
      seekFromEvent(e);
      const move = (ev) => seekFromEvent(ev);
      const up = () => { track.removeEventListener("pointermove", move); track.removeEventListener("pointerup", up); };
      track.addEventListener("pointermove", move);
      track.addEventListener("pointerup", up);
    });
    // Click on the picture itself toggles play/pause.
    // With ?click=open the picture is a preview instead: clicking it opens the demo
    // in a new tab and the demo keeps playing.
    const stage = frame.querySelector(".ud-stage");
    if (o.clickOpens) {
      stage.addEventListener("click", () => window.open(location.pathname, "_blank", "noopener"));
    } else {
      stage.addEventListener("click", o.onToggle);
      frame.addEventListener("keydown", (e) => {
        if (e.key === " " || e.key === "k") { e.preventDefault(); o.onToggle(); }
      });
    }

    return {
      progress(t) {
        // scaleX rather than width so the bar moves without a layout pass,
        // and the label is only rewritten on the second it displays changing.
        fill.style.transform = `scaleX(${t / o.duration})`;
        const label = `${fmt(t)} / ${total}`;
        if (label !== shownTime) { shownTime = label; timeEl.textContent = label; }
      },
      // The bar may sit beside the frame (in the shell) rather than inside it,
      // so state classes go on both for the icon selectors to match.
      playing(p) { for (const el of [frame, bar]) el.classList.toggle("is-playing", p); },
      ended(e) { ended = e; if (card) card.hidden = !e; },
      setCtas,
      setUnmutePrompt(on) {
        promptUnmute = on;
        unmute.hidden = !mutedUi || !promptUnmute;
      },
      muted(m) {
        mutedUi = m;
        for (const el of [frame, bar]) el.classList.toggle("is-muted", m);
        unmute.hidden = !m || !promptUnmute;
        if (muteBtn) muteBtn.setAttribute("aria-label", m ? "Unmute" : "Mute");
      },
    };
  }

  window.UserDemos = { define, EASE, version: 1 };
})();
