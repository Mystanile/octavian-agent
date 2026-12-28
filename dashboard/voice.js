// Talking out loud. Hold a key or the orb and speak, or tap once and he waits until you stop.
// While he talks after that, the microphone stays open, so you can talk over him.
import { rms } from './levels.js';
import { called, gestures } from './words.js';

const RATE = 16000, PIECE = 1024 / RATE;

// Hears where speech starts and stops, whatever the noise in the room. No browser code, so Node can test it.
export class Talk {
  floor = 0.004; run = 0; heard = 0; quiet = 0;
  begin() { this.heard = 0; this.quiet = 0; this.run = 0; }
  hear(loud, dt = PIECE, echo = 0) {
    this.floor += (loud - this.floor) * (loud < this.floor ? 0.3 : 0.004);
    this.floor = Math.min(Math.max(this.floor, 0.0015), 0.02);
    const speech = loud > Math.max(0.008, this.floor * 3, echo);
    this.run = speech ? this.run + dt : Math.max(0, this.run - dt * 2);     // speech without a real break
    if (speech) { this.heard += dt; this.quiet = 0; } else this.quiet += dt;
    return speech;
  }
}

// How much of his own voice gets back into the microphone. It learns this in the first second he talks,
// and again whenever he turns out to have interrupted himself.
export class Echo {
  gain = 0; time = 0; out = []; worst = 0;
  // Takes the loudness of the microphone and of his voice. Returns how loud a person must be to count.
  hear(mic, his, dt = PIECE) {
    this.out.push(his);
    if (this.out.length > 7) this.out.shift();                 // sound takes a moment to travel, so look back 0.45 s
    const loud = Math.max(...this.out);
    if (loud < 0.01) return 0;
    this.worst = Math.max(this.worst * 0.97, mic / loud);
    if (this.time < 1) { this.time += dt; this.gain = Math.max(this.gain, mic / loud); return Infinity; }
    return this.gain * loud * 1.5;
  }
  wrong() { this.gain = Math.max(this.gain, this.worst); }
}

// Is this just his own voice, coming back from the speakers into the microphone?
export function isEcho(heard, saying) {
  const words = s => s.toLowerCase().replace(/['’]/g, '').match(/[a-z0-9]+/g) ?? [];
  const his = new Set(words(saying)), mine = words(heard);
  return !mine.length || mine.filter(w => his.has(w)).length / mine.length > 0.7;
}

const picked = () => { try { return JSON.parse(localStorage.getItem('mic')); } catch { return null; } };

export function createVoice({ api, orb, mood, tone, setSource, onWords, onState, onProblem, onSaying = () => {} }) {
  let waiting = false, near = [], checking = false, mic = null, opening = null, recording = false, barged = false, take = [], recent = [];
  const talk = new Talk(), echo = new Echo();

  // ---- his voice: one sentence at a time, the next one already on its way
  let out, ear, current = null, queue = [], playing = false, closed = true, turn = 0, saying = '', whenDone = null;

  function openOut() {
    if (!out) { out = new AudioContext(); ear = out.createAnalyser(); ear.fftSize = 4096; }
    return out.resume();
  }
  const samples = new Float32Array(4096);
  function hisLoudness() { ear.getFloatTimeDomainData(samples); return rms(samples); }

  function say(sentence) {
    const sound = api('speak', { text: sentence }).then(async r => {
      if (r.headers.get('X-Note')) onProblem(r.headers.get('X-Note'));
      return out.decodeAudioData(await r.arrayBuffer());
    });
    sound.catch(() => {});
    queue.push({ sentence, sound });
    closed = false;
    if (!playing) play(turn);
  }
  async function play(mine) {
    playing = true;
    while (queue.length) {
      const { sentence, sound } = queue.shift();
      let buffer;
      try { buffer = await sound; } catch (e) { onProblem(e.message); continue; }
      if (mine !== turn) return;
      saying += ` ${sentence}`;
      current = out.createBufferSource();
      current.buffer = buffer;
      current.connect(out.destination); current.connect(ear);
      setSource(current); mood(tone(saying));
      const start = out.currentTime, cues = gestures(sentence).map(g => ({ ...g, at: start + g.at * buffer.duration - .16 }));      // a hand starts just before the word, as a person's does
      onSaying(sentence, buffer.duration);
      const watch = setInterval(() => { while (cues.length && out.currentTime >= cues[0].at) { const g = cues.shift(); orb.say(g.name, g.hold, g.n); } }, 40);
      await new Promise(done => { current.onended = done; current.start(); });
      clearInterval(watch);
      if (mine !== turn) return;
      if (!recording) setSource(null);
    }
    playing = false; current = null;
    if (closed) end();
    else mood('thinking');
  }
  function end() { closeMic(); saying = ''; const done = whenDone; whenDone = null; done?.(); }
  // The reply is complete: call back when the last word has been spoken.
  function finish(done) { closed = true; whenDone = done; if (!playing) end(); }
  let asked = 0;
  function hush() {                              // stop talking now and forget the rest
    turn++; queue = []; playing = false; closed = true; whenDone = null; saying = '';
    if (current) { current.onended = null; try { current.stop(); } catch { /* had not started */ } current = null; }
    setSource(null); out?.resume();
  }

  // ---- your voice
  const inputs = async () => (await navigator.mediaDevices.enumerateDevices()).filter(d => d.kind === 'audioinput' && d.label && !['default', 'communications'].includes(d.deviceId));
  // The microphone you picked, or the Mac's own choice. Its id can change between starts, so the name counts too.
  async function sound() {
    const open = id => navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: false, ...(id && { deviceId: { exact: id } }) } });
    const want = picked(); let stream;
    try { stream = await open(want?.id); } catch (e) { if (!want || e.name === 'NotAllowedError') throw e; stream = await open(); }
    if (!want || stream.getAudioTracks()[0].label === want.label) return stream;
    const found = (await inputs()).find(d => d.label === want.label);
    if (!found) { onProblem(`${want.label} is not connected, so he uses the Mac's default microphone.`); return stream; }
    stream.getTracks().forEach(t => t.stop());
    return open(found.deviceId);
  }
  async function openMic() {
    if (mic) return mic;
    return opening ??= (async () => {
      const stream = await sound();
      const context = new AudioContext({ sampleRate: RATE });
      await context.audioWorklet.addModule('ear.js');
      const node = context.createMediaStreamSource(stream), ear = new AudioWorkletNode(context, 'ear', { numberOfOutputs: 0 });
      node.connect(ear);
      ear.port.onmessage = e => piece(e.data);
      await context.resume();
      return mic = { stream, context, node };
    })().finally(() => { opening = null; });
  }
  function closeMic() {
    if (recording || waiting || !mic) return;
    mic.stream.getTracks().forEach(t => t.stop()); mic.context.close();
    mic = null; recent = [];
  }

  function piece(sound) {
    const loud = rms(sound);
    talk.hear(loud, PIECE, current && !recording ? echo.hear(loud, hisLoudness()) : 0);
    if (recording) {
      take.push(sound);
      const long = take.length * PIECE;
      if (long > 60) stop();
      else if (!recording.held && ((talk.heard > 0.25 && talk.quiet > 1.1) || (talk.heard <= 0.25 && long > 7))) stop();
      return;
    }
    if (waiting && !current) name(sound);
    recent.push(sound);
    if (recent.length > 12) recent.shift();                    // keep the last 0.8 s, so your first word is not lost
    if (current && talk.run > 0.3) { barged = true; out.suspend(); record(false); }     // you are talking over him
  }

  // Waiting for his name: each short piece of speech is read on this Mac, and forgotten unless it starts with "Hey Octavian".
  // ponytail: Whisper reads every sentence it hears nearby. A small keyword model would use less battery, if that ever matters.
  async function name(sound) {
    if (!closed) { near = []; return; }
    near.push(sound);
    if (talk.heard < 0.3) { if (near.length > 12) near.shift(); if (talk.quiet > 0.5) talk.heard = 0; return; }
    if (near.length * PIECE > 14) near.shift();
    if (checking || (talk.quiet < 0.7 && near.length * PIECE < 12)) return;      // while one sentence is read, the next one is kept
    const said = near; near = []; talk.heard = 0; checking = true;
    try {
      const { text } = await (await api('hear', whole(said))).json(), rest = called(text);
      if (rest === null || recording || !waiting) return;
      if (/\w+\W+\w+/.test(rest)) { openOut(); onWords(rest); } else start(false);
    } catch { /* the next sentence gets a new try */ } finally { checking = false; }
  }
  const whole = pieces => { const all = new Int16Array(pieces.length * 1024); pieces.forEach((s, i) => { for (let k = 0; k < 1024; k++) all[i * 1024 + k] = Math.max(-1, Math.min(1, s[k])) * 32767; }); return all; };

  function record(held) {
    take = held === false && barged ? recent : [];
    recent = [];
    const heard = barged ? talk.run : 0;
    talk.begin(); talk.heard = heard;
    recording = { held };
    setSource(mic.node); mood('listening'); onState('listening');
  }

  async function start(held = true) {
    if (recording) return;
    openOut();
    const wasTalking = !!current;
    if (wasTalking) out.suspend();
    const want = start.want = {};
    if (held) want.held = true;
    onState('opening');
    try { await openMic(); }
    catch (e) {
      onState('off'); if (wasTalking) out.resume();
      return onProblem({ NotAllowedError: 'The microphone is blocked. Allow it in the address bar and in System Settings > Privacy & Security > Microphone.',
        NotFoundError: 'No microphone found.' }[e.name] ?? `The microphone did not start: ${e.message}`);
    }
    if (start.want !== want) { if (wasTalking) out.resume(); else closeMic(); return; }       // you let go before it opened
    barged = false;
    record(!!want.held);
  }
  // You let go after a short tap: keep listening until you stop talking.
  function handsFree() { if (recording) recording.held = false; if (start.want) start.want.held = false; }

  async function stop() {
    start.want = null;
    if (!recording) return onState('off');
    const mine = asked, sound = take, enough = talk.heard > 0.15 || barged, over = barged, said = saying;
    recording = false; barged = false; take = [];
    setSource(null);
    const resume = () => { if (current) { setSource(current); mood(tone(saying)); out.resume(); } else closeMic(); };
    if (!enough) { onState('off'); mood('idle'); resume(); return onProblem('I did not hear anything.'); }
    onState('reading'); mood('thinking');
    try {
      const { text } = await (await api('hear', whole(sound))).json();
      if (mine !== asked) { onState('off'); mood('idle'); return; }      // you pressed Stop while he was still reading what you said
      onState('off');
      if (!text || (over && isEcho(text, said))) { if (over) echo.wrong(); if (!current) mood('idle'); resume(); return over || onProblem('I did not catch that.'); }
      hush();
      onWords(text);
    } catch (e) { onState('off'); mood('idle'); resume(); onProblem(e.message); }
  }

  return {
    start, stop, handsFree, say, finish,
    // The names of the microphones. The browser gives them only while one is open, so this opens one for a moment.
    async mics() { const had = mic; await openMic(); const all = await inputs(); if (!had) closeMic(); return all.map(d => ({ id: d.deviceId, label: d.label })); },
    async changed() { if (recording || !mic) return; const again = waiting; waiting = false; closeMic(); waiting = again; if (again) await openMic(); },
    async wait(on) { waiting = on; near = []; if (on) await openMic(); else if (!current) closeMic(); },
    hush() {                                        // Stop: also forget what you are saying now
      asked++; start.want = null; if (recording) { recording = false; barged = false; take = []; setSource(null); onState('off'); }
      hush(); closeMic();
    },
    get listening() { return !!recording; },
    get talking() { return !closed || playing; },
    async sample(id) {                              // hear a voice before choosing it
      hush(); await openOut();
      const mine = turn, r = await api('sample', { voice: id });
      const buffer = await out.decodeAudioData(await r.arrayBuffer());
      if (mine !== turn) return;
      current = out.createBufferSource(); current.buffer = buffer; current.connect(out.destination);
      setSource(current); mood('speaking');
      current.onended = () => { current = null; setSource(null); mood('idle'); };
      current.start();
    },
  };
}
