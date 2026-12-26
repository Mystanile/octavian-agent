// Run: node test_words.mjs
import assert from 'node:assert';
import { doing, gestures, sentences, speakable } from './words.js';
assert.equal(doing('read_file', '/Users/x/Brain/Inbox.md'), 'Reading your note Inbox.md');
assert.equal(doing('terminal', 'python3 ~/Brain/Octavian/promises.py list'), 'Checking your promises');
assert.equal(doing('terminal', 'ls'), 'Running a command');
assert.equal(doing('web_search', ''), 'Searching the web');
assert.equal(doing('web_extract', 'https://www.utoronto.ca/a'), 'Reading a web page at utoronto.ca');
assert.equal(doing('browser_exec'), 'Using the browser');
assert.equal(doing('some_new_tool', null), 'Using some new tool');
assert.equal(doing('web_search', 'site:apple.com/ca/shop iPhone 18 price'), 'Searching the web for iPhone 18 price');

assert.equal(speakable('It is C$1,749, before tax.[1]\n\nSources: [1] https://a.ca - Apple'), 'It is 1,749 Canadian dollars, before tax.');
assert.equal(speakable('**Done.** See `x`'), 'Done. See x');
assert.deepEqual(sentences('It costs $1.50 today. And then'), [['It costs $1.50 today.'], ' And then']);
assert.deepEqual(sentences('Ask Dr. Smith about it. Yes. Fine then. '), [['Ask Dr. Smith about it.', 'Yes. Fine then.'], ' ']);
assert.deepEqual(sentences('One line\nTwo'), [['One line'], 'Two']);
assert.deepEqual(gestures('On the other hand, you could sleep.').map(g => g.name), ['other']);
assert.deepEqual(gestures('You could start it tonight, but you will not.').map(g => g.name), ['offer', 'other']);
assert.deepEqual(gestures('Octavian.'), []);
const { wantsLook } = await import('./words.js');
for (const t of ['Look at this.', 'Hey, can you look at my screen?', "What is on my screen?", 'read this for me']) assert(wantsLook(t), t);
for (const t of ['Look at my calendar', "Don't look at my screen", 'I looked at this yesterday', 'What do you see?']) assert(!wantsLook(t), t);
const { called } = await import('./words.js');
assert.deepEqual(['Hey Octavian.', 'Hey, Octavian, what is on today?', 'Okay Octavian stop', 'hi Octavien!'].map(called), ['', 'what is on today?', 'stop', '']);
assert.deepEqual(['Octavian is my assistant', 'I told him hey Octavian', 'Hey October', 'Hey there'].map(called), [null, null, null, null]);
console.log('words ok');
