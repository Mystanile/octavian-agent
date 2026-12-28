// Run: node test_work.mjs. What needs Myst, in words, and the order of the list.
import assert from 'node:assert';
globalThis.window = {}; const kept = {}; globalThis.localStorage = { getItem: k => kept[k] ?? null, setItem: (k, v) => { kept[k] = v; } };
const { headline, isLater, needs, putOff, rows, some } = await import('./work.js');
assert.deepEqual([0, 1, 3, 12].map(headline), ['Nothing needs you.', 'One thing needs you.', 'Three things need you.', '12 things need you.']);
assert.deepEqual([['A'], ['A', 'B', 'A'], ['A', 'B', 'C'], ['A', 'B', 'C', 'D']].map(some), ['A', 'A and B', 'A, B and C', 'A, B and 2 more']);

const job = (id, needs = '', why = '') => ({ id, company: id.toUpperCase(), role: 'Intern', needs, why, link: '' });
const apply = more => ({ known: true, on: true, google: 'in', ready: 5, resume_problem: '', read_only: '', questions: [], replies: [], working: [], waiting: [], failed: [], dropped: [], next: [], resting: [], sent: [], letters: { left: true, row: 2, need: 5, pass: 90, trained: true, show: [] }, ...more });
const of = (more, d = {}) => needs({ suite: { apply: apply(more) }, ...d }).map(n => n.title);
assert.deepEqual(needs({}), []); assert.deepEqual(of({}), [], 'a quiet day asks for nothing');
assert.deepEqual(of({ waiting: [job('a', 'human')] }), ['A human check at A']);
assert.deepEqual(of({ waiting: [job('a', 'human'), job('b', 'human')] }), ['2 human checks'], 'many checks are one thing');
assert.deepEqual(of({ on: false, waiting: [job('a', 'human')] }), ['His letters passed'], 'paused: a check can wait');
assert.deepEqual(of({ waiting: [job('a', 'look')] }), [], 'a look is his own work now');
assert.deepEqual(of({ google: 'out', waiting: [job('a', 'login', 'It uses Google to sign in')] }), ['Sign in with Google once'], 'one sign-in is enough, not one for each job');
assert.deepEqual(of({ waiting: [job('a', 'login', 'Its own accounts'), job('b', 'login', 'Its own accounts')] }), ['Sign in once at A and B']);
assert.deepEqual(of({ letters: { row: 3, need: 5, pass: 90, trained: false, show: [job('h')] } }), ['A letter to score']);
assert.deepEqual(of({ known: false, google: 'out' }), ['A few questions about you'], 'first things first');
assert.equal(of({}, { questions: [{ what: 'Run this?' }] })[0], 'Octavian needs a yes or no');
assert.deepEqual(needs({ jobs: [{ id: 'x', rounds: 1, state: 'asks', last: 'Which one?' }] }).map(n => [n.title, n.more]), [['A question about a job you gave him', 'Which one?']]);

assert(!isLater('check a')); putOff('check a'); assert(isLater('check a')); putOff('b', -1); assert(!isLater('b'));

const list = rows(apply({ working: [job('w')], waiting: [job('a', 'human')], next: [job('n')], resting: [{ ...job('r', '', 'The site is down. He tries again later'), until: Date.now() / 1000 + 60 }], sent: [job('s'), job('t')], failed: [job('f')] }));
assert.deepEqual(list.map(r => r.kind), ['working', 'human', 'rest', 'next', 'sent', 'failed', 'papers']);
assert.match(list[2].said, /^The site is down, again /); assert.equal(list[4].name, '2 sent'); assert.equal(new Set(list.map(r => r.key)).size, list.length, 'two rows with one key');
console.log('work ok');
