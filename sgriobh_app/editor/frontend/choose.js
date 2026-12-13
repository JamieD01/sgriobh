/* Choose (mock-up screen 2): prompt cards, own title, continue a story. */
const Choose = (() => {
  let A = null;
  let root = null;
  let pick = null; // {type:'prompt', id} | {type:'own'} | {type:'cont'}
  let own = '';
  let cont = null;
  let sent = false;

  function card(sel, onclick, ...kids) {
    return SG.el('div', { class: 'ch-card' + (sel ? ' on' : ''), onclick }, sel ? SG.el('span', { class: 'ch-tick' }, '✓') : null, ...kids);
  }

  function draw() {
    const cards = (A.prompts || []).map((p) => card(pick && pick.type === 'prompt' && pick.id === p.id,
      () => { pick = { type: 'prompt', id: p.id }; draw(); },
      SG.el('div', { class: 'ch-letter' }, p.letter),
      SG.el('div', { class: 'ch-q' }, '“' + p.text + '”')));

    const ownIn = SG.el('input', { class: 'ch-in', placeholder: 'Sgrìobh an tiotal agad…', maxlength: 120, value: own, spellcheck: 'false', autocomplete: 'off' });
    ownIn.addEventListener('focus', () => { if (!pick || pick.type !== 'own') { pick = { type: 'own' }; draw(); } });
    ownIn.addEventListener('input', (e) => { own = e.target.value; btn.disabled = !ready(); });
    const ownCard = SG.el('div', { class: 'ch-card dash' + (pick && pick.type === 'own' ? ' on' : ''), onclick: () => { if (!pick || pick.type !== 'own') { pick = { type: 'own' }; draw(); } } },
      SG.el('div', { class: 'ch-plus' }, '+'), SG.el('div', { class: 'ch-q light' }, 'Mo roghainn fhèin'), ownIn);

    let contCard = null;
    if ((A.past || []).length) {
      const sel = SG.el('select', { class: 'ch-in' }, ...A.past.map((p) => SG.el('option', { value: p.id }, p.label)));
      if (cont) sel.value = cont;
      else cont = A.past[0].id;
      sel.addEventListener('change', (e) => { cont = e.target.value; pick = { type: 'cont' }; draw(); });
      contCard = SG.el('div', { class: 'ch-card dash' + (pick && pick.type === 'cont' ? ' on' : ''), onclick: (e) => { if (e.target.tagName !== 'SELECT' && (!pick || pick.type !== 'cont')) { pick = { type: 'cont' }; draw(); } } },
        SG.el('div', { class: 'ch-arrow' }, '→'), SG.el('div', { class: 'ch-q light' }, 'Lean air adhart le sgeulachd'), sel,
        SG.el('p', { class: 'ch-note' }, 'Chì thu an sgeulachd gu h-àrd. Cha tèid ach am pàirt ùr a sgrùdadh.'));
    }

    const btn = SG.el('button', { class: 'sg-btn y ch-go', onclick: submit }, 'Tha mi deiseil');
    btn.disabled = !ready();
    const focusOwn = pick && pick.type === 'own';

    root.innerHTML = '';
    root.append(SG.el('div', { class: 'ch' },
      SG.top(A.hdr, A.lesson_label ? SG.el('span', {}, A.lesson_label) : null),
      SG.el('h1', { class: 'sg-h ch-h' }, 'Dè sgrìobhas tu ', SG.el('span', { class: 'y' }, 'an-diugh?')),
      SG.el('p', { class: 'sg-sub' }, 'Tagh tè, no dèan suas do thiotal fhèin. Tòisichidh an uaireadair nuair a bhrùthas an tidsear am putan.'),
      SG.el('div', { class: 'ch-grid' }, ...cards, ownCard, contCard),
      SG.el('div', { class: 'ch-foot' },
        SG.el('div', { class: 'ch-musts' }, SG.el('span', {}, 'Feumaidh a h-uile sgrìobhadh:'), ...(A.musts || []).map((m) => SG.el('span', { class: 'sg-chip' }, m))),
        btn)));
    if (focusOwn) { const i = root.querySelector('.ch-card.dash.on .ch-in'); if (i) { i.focus(); i.setSelectionRange(i.value.length, i.value.length); } }
  }

  function ready() {
    if (sent || !pick) return false;
    if (pick.type === 'own') return own.trim().length > 0;
    return true;
  }

  function submit() {
    if (!ready()) return;
    sent = true;
    SG.send({ kind: 'choose', prompt_id: pick.type === 'prompt' ? pick.id : null,
      own_title: pick.type === 'own' ? own.trim() : null, continued_from: pick.type === 'cont' ? cont : null });
    draw();
  }

  return {
    render(r, args) {
      root = r;
      const first = !A;
      A = args;
      if (first) {
        if (args.current) {
          const c = args.current;
          if (c.prompt_id) pick = { type: 'prompt', id: c.prompt_id };
          else if (c.continued_from) { pick = { type: 'cont' }; cont = c.continued_from; }
          else if (c.own_title) { pick = { type: 'own' }; own = c.own_title; }
        }
        draw();
        SG.autoHeight();
      }
    },
  };
})();
