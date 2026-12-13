/* Proofread mode: drag (or tap) over suspected mistakes and tag the rule. */
const Proofread = (() => {
  let A = null;
  let text = '';
  let hl = []; // {start, end, quote, tag_id, suggestion}
  let tokens = []; // {s, e, word}
  let textEl, listEl, pop, sendBtn, noneBtn, msgEl, countEl;
  let mounted = false;
  let submitted = false;

  const WORD_RE = /[\p{L}\p{M}\p{N}'’-]+/gu;
  const tagOf = (id) => (A.tags || []).find((t) => t.id === id);

  function tokenize() {
    tokens = [];
    for (const m of text.matchAll(WORD_RE)) tokens.push({ s: m.index, e: m.index + m[0].length });
  }

  // Map a DOM point in the text to a character offset.
  function offsetOf(node, off) {
    const r = document.createRange();
    r.setStart(textEl, 0);
    r.setEnd(node, off);
    return r.toString().length;
  }

  // Snap a raw [a, b) range to whole words (punctuation next to a word comes with it).
  function snap(a, b) {
    const hit = tokens.filter((t) => t.e > a && t.s < Math.max(b, a + 1));
    if (!hit.length) {
      // Clicked on punctuation or space: take the nearest word to the left.
      const left = tokens.filter((t) => t.e <= a).pop() || tokens.find((t) => t.s >= a);
      if (!left) return null;
      return extendPunct(left.s, left.e);
    }
    return extendPunct(hit[0].s, hit[hit.length - 1].e);
  }
  function extendPunct(s, e) {
    while (e < text.length && /[.,!?;:“”"»)]/.test(text[e])) e++;
    return [s, e];
  }

  function render() {
    // Text with highlight spans.
    const sorted = [...hl].sort((a, b) => a.start - b.start);
    let html = '';
    let i = 0;
    sorted.forEach((h) => {
      const n = hl.indexOf(h) + 1;
      const t = tagOf(h.tag_id);
      html += SG.esc(text.slice(i, h.start));
      html += `<mark class="hl ${t ? '' : 'untagged'}" data-n="${n - 1}" style="${t ? `background:${t.colour}2e;border-bottom:3px solid ${t.colour}` : ''}">${SG.esc(text.slice(h.start, h.end))}</mark>`;
      i = h.end;
    });
    html += SG.esc(text.slice(i));
    textEl.innerHTML = html;
    textEl.querySelectorAll('mark').forEach((m) => m.addEventListener('mouseup', (e) => { e.stopPropagation(); openPop(+m.dataset.n, m); }));

    listEl.innerHTML = '';
    hl.forEach((h, k) => {
      const t = tagOf(h.tag_id);
      const short = h.quote.length > 28 ? '…' + h.quote.slice(-26) : h.quote;
      const open = () => openPop(k, textEl.querySelector(`mark[data-n="${k}"]`));
      listEl.append(t
        ? SG.el('li', { onclick: open }, SG.el('div', { class: 'ft' }, SG.el('i', { style: `background:${t.colour}` }), t.label),
            SG.el('div', { class: 'fq' }, '“' + h.quote + '”'))
        : SG.el('li', { class: 'pending', onclick: open }, '“' + short + '”: tagh riaghailt'));
    });
    countEl.textContent = `${hl.length} air an lorg`;
    noneBtn.style.display = hl.length || submitted ? 'none' : '';
    sendBtn.disabled = !hl.length || submitted;
  }

  function changed() {
    render();
    SG.send({ kind: 'highlights', highlights: hl.filter((h) => h.tag_id) });
  }

  function onMouseUp() {
    if (submitted) return;
    const sel = window.getSelection();
    if (!sel.rangeCount) return;
    const r = sel.getRangeAt(0);
    if (!textEl.contains(r.startContainer)) return;
    const a = offsetOf(r.startContainer, r.startOffset);
    const b = offsetOf(r.endContainer, r.endOffset);
    const sn = snap(Math.min(a, b), Math.max(a, b));
    sel.removeAllRanges();
    if (!sn) return;
    const [s, e] = sn;
    // Overlapping an existing highlight edits that one instead.
    const k = hl.findIndex((h) => h.start < e && s < h.end);
    if (k >= 0) return openPop(k, textEl.querySelector(`mark[data-n="${k}"]`));
    hl.push({ start: s, end: e, quote: text.slice(s, e), tag_id: null, suggestion: null });
    render();
    openPop(hl.length - 1, textEl.querySelector(`mark[data-n="${hl.length - 1}"]`));
  }

  function closePop() {
    if (pop) { pop.remove(); pop = null; }
  }

  function openPop(k, anchor) {
    closePop();
    if (submitted || !anchor) return;
    const h = hl[k];
    const host = textEl.parentElement.getBoundingClientRect();
    const rect = anchor.getBoundingClientRect();
    const fix = A.fix_box_on
      ? SG.el('input', { class: 'fix', placeholder: 'Ceartachadh (ma thogras tu)', value: h.suggestion || '', spellcheck: 'false', autocomplete: 'off',
          oninput: (e) => { h.suggestion = e.target.value || null; } })
      : null;
    pop = SG.el('div', { class: 'pop tagpop', style: `left:${Math.max(0, rect.left - host.left)}px;top:${rect.bottom - host.top + 8}px` },
      SG.el('div', { class: 'pop-q' }, 'Dè an riaghailt a tha seo a’ briseadh?'),
      SG.el('div', { class: 'tagrow' },
        ...(A.tags || []).map((t) => SG.el('button', {
          class: 'tagbtn' + (h.tag_id === t.id ? ' on' : ''),
          style: `--c:${t.colour};background:${h.tag_id === t.id ? t.colour : t.colour + '26'}`,
          onclick: () => { h.tag_id = t.id; closePop(); changed(); },
        }, t.label))),
      fix,
      SG.el('div', { class: 'pop-actions' },
        SG.el('button', { class: 'del', onclick: () => { hl.splice(k, 1); closePop(); changed(); } }, 'Sguab às'),
        SG.el('button', { class: 'close', onclick: () => { closePop(); if (fix) changed(); else render(); } }, 'Dùin')));
    textEl.parentElement.append(pop);
  }

  function submit(none) {
    if (hl.some((h) => !h.tag_id)) {
      msgEl.textContent = 'Tagh riaghailt airson gach comharra (no sguab às e).';
      return;
    }
    submitted = true;
    closePop();
    SG.send({ kind: 'submit', no_mistakes: !!none, highlights: hl });
    render();
  }

  return {
    render(root, args) {
      A = args;
      Watch.ack(args.ack_event);
      if (mounted) return;
      mounted = true;
      text = args.text || '';
      hl = (args.highlights || []).map((h) => ({ ...h }));
      tokenize();
      Watch.init(args.piece_id);
      Watch.active = true;
      Watch.changed = () => SG.send({ kind: 'events', events: Watch.events });
      textEl = SG.el('div', { class: 'ptext' });
      listEl = SG.el('ol', { class: 'found' });
      msgEl = SG.el('div', { class: 'msg' });
      sendBtn = SG.el('button', { class: 'sg-btn y wide', onclick: () => submit(false) }, 'Deiseil! Cuir air ais e');
      noneBtn = SG.el('button', { class: 'sg-btn o wide', onclick: () => submit(true) }, 'Cha do lorg mi mearachd');
      countEl = SG.el('span', {}, '0 air an lorg');
      root.append(
        SG.top(args.hdr, SG.el('span', { class: 'sg-pill' }, SG.el('span', { class: 'mag' }, '⌕'), countEl)),
        SG.el('div', { class: 'proof' },
          SG.el('div', { class: 'page pwrap' },
            SG.el('div', { class: 'phead' }, SG.avatar(args.writer_avatar, 40),
              SG.el('div', {}, SG.el('b', {}, 'Sgrìobhadh ' + (args.writer_anon || '…')),
                SG.el('small', {}, 'Slaod thairis air mearachd, an uair sin tagh an riaghailt.'))),
            args.title ? SG.el('h3', { class: 'ptitle' }, args.title) : null,
            textEl),
          SG.el('aside', { class: 'pside' },
            SG.el('h3', { class: 'sg-h side-h' }, 'Na lorg thu'),
            listEl,
            SG.el('div', { class: 'grow' }),
            msgEl, noneBtn, sendBtn)));
      Watch.mount(root);
      textEl.addEventListener('mouseup', onMouseUp);
      document.addEventListener('mousedown', (e) => { if (pop && !pop.contains(e.target)) closePop(); });
      render();
      SG.autoHeight();
      if (Watch.events.length) Watch.changed();
    },
  };
})();
