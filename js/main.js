/* JoeyListens landing page. No framework: one scroll loop drives every scene from a 0..1 progress value.
   Joey's face is the same 5x5 pixel eyes the notch uses, so the page and the app share one character. */
(() => {
  'use strict';
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const ease = t => 1 - Math.pow(1 - t, 3);
  const root = document.documentElement;
  const motionQuery = window.matchMedia('(prefers-reduced-motion: reduce)');
  let reduce = motionQuery.matches;

  /* ---------- Joey's eyes ---------- */
  const EYES = {
    open: [[1, 1], [2, 1], [3, 1], [1, 2], [2, 2], [3, 2], [1, 3], [2, 3], [3, 3]],
    wide: [...Array(25)].map((_, i) => [i % 5, Math.floor(i / 5)]),
    closed: [0, 1, 2, 3, 4].map(x => [x, 3]),
    up: [[1, 0], [2, 0], [3, 0], [1, 1], [2, 1], [3, 1]],
    down: [[1, 3], [2, 3], [3, 3], [1, 4], [2, 4], [3, 4]],
    left: [[0, 1], [1, 1], [0, 2], [1, 2], [0, 3], [1, 3]],
    right: [[3, 1], [4, 1], [3, 2], [4, 2], [3, 3], [4, 3]],
    x: [0, 1, 2, 3, 4].flatMap(i => i === 2 ? [[2, 2]] : [[i, i], [4 - i, i]]),
    brow: [[0, 0], [1, 0], [2, 0], [3, 0], [4, 0], [1, 2], [2, 2], [3, 2], [1, 3], [2, 3], [3, 3]],
    happy: [[0, 3], [1, 2], [2, 1], [3, 2], [4, 3]],
  };
  const eyeSVG = kind => '<svg viewBox="0 0 5 5" shape-rendering="crispEdges" aria-hidden="true"><g fill="currentColor">' +
    (EYES[kind] || EYES.open).map(([x, y]) => '<rect x="' + x + '" y="' + y + '" width="1" height="1"/>').join('') + '</g></svg>';
  const setEye = (slot, kind) => {
    if (!slot || slot.dataset.now === kind) return;
    slot.dataset.now = kind;
    slot.innerHTML = eyeSVG(kind);
  };
  $$('.eye-slot').forEach(s => { if (s.dataset.px) s.style.setProperty('--px', s.dataset.px); setEye(s, s.dataset.eye || 'open'); });
  const pairOf = el => $$('.eye-slot', el);
  const setFace = (el, l, r) => { const [a, b] = pairOf(el); setEye(a, l); setEye(b, r === undefined ? l : r); };

  // a helper agent's face: two 3x3 eyes in a 9x5 box (from the notch's helpers)
  const mini = kind => {
    const L = { busy: [[2, 1], [2, 2]], need: [[0, 0], [1, 0], [2, 0], [0, 1], [1, 1], [2, 1], [0, 2], [1, 2], [2, 2]], done: [[0, 2], [1, 1], [2, 2]] }[kind];
    const pts = L.flatMap(([x, y]) => [[x, y + 1], [x + 6, y + 1]]);
    return '<svg width="54" height="30" viewBox="0 0 9 5" shape-rendering="crispEdges" aria-hidden="true"><g fill="currentColor">' +
      pts.map(([x, y]) => '<rect x="' + x + '" y="' + y + '" width="1" height="1"/>').join('') + '</g></svg>';
  };
  $$('.helper').forEach(h => { h.innerHTML = mini(h.classList.contains('need') ? 'need' : h.classList.contains('done') ? 'done' : 'busy'); });
  const watchEyes = $('.eyes-mini');
  const tick = '<svg viewBox="0 0 9 9" width="14" height="14" shape-rendering="crispEdges" aria-hidden="true"><path fill="currentColor" d="M1 4h1v1h1v1h1v-1h1v-1h1v-1h1v-1h1v1h-1v1h-1v1h-1v1h-1v1h-1v-1h-1v-1h-1z"/></svg>';

  /* ---------- dithered curtains (8x8 Bayer) ---------- */
  const BAYER = [0, 32, 8, 40, 2, 34, 10, 42, 48, 16, 56, 24, 50, 18, 58, 26, 12, 44, 4, 36, 14, 46, 6, 38, 60, 28, 52, 20, 62, 30, 54, 22,
    3, 35, 11, 43, 1, 33, 9, 41, 51, 19, 59, 27, 49, 17, 57, 25, 15, 47, 7, 39, 13, 45, 5, 37, 63, 31, 55, 23, 61, 29, 53, 21];
  const dith = (w, h, shade) => {   // shade(x, y) -> 0 (white) .. 1 (black)
    const c = document.createElement('canvas'); c.width = w; c.height = h;
    const g = c.getContext('2d'), im = g.createImageData(w, h);
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const v = shade(x, y) * 64 > BAYER[(y % 8) * 8 + (x % 8)] ? 0 : 255, i = (y * w + x) * 4;
      im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = 255;
    }
    g.putImageData(im, 0, 0); return c;
  };
  try {
    const down = dith(64, 48, (x, y) => y / 47), up = dith(64, 48, (x, y) => 1 - y / 47);
    root.style.setProperty('--dither-down', 'url(' + down.toDataURL() + ')');
    root.style.setProperty('--dither-up', 'url(' + up.toDataURL() + ')');
  } catch (e) { /* the CSS gradient fallback stays */ }

  // The photo for "Circle it": a mountain at dawn, dithered the way a 1-bit screen would show it.
  const photo = $('#photo');
  if (photo) {
    const W = photo.width, H = photo.height;
    const ridge = x => 66 + Math.abs(x - 168) * 0.78 + Math.sin(x * .09) * 3;     // Fuji's slope
    const snow = x => 66 + Math.abs(x - 168) * 0.78 + 22 + Math.sin(x * .5) * 4;
    const src = dith(W, H, (x, y) => {
      const sun = Math.hypot(x - 70, y - 52) < 18;
      if (y < ridge(x) && y < 160) return sun ? 0 : 0.05 + (y / 160) * 0.28;           // sky lightens toward the sun
      if (y < 160) return y < snow(x) ? 0.06 : 0.62 + ((x * 7 + y * 3) % 11) / 60;     // snow cap, then rock
      if (y < 168) return 0.9;                                                         // the shore
      const hill = 168 + Math.sin(x * .03) * 6;
      return y < hill ? 0.9 : 0.35 + Math.sin(y * 1.7) * 0.12 + ((y - 168) / 32) * 0.25; // the lake, with ripples
    });
    photo.getContext('2d').drawImage(src, 0, 0);
  }

  /* ---------- typing headlines ---------- */
  const typers = $$('[data-type]').map(h => {
    h.setAttribute('aria-label', h.textContent.replace(/\s+/g, ' ').trim());
    const chars = [];
    const walk = node => [...node.childNodes].forEach(n => {
      if (n.nodeType === 3) {
        const frag = document.createDocumentFragment();
        [...n.textContent].forEach(ch => {
          const s = document.createElement('span'); s.className = 'ch'; s.textContent = ch; s.setAttribute('aria-hidden', 'true');
          frag.appendChild(s); chars.push(s);
        });
        n.replaceWith(frag);
      } else if (n.nodeType === 1 && n.tagName !== 'BR') walk(n);
      else if (n.nodeType === 1) n.setAttribute('aria-hidden', 'true');
    });
    walk(h);
    const cur = document.createElement('span'); cur.className = 'tcur'; cur.setAttribute('aria-hidden', 'true');
    return { h, chars, cur, started: false };
  });
  const typeOut = t => {
    if (t.started) return; t.started = true;
    if (reduce) { t.chars.forEach(c => c.classList.add('on')); return; }
    let i = 0; const per = Math.max(14, Math.min(38, 900 / t.chars.length));
    t.h.appendChild(t.cur);
    const step = () => {
      const n = Math.min(t.chars.length, i + 2);
      for (; i < n; i++) t.chars[i].classList.add('on');
      if (i < t.chars.length) setTimeout(step, per * 2); else t.h.classList.add('done');
    };
    step();
  };

  /* ---------- reveals ---------- */
  const groups = ['.tiles .tile', '.runs .run', '.ticks li', '#learns .lede', '#everything .eyebrow', '#safe .eyebrow', '.askdemo', '.join', '#waitlist .lede', '.fine', '#replay', '.train-head', '#notch .copy', '.laptop', '#circle .copy', '.photo', '#draw .copy', '.board', '#learns .eyebrow'];
  groups.forEach(sel => $$(sel).forEach((el, i) => { el.setAttribute('data-reveal', ''); el.style.setProperty('--i', i % 8); }));
  const io = new IntersectionObserver(entries => entries.forEach(e => {
    if (!e.isIntersecting) return;
    e.target.classList.add('in');
    const t = typers.find(x => x.h === e.target); if (t && e.target.id !== 'hero-h') typeOut(t);
    if (e.target.id === 'runs') playRuns();
    io.unobserve(e.target);
  }), { rootMargin: '0px 0px -12% 0px' });
  $$('[data-reveal]').forEach(el => io.observe(el));
  typers.forEach(t => io.observe(t.h));

  /* ---------- the face in the menu bar ---------- */
  const notch = $('#notch-face'), mark = $('#notch-mark');
  let mood = 'closed', override = null, overrideUntil = 0, gaze = null, speed = 0;
  const OPEN_LIKE = ['open', 'left', 'right', 'up', 'down', 'wide'];
  const showFace = () => {
    const now = performance.now();
    let m = now < overrideUntil && override ? override : mood;
    if (Math.abs(speed) > 2.2 && !reduce && OPEN_LIKE.includes(m)) m = speed > 0 ? 'down' : 'up';   // watching you rush past
    else if (gaze && m === 'open') m = gaze;
    if (Array.isArray(m)) setFace(notch, m[0], m[1]); else setFace(notch, m);
  };
  const flash = (m, ms) => { override = m; overrideUntil = performance.now() + ms; showFace(); };
  // blink now and then, like the app does
  const blink = () => {
    if (!reduce && OPEN_LIKE.includes(notch.querySelector('.eye-slot').dataset.now)) {
      $$('.eye-slot', notch).forEach(s => { s.classList.remove('blinking'); void s.offsetWidth; s.classList.add('blinking'); });
    }
    setTimeout(blink, 3400 + Math.random() * 3000);
  };
  setTimeout(blink, 3000);
  window.addEventListener('pointermove', e => {
    const r = notch.getBoundingClientRect(), dx = e.clientX - (r.left + r.width / 2), dy = e.clientY - (r.top + r.height / 2);
    gaze = Math.abs(dx) > Math.abs(dy) * 1.4 ? (dx < 0 ? 'left' : 'right') : dy > 0 ? (Math.abs(dx) < 140 && dy < 160 ? 'wide' : 'down') : 'up';
    showFace();
  }, { passive: true });
  document.addEventListener('pointerleave', () => { gaze = null; showFace(); });
  notch.addEventListener('click', () => flash('happy', 900));

  const clock = $('#clock'), miniClock = $('#mini-clock');
  const tickClock = () => {
    const d = new Date(), t = d.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }).replace(/\s?[AP]M$/i, '');
    if (clock) clock.textContent = t; if (miniClock) miniClock.textContent = t;
  };
  tickClock(); setInterval(tickClock, 15000);

  /* ---------- layout ---------- */
  const sections = $$('[data-station]').filter(s => s.tagName === 'SECTION');
  const railLinks = $$('.rail a'), menuLinks = $$('.menu a.mi'), engine = $('#engine'), rail = $('.rail ol');
  const progressBar = $('#progress');
  const scenes = {};
  let vh = innerHeight, vw = innerWidth, docH = 1;
  const pageTop = el => { let y = 0; for (let n = el; n; n = n.offsetParent) y += n.offsetTop; return y; };

  const track = $('#track'), trainSec = $('#train');
  let measured = false;
  const measure = () => {
    measured = true;
    vh = innerHeight; vw = innerWidth;
    if (track && trainSec) {
      if (reduce) trainSec.style.height = '';
      else {
        const travel = Math.max(0, track.scrollWidth - vw);
        trainSec.style.height = Math.round(travel + vh * 1.25) + 'px';
        scenes.train.travel = travel;
      }
    }
    sections.forEach(s => { s._top = pageTop(s); s._h = s.offsetHeight; });
    docH = document.documentElement.scrollHeight;
  };
  const sectionProgress = (s, y) => clamp((y - s._top) / Math.max(1, s._h - vh));

  /* ---------- scene: the notch ---------- */
  const beatsEl = $$('#beats li'), miniNotch = $('#mini-notch'), wing = $('#mini-wing'), bubble = $('#bubble'), bubbleBody = $('#bubble-body');
  const winA = $('#mwin-a'), winB = $('#mwin-b'), beatFill = $('#beat-fill');
  const ASK = 'spotify on the left, chrome on the right';
  let lastBubble = '';
  const setBubble = html => { if (html === lastBubble) return; lastBubble = html; if (html) bubbleBody.innerHTML = html; bubble.classList.toggle('show', !!html); };
  const placeWin = (w, a, b, t) => {
    const k = ['left', 'top', 'width', 'height'];
    k.forEach((p, i) => { w.style[p] = lerp(a[i], b[i], t).toFixed(2) + '%'; });
  };
  const A0 = [12, 38, 40, 44], A1 = [0, 0, 50, 100], B0 = [44, 26, 44, 50], B1 = [50, 0, 50, 100];
  scenes.notch = { el: $('#notch'), update(p) {
    const n = 6, raw = clamp(p * 1.04) * n, beat = Math.min(n - 1, Math.floor(raw)), t = raw - beat;
    beatsEl.forEach((li, i) => { li.classList.toggle('on', i === beat); li.classList.toggle('done', i < beat); });
    if (beatFill) beatFill.style.transform = 'scaleX(' + p.toFixed(4) + ')';
    let face = 'closed', w = '', b = '', topMark = '';
    if (beat === 0) { face = 'closed'; }
    else if (beat === 1) { face = t < .33 ? 'open' : t < .66 ? 'left' : 'right'; b = '<span class="dim">Hold control option space to talk, or click to talk.</span>'; }
    else if (beat === 2) {
      face = 'wide';
      const lv = [3, 7, 11, 5, 9, 13, 4, 10], k = Math.floor(t * 24);
      w = '<span class="meter">' + [0, 1, 2, 3].map(i => '<i style="height:' + lv[(k + i * 3) % lv.length] + 'px"></i>').join('') + '</span>';
      topMark = w;
      b = '<div class="field">' + ASK.slice(0, Math.ceil(clamp(t * 1.25) * ASK.length)) + '<span class="cursor"></span></div>';
    }
    else if (beat === 3) { face = 'up'; const k = Math.floor(t * 16) % 4; w = '<span class="cells">' + [0, 1, 2, 3].map(i => '<i' + (i === k ? ' class="on"' : '') + '></i>').join('') + '</span>'; topMark = '<span class="spin"></span>'; b = '<span class="dim">Thinking…</span>'; }
    else if (beat === 4) { face = Math.floor(t * 6) % 2 ? 'left' : 'right'; topMark = '<span class="spin"></span>';
      const k = Math.floor(t * 16) % 4; w = '<span class="cells">' + [0, 1, 2, 3].map(i => '<i' + (i === k ? ' class="on"' : '') + '></i>').join('') + '</span>';
      b = t < .5 ? '<span class="spin"></span> Moving Spotify' : '<span class="spin"></span> Moving Chrome'; }
    else { face = 'happy'; w = tick; topMark = tick; b = 'Done. Spotify is on the left and Chrome is on the right.<div class="row"><span class="key sm">Undo</span><span class="key sm main">Thanks</span></div>'; }
    setFace(miniNotch, face);
    if (wing.dataset.h !== w) { wing.innerHTML = w; wing.dataset.h = w; }
    setBubble(b);
    const ta = beat < 4 ? 0 : beat > 4 ? 1 : ease(clamp(t * 2.2)), tb = beat < 4 ? 0 : beat > 4 ? 1 : ease(clamp(t * 2.2 - 1.1));
    placeWin(winA, A0, A1, ta); placeWin(winB, B0, B1, tb);
    miniNotch.style.width = beat >= 1 && beat <= 4 ? '44%' : '34%';
    this.face = face; this.mark = topMark;
  } };

  /* ---------- scene: the train ---------- */
  const carN = $('#car-n'), cars = $$('#train .cars > li');
  scenes.train = { el: trainSec, travel: 0, update(p) {
    const x = p * this.travel;
    track.style.transform = 'translate3d(' + (-x).toFixed(1) + 'px,0,0)';
    const deg = Math.round((-x / 24) * 57.3 / 15) * 15;   // wheels turn in 15 degree steps
    track.style.setProperty('--rot', deg + 'deg');
    this.face = Math.floor(x / 140) % 2 ? 'left' : 'right';
    if (carN) {   // which car is under the middle of the screen
      const mid = innerWidth / 2;
      let n = 1;
      cars.forEach((c, i) => { if (c.getBoundingClientRect().left <= mid) n = i + 1; });
      n = Math.min(n, 10);
      const t = String(n).padStart(2, '0');
      if (carN.textContent !== t) carN.textContent = t;
    }
  } };

  /* ---------- scene: circle it ---------- */
  const lasso = $('#lasso'), pointer = $('#pointer'), askEl = $('#ask'), answerEl = $('#answer'), lassoSvg = $('.lasso');
  let lassoLen = 0;
  if (lasso) {
    const halo = lasso.cloneNode(); halo.removeAttribute('id'); halo.setAttribute('class', 'halo'); lasso.before(halo); lasso.setAttribute('class', 'ink');
    lassoLen = lasso.getTotalLength();
  }
  scenes.circle = { el: $('#circle'), update(p) {
    const d = clamp((p - .1) / .42);
    lassoSvg.style.setProperty('--draw', d.toFixed(4));
    const pt = lasso.getPointAtLength(d * lassoLen);
    pointer.style.setProperty('--px', (pt.x / 320 * pointer.parentElement.clientWidth - 2).toFixed(1) + 'px');
    pointer.style.setProperty('--py', (pt.y / 200 * pointer.parentElement.clientHeight - 2).toFixed(1) + 'px');
    askEl.classList.toggle('show', p > .56);
    answerEl.classList.toggle('show', p > .72);
    this.face = p > .72 ? 'happy' : p > .56 ? 'up' : p > .1 ? 'down' : 'open';
  } };

  /* ---------- scene: draw ---------- */
  const parts = $$('#sketch .part'), stepsEl = $$('#steps li'), stepN = $('#step-n');
  scenes.draw = { el: $('#draw'), update(p) {
    let step = 0;
    parts.forEach(g => {
      const from = +g.dataset.from, to = +g.dataset.to, d = clamp((p - from) / (to - from));
      g.style.setProperty('--d', d.toFixed(4));
      g.classList.toggle('drawn', d >= 1);
      if (d > 0) step = Math.max(step, +g.dataset.step);
    });
    parts.forEach(g => g.classList.toggle('lit', +g.dataset.step === step && !g.classList.contains('eq') && !g.classList.contains('tri') && p < .99));
    stepsEl.forEach((li, i) => { li.classList.toggle('on', i === step); li.classList.toggle('done', i < step); });
    if (stepN) stepN.textContent = (step + 1) + '/4';
    this.face = p > .96 ? 'happy' : 'down';
  } };

  /* ---------- scene: waitlist arrival ---------- */
  const arriveLoco = $('.arrive .loco'), waitSec = $('#waitlist');
  scenes.arrive = { el: waitSec, always: true, update() {
    if (reduce) return;
    const r = waitSec.getBoundingClientRect(), q = clamp((vh - r.top) / (vh * .75));
    const off = Math.round((1 - ease(q)) * -(vw * .9) / 8) * 8;   // brakes in 8px steps
    arriveLoco.style.setProperty('--arrive', off + 'px');
    arriveLoco.style.setProperty('--rot', Math.round(off / 20 * 57.3 / 15) * 15 + 'deg');
  } };

  /* ---------- the loop ---------- */
  const floats = $$('.float').map((el, i) => ({ el, k: [.12, .22, .3, .16][i] || .2 }));
  let lastY = -1, current = -1, lastT = performance.now();
  const update = force => {
    if (!measured) return;
    const y = window.scrollY || root.scrollTop;
    const now = performance.now(), dt = Math.max(1, now - lastT);
    if (!force && y === lastY) { speed *= .85; if (Math.abs(speed) > .01) showFace(); return; }
    speed = lerp(speed, (y - lastY) / dt, .3); lastT = now; lastY = y;
    progressBar.style.transform = 'scaleX(' + clamp(y / Math.max(1, docH - vh)).toFixed(4) + ')';

    // which station are we at
    const mid = y + vh * .45;
    let idx = 0; sections.forEach((s, i) => { if (mid >= s._top) idx = i; });
    if (idx !== current) {
      current = idx;
      railLinks.forEach((a, i) => { a.classList.toggle('on', i === idx); a.classList.toggle('passed', i < idx); a.setAttribute('aria-current', i === idx ? 'step' : 'false'); });
      const id = sections[idx].id;
      menuLinks.forEach(a => a.classList.toggle('on', a.getAttribute('href') === '#' + id));
      notch.classList.toggle('wide', id === 'notch' || id === 'train');
    }
    // the engine rides the rail between stations
    if (engine && rail) {
      const s = sections[idx], next = sections[idx + 1];
      const frac = next ? clamp((y - s._top) / Math.max(1, next._top - s._top)) : clamp((y - s._top) / Math.max(1, docH - vh - s._top));
      engine.style.top = ((idx + frac) / (sections.length - 1) * 100).toFixed(2) + '%';
    }

    // scenes
    let sceneFace = null, sceneMark = '';
    Object.values(scenes).forEach(sc => {
      if (!sc.el) return;
      const s = sc.el;
      if (sc.always) { sc.update(); return; }
      if (y + vh < s._top - vh * .2 || y > s._top + s._h + vh * .2) return;
      sc.update(reduce ? 1 : sectionProgress(s, y));
      if (s === sections[idx] && sc.face) { sceneFace = sc.face; sceneMark = sc.mark || ''; }
    });
    mood = sceneFace || sections[idx].dataset.mood || 'open';
    if (sections[idx].id === 'train' && !sceneFace) mood = 'right';
    if (mark.dataset.h !== sceneMark) { mark.innerHTML = sceneMark; mark.dataset.h = sceneMark; }
    showFace();

    if (!reduce) floats.forEach(f => { if (y < vh * 1.2) f.el.style.transform = 'translate3d(0,' + (-y * f.k).toFixed(1) + 'px,0)'; });
  };

  /* ---------- smooth scrolling, links and keyboard ---------- */
  let lenis = null;
  const startLenis = () => {
    if (reduce || !window.Lenis || lenis) return;
    lenis = new window.Lenis({ lerp: .085, smoothWheel: true, wheelMultiplier: .9, touchMultiplier: 1.2 });
    root.classList.add('lenis');
    const raf = t => { lenis.raf(t); update(); requestAnimationFrame(raf); };
    requestAnimationFrame(raf);
  };
  const stopLenis = () => { if (lenis) { lenis.destroy(); lenis = null; root.classList.remove('lenis'); } };
  let ticking = false;
  window.addEventListener('scroll', () => { if (lenis) return; if (!ticking) { ticking = true; requestAnimationFrame(() => { ticking = false; update(); }); } }, { passive: true });
  if (reduce) setInterval(() => update(), 400);   // keeps the face calm without a running loop
  else (function idle() { if (!lenis) update(); requestAnimationFrame(idle); })();

  document.addEventListener('click', e => {
    const a = e.target.closest('a[href^="#"]');
    if (!a) return;
    const id = a.getAttribute('href').slice(1), target = id ? document.getElementById(id) : null;
    if (!target) return;
    e.preventDefault();
    // Pinned scenes start at their top, which is where their story starts too.
    const y = id === 'hero' ? 0 : pageTop(target);
    if (lenis) lenis.scrollTo(y, { duration: Math.min(2.4, .8 + Math.abs(y - scrollY) / 4000), easing: t => 1 - Math.pow(1 - t, 4) });
    else window.scrollTo({ top: y, behavior: reduce ? 'auto' : 'smooth' });
    const focusEl = id === 'waitlist' ? $('#email') : target;
    if (focusEl !== $('#email')) focusEl.setAttribute('tabindex', '-1');
    setTimeout(() => focusEl.focus({ preventScroll: true }), reduce ? 0 : 900);
    history.replaceState(null, '', '#' + id);
  });

  /* ---------- learns: two runs, side by side ---------- */
  const runsEl = $('#runs');
  if (runsEl) runsEl.setAttribute('data-reveal', '') , io.observe(runsEl);
  let runTimers = [];
  function playRuns() {
    runTimers.forEach(clearTimeout); runTimers = [];
    const first = $('.run[data-run="first"]'), again = $('.run[data-run="again"]');
    [first, again].forEach(r => { r.classList.remove('fin'); $$('.log li', r).forEach(li => li.classList.remove('on', 'ok')); $('.t', r).textContent = '0.0'; $('.meter-bar i', r).style.width = '0'; });
    if (reduce) {
      [first, again].forEach(r => { $$('.log li', r).forEach(li => li.classList.add('on', 'ok')); const t = $('.t', r); t.textContent = (+t.dataset.to).toFixed(1); $('.meter-bar i', r).style.width = (r === first ? 100 : 3) + '%'; });
      again.classList.add('fin'); return;
    }
    const runOne = (r, ms, done) => {
      const lis = $$('.log li', r), t = $('.t', r), to = +t.dataset.to, bar = $('.meter-bar i', r), t0 = performance.now();
      const frame = () => {
        const k = clamp((performance.now() - t0) / ms);
        t.textContent = (Math.floor(k * to * 10) / 10).toFixed(1);
        bar.style.width = (Math.round(k * (to / 4.2) * 100 / 5) * 5) + '%';
        lis.forEach((li, i) => { if (k >= i / lis.length) li.classList.add('on'); if (k >= (i + 1) / lis.length) li.classList.add('ok'); });
        if (k < 1) requestAnimationFrame(frame); else { t.textContent = to.toFixed(1); done && done(); }
      };
      requestAnimationFrame(frame);
    };
    runOne(first, 2800, () => runTimers.push(setTimeout(() => runOne(again, 160, () => { again.classList.add('fin'); flash('happy', 1200); }), 500)));
  }
  $('#replay') && $('#replay').addEventListener('click', playRuns);

  /* ---------- asks before it acts ---------- */
  const card = $('#askcard'), note = $('#asknote'), eyeL = $('#ask-eye-l'), eyeR = $('#ask-eye-r');
  const resetAsk = () => {
    card.classList.remove('result');
    card.querySelector('.q').textContent = 'Send this to Maya?';
    setEye(eyeL, 'brow'); setEye(eyeR, 'open');
    note.textContent = 'Try it. Nothing is really sent from this page.';
  };
  let askT;
  const answerAsk = sent => {
    clearTimeout(askT);
    card.classList.add('result');
    card.querySelector('.q').textContent = sent ? 'Sent to Maya.' : 'Okay, I won\'t send it.';
    setEye(eyeL, sent ? 'happy' : 'closed'); setEye(eyeR, sent ? 'happy' : 'closed');
    note.textContent = sent ? 'Well, it would have been. Nothing left this page.' : 'Nothing goes out without your yes.';
    flash(sent ? 'happy' : 'closed', 1200);
    askT = setTimeout(resetAsk, 4200);
  };
  $('#send').addEventListener('click', () => answerAsk(true));
  $('#dont').addEventListener('click', () => answerAsk(false));

  /* ---------- the waitlist ---------- */
  const form = $('#join'), email = $('#email'), status = $('#join-status');
  const say = (msg, ok) => { status.textContent = msg; status.classList.toggle('ok', !!ok); };
  email.addEventListener('input', () => flash(['down', 'down'], 600));
  form.addEventListener('submit', async e => {
    e.preventDefault();
    if (form.elements.website.value) return;                                   // a bot filled the hidden field
    const v = email.value.trim();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v)) { say('That email looks off. Try again?'); flash('x', 1400); email.focus(); return; }
    const endpoint = form.dataset.endpoint || '';
    const soon = () => { say('The waitlist opens very soon. Please check back shortly.'); flash('brow', 1600); };
    if (!endpoint) { soon(); return; }
    const btn = form.querySelector('button'); btn.disabled = true; say('Sending…');
    const stop = new AbortController(), timer = setTimeout(() => stop.abort(), 12000);
    try {
      // Works with the site's own /api/waitlist, or any form service that takes a JSON POST (Formspree, Basin and the like).
      const res = await fetch(endpoint, { method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify({ email: v }), signal: stop.signal });
      let data = {}; try { data = await res.json(); } catch (e) {}
      if (res.ok && data.status === 'already') { say('You\'re already on the list. One email when it\'s ready.', true); flash('happy', 2000); form.reset(); }
      else if (res.ok) { say('You\'re on the list. See you at the station.', true); flash('happy', 2600); form.reset(); }
      else if (res.status === 400 || res.status === 422) { say('That email looks off. Try again?'); flash('x', 1400); email.focus(); }
      else if (res.status === 404 || res.status === 503) soon();
      else if (res.status === 429) { say('Lots of people at the station right now. Try again in a minute.'); flash('brow', 1600); }
      else throw new Error(res.status);
    } catch (err) {
      say(navigator.onLine === false ? 'You seem to be offline. Try again once you\'re back.' : 'That didn\'t go through. Please try again in a moment.');
      flash('x', 1600);
    }
    finally { clearTimeout(timer); btn.disabled = false; }
  });

  /* ---------- boot ---------- */
  const heroTyper = typers.find(t => t.h.id === 'hero-h');
  const boot = $('#boot');
  const afterBoot = () => { startLenis(); if (heroTyper) setTimeout(() => typeOut(heroTyper), 80); mood = 'open'; flash('wide', 700); };
  const runBoot = () => {
    let seen = false; try { seen = sessionStorage.getItem('jl-boot') === '1'; } catch (e) {}
    if (reduce || seen || location.hash || scrollY > 10) { afterBoot(); return; }
    try { sessionStorage.setItem('jl-boot', '1'); } catch (e) {}
    boot.classList.add('on'); root.style.overflow = 'hidden';
    const face = $('.boot-face', boot), text = $('#boot-text'), bar = $('.boot-bar i', boot), line = 'Hi. I\'m Joey.';
    let done = false;
    const finish = () => {
      if (done) return; done = true;
      const r = notch.getBoundingClientRect();
      boot.style.clipPath = 'inset(0 0 0 0)';
      boot.classList.add('leaving');
      requestAnimationFrame(() => { boot.style.clipPath = 'inset(' + r.top + 'px ' + (vw - r.right) + 'px ' + (vh - r.bottom) + 'px ' + r.left + 'px round 0 0 12px 12px)'; });
      setTimeout(() => { boot.remove(); root.style.overflow = ''; afterBoot(); }, 760);
    };
    setTimeout(() => setFace(face, 'open'), 380);
    setTimeout(() => setFace(face, 'wide'), 900);
    [...line].forEach((ch, i) => setTimeout(() => { text.textContent += ch; }, 520 + i * 42));
    let k = 0; const fill = setInterval(() => { k += 1; bar.style.width = Math.min(100, k * 12.5) + '%'; if (k >= 8) clearInterval(fill); }, 150);
    setTimeout(() => setFace(face, 'happy'), 1500);
    setTimeout(finish, 1850);
    ['pointerdown', 'keydown', 'wheel', 'touchstart'].forEach(ev => window.addEventListener(ev, finish, { once: true, passive: true }));
  };

  const init = () => { measure(); update(true); runBoot(); };
  const remeasure = () => { measure(); update(true); };
  window.addEventListener('resize', () => { clearTimeout(remeasure.t); remeasure.t = setTimeout(remeasure, 120); });
  window.addEventListener('load', remeasure);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(remeasure);
  motionQuery.addEventListener && motionQuery.addEventListener('change', e => {
    reduce = e.matches; document.body.classList.toggle('reduce', reduce);
    if (reduce) stopLenis(); else startLenis();
    typers.forEach(t => { if (reduce) t.chars.forEach(c => c.classList.add('on')); });
    remeasure();
  });
  document.body.classList.toggle('reduce', reduce);
  init();
})();
