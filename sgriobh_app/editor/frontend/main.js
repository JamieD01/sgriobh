/* Routes each Streamlit render to the right mode. */
(() => {
  const root = document.getElementById('root');
  const modes = { write: Write, proofread: Proofread, correct: Correct, device: Device, watch: WatchOnly, replay: Replay };
  window.addEventListener('message', (e) => {
    if (!e.data || e.data.type !== 'streamlit:render') return;
    const args = e.data.args || {};
    const m = modes[args.mode];
    if (m) m.render(root, args);
  });
  SG.ready();
})();
