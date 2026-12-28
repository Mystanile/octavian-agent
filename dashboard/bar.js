// The bar that floats over your other apps. It shows what he does on your screen, asks before anything that matters, and stops him.
// The app (app/Screen.swift) draws his cursor and sends the live view. This page tells it where and which window.
import { createOrb } from './orb.js';
import { api, get } from './chat.js';
import { Meter, rms, bands } from './levels.js';
import { createVoice } from './voice.js';

const $ = id => document.getElementById(id), hand = $('hand'), app = window.webkit?.messageHandlers?.tell, mac = d => app?.postMessage(d)?.catch?.(() => {});
let orb; try { orb = createOrb($('orb'), { thin: true, alpha: true }); orb.place(0, 0, 1.45, true); } catch { orb = { setState() {}, step() {}, say() {}, frame() {} }; }

// ---- his voice, only if you spoke first
let aloud = false, source = null, audio;
const voice = createVoice({ api, orb, mood: n => orb.setState(n), tone: () => 'speaking', onProblem: t => line(t, 'You can also type it.'),
  setSource: node => { if (!node) { source = null; return; } const a = node.context.createAnalyser(); a.fftSize = 2048; node.connect(a); source = { a, meter: new Meter(), wave: new Float32Array(1024), freq: new Uint8Array(a.frequencyBinCount) }; },
  onWords: text => {
    aloud = true;
    if (now.ask?.kind === 'allow' && /^\W*((yes|yeah|yep|ok|okay|sure|please|do it|do that|go ahead|go on|allow it|send it)\W*)+$/i.test(text)) { line('Please press the button', 'A spoken yes does not count, because I can mishear it.'); speak(`Please press ${now.ask.yes}.`); return; }
    start(text);
  },
  onState: s => { $('talk').setAttribute('aria-pressed', s === 'listening'); if (now.on) { if (s === 'listening') line('I am listening', 'Say what to change.'); } else $('task').placeholder = { listening: 'Listening. Go on.', opening: 'Opening the microphone', reading: 'One moment' }[s] ?? 'What should I do on your screen?'; } });
const speak = text => { if (aloud) { voice.say(text); voice.finish(); } };

let last = performance.now(); const quiet = new Float32Array(8), eight = new Float32Array(8);
requestAnimationFrame(function loop(t) {
  const dt = Math.min(.05, Math.max(0, (t - last) / 1000)); last = t; let level = 0, b = quiet;
  if (source) { source.a.getFloatTimeDomainData(source.wave); source.a.getByteFrequencyData(source.freq); level = source.meter.update(rms(source.wave), dt); b = bands(source.freq, source.a.context.sampleRate, eight); }
  orb.frame(dt, level, b); requestAnimationFrame(loop);
});

// ---- what it shows
let ripe = 0, now = { on: false, seq: 0 }, asked = '', quietUntil = 0, hide = 0;
const calm = () => { quietUntil = performance.now() + 1500; };      // you just pressed something, so your hand still moves
function line(text, sub, bad) { const l = $('last'); if (l.textContent !== text) { l.textContent = l.title = text; l.classList.remove('new'); l.offsetWidth; l.classList.add('new'); } l.classList.toggle('bad', !!bad); if (sub !== undefined) $('sub').textContent = sub; }
function is(name) { if (name === 'idle') clearTimeout(hide); hand.dataset.is = name; }
function fit() { const c = $('card'); mac({ bar: { width: 680, height: 72 + hand.offsetHeight + (c.hidden ? 0 : 16 + c.offsetHeight) } }); }
const size = new ResizeObserver(fit); size.observe($('card')); size.observe(hand);

function show(d) {
  if (d.seq < now.seq) return;      // an older answer that came late
  const was = now; now = d; clearTimeout(hide);
  if (d.on) {
    is(d.paused ? 'paused' : 'working');
    if (d.paused) line('You have the mouse', 'I wait until you press Go on.');
    else if (d.ask) line({ allow: 'I need your yes', yours: 'Your turn', ask: 'I have a question' }[d.ask.kind], 'Nothing happens until you answer.');
    else line(d.last, 'Watching this window. Move the mouse to take over.');
    orb.setState(d.paused || d.ask ? 'listening' : 'working');
  } else if (was.on || hand.dataset.is === 'done') { is('done'); orb.setState('idle'); }
  if (d.on !== was.on) mac({ hands: d.on });
  if ((d.ask?.id ?? '') !== asked) {
    asked = d.ask?.id ?? ''; $('card').hidden = !d.ask;
    if (d.ask) {
      const q = d.ask, words = q.kind === 'ask'; $('title').textContent = q.title; $('facts').textContent = q.text; $('yes').textContent = words ? 'Answer' : q.yes; $('no').textContent = words ? 'Skip' : q.kind === 'yours' ? 'I will not' : 'Change something';
      $('yes').onclick = usual; $('no').onclick = other;
      $('more').hidden = !words; $('more').value = ''; $('more').placeholder = 'Your answer'; clearTimeout(ripe); $('yes').disabled = q.kind === 'allow'; if (q.kind === 'allow') ripe = setTimeout(() => { $('yes').disabled = false; }, 600);      // a click that was already on its way does not count
      orb.say('offer', 2); mac({ ask: true }); if (words) $('more').focus(); speak(q.title);
    }
    fit();
  }
}
function event(e) {
  if (e.kind === 'point') { mac({ point: { x: e.x, y: e.y } }); orb.step(); }
  if (e.kind === 'draw') mac({ draw: e.frame, text: e.text });
  if (e.kind === 'window') mac({ watch: e.id, token: document.querySelector('meta[name=token]').content });
  if (e.kind === 'start') { $('task').value = ''; calm(); }
  if (e.kind === 'done') { mac({ watch: 0 }); line(e.text, '', e.bad); orb.say(e.bad ? 'no' : 'both', 1.4); speak(e.text); hide = setTimeout(() => hand.matches(':hover') || shut(), 15000); }
}
const act = async body => { try { show(await get('control', body)); } catch (e) { is('done'); line(e.message, '', true); } };
const start = text => { calm(); act({ do: 'start', text }); };
const answer = (yes, text = '') => { calm(); act({ do: 'answer', id: asked, yes, text }); };
const stop = () => { voice.hush(); act({ do: 'stop' }); };
function shut() { if (now.on) return; voice.hush(); aloud = false; is('idle'); act({ do: 'cool' }); mac({ close: true }); }

hand.onsubmit = e => { e.preventDefault(); const t = $('task').value.trim(); if (t) { aloud = false; start(t); } };
$('talk').onclick = () => { if (voice.listening) return voice.stop(); if (now.on && !now.paused && !now.ask) act({ do: 'pause' }); voice.start(false); };
$('stop').onclick = stop; $('on').onclick = () => { calm(); act({ do: 'go' }); }; $('shut').onclick = shut;
$('yes').onclick = () => answer(true, $('more').hidden ? '' : $('more').value.trim());
$('no').onclick = () => { if (!$('more').hidden || now.ask?.kind === 'yours') return answer(false); $('more').hidden = false; $('more').placeholder = 'What should be different?'; $('more').focus(); $('no').textContent = 'Do not do it'; $('yes').textContent = 'Change it'; $('yes').onclick = () => { $('yes').onclick = usual; answer(false, $('more').value.trim()); }; $('no').onclick = () => { $('yes').onclick = usual; $('no').onclick = other; answer(false); }; };
const usual = $('yes').onclick, other = $('no').onclick;
$('more').onkeydown = e => { if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); $('yes').click(); } };
$('last').onclick = () => { if (hand.dataset.is === 'done') { is('idle'); $('task').focus(); } };
addEventListener('keydown', e => { if (e.key === 'Escape') now.on ? stop() : shut(); });
hand.onmousedown = e => { if (!e.target.closest('button, input')) mac({ drag: true }); };

// What the app calls: you opened the bar, you moved the mouse, or you pressed Escape.
window.octavianBar = { open(text) { if (now.on) { if (text) start(text); } else { is('idle'); act({ do: 'warm' }); if (text) start(text); else $('task').focus(); } }, taken() { if (now.on && !now.paused && !now.ask && performance.now() > quietUntil) act({ do: 'pause' }); }, stop() { if (now.on) stop(); } };

(async () => {
  let seq = 0;
  for (;;) {
    try { const d = await get('control/after', { seq }); if (d.seq < seq) { const cut = now.on && !d.on; seq = now.seq = 0; if (cut) { show(d); event({ kind: 'done', text: 'Octavian started again, so this work was cut off. Tell me once more.', bad: true }); seq = d.seq; } continue; } const first = !seq; seq = d.seq; show(d); if (!first || d.on) d.events.forEach(event); if (!seq) await new Promise(r => setTimeout(r, 300)); }
    catch { await new Promise(r => setTimeout(r, 1000)); }
  }
})();
