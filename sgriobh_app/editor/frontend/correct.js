/* Correct mode: the writer fixes each highlight or marks it "not wrong". */
const Correct = (() => {
  let A = null;
  let text = '';
  let hl = []; // from Python, sorted by start
  let resp = {}; // id -> {response, edit_start, edit_end, replacement, absorbed_by}
  let textEl, listEl, ringFg, ringTxt, submitBtn, msgEl;
  let editing = null; // {id, s, e}
  let mounted = false;
  let submitted = false;

  const tagOf = (id) => (A.tags || []).find((t) => t.id === id) || { label: '?', colour: '#888' };
  const done = (h) => !!resp[h.id];

  function sentenceBounds(s, e) {
    let a = s;
    while (a > 0 && !/[.?!\n]/.test(text[a - 1])) a--;
    while (a < s && /\s/.test(text[a])) a++;
    let b = e;
    while (b < text.length && !/[.?!\n]/.test(text[b])) b++;
    while (b < text.length && /[.?!”"]/.test(text[b])) b++;
    return [a, b];
  }

  function edits() {
    return hl.map((h) => resp[h.id]).filter((r) => r && r.response === 'fixed' && r.edit_start != null);
  }

  function emit(kind) {
    const items = hl.map((h) => ({ id: h.id, ...(resp[h.id] || { response: null }) }));
    SG.send({ kind, items });
  }

  function render() {
    // Text: edited ranges show the replacement; open highlights are marked.
    const eds = edits().map((r) => ({ s: r.edit_start, e: r.edit_end, rep: r.replacement }));
    const marks = hl.filter((h) => !eds.some((x) => h.start < x.e && x.s < h.end));
    const pieces = [
      ...eds.map((x) => ({ s: x.s, e: x.e, html: `<span class="fixed">${SG.esc(x.rep)}</span>` })),
      ...marks.map((h) => {
        const n = hl.indexOf(h) + 1;
        const t = tagOf(h.tag_id);
        const r = resp[h.id];
        const cls = r ? 'hl ok' : 'hl';
        const style = r ? '' : `background:${t.colour}33;border-bottom:3px solid ${t.colour}`;
        return { s: h.start, e: h.end, html: `<mark class="${cls}" style="${style}">${SG.esc(text.slice(h.start, h.end))}<sup>${n}</sup></mark>` };
      }),
    ].sort((a, b) => a.s - b.s);
    let html = '';
    let i = 0;
    for (const p of pieces) { html += SG.esc(text.slice(i, p.s)) + p.html; i = p.e; }
    textEl.innerHTML = html + SG.esc(text.slice(i));

    listEl.innerHTML = '';
    hl.forEach((h, k) => {
      const t = tagOf(h.tag_id);
      const r = resp[h.id];
      const li = SG.el('li', { class: r ? 'done' : '' },
        SG.el('div', { class: 'row' },
          SG.el('span', { class: 'num' }, r ? '✓' : k + 1),
          SG.el('span', { class: 'tagchip', style: `background:${t.colour}` }, t.label),
          SG.el('span', { class: 'quote' }, '“' + h.quote + '”')),
        A.fix_box_on && h.suggestion ? SG.el('div', { class: 'sugg-note' }, 'Moladh: ', h.suggestion) : null);
      if (editing && editing.id === h.id) li.append(editor(h));
      else if (!submitted) {
        li.append(SG.el('div', { class: 'acts' },
          r
            ? SG.el('button', { class: 'plain', onclick: () => undo(h) }, r.absorbed_by ? 'Air a cheartachadh le seantans' : 'Atharraich')
            : [SG.el('button', { class: 'yellow', onclick: () => startEdit(h) }, 'Ceartaich'),
               SG.el('button', { class: 'plain', onclick: () => { resp[h.id] = { response: 'not_wrong' }; emit('responses'); render(); } }, 'Chan eil e ceàrr')]));
      }
      listEl.append(li);
    });

    const n = hl.filter(done).length;
    const C = 2 * Math.PI * 20;
    ringFg.setAttribute('stroke-dasharray', `${hl.length ? (C * n) / hl.length : C} ${C}`);
    ringTxt.textContent = `${n} de ${hl.length} deiseil`;
    submitBtn.disabled = submitted || n < hl.length;
  }

  function editor(h) {
    const inp = SG.el('textarea', { class: 'fixin', spellcheck: 'false', autocorrect: 'off', autocapitalize: 'off', autocomplete: 'off', rows: 2 });
    inp.value = text.slice(editing.s, editing.e);
    inp.addEventListener('paste', (e) => { e.preventDefault(); Watch.add('paste_blocked', Date.now(), null, { kind: 'paste' }); });
    setTimeout(() => { inp.focus(); inp.select(); }, 0);
    const wide = editing.s !== h.start || editing.e !== h.end;
    return SG.el('div', { class: 'editbox' },
      inp,
      SG.el('div', { class: 'acts' },
        SG.el('button', { class: 'yellow', onclick: () => saveEdit(h, inp.value) }, 'Sàbhail'),
        wide ? null : SG.el('button', { class: 'plain', onclick: () => { const [s, e] = sentenceBounds(h.start, h.end); editing = { id: h.id, s, e }; render(); } }, 'Seantans slàn'),
        SG.el('button', { class: 'plain', onclick: () => { editing = null; render(); } }, 'Sguir dheth')));
  }

  function startEdit(h) {
    editing = { id: h.id, s: h.start, e: h.end };
    render();
  }

  function saveEdit(h, value) {
    const { s, e } = editing;
    // An edit may not cut into another edit.
    const clash = edits().some((x) => x.edit_start < e && s < x.edit_end);
    if (clash) { msgEl.textContent = 'Tha pàirt dhen seantans seo air a cheartachadh mu thràth. Atharraich am fear sin an toiseach.'; return; }
    msgEl.textContent = '';
    resp[h.id] = { response: 'fixed', edit_start: s, edit_end: e, replacement: value };
    // Other highlights inside a widened (sentence) edit are fixed with it.
    hl.forEach((o) => { if (o.id !== h.id && !resp[o.id] && o.start >= s && o.end <= e) resp[o.id] = { response: 'fixed', absorbed_by: h.id }; });
    editing = null;
    emit('responses');
    render();
  }

  function undo(h) {
    const r = resp[h.id];
    const owner = r.absorbed_by || h.id;
    for (const o of hl) if (o.id === owner || (resp[o.id] && resp[o.id].absorbed_by === owner)) delete resp[o.id];
    emit('responses');
    render();
  }

  return {
    render(root, args) {
      A = args;
      Watch.ack(args.ack_event);
      if (mounted) return;
      mounted = true;
      text = args.text || '';
      hl = [...(args.highlights || [])].sort((a, b) => a.start - b.start);
      for (const h of hl) {
        if (h.writer_response === 'not_wrong') resp[h.id] = { response: 'not_wrong' };
        else if (h.writer_response === 'fixed') resp[h.id] = { response: 'fixed', edit_start: h.edit_start, edit_end: h.edit_end, replacement: h.replacement, absorbed_by: h.absorbed_by || null };
      }
      Watch.init(args.piece_id);
      Watch.active = true;
      Watch.changed = () => emit('responses');

      const svgNS = 'http://www.w3.org/2000/svg';
      const svg = document.createElementNS(svgNS, 'svg');
      svg.setAttribute('viewBox', '0 0 50 50');
      svg.setAttribute('class', 'ring small');
      const bg = document.createElementNS(svgNS, 'circle');
      ringFg = document.createElementNS(svgNS, 'circle');
      for (const c of [bg, ringFg]) { c.setAttribute('cx', 25); c.setAttribute('cy', 25); c.setAttribute('r', 20); c.setAttribute('fill', 'none'); c.setAttribute('stroke-width', 6); }
      bg.setAttribute('stroke', '#d9e9e7');
      ringFg.setAttribute('stroke', '#2E9E5B');
      ringFg.setAttribute('transform', 'rotate(-90 25 25)');
      svg.append(bg, ringFg);
      ringTxt = SG.el('span', { class: 'ringtxt' });

      textEl = SG.el('div', { class: 'ptext' });
      listEl = SG.el('ol', { class: 'fixlist' });
      msgEl = SG.el('div', { class: 'msg' });
      submitBtn = SG.el('button', { class: 'yellow big', onclick: () => {
        submitted = true;
        emit('submit');
        Watch.exitFs(); // the final submit releases fullscreen
        render();
      } }, 'Cuir a-steach');

      root.append(SG.el('div', { class: 'proof' },
        SG.el('div', { class: 'main' },
          SG.el('div', { class: 'who' }, 'Chaidh do sgrìobhadh a sgrùdadh le ', SG.el('b', {}, args.reviewer_anon || '…')),
          SG.el('div', { class: 'page pwrap' }, args.title ? SG.el('h3', {}, args.title) : null, textEl)),
        SG.el('aside', { class: 'side' },
          SG.el('div', { class: 'progress' }, svg, ringTxt),
          SG.el('div', { class: 'card' }, SG.el('h4', {}, 'Ceartaich gach fear'), listEl),
          msgEl, submitBtn)));
      Watch.mount(root);
      render();
      SG.autoHeight();
    },
  };
})();
