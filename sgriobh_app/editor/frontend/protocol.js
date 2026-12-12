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
    const fit = () => SG.height(document.getElementById('root').getBoundingClientRect().height + 8);
    new ResizeObserver(fit).observe(document.getElementById('root'));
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
  esc(s) {
    return String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  },
};
