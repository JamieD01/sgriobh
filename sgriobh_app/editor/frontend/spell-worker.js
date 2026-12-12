/* Spell check worker: loads An Dearbhair Beag (hunspell-gd) off the main thread.
   Spelling only: no grammar or punctuation, ever. */
importScripts('nspell.bundle.js');

let spell = null;
const pending = [];

const fold = (w) => w.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
const unlen = (w) => w.replace(/^(.)h/, '$1');

// Plain hunspell suggestions, re-ordered so accent-only and lenition-only
// differences come first (mathair → màthair). No "sounds like" layer.
function rank(word, list) {
  const fw = fold(word);
  return list
    .map((c, i) => {
      const fc = fold(c);
      const tier = fc === fw ? 0 : unlen(fc) === unlen(fw) ? 1 : 2;
      return [c, tier * 1000 + i];
    })
    .sort((a, b) => a[1] - b[1])
    .map((x) => x[0]);
}

function handle(msg) {
  const { id, type } = msg;
  if (type === 'check') {
    const bad = [];
    for (const w of msg.words) if (!spell.correct(w)) bad.push(w);
    postMessage({ id, bad });
  } else if (type === 'suggest') {
    postMessage({ id, suggestions: rank(msg.word, spell.suggest(msg.word)).slice(0, 4) });
  } else if (type === 'add') {
    for (const w of msg.words) spell.add(w);
    postMessage({ id, ok: true });
  }
}

Promise.all([
  fetch('dict/gd_GB.aff').then((r) => r.text()),
  fetch('dict/gd_GB.dic').then((r) => r.text()),
]).then(([aff, dic]) => {
  spell = self.nspell(aff, dic);
  postMessage({ ready: true });
  while (pending.length) handle(pending.shift());
});

onmessage = (e) => (spell ? handle(e.data) : pending.push(e.data));
