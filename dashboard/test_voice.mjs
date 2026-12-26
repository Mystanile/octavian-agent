// Run: node test_voice.mjs
import assert from 'node:assert';
import { Echo, Talk, isEcho } from './voice.js';
const feed = (t, loud, s) => { for (let i = 0; i < s / 0.064; i++) t.hear(loud); };
for (const room of [0.0005, 0.004]) {
  const t = new Talk(); feed(t, room, 1); assert(t.heard === 0, 'an empty room is not speech');
  t.begin(); feed(t, 0.06, 1); assert(t.heard > 0.9 && t.run > 0.9); feed(t, room, 1.2); assert(t.quiet > 1.1, 'hears you stop');
}
const t = new Talk(); feed(t, 0.003, 1); for (let i = 0; i < 20; i++) { feed(t, 0.1, 0.06); feed(t, 0.003, 0.4); } assert(t.run < 0.3, 'taps on the desk do not stop him');
const saying = 'The iPhone starts at 1,749 Canadian dollars before tax';
assert(isEcho('iPhone starts at 1,749', saying) && isEcho('', saying) && !isEcho('stop, tell me about my promises', saying));
assert(isEcho("That's the joke.", 'That’s the joke.'), 'both kinds of apostrophe');
const e = new Echo(), v = new Talk(); let longest = 0;
for (let i = 0; i < 100; i++) { const his = 0.05 + 0.04 * Math.sin(i); v.hear(his * 0.4, 0.064, e.hear(his * 0.4, his)); longest = Math.max(longest, v.run); }
assert(longest === 0, 'he does not interrupt himself');
for (let i = 0; i < 8; i++) v.hear(0.09, 0.064, e.hear(0.09, 0.05)); assert(v.run > 0.3, 'you can still talk over him');
console.log('voice ok');
