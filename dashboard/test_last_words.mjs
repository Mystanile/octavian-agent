// Run: node test_last_words.mjs. An ordinary request is answered in the conversation and does not start work on the screen.
import assert from 'node:assert/strict';
import { wantsHands } from './words.js';
const plain = ['Write a press release for me', 'Select the best three internships for me', 'Summarize the press coverage for me', 'Please select a good restaurant for me tonight'];
for (const t of plain) console.log(wantsHands(t), 'expected false:', t);
assert.ok(wantsHands('Click the blue button on my screen') && wantsHands('Click Save for me'));
assert.deepEqual(plain.filter(wantsHands), []);
