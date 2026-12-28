// Run: node test_body.mjs
import assert from 'node:assert';
import { Pose } from './body.js';

const run = (p, seconds, level = () => 0, dt = 1 / 60) => { let most = 0; for (let t = 0; t < seconds; t += dt) { p.update(dt, level(t)); for (const a of [...p.arms, p.body]) for (const v of a.at) { assert(Number.isFinite(v)); most = Math.max(most, Math.abs(v)); } } return most; };
const held = (name, seconds = 4) => { const p = new Pose(); p.setState(name); run(p, seconds); return p; };
const words = t => (t % .8 < .4 ? .9 : .05), lift = p => p.arms.map(a => a.at[0]), reach = p => p.arms.map(a => a.at[1]), up = (p, more) => lift(p).filter(x => x > more).length;

for (const name of ['idle', 'listening', 'thinking', 'working', 'speaking', 'callout']) for (const dt of [1 / 120, 1 / 20]) { const p = new Pose(); p.setState(name); assert(run(p, 20, words, dt) < 2.2, `${name} stays in range`); }
const talk = held('speaking'), still = lift(talk); assert(Math.max(...still) - Math.min(...still) < .01, 'no gestures without sound');
let most = 0; for (let t = 0; t < 2; t += 1 / 60) { talk.update(1 / 60, words(t)); most = Math.max(most, ...lift(talk)); } assert(most > still[0] + .1, 'a stressed word goes through the body');

const says = (name, n) => { const p = held('speaking'); p.say(name, 1.5, n); run(p, .7); return p; };
assert.equal(up(says('count', 2), .5), 2); assert.equal(up(says('count', 4), .5), 4);
assert.equal(says('point').arms.filter(a => a.at[3] > .8).length, 3, 'three arms make one pointer');
assert(Math.min(...reach(says('big'))) > .4 && Math.max(...reach(says('small'))) < -.4, 'big opens and small closes');
assert.equal(up(says('offer'), .1), 4); const other = says('offer'), side = other.side; other.say('other'); assert.equal(other.side, -side, 'the other hand is on the other side');
const no = held('speaking'); no.say('no'); const turns = []; for (let i = 0; i < 60; i++) { no.update(1 / 60, 0); turns.push(no.body.at[2]); } assert(Math.max(...turns) > .1 && Math.min(...turns) < -.1, 'he shakes his body for no');
run(no, 4); assert(Math.abs(no.body.at[2]) < .02 && !no.mood, 'and it ends');
const w = held('working'), before = lift(w); w.step(); run(w, .2); assert(lift(w)[w.turn] - before[w.turn] > .1, 'a step makes one arm reach');
const quiet = new Pose(); quiet.setState('speaking'); for (let t = 0; t < 3; t += 1 / 60) quiet.update(1 / 60, words(t), .12); assert(quiet.beat === 0, 'with less motion asked for, he does not beat');
console.log('body ok');
