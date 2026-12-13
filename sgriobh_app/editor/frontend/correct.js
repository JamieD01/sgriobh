/* Correct mode: the writer fixes each highlight or marks it "not wrong". */
const Correct = (() => {
  let A = null;
  let text = '';
  let hl = []; // from Python, sorted by start
  let resp = {}; // id -> {response, edit_start, edit_end, replacement, absorbed_by}
  let textEl, listEl, ringFg, ringTxt, submitBtn, msgEl;
  let current = null; // id of the open item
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
        const cls = (r ? 'hl ok' : 'hl') + (h.id === current ? ' cur' : '');
        const style = r ? '' : `background:${t.colour}2e;border-bottom:3px solid ${t.colour}`;
        return { s: h.start, e: h.end, html: `<mark class="${cls}" style="${style}">${SG.esc(text.slice(h.start, h.end))}</mark>` };
      }),
    ].sort((a, b) => a.s - b.s);
    let html = '';
    let i = 0;
    for (const p of pieces) { html += SG.esc(text.slice(i, p.s)) + p.html; i = p.e; }
    textEl.innerHTML = html + SG.esc(text.slice(i));

    listEl.innerHTML = '';
    if (!current || resp[current]) { const nx = hl.find((h) => !resp[h.id]); current = nx ? nx.id : null; }
    if (editing) current = editing.id;
    hl.forEach((h, k) => {
      const t = tagOf(h.tag_id);
      const r = resp[h.id];
      const short = h.quote.length > 22 ? '…' + h.quote.slice(-20) : h.quote;
      if (h.id === current && !submitted) {
        const li = SG.el('li', { class: 'cur' },
          SG.el('div', { class: 'row' }, SG.el('b', {}, k + 1), SG.el('span', { class: 'tagchip', style: `--c:${t.colour}` }, t.label)),
          SG.el('div', { class: 'cq' }, '“' + h.quote + '”'),
          A.fix_box_on && h.suggestion ? SG.el('div', { class: 'sugg-note' }, 'Moladh: ', h.suggestion) : null);
        if (editing && editing.id === h.id) li.append(editor(h));
        else li.append(SG.el('div', { class: 'acts' },
          SG.el('button', { class: 'sg-btn y', onclick: () => startEdit(h) }, 'Ceartaich'),
          SG.el('button', { class: 'sg-btn w', onclick: () => { resp[h.id] = { response: 'not_wrong' }; current = null; emit('responses'); render(); } }, 'Chan eil e ceàrr')));
        listEl.append(li);
      } else {
        const label = r
          ? `${k + 1} · ${t.label}` + (r.response === 'not_wrong' ? ': chan eil e ceàrr' : `: “${short}”`)
          : `${t.label} · “${short}”`;
        listEl.append(SG.el('li', { class: r ? 'done' : 'todo', onclick: () => { if (submitted) return; if (r) undo(h); current = h.id; editing = null; render(); } },
          SG.el('span', { class: 'cnum' }, r ? '✓' : k + 1), SG.el('span', {}, label)));
      }
    });

    const n = hl.filter(done).length;
    const C = 2 * Math.PI * 20;
    ringFg.setAttribute('stroke-dasharray', `${hl.length ? (C * n) / hl.length : C} ${C}`);
    ringTxt.textContent = n === 0 ? 'Tòisich!' : n === hl.length ? 'Deiseil!' : n * 2 >= hl.length ? 'Leth-shlighe!' : `${n} de ${hl.length}`;
    const left = hl.length - n;
    submitBtn.disabled = submitted || left > 0;
    submitBtn.textContent = submitted ? 'Air a chur a-steach ✓' : left > 0 ? `Cuir a-steach · ${left} eile ri dhèanamh` : 'Cuir a-steach';
    submitBtn.className = 'sg-btn wide ' + (left > 0 || submitted ? 'dim' : 'y');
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
        SG.el('button', { class: 'sg-btn y', onclick: () => saveEdit(h, inp.value) }, 'Sàbhail'),
        wide ? null : SG.el('button', { class: 'sg-btn w', onclick: () => { const [s, e] = sentenceBounds(h.start, h.end); editing = { id: h.id, s, e }; render(); } }, 'Seantans slàn'),
        SG.el('button', { class: 'sg-btn w', onclick: () => { editing = null; render(); } }, 'Sguir dheth')));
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
      for (const c of [bg, ringFg]) { c.setAttribute('cx', 25); c.setAttribute('cy', 25); c.setAttribute('r', 20); c.setAttribute('fill', 'none'); c.setAttribute('stroke-width', 6.5); }
      bg.setAttribute('stroke', '#3a4a53');
      ringFg.setAttribute('stroke', '#83dbc7');
      ringFg.setAttribute('stroke-linecap', 'round');
      ringFg.setAttribute('transform', 'rotate(-90 25 25)');
      svg.append(bg, ringFg);
      ringTxt = SG.el('b', { class: 'ringtxt' });

      textEl = SG.el('div', { class: 'ptext' });
      msgEl = SG.el('div', { class: 'msg' });
      submitBtn = SG.el('button', { class: 'sg-btn wide dim', onclick: () => {
        if (submitted || hl.some((h) => !resp[h.id])) return;
        submitted = true;
        emit('submit');
        Watch.exitFs(); // the final submit releases fullscreen
        render();
      } }, 'Cuir a-steach');

      root.append(
        SG.top(args.hdr, SG.el('span', { class: 'sg-pill ringpill' }, svg, ringTxt)),
        SG.el('div', { class: 'proof' },
          SG.el('div', { class: 'page pwrap' },
            SG.el('div', { class: 'phead' }, SG.avatar(args.reviewer_avatar, 40),
              SG.el('div', {}, SG.el('b', {}, `Lorg ${args.reviewer_anon || '…'} ${hl.length} ${hl.length === 1 ? 'rud' : hl.length === 2 ? 'rud' : 'rudan'}`),
                SG.el('small', {}, 'Is tusa an t-ùghdar: ceartaich e no can nach eil e ceàrr.'))),
            args.title ? SG.el('h3', { class: 'ptitle' }, args.title) : null,
            textEl),
          SG.el('aside', { class: 'pside' },
            SG.el('ol', { class: 'fixlist' }),
            SG.el('div', { class: 'grow' }),
            msgEl, submitBtn)));
      listEl = root.querySelector('.fixlist');
      Watch.mount(root);
      render();
      SG.autoHeight();
    },
  };
})();
