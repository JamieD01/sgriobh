/* Small modes: device token, fullscreen watch on waiting screens, typing replay. */
const Device = (() => {
  let lastSent;
  return {
    render(root, args) {
      SG.height(0);
      const k = args.store || 'sg_token';
      try {
        if (args.set_token) localStorage.setItem(k, args.set_token);
        if (args.clear) localStorage.removeItem(k);
      } catch (e) {}
      let tok = null;
      try { tok = localStorage.getItem(k); } catch (e) {}
      if (tok !== lastSent) { lastSent = tok; SG.send({ kind: 'token', token: tok, events: [] }); }
    },
  };
})();

// Waiting / choosing screens: keep watching fullscreen and the tab.
const WatchOnly = (() => {
  let mounted = false;
  return {
    render(root, args) {
      SG.height(0);
      Watch.ack(args.ack_event);
      if (args.release) {
        Watch.active = false;
        Watch.unmount();
        if (!mounted) { mounted = true; if (args.exit_fs) Watch.exitFs(); }
        return;
      }
      if (mounted) return;
      mounted = true;
      if (!args.piece_id) return;
      Watch.init(args.piece_id);
      Watch.active = true;
      Watch.changed = () => SG.send({ kind: 'events' });
      Watch.mount();
      if (Watch.events.length) Watch.changed();
    },
  };
})();

// Teacher: replay a piece being written, keystroke by keystroke.
const Replay = (() => {
  let mounted = false;
  return {
    render(root, args) {
      if (mounted) return;
      mounted = true;
      const ds = args.deltas || [];
      const states = [''];
      let t = '';
      for (const d of ds) { t = t.slice(0, d.pos) + d.ins + t.slice(d.pos + d.del); states.push(t); }
      const box = SG.el('div', { class: 'replay-text' });
      const slider = SG.el('input', { type: 'range', min: 0, max: ds.length, value: 0, class: 'slider' });
      const info = SG.el('span', { class: 'rinfo' });
      const speed = SG.el('select', {}, ...[1, 4, 16, 64].map((v) => SG.el('option', { value: v }, v + '×')));
      let i = 0;
      let timer = null;
      const show = () => {
        box.textContent = states[i];
        slider.value = i;
        const t0 = ds.length ? ds[0].t : 0;
        const ti = i > 0 ? ds[i - 1].t : t0;
        const sec = Math.round((ti - t0) / 1000);
        info.textContent = `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, '0')} · ${i}/${ds.length}`;
      };
      const step = () => {
        if (i >= ds.length) { stop(); return; }
        i++;
        show();
        const gap = i < ds.length ? Math.min(2000, ds[i].t - ds[i - 1].t) : 0;
        timer = setTimeout(step, gap / +speed.value);
      };
      const play = SG.el('button', { class: 'yellow' }, '▶');
      const stop = () => { clearTimeout(timer); timer = null; play.textContent = '▶'; };
      play.addEventListener('click', () => { if (timer) stop(); else { if (i >= ds.length) i = 0; play.textContent = '❚❚'; step(); } });
      slider.addEventListener('input', () => { stop(); i = +slider.value; show(); });
      root.append(SG.el('div', { class: 'replay' }, SG.el('div', { class: 'rbar' }, play, slider, speed, info), box));
      show();
      SG.autoHeight();
    },
  };
})();
