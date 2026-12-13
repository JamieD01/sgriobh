/* Login (mock-up screen 1): class code, then name tiles + PIN keypad on one card. */
const Login = (() => {
  let A = null;
  let root = null;
  let who = null; // selected pupil
  let pin = '';
  let err = '';
  let lastNonce = null;
  let busy = false;

  function hero() {
    return SG.el('div', { class: 'lg-hero' },
      SG.el('h1', { class: 'sg-h lg-big' }, 'Halò!', SG.el('br'), SG.el('span', { class: 'y' }, 'Cò thusa?')),
      SG.el('p', { class: 'lg-p' }, A.step === 'code'
        ? 'Cuir a-steach còd a’ chlas agad. Aon turas a-mhàin: cuimhnichidh an Chromebook seo ort.'
        : 'Tagh d’ ainm agus cuir a-steach do PIN. Aon turas a-mhàin: cuimhnichidh an Chromebook seo ort.'),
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
    if (!who || busy || who.needs_set) return;
    if (k === '⌫') pin = pin.slice(0, -1);
    else if (/^[0-9]$/.test(k) && pin.length < 4) pin += k;
    else return;
    err = '';
    draw();
    // Four digits: check straight away (no ✓ button).
    if (pin.length === 4) {
      busy = true;
      setTimeout(() => SG.send({ kind: 'check', pupil_id: who.id, pin }), 150);
    }
  }

  function namesCard() {
    const tiles = SG.el('div', { class: 'lg-tiles' }, ...(A.pupils || []).map((p) =>
      SG.el('button', { class: 'sg-btn ' + (who && who.id === p.id ? 'y' : 'w'), onclick: () => { if (busy) return; who = p; pin = ''; err = ''; draw(); } }, p.name)));
    const lab = '2 · Do PIN dìomhair';
    const noPin = who && who.needs_set;
    const dots = SG.el('div', { class: 'lg-dots' }, ...[0, 1, 2, 3].map((i) => SG.el('i', { class: i < pin.length ? 'on' : '' })));
    const keys = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '', '0', '⌫'];
    const pad = SG.el('div', { class: 'lg-pad' + (who && !noPin && !busy ? '' : ' off') }, ...keys.map((k) => k === ''
      ? SG.el('span')
      : SG.el('button', { class: 'sg-btn w', onclick: () => press(k), 'aria-label': k === '⌫' ? 'Sguab às' : k }, k)));
    return SG.el('div', { class: 'sg-card lg-card' },
      SG.el('div', { class: 'lg-lab' }, '1 · Tagh d’ ainm'),
      tiles,
      SG.el('div', { class: 'lg-pinrow' },
        SG.el('div', {},
          SG.el('div', { class: 'lg-lab' }, lab),
          dots,
          noPin ? SG.el('div', { class: 'lg-err' }, 'Chan eil PIN agad fhathast. Faighnich dhan tidsear.')
            : err ? SG.el('div', { class: 'lg-err' }, err) : null,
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
      }
      if (stepChanged) { who = null; pin = ''; }
      if (who) who = (A.pupils || []).find((p) => p.id === who.id) || null;
      draw();
      SG.autoHeight();
    },
  };
})();
