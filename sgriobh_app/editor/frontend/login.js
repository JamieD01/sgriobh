/* Login (mock-up screen 1): class code, then name tiles + PIN keypad on one card. */
const Login = (() => {
  let A = null;
  let root = null;
  let who = null; // selected pupil
  let pin = '';
  let first = null; // first entry when setting a new PIN
  let err = '';
  let lastNonce = null;
  let busy = false;

  function hero() {
    return SG.el('div', { class: 'lg-hero' },
      SG.el('h1', { class: 'sg-h lg-big' }, 'Halò!', SG.el('br'), SG.el('span', { class: 'y' }, 'Cò thusa?')),
      SG.el('p', { class: 'lg-p' }, A.step === 'code'
        ? 'Cuir a-steach còd a’ chlas agad. Aon turas a-mhàin: cuimhnichidh an Chromebook seo ort.'
        : 'Tagh d’ ainm agus dèan PIN dìomhair. Aon turas a-mhàin: cuimhnichidh an Chromebook seo ort.'),
      SG.el('div', { class: 'lg-avs' }, ...(A.avatars || []).map((s) => SG.avatar(s, 56))),
      SG.el('p', { class: 'lg-small' }, 'Gach leasan, gheibh thu ainm beathaich ùr dìomhair.', SG.el('br'), 'Chan fhios do dhuine cò thu.'));
  }

  function codeCard() {
    const inp = SG.el('input', { class: 'lg-code', placeholder: 'm.e. GAID-S2', maxlength: 12, autocomplete: 'off', spellcheck: 'false' });
    const go = () => { if (inp.value.trim() && !busy) { busy = true; SG.send({ kind: 'code', code: inp.value.trim() }); } };
    inp.addEventListener('keydown', (e) => { if (e.key === 'Enter') go(); });
    setTimeout(() => inp.focus(), 50);
    return SG.el('div', { class: 'sg-card lg-card' },
      SG.el('div', { class: 'lg-lab' }, 'Còd a’ chlas'),
      inp,
      err ? SG.el('div', { class: 'lg-err' }, err) : null,
      SG.el('button', { class: 'sg-btn y lg-go', onclick: go }, 'Air adhart'));
  }

  function press(k) {
    if (!who || busy) return;
    if (k === '⌫') pin = pin.slice(0, -1);
    else if (k === '✓') {
      if (pin.length < 4) return;
      if (who.needs_set && first === null) { first = pin; pin = ''; err = ''; }
      else if (who.needs_set) {
        if (pin !== first) { err = 'Cha robh iad an aon rud. Feuch a-rithist.'; first = null; pin = ''; }
        else { busy = true; SG.send({ kind: 'set', pupil_id: who.id, pin }); }
      } else { busy = true; SG.send({ kind: 'check', pupil_id: who.id, pin }); }
    } else if (pin.length < 4) pin += k;
    draw();
  }

  function namesCard() {
    const tiles = SG.el('div', { class: 'lg-tiles' }, ...(A.pupils || []).map((p) =>
      SG.el('button', { class: 'sg-btn ' + (who && who.id === p.id ? 'y' : 'w'), onclick: () => { who = p; pin = ''; first = null; err = ''; draw(); } }, p.name)));
    const lab = !who ? '2 · Do PIN dìomhair'
      : who.needs_set ? (first === null ? '2 · Dèan PIN dìomhair ùr' : '2 · Cuir a-steach e a-rithist') : '2 · Do PIN dìomhair';
    const dots = SG.el('div', { class: 'lg-dots' }, ...[0, 1, 2, 3].map((i) => SG.el('i', { class: i < pin.length ? 'on' : '' })));
    const keys = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '⌫', '0', '✓'];
    const pad = SG.el('div', { class: 'lg-pad' + (who ? '' : ' off') }, ...keys.map((k) =>
      SG.el('button', { class: 'sg-btn w', onclick: () => press(k), 'aria-label': k === '⌫' ? 'Sguab às' : k === '✓' ? 'Deiseil' : k }, k)));
    return SG.el('div', { class: 'sg-card lg-card' },
      SG.el('div', { class: 'lg-lab' }, '1 · Tagh d’ ainm'),
      tiles,
      SG.el('div', { class: 'lg-pinrow' },
        SG.el('div', {},
          SG.el('div', { class: 'lg-lab' }, lab),
          dots,
          err ? SG.el('div', { class: 'lg-err' }, err) : null,
          SG.el('p', { class: 'lg-hint' }, 'Na innis do dhuine e. Dhìochuimhnich thu? Faighnich dhan tidsear.')),
        pad));
  }

  function draw() {
    root.innerHTML = '';
    root.append(SG.el('div', { class: 'lg' },
      SG.el('div', { class: 'sg-top edge' }, SG.el('span', { class: 'sg-logo' }, 'Sgrìobh', SG.el('i', {}, '.')),
        A.class_name ? SG.el('button', { class: 'lg-class', onclick: () => SG.send({ kind: 'reset' }) }, 'Clas: ' + A.class_name + ' ✓') : SG.el('span')),
      SG.el('div', { class: 'lg-grid' }, hero(), A.step === 'code' ? codeCard() : namesCard())));
  }

  // Physical keyboard works on the keypad too.
  document.addEventListener('keydown', (e) => {
    if (!A || A.step !== 'names') return;
    if (/^[0-9]$/.test(e.key)) press(e.key);
    else if (e.key === 'Backspace') press('⌫');
    else if (e.key === 'Enter') press('✓');
  });

  return {
    render(r, args) {
      root = r;
      const stepChanged = !A || A.step !== args.step;
      A = args;
      if (args.nonce !== lastNonce) {
        lastNonce = args.nonce;
        busy = false;
        err = args.error || '';
        pin = '';
        if (args.error && who && who.needs_set) first = null;
      }
      if (stepChanged) { who = null; pin = ''; first = null; }
      draw();
      SG.autoHeight();
    },
  };
})();
