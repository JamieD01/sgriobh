/* Write mode: the 15-minute timed write. */
const Write = (() => {
  let A = null; // latest args
  let ta, mirror, titleIn, countEl, savedEl, ringFg, ringLabel, ringTime, pauseOv, lockMsg, pop, shiftBtn;
  let lastText = '';
  let deltas = [];
  let nextDelta = 1;
  let dirty = false;
  let bad = new Set();
  let ignored = new Set();
  let worker = null;
  let workerReady = false;
  let reqId = 0;
  const waiting = {};
  let offset = 0;
  let locked = false;
  let shift = false;
  let burst = []; // [t, n]
  let mounted = false;
  let finalSent = false;

  const WORD_RE = /[\p{L}\p{M}'’-]+/gu;
  const key = () => 'sg_draft_' + A.piece_id;

  function ask(msg) {
    return new Promise((res) => {
      const id = ++reqId;
      waiting[id] = res;
      worker.postMessage({ ...msg, id });
    });
  }

  function startSpell() {
    if (!A.spellcheck || worker) return;
    worker = new Worker('spell-worker.js?v=' + Math.floor(Date.now() / 3600000));
    worker.onmessage = (e) => {
      if (e.data.ready) {
        workerReady = true;
        if (A.custom_words && A.custom_words.length) ask({ type: 'add', words: A.custom_words });
        checkAll();
        return;
      }
      const f = waiting[e.data.id];
      if (f) { delete waiting[e.data.id]; f(e.data); }
    };
  }

  // Check finished words only: the word under the caret is skipped while typing.
  async function checkAll() {
    if (!workerReady) return;
    const text = ta.value;
    const caret = ta.selectionStart;
    const words = new Set();
    for (const m of text.matchAll(WORD_RE)) {
      const w = m[0].replace(/^['’-]+|['’-]+$/g, '');
      const end = m.index + m[0].length;
      if (!w || (caret >= m.index && caret <= end && document.activeElement === ta)) continue;
      words.add(w);
    }
    const r = await ask({ type: 'check', words: [...words] });
    bad = new Set(r.bad);
    paint();
  }

  function paint() {
    const text = ta.value;
    let html = '';
    let i = 0;
    let n = 0;
    for (const m of text.matchAll(WORD_RE)) {
      const w = m[0].replace(/^['’-]+|['’-]+$/g, '');
      html += SG.esc(text.slice(i, m.index));
      if (bad.has(w) && !ignored.has(w)) html += `<span class="bad" data-w="${SG.esc(w)}" data-i="${m.index}" id="w${n++}">${SG.esc(m[0])}</span>`;
      else html += SG.esc(m[0]);
      i = m.index + m[0].length;
    }
    html += SG.esc(text.slice(i)) + '\n';
    mirror.innerHTML = html;
    mirror.scrollTop = ta.scrollTop;
  }

  function wordAt(pos) {
    for (const m of ta.value.matchAll(WORD_RE)) {
      if (pos >= m.index && pos <= m.index + m[0].length) return m;
    }
    return null;
  }

  async function showSuggest() {
    hidePop();
    if (!workerReady || locked) return;
    const m = wordAt(ta.selectionStart);
    if (!m) return;
    const w = m[0].replace(/^['’-]+|['’-]+$/g, '');
    if (!bad.has(w) || ignored.has(w)) return;
    const span = [...mirror.querySelectorAll('.bad')].find((s) => +s.dataset.i === m.index);
    if (!span) return;
    const r = await ask({ type: 'suggest', word: w });
    const rect = span.getBoundingClientRect();
    const host = ta.parentElement.getBoundingClientRect();
    pop = SG.el('div', { class: 'pop spop', style: `left:${Math.max(0, rect.left - host.left - 20)}px;top:${rect.bottom - host.top + 10}px` },
      SG.el('div', { class: 'pop-q' }, r.suggestions.length ? 'An e seo a bha thu a’ ciallachadh?' : 'Chan eil moladh agam.'),
      ...(r.suggestions.length ? r.suggestions.slice(0, 4) : []).map((s) =>
        SG.el('button', { class: 'sugg', onmousedown: (e) => { e.preventDefault(); replaceWord(m, s); } }, s)),
      SG.el('button', { class: 'ignore', onmousedown: (e) => { e.preventDefault(); ignored.add(w); hidePop(); paint(); } }, 'Tha e ceart mar-thà')
    );
    ta.parentElement.append(pop);
  }
  function hidePop() { if (pop) { pop.remove(); pop = null; } }

  function replaceWord(m, s) {
    const start = m.index + (m[0].length - m[0].replace(/^['’-]+/, '').length);
    const w = m[0].replace(/^['’-]+|['’-]+$/g, '');
    ta.setRangeText(s, start, start + w.length, 'end');
    hidePop();
    onInput({ inputType: 'spell' });
    ta.focus();
  }

  function insertAtCaret(ch) {
    if (locked) return;
    ta.setRangeText(shift ? ch.toUpperCase() : ch, ta.selectionStart, ta.selectionEnd, 'end');
    if (shift) toggleShift();
    onInput({ inputType: 'accent' });
    ta.focus();
  }
  function toggleShift() {
    shift = !shift;
    shiftBtn.classList.toggle('on', shift);
    document.querySelectorAll('.acc').forEach((b) => (b.textContent = shift ? b.dataset.c.toUpperCase() : b.dataset.c));
  }

  function onInput(e) {
    const now = ta.value;
    if (now === lastText) return;
    let p = 0;
    while (p < now.length && p < lastText.length && now[p] === lastText[p]) p++;
    let s = 0;
    while (s < now.length - p && s < lastText.length - p && now[now.length - 1 - s] === lastText[lastText.length - 1 - s]) s++;
    const ins = now.slice(p, now.length - s);
    const del = lastText.length - p - s;
    const t = Date.now();
    deltas.push({ id: nextDelta++, t, pos: p, ins, del });
    // Burst flag: more than ~25 characters inserted within 2 seconds.
    if (e && e.inputType !== 'spell') {
      burst.push([t, ins.length]);
      burst = burst.filter((b) => t - b[0] <= 2000);
      const total = burst.reduce((a, b) => a + b[1], 0);
      if (total > 25) {
        Watch.add('burst', burst[0][0], (t - burst[0][0]) / 1000, { chars: total });
        burst = [];
      }
    }
    lastText = now;
    dirty = true;
    savedEl.textContent = 'A’ sàbhaladh…';
    savedEl.classList.remove('ok');
    countEl.textContent = wordCount(now) + ' faclan';
    backup();
    paint();
    clearTimeout(Write._ct);
    Write._ct = setTimeout(checkAll, 600);
  }

  function wordCount(t) { return (t.match(WORD_RE) || []).length; }

  function backup() {
    try { localStorage.setItem(key(), JSON.stringify({ text: ta.value, title: titleIn.value, t: Date.now(), deltas, nextDelta })); } catch (e) {}
  }

  function flush(force) {
    if (!dirty && !force && !Watch.events.length) return;
    SG.send({ kind: 'save', piece_id: A.piece_id, text: ta.value, title: titleIn.value, deltas, events: Watch.events });
    dirty = false;
  }

  function block(e) {
    e.preventDefault();
    Watch.add('paste_blocked', Date.now(), null, { kind: e.type });
    flush(true);
  }

  function tick() {
    if (!A) return;
    const total = A.duration_ms || 900000;
    const left = Math.max(0, A.end_ms - (Date.now() + offset));
    const frac = left / total;
    const C = 2 * Math.PI * 44;
    ringFg.setAttribute('stroke-dasharray', `${C * frac} ${C}`);
    const secs = Math.ceil(left / 1000);
    ringTime.textContent = `${Math.floor(secs / 60)}:${String(secs % 60).padStart(2, '0')}`;
    ringLabel.textContent = locked ? 'ùine seachad' : left > 300000 ? 'ùine gu leòr' : left > 60000 ? 'beagan ùine air fhàgail' : 'crìochnaich an seantans';
    if (left <= 0 && !A.paused && !locked) lock(true);
  }

  function lock(byTimer) {
    locked = true;
    ta.readOnly = true;
    titleIn.readOnly = true;
    hidePop();
    lockMsg.style.display = 'block';
    if (!finalSent) { finalSent = true; flush(true); }
  }

  function build(root) {
    const accents = ['à', 'è', 'ì', 'ò', 'ù'];
    titleIn = SG.el('input', { class: 'title', placeholder: 'Tiotal (ma thogras tu)', maxlength: 120, spellcheck: 'false', autocomplete: 'off' });
    ta = SG.el('textarea', { class: 'ed', spellcheck: 'false', autocorrect: 'off', autocapitalize: 'off', autocomplete: 'off', 'aria-label': 'Sgrìobh an seo' });
    mirror = SG.el('div', { class: 'mirror', 'aria-hidden': 'true' });
    shiftBtn = SG.el('button', { class: 'shift', title: 'Litir mhòr', onmousedown: (e) => { e.preventDefault(); toggleShift(); } }, '⇧ À È');
    countEl = SG.el('span', { class: 'count' }, '0 faclan');
    savedEl = SG.el('span', { class: 'saved ok' }, '✓ Air a shàbhaladh');
    lockMsg = SG.el('div', { class: 'lockmsg' }, 'Ùine seachad. Tha do sgrìobhadh glaiste agus air a shàbhaladh.');

    const C = 2 * Math.PI * 44;
    const svgNS = 'http://www.w3.org/2000/svg';
    const svg = document.createElementNS(svgNS, 'svg');
    svg.setAttribute('viewBox', '0 0 100 100');
    svg.setAttribute('class', 'ring');
    const bg = document.createElementNS(svgNS, 'circle');
    ringFg = document.createElementNS(svgNS, 'circle');
    for (const c of [bg, ringFg]) { c.setAttribute('cx', 50); c.setAttribute('cy', 50); c.setAttribute('r', 44); c.setAttribute('fill', 'none'); c.setAttribute('stroke-width', 11); }
    bg.setAttribute('stroke', '#3a4a53');
    ringFg.setAttribute('stroke', '#83dbc7');
    ringFg.setAttribute('stroke-linecap', 'round');
    ringFg.setAttribute('transform', 'rotate(-90 50 50)');
    ringFg.setAttribute('stroke-dasharray', `${C} ${C}`);
    svg.append(bg, ringFg);
    ringTime = SG.el('b', { class: 'ring-time' });
    ringLabel = SG.el('small', { class: 'ring-label' });

    const musts = A.musthaves || [];
    const countMusts = SG.el('span', {}, `0 de ${musts.length}`);
    const checks = SG.el('div', { class: 'checks' },
      ...musts.map((m, i) => {
        const box = SG.el('input', { type: 'checkbox', 'data-i': i });
        const lab = SG.el('label', {}, box, SG.el('i'), SG.el('span', {}, m));
        box.addEventListener('change', () => {
          lab.classList.toggle('on', box.checked);
          countMusts.textContent = `${checks.querySelectorAll('input:checked').length} de ${musts.length}`;
        });
        return lab;
      }));
    const chips = SG.el('div', { class: 'chips' }, ...(A.chips || []).map((c) => SG.el('span', { class: 'sg-chip' }, c)));

    const earlier = A.earlier
      ? SG.el('details', { class: 'earlier' },
          SG.el('summary', {}, 'An sgeulachd agad gu ruige seo: ', A.earlier.title || ''),
          SG.el('div', { class: 'earlier-text' }, A.earlier.text))
      : null;

    pauseOv = SG.el('div', { class: 'pause' }, SG.el('div', { class: 'ov-card' }, 'Stad an tidsear a h-uile duine. Fuirich mionaid.'));

    root.append(
      SG.top(A.hdr, SG.el('div', { class: 'timer' }, svg, SG.el('div', {}, ringTime, ringLabel))),
      SG.el('div', { class: 'write' },
        SG.el('aside', { class: 'wside' },
          A.prompt ? SG.el('div', {}, SG.el('div', { class: 'wlab' }, 'An obair an-diugh'), SG.el('div', { class: 'wtask' }, A.prompt)) : null,
          musts.length ? SG.el('div', {}, SG.el('div', { class: 'wlab' }, 'Na feumaidh tu · ', countMusts), checks) : null,
          (A.chips || []).length ? SG.el('div', {}, SG.el('div', { class: 'wlab' }, 'Faclan-sreatha'), chips) : null,
          SG.el('div', { class: 'fsnote' }, SG.el('span', { class: 'fsic' }, '⛶'),
            SG.el('span', {}, 'Sgrìn shlàn. Chan obraich lethbhreac is pasgadh. Chì an tidsear ma dh’fhàgas tu an duilleag.'))),
        SG.el('div', { class: 'main' },
          earlier,
          SG.el('div', { class: 'page' },
            SG.el('div', { class: 'tlab' }, 'Tiotal (ma thogras tu)'),
            titleIn,
            SG.el('div', { class: 'edwrap' }, mirror, ta),
            lockMsg,
            SG.el('div', { class: 'bar' },
              SG.el('div', { class: 'accents' },
                ...accents.map((c) => SG.el('button', { class: 'acc', 'data-c': c, onmousedown: (e) => { e.preventDefault(); insertAtCaret(c); } }, c)),
                shiftBtn),
              SG.el('div', { class: 'status' }, savedEl, countEl))))),
      pauseOv
    );

    ta.addEventListener('input', onInput);
    ta.addEventListener('paste', block);
    ta.addEventListener('drop', block);
    ta.addEventListener('dragover', (e) => e.preventDefault());
    titleIn.addEventListener('paste', block);
    titleIn.addEventListener('drop', block);
    titleIn.addEventListener('input', () => { dirty = true; backup(); });
    ta.addEventListener('scroll', () => (mirror.scrollTop = ta.scrollTop));
    ta.addEventListener('click', showSuggest);
    ta.addEventListener('keyup', (e) => { if (e.key.startsWith('Arrow')) showSuggest(); });
    ta.addEventListener('keydown', hidePop);
    ta.addEventListener('blur', () => { setTimeout(hidePop, 150); flush(); checkAll(); });

    // Restore: server text, unless this device holds a newer local backup.
    let text = A.text || '';
    let title = A.title || '';
    try {
      const b = JSON.parse(localStorage.getItem(key()) || 'null');
      if (b && b.t > (A.saved_at_ms || 0) && b.text.length >= text.length && !A.locked) {
        text = b.text; title = b.title || title;
        deltas = b.deltas || []; nextDelta = b.nextDelta || 1;
        dirty = true;
      }
    } catch (e) {}
    ta.value = text;
    titleIn.value = title;
    lastText = text;
    countEl.textContent = wordCount(text) + ' faclan';
    paint();
    startSpell();
    setInterval(flush, 2000);
    setInterval(tick, 1000);
    Watch.changed = () => flush(true);
  }

  return {
    render(root, args) {
      const first = !mounted;
      A = args;
      offset = args.now_ms - Date.now();
      // Python acknowledges what it stored; drop those from the outbox.
      if (args.ack_delta) deltas = deltas.filter((d) => d.id > args.ack_delta);
      Watch.ack(args.ack_event);
      if (first) {
        mounted = true;
        Watch.init(args.piece_id);
        Watch.active = true;
        build(root);
        Watch.mount(root);
        SG.autoHeight();
        if (deltas.length || Watch.events.length) flush(true);
      }
      if (savedEl && !dirty) { savedEl.textContent = '✓ Air a shàbhaladh'; savedEl.classList.add('ok'); }
      pauseOv.style.display = args.paused ? 'flex' : 'none';
      ta.disabled = !!args.paused;
      if (args.locked && !locked) lock(false);
      tick();
    },
  };
})();
