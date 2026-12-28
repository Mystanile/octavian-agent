import { createOrb } from './orb.js';
import { Meter, rms, bands } from './levels.js';
import { get, startChat } from './chat.js';
import { startSide } from './side.js';
import { startScreens } from './screens.js';
import { startSizes } from './size.js';
import { startStage } from './stage.js';

const $ = id => document.getElementById(id);
const note = $('note'), voice = $('voice'), micButton = $('mic'), meterBar = $('meter');

let orb;
try { orb = createOrb($('orb')); }
catch (e) { note.textContent = 'The 3D graphics (WebGL) did not start, so his body is missing. Quit Octavian and open it again.'; orb = { view: { x: .7, y: .2 }, setState() {}, step() {}, say() {}, place() {}, frame() {} }; }

let state = 'idle', audio, stream, voiceTap, source = null;   // source: the sound that moves the orb now
let micRequest = 0, heardAt = 0;
// The words of the stand-in line, as gestures: [seconds, gesture]. In step 3 these come from his real reply.
const CUES = [[0.20, 'offer'], [2.61, 'other'], [4.6, 'no'], [6.51, 'point'], [8.17, 'both'], [9.8, 'small'], [11.18, 'count', 1.2, 3]];
let nextCue = 0;
const silent = new Float32Array(8), bandValues = new Float32Array(8);

// An analyser reads sound levels. It does not record or send anything.
function tap(node) {
  const analyser = node.context.createAnalyser();
  analyser.fftSize = 2048;
  analyser.smoothingTimeConstant = 0.6;
  node.connect(analyser);
  return { analyser, meter: new Meter(), wave: new Float32Array(1024), freq: new Uint8Array(analyser.frequencyBinCount) };
}

function wakeAudio() {
  audio ??= new AudioContext();
  return audio.resume();
}

function stopSound() {
  micRequest++;
  stream?.getTracks().forEach(t => t.stop());
  stream = null; source = null;
  voice.pause();
  meterBar.classList.remove('on');
  micButton.setAttribute('aria-pressed', 'false');
  micButton.textContent = 'Test microphone';
}

function show(name, text = '') {
  stopSound();
  state = name;
  orb.setState(name);
  note.textContent = text;
  $('step').hidden = name !== 'working';
  for (const b of $('states').children) b.setAttribute('aria-pressed', b.dataset.state === name);
}

async function speak() {
  show('speaking', 'Stand-in voice. His real one comes in step 3.');
  try {
    await wakeAudio();
    if (!voiceTap) {
      const node = audio.createMediaElementSource(voice);
      node.connect(audio.destination);
      voiceTap = tap(node);
    }
    if (state !== 'speaking') return;
    source = voiceTap;
    voice.currentTime = 0;
    nextCue = 0;
    await voice.play();
  } catch (e) {
    if (e.name !== 'AbortError') note.textContent = `Could not play the stand-in voice: ${e.message}`;
  }
}

async function testMic() {
  show('listening', 'Waiting for microphone permission.');
  const request = micRequest;
  try {
    await wakeAudio();
    const s = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, autoGainControl: false } });
    if (request !== micRequest) return s.getTracks().forEach(t => t.stop());   // he moved on while the browser asked
    stream = s;
    s.getAudioTracks()[0].onended = () => show('idle', 'The microphone was disconnected.');
    source = tap(audio.createMediaStreamSource(s));
    heardAt = performance.now();
    note.textContent = 'Say something. The sound stays on this Mac.';
    meterBar.classList.add('on');
    micButton.setAttribute('aria-pressed', 'true');
    micButton.textContent = 'Stop microphone';
  } catch (e) {
    if (request !== micRequest) return;
    note.textContent = {
      NotAllowedError: 'The microphone is blocked. Allow it in the address bar and in System Settings > Privacy & Security > Microphone.',
      NotFoundError: 'No microphone found.',
    }[e.name] ?? `The microphone did not start: ${e.message}`;
  }
}

const choose = name => name === 'speaking' ? speak() : show(name, name === 'working' ? 'Each step sends one pulse.' : '');

$('states').onclick = e => e.target.dataset.state && choose(e.target.dataset.state);
micButton.onclick = () => stream ? show('idle') : testMic();
$('step').onclick = () => orb.step();
voice.onended = () => state === 'speaking' && show('idle');

let last = performance.now();
requestAnimationFrame(function loop(t) {
  const dt = Math.min(0.05, Math.max(0, (t - last) / 1000));
  last = t;
  let level = 0, b = silent;
  if (source) {
    source.analyser.getFloatTimeDomainData(source.wave);
    source.analyser.getByteFrequencyData(source.freq);
    level = source.meter.update(rms(source.wave), dt);
    b = bands(source.freq, source.analyser.context.sampleRate, bandValues);
  }
  if (stream) {
    meterBar.firstElementChild.style.transform = `scaleX(${level})`;
    if (level > 0.15) {
      if (heardAt < 0) note.textContent = 'Say something. The sound stays on this Mac.';
      heardAt = t;
    } else if (heardAt > 0 && t - heardAt > 6000) {
      note.textContent = 'I hear nothing. Check the input in System Settings > Sound.';
      heardAt = -1;
    }
  }
  // A hand starts to move just before the word, as a person's does.
  if (source && source === voiceTap && voice.currentTime > CUES[nextCue]?.[0] - 0.15) orb.say(...CUES[nextCue++].slice(1));
  orb.frame(dt, level, b);
  requestAnimationFrame(loop);
});

show('idle');
// The page is the conversation. With ?test at the end of the address it shows the state and microphone tests instead.
if (new URLSearchParams(location.search).has('test')) {
  $('test').hidden = false;
  $('talking').hidden = $('bar').hidden = $('nav').hidden = $('tools').hidden = true; startStage(orb);
} else {
  startSizes(); startStage(orb);
  const chat = startChat(orb, node => { source = node && tap(node); });
  addEventListener('he', e => { if (e.detail === 'point') { orb.setState('speaking'); orb.pose && (orb.pose.side = -1); orb.say('point', 6); } else if (e.detail === 'both') { orb.say('both', 2); setTimeout(() => orb.setState('idle'), 2600); } else orb.setState(e.detail); });
  const screens = startScreens(get, chat), refresh = startSide(get, chat, screens.seen);
  screens.onRefresh(refresh);
  chat.whenDone(text => { refresh(); if (text) screens.notice('Octavian', text); });             // he may have changed a promise, so look again after each reply
}
