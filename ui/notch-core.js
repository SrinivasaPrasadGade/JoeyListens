// The notch's page runtime, shared by every direction (ui/notch.html sets window.NotchDirection).
// Swift sends the state (notch.state); the direction draws it as HTML; this file measures what was drawn and posts its size,
// and Swift springs the black island to that size. Swift → page: state, pointer, history, files, dragging, key, flash, level.
// Page → Swift: {a: ready | size | press | click | talk | send | typing | copy | open | fold | stop | history | seen | pref
//                  | move (the running ask to Agents) | showHow {k} (point at a permission switch) | draw {d: next | back | clear}
//                  | pin {title, text} (a note on the desktop) | hello {text} (said aloud once) | dragArm {path} (a file the pointer can drag out)
//                  | meetingAsk ("What should I say?") | retryCancel}.
// Full screen: while a video or game fills the notch's screen (S.fullScreen), the notch keeps its own extras (a meeting whisper, a helper,
// the hello) at rest. Anything you started with the shortcut (listening, thinking, the answer) and anything that needs you still shows,
// as does the notch while you type in it or point at it. The direction never has to think about it.
(() => {
  const post = m => { try { window.webkit.messageHandlers.notch.postMessage(m); } catch (e) { /* not in JoeyListens */ } };
  const root = () => document.getElementById('root');
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
  let S = null, html = '', px = -1, py = -1, hot = [], fields = {}, lastSize = '';
  const ui = {};   // the direction's own small state (a tab, an open list): it lives here, so a redraw keeps it

  // A persistent text field: redraws move the same node, so its words and caret survive.
  function field(name, placeholder) {
    let f = fields[name];
    if (!f) {
      f = document.createElement('input'); f.type = 'text'; f.spellcheck = false; f.autocomplete = 'off'; f.dataset.field = name;
      f.addEventListener('mousedown', () => { if (!S || !S.typing) post({ a: 'typing', on: true }); });
      f.addEventListener('keydown', e => keydown(e, f));
      f.addEventListener('input', () => { const d = dir(); if (d && d.input) { d.input(f.value, f, api); render(); } });
      fields[name] = f;
    }
    if (placeholder != null) f.placeholder = placeholder;
    return f;
  }
  function keydown(e, f) {
    const d = dir();
    if (d && d.keydown && d.keydown(e, f, api)) { e.preventDefault(); render(); return; }
    if (e.key === 'Enter' && !e.isComposing) {
      e.preventDefault();
      let text = f.value;
      if (d && d.send) { text = d.send(text, f, api); if (text == null) { render(); return; } }
      f.value = ''; post({ a: 'send', text });
    } else if (e.key === 'Escape') {
      e.preventDefault();
      if (d && d.escape && d.escape(api)) { render(); return; }
      f.blur(); post({ a: 'typing', on: false });
    }
  }
  const dir = () => window.NotchDirection;

  // WebKit draws no :hover while JoeyListens is in the background: .hover follows the pointer Swift reports.
  function hoverAt(x, y) {
    hot.forEach(e => e.classList.remove('hover')); hot = [];
    if (x < 0 || y < 0) return;
    let e = document.elementFromPoint(x, y);
    while (e && e !== document.body && e !== document.documentElement) { e.classList.add('hover'); hot.push(e); e = e.parentElement; }
  }

  function vars(s) {
    const r = document.documentElement.style;
    r.setProperty('--lift', s.lift + 'px'); r.setProperty('--band', s.band + 'px');
    r.setProperty('--gap', s.gap + 'px'); r.setProperty('--top', (s.lift + (s.hasNotch ? 0 : s.pillGap)) + 'px');
    r.setProperty('--maxw', s.maxW + 'px'); r.setProperty('--maxh', s.maxH + 'px');
    document.body.classList.toggle('reduce', !!s.reduce);
    document.body.classList.toggle('pill', !s.hasNotch);
    document.documentElement.dataset.text = s.textSize || 'a';   // the app's A / A+ / A++ (Settings) sizes the notch's words too
  }
  const IDLE = ['hidden', 'peek'];   // only the notch's own extras: an ask, its answer and a question for you always come up
  const hushed = s => !!s.fullScreen && IDLE.includes(s.mode) && !s.typing && !s.hover && !ui.dragging;
  const REST = '<div data-island data-rest="1"></div>';

  // Redraw in place: nodes that stay the same kind are kept and only their words and attributes change, so the bubble does not
  // flash (its pop plays only when it first appears) and blinks keep their beat. A step's words (data-step) start fresh, so their fade replays.
  const same = (a, b) => a.nodeType === b.nodeType && a.nodeName === b.nodeName && (a.nodeType !== 1 || a.getAttribute('data-step') === b.getAttribute('data-step'));
  function patch(old, want) {
    const kids = [...want.childNodes];
    kids.forEach((n, i) => {
      const o = old.childNodes[i];
      if (!o) { old.appendChild(n); return; }
      if (n.nodeType === 1 && n.dataset.slot && o === fields[n.dataset.slot]) return;   // the persistent field already sits in its slot
      if (!same(o, n) || (n.nodeType === 1 && n.dataset.slot)) { old.replaceChild(n, o); return; }
      if (o.nodeType !== 1) { if (o.nodeValue !== n.nodeValue) o.nodeValue = n.nodeValue; return; }
      for (const a of [...o.attributes]) if (!n.hasAttribute(a.name)) o.removeAttribute(a.name);
      for (const a of [...n.attributes]) if (o.getAttribute(a.name) !== a.value) o.setAttribute(a.name, a.value);
      patch(o, n);
    });
    while (old.childNodes.length > kids.length) old.removeChild(old.lastChild);
  }
  function morph(r, next) { const t = document.createElement('template'); t.innerHTML = next; patch(r, t.content); }

  // Draw, put the persistent fields in their slots, then measure and post the size (synchronously: a hidden window gets no frames).
  function render() {
    const d = dir(), r = root();
    if (!S || !d || !r) return;
    vars(S);
    const next = hushed(S) ? REST : d.render(S, api);
    if (next !== html) {
      // follows new words only if they scrolled down to the end themselves: an answer opens at its first line, as it is read aloud
      const keep = {}; r.querySelectorAll('.scroll[data-keep]').forEach(el => { keep[el.dataset.keep] = [el.scrollTop, el.scrollTop > 0 && el.scrollHeight - el.scrollTop - el.clientHeight < 4]; });
      html = next; morph(r, next);
      r.querySelectorAll('[data-slot]').forEach(slot => { const f = fields[slot.dataset.slot]; if (f) slot.replaceWith(f); });
      r.querySelectorAll('.scroll[data-keep]').forEach(el => {   // a scrolled answer keeps its place
        const k = keep[el.dataset.keep]; if (!k) return;
        el.scrollTop = k[1] ? el.scrollHeight : k[0];
      });
    }
    if (d.after) d.after(S, r, api);
    const focus = Object.values(fields).find(f => f.isConnected && f.dataset.focus === '1');
    if (S.typing && focus && document.activeElement !== focus) { focus.focus(); const n = focus.value.length; focus.setSelectionRange(n, n); }
    if (!S.typing && document.activeElement && document.activeElement.tagName === 'INPUT') document.activeElement.blur();
    hoverAt(px, py);
    measure();
  }
  function measure() {
    const d = dir(), r = root();
    if (!S || !d || !r) return;
    let m = d.measure ? d.measure(S, r, api) : null;
    if (!m) {
      const island = r.querySelector('[data-island]');
      if (!island || island.dataset.rest === '1') m = { w: S.rest, h: S.band, rest: true };
      else {
        const b = island.getBoundingClientRect();
        let w = Math.ceil(b.width); if (w % 2) { w += 1; island.style.width = w + 'px'; }   // even: Swift centres the black on the same pixel
        m = { w, h: Math.ceil(b.bottom - S.lift) };
      }
      m.paper = [...r.querySelectorAll('[data-paper]')].map(p => { const b = p.getBoundingClientRect(); return [Math.floor(b.left), Math.floor(b.top), Math.ceil(b.width) + 4, Math.ceil(b.height) + 4]; });
    }
    const size = { a: 'size', w: m.w, h: m.h, paper: m.paper || [], rest: !!m.rest };
    const key = JSON.stringify(size);
    if (key !== lastSize || S._push) { lastSize = key; post(size); }
    S._push = false;
  }

  // One handler for every [data-act]: the direction's markup says what a click does.
  document.addEventListener('click', e => {
    const el = e.target.closest('[data-act]');
    if (!el) return;
    if (el.tagName === 'INPUT') return;
    const quiet = e.target.closest('.answer, [data-noact]'); if (quiet && el.contains(quiet) && quiet !== el) return;   // reading or selecting words is not a click
    const act = el.dataset.act, d = dir();
    e.preventDefault(); e.stopPropagation();
    switch (act) {
      case 'press': post({ a: 'press', i: +el.dataset.i }); break;
      case 'open': post({ a: 'open', what: el.dataset.what, id: el.dataset.id || '' }); break;
      case 'copy': post({ a: 'copy', text: el.dataset.text != null ? el.dataset.text : (S ? S.detail : '') }); flash('copied'); break;
      case 'type': post({ a: 'typing', on: true }); break;
      case 'pref': post({ a: 'pref', k: el.dataset.k, v: el.dataset.v === 'true' ? true : el.dataset.v === 'false' ? false : el.dataset.v }); break;
      case 'click': case 'talk': case 'fold': case 'stop': case 'history': case 'seen': case 'move': case 'meetingAsk': case 'retryCancel': post({ a: act }); break;
      case 'showHow': post({ a: 'showHow', k: el.dataset.k }); break;
      case 'draw': post({ a: 'draw', d: el.dataset.d }); break;
      case 'pin': post({ a: 'pin', title: el.dataset.title || (S ? S.label : ''), text: el.dataset.text != null ? el.dataset.text : (S ? S.detail : '') }); break;
      default:
        if (act.startsWith('ui:') && d && d.act) { d.act(act.slice(3), el, api); render(); }
    }
  }, true);
  document.addEventListener('wheel', e => { const d = dir(); if (d && d.wheel && d.wheel(e, api)) { e.preventDefault(); render(); } }, { passive: false });
  document.addEventListener('keydown', e => {   // keys outside a field (the notch is key only while typing, so this is rare)
    if (e.target && e.target.tagName === 'INPUT') return;
    const d = dir(); if (d && d.keydown && d.keydown(e, null, api)) { e.preventDefault(); render(); }
  });
  document.addEventListener('mousedown', e => {
    const f = e.target.closest('[data-drag-path]'); post({ a: 'dragArm', path: f ? f.dataset.dragPath : '' });   // a Shelf file: Swift drags it out if the pointer moves
    if (!e.target.closest('input, [data-act], .answer, .scroll')) e.preventDefault();
  });   // no stray focus or text drag on the black

  let flashT = 0;
  function flash(kind) { ui.flash = kind; ui.flashAt = Date.now(); render(); clearTimeout(flashT); flashT = setTimeout(() => { ui.flash = ''; render(); }, 1600); }

  const api = { post, esc, field, ui, flash, render, get S() { return S; },
    // "3m", "1h 4m": how long ago or how long for, from Swift's seconds
    ago(t) { const s = Math.max(0, Math.round((S ? S.now : Date.now() / 1000) - t)); return s < 60 ? s + 's' : s < 3600 ? Math.floor(s / 60) + 'm' : Math.floor(s / 3600) + 'h ' + Math.floor(s % 3600 / 60) + 'm'; },
    clock(t) { const s = Math.max(0, Math.floor(Date.now() / 1000 - t)); const m = Math.floor(s / 60), h = Math.floor(m / 60); return (h ? h + ':' + String(m % 60).padStart(2, '0') : m) + ':' + String(s % 60).padStart(2, '0'); },
    live(a) { return ['running', 'needs-you', 'waiting-screen', 'queued'].includes(a.status); },
    lines(s) { return String(s || '').split('\n'); },
    // the answer's own words, escaped, with `code` kept as an inverted run (the only formatting the black can carry)
    rich(s) { return esc(s).replace(/`([^`\n]{1,200})`/g, '<span class="code">$1</span>').replace(/\*\*([^*\n]{1,200})\*\*/g, '$1'); },
    hushed() { return !!S && hushed(S); },
    hello(text) { if (!ui.helloSaid) { ui.helloSaid = true; post({ a: 'hello', text }); } },   // the first hello, said aloud once per launch
    // Where Joey looks: [x, y] from S.look (-1…1 across, 0…1 down), or straight ahead.
    look() { const l = S && S.look; return Array.isArray(l) && l.length === 2 ? l : [0, .35]; },
    // The permissions the notch can see, as rows: {k, name, ok}. Swift reads them every second, so a row ticks itself.
    perms() { const p = (S && S.perms) || {}; return [['mic', 'Microphone'], ['speech', 'Speech'], ['ax', 'Accessibility'], ['screen', 'Screen Recording']].map(([k, name]) => ({ k, name, ok: p[k] === true })); },
    measureText(text, font) { pen = pen || document.createElement('canvas').getContext('2d'); pen.font = font || '20px VT323'; return pen.measureText(text).width; },
  };
  let pen = null;

  window.notch = {
    state(s) { S = s; S._push = true; ui.now = s.now; render(); },
    pointer(x, y) { px = x; py = y; hoverAt(x, y); const d = dir(); if (d && d.pointer && d.pointer(x, y, api)) render(); },
    history(list) { const d = dir(); if (d && d.history) { d.history(list, api); render(); } },
    files(list) { const d = dir(); if (d && d.files) { d.files(list, api); render(); } },
    dragging(on) { ui.dragging = !!on; render(); },
    key(name) { const d = dir(); if (d && d.key) { d.key(name, api); render(); } },
    flash,
    // The mic's loudness (0…1), many times a second: the meter's bars read it from CSS, so nothing redraws. Silence for a moment
    // hands the bars back to their idle beat.
    level(v) {
      v = Math.max(0, Math.min(1, +v || 0)); lv.unshift(v); lv.length = 6;
      const r = document.documentElement; lv.forEach((x, i) => r.style.setProperty('--l' + i, Math.round(2 + (x || 0) * 11) + 'px'));
      r.classList.add('lvl'); clearTimeout(lvT); lvT = setTimeout(() => r.classList.remove('lvl'), 600);
    },
  };
  const lv = []; let lvT = 0;
  setInterval(() => { const d = dir(); if (S && d && d.tick && d.tick(S, api)) render(); }, 1000);
  const ready = () => post({ a: 'ready' });
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { ready(); if (S) render(); }); else ready();
})();
