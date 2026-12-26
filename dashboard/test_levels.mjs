// Run: node test_levels.mjs
import assert from 'node:assert';
import { Meter, rms, bands } from './levels.js';

const run = (m, value, seconds) => { for (let i = 0; i < seconds * 60; i++) m.update(value, 1 / 60); return m.level; };

assert.equal(rms([0.5, -0.5]), 0.5);
for (const [room, voice] of [[0.001, 0.03], [0.01, 0.25]]) {   // quiet mic, loud mic
  const m = new Meter();
  assert(run(m, room, 5) < 0.05, 'a quiet room must not move the orb');
  assert(run(m, voice, 0.3) > 0.8, 'speech must move it');
  assert(run(m, room, 1) < 0.05, 'it must settle after speech');
}
const bins = new Uint8Array(1024);
bins[Math.round(200 / (48000 / 2 / 1024))] = 255;              // a 200 Hz tone
const b = bands(bins, 48000, new Float32Array(8));
assert.equal(b.indexOf(Math.max(...b)), 1, 'a low tone must land in a low band');
console.log('levels ok');
