/* Minimal Streamlit component protocol (v1), no build step needed. */
const SG = {
  seq: 0,
  send(value) {
    SG.seq += 1;
    // Every message carries the unacknowledged integrity events.
    if (typeof Watch !== 'undefined' && !('events' in value)) value = { ...value, events: Watch.events };
    window.parent.postMessage(
      { isStreamlitMessage: true, type: 'streamlit:setComponentValue', value: { ...value, msg_id: Date.now() + '-' + Math.random().toString(36).slice(2) }, dataType: 'json' },
      '*'
    );
  },
  height(h) {
    window.parent.postMessage({ isStreamlitMessage: true, type: 'streamlit:setFrameHeight', height: Math.ceil(h) }, '*');
  },
  autoHeight() {
    if (SG._ro) return;
    const fit = () => SG.height(document.getElementById('root').getBoundingClientRect().height + 8);
    SG._ro = new ResizeObserver(fit);
    SG._ro.observe(document.getElementById('root'));
    fit();
  },
  ready() {
    window.parent.postMessage({ isStreamlitMessage: true, type: 'streamlit:componentReady', apiVersion: 1 }, '*');
  },
  // The component iframe is same-origin with the app, so it can reach the
  // top page (for fullscreen and tab watching). Fall back to itself if not.
  topDoc() {
    try {
      return window.top.document;
    } catch (e) {
      return document;
    }
  },
  el(tag, attrs = {}, ...kids) {
    const n = document.createElement(tag);
    for (const [k, v] of Object.entries(attrs)) {
      if (k === 'class') n.className = v;
      else if (k === 'style') n.style.cssText = v;
      else if (k.startsWith('on')) n.addEventListener(k.slice(2), v);
      else if (v === true) n.setAttribute(k, '');
      else if (v !== false && v != null) n.setAttribute(k, v);
    }
    for (const kid of kids.flat()) if (kid != null) n.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
    return n;
  },
  // The pupil top bar (same markup as style.top_bar in Python).
  top(h, right) {
    h = h || {};
    const steps = ['Sgrìobh', 'Sgrùd', 'Ceartaich'].map((n, i) =>
      i < h.step ? SG.el('span', { class: 'sg-step done' }, '✓ ' + n)
        : SG.el('span', { class: 'sg-step' + (i === h.step ? ' on' : '') }, `${i + 1} · ${n}`));
    let me;
    if (h.anon) {
      const av = SG.el('span', { class: 'sg-av', style: 'width:44px;height:44px' });
      av.innerHTML = h.avatar || '';
      me = SG.el('div', { class: 'sg-me' }, av, SG.el('div', {}, SG.el('small', {}, 'An-diugh is tusa'), SG.el('b', {}, h.anon)));
    } else {
      me = SG.el('span', { class: 'sg-logo' }, 'Sgrìobh', SG.el('i', {}, '.'));
    }
    return SG.el('div', { class: 'sg-top' }, me, h.step == null ? SG.el('span') : SG.el('div', { class: 'sg-steps' }, steps),
      SG.el('div', { class: 'sg-right' }, right || null));
  },
  avatar(svg, size) {
    const a = SG.el('span', { class: 'sg-av', style: `width:${size}px;height:${size}px` });
    a.innerHTML = svg || '';
    return a;
  },
  esc(s) {
    return String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  },
};
