// Run: node test_body.mjs
import assert from 'node:assert';
import { Body } from './body.js';

const run = (body, seconds, level = () => 0, dt = 1 / 60) => {
  let most = 0;
  for (let t = 0; t < seconds; t += dt) {
    body.update(dt, level(t));
    for (const p of [...body.arms, body.head]) for (const v of p.at) { assert(Number.isFinite(v)); most = Math.max(most, Math.abs(v)); }
  }
  return most;
};
const held = (name, seconds = 4) => { const b = new Body(() => 0.5); b.setState(name); run(b, seconds); return b; };
const words = t => (t % 0.8 < 0.4 ? 0.9 : 0.05);

for (const name of ['idle', 'listening', 'thinking', 'working', 'speaking', 'callout']) {
  for (const dt of [1 / 120, 1 / 20]) { const b = new Body(); b.setState(name); assert(run(b, 20, words, dt) < 1.1, `${name} stays in range`); }
}
const spread = b => { const l = b.arms.map(a => a.at[0]); return Math.max(...l) - Math.min(...l); };
const talking = held('speaking'); assert(spread(talking) < 0.01, 'no gestures without sound');
const up = b => b.arms.filter(a => a.hand > 0.5), sides = b => new Set(up(b).map(a => a.finger.side));
const phrase = t => t % 2 < 1.3 ? words(t) * 0.6 + 0.3 : 0, seen = [];
for (let i = 0; i < 80; i++) { run(talking, 0.1, () => phrase(i * 0.1)); if (up(talking).length === 3) seen.push(...sides(talking)); }
assert(seen.includes(1) && seen.includes(-1), 'each phrase goes to the other hand, three fingers to a hand');
run(talking, 5); assert(up(talking).length === 0 && spread(talking) < 0.01, 'and settle after it');
talking.say('both'); run(talking, 0.6, () => 0.5); assert(up(talking).length === 6 && sides(talking).size === 2, 'both hands share no finger');
talking.setState('idle'); run(talking, 3); assert(up(talking).length === 0, 'hands drop when the state changes');

const ear = held('listening'), still = ear.head.at[0];
run(ear, 1, () => 0.6); let nod = 0; for (let i = 0; i < 60; i++) { ear.update(1 / 60, 0); nod = Math.max(nod, ear.head.at[0] - still); }
assert(nod > 0.05, 'nods when you pause');
assert(held('callout').arms[0].at[0] > 0.35 && held('thinking').head.at[0] < -0.1);
const w = held('working'); w.step(); const arm = w.arms[w.turn], before = arm.at[1]; run(w, 0.35); assert(arm.at[1] - before > 0.1, 'a step makes one tentacle reach');
console.log('body ok');
