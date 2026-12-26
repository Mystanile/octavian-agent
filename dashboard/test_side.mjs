// Run: node test_side.mjs
import assert from 'node:assert';
import { changes, dayName, dueIn, phase, todayLine } from './side.js';
import { callsOut } from './words.js';
const now = new Date(2026, 11, 31, 14, 30), e = (from, to, day = '2026-12-31', title = 'Lab') => ({ from, to, day, title });
assert.deepEqual(['2026-12-30', '2026-12-31', '2027-01-01', '2027-01-04'].map(d => dayName(d, now)), ['Yesterday', 'Today', 'Tomorrow', 'Monday']);
assert.deepEqual([-2, -1, 0, 1, 5].map(dueIn), ['2 days late', '1 day late', 'due today', 'due tomorrow', 'due in 5 days']);
assert.deepEqual([e('10:00', '14:30'), e('14:30', '15:00'), e('23:00', '01:00'), e('14:00', '01:00'), e('', ''), e('09:00', '10:00', '2027-01-01')].map(x => phase(x, now)), ['over', 'now', 'later', 'now', 'all day', 'later']);
assert.equal(todayLine(null, now), 'reading your calendars');
assert.equal(todayLine([], now), 'nothing today');
assert.equal(todayLine([e('10:00', '11:00')], now), 'nothing else today');
assert.equal(todayLine([e('10:00', '11:00'), e('16:00', '17:00')], now), '16:00 Lab');
assert.equal(todayLine([e('14:00', '17:00')], now), 'Lab, until 17:00');
const late = [{ n: 1, text: 'Rocket working app with the new menu' }];
assert(callsOut('You said the Rocket app would be working by now.', late) && callsOut('Promise #1 is late.', late));
assert(!callsOut('Rocket is a nice name.', late) && !callsOut('Promise #12 is fine.', late) && !callsOut('Promise #1 is late.', []));
assert.deepEqual(changes("## op 1/1: patch 'x' SKILL.md (+1/-1 lines)\n\n--- a/SKILL.md\n+++ b/SKILL.md\n@@ -1 +1 @@\n ### Plan\n-Rank by cost. Done when it fits.\n+Rank by cost. Pause first. Done when it fits.\n end"),
  [['Rank by cost. ', ''], ['Pause first. ', 'new'], ['Done when it fits.\n\n', '']]);
assert.deepEqual(changes('+++ b/S.md\n+new\n+file'), [['new\nfile', 'new'], ['\n\n', '']].map(p => p));
assert.deepEqual(changes('-old words here\n+other words now'), [['old words here', 'gone'], ['other words now', 'new'], ['\n\n', '']]);
console.log('side ok');
