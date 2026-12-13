/* Integrity watch shared by every pupil mode: fullscreen + tab visibility,
   plus an outbox of events that is resent until Python acknowledges it. */
const Watch = {
  events: [], // {id, type, started_at, duration_s, detail}
  nextId: 1,
  active: false, // true while the pupil is in a lesson stage that needs fullscreen
  overlay: null,
  fsStart: null,
  hideStart: null,
  storeKey: null,

  init(key) {
    if (Watch.storeKey === key) return;
    Watch.storeKey = key;
    try {
      const saved = JSON.parse(localStorage.getItem('sg_events_' + key) || 'null');
      if (saved) { Watch.events = saved.events; Watch.nextId = saved.nextId; }
    } catch (e) {}
    const doc = SG.topDoc();
    doc.addEventListener('fullscreenchange', Watch.onFs);
    doc.addEventListener('visibilitychange', Watch.onVis);
  },
  persist() {
    if (!Watch.storeKey) return;
    try { localStorage.setItem('sg_events_' + Watch.storeKey, JSON.stringify({ events: Watch.events, nextId: Watch.nextId })); } catch (e) {}
  },
  add(type, started, duration, detail) {
    Watch.events.push({ id: Watch.nextId++, type, started_at: new Date(started).toISOString(), duration_s: duration, detail: detail || null });
    Watch.persist();
  },
  ack(id) {
    if (!id) return;
    const before = Watch.events.length;
    Watch.events = Watch.events.filter((e) => e.id > id);
    if (Watch.events.length !== before) Watch.persist();
  },
  isFs() {
    return !!SG.topDoc().fullscreenElement;
  },
  async enterFs() {
    const doc = SG.topDoc();
    try {
      await doc.documentElement.requestFullscreen({ navigationUI: 'hide' });
    } catch (e) {
      try { await document.documentElement.requestFullscreen(); } catch (e2) {}
    }
    Watch.refresh();
  },
  exitFs() {
    Watch.active = false;
    const doc = SG.topDoc();
    if (doc.fullscreenElement) doc.exitFullscreen().catch(() => {});
    Watch.refresh();
  },
  onFs() {
    if (!Watch.active) return Watch.refresh();
    if (Watch.isFs()) {
      if (Watch.fsStart) {
        Watch.add('fullscreen_exit', Watch.fsStart, (Date.now() - Watch.fsStart) / 1000);
        Watch.fsStart = null;
        Watch.changed && Watch.changed();
      }
    } else if (Watch.started) {
      Watch.fsStart = Date.now();
    }
    Watch.refresh();
  },
  onVis() {
    if (!Watch.active) return;
    const doc = SG.topDoc();
    if (doc.visibilityState === 'hidden') Watch.hideStart = Date.now();
    else if (Watch.hideStart) {
      Watch.add('tab_hidden', Watch.hideStart, (Date.now() - Watch.hideStart) / 1000);
      Watch.hideStart = null;
      Watch.changed && Watch.changed();
    }
  },
  // Overlay inside the component: first press starts fullscreen; later it
  // calmly asks the pupil to come back.
  refresh() {
    if (Watch.isFs()) Watch.started = true;
    if (!Watch.overlay) return;
    const show = Watch.active && !Watch.isFs();
    Watch.overlay.style.display = show ? 'flex' : 'none';
    const msg = Watch.overlay.querySelector('.ov-msg');
    if (msg) msg.textContent = Watch.started
      ? 'Till gu sgrìn shlàn airson cumail a’ dol.'
      : 'Brùth am putan gus tòiseachadh. Fosglaidh an sgrìn shlàn.';
  },
  // The overlay goes on the top page (same origin), so it covers the whole
  // app whichever screen the pupil is on.
  mount() {
    const doc = SG.topDoc();
    const old = doc.getElementById('sg-ov');
    if (old) old.remove();
    const btn = doc.createElement('button');
    btn.textContent = 'Sgrìn shlàn';
    btn.style.cssText = "background:#f7d55e;color:#1f2a32;border:0;border-radius:14px;padding:14px 30px;font:800 20px Nunito,system-ui,sans-serif;cursor:pointer;margin-top:20px;box-shadow:0 4px 0 #e3b93a";
    btn.addEventListener('click', () => { Watch.started = true; Watch.enterFs(); });
    const msg = doc.createElement('div');
    msg.className = 'ov-msg';
    msg.style.cssText = "font:600 22px Fredoka,Nunito,system-ui,sans-serif;color:#1f2a32;max-width:420px";
    const card = doc.createElement('div');
    card.style.cssText = 'background:#fff;border-radius:24px;padding:34px 44px;text-align:center;box-shadow:0 10px 40px rgba(0,0,0,.35)';
    card.append(msg, btn);
    const ov = doc.createElement('div');
    ov.id = 'sg-ov';
    ov.style.cssText = 'position:fixed;inset:0;background:rgba(21,38,48,.93);display:none;align-items:center;justify-content:center;z-index:999999';
    ov.append(card);
    doc.body.append(ov);
    Watch.overlay = ov;
    window.addEventListener('pagehide', () => ov.remove());
    Watch.refresh();
  },
  unmount() {
    const ov = SG.topDoc().getElementById('sg-ov');
    if (ov) ov.remove();
  },
};
