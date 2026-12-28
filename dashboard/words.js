// Turns a tool name into what he is doing, in plain words.
const file = p => p.split('/').filter(Boolean).pop() ?? '';
const notes = p => /\/Brain\b/.test(p);
const short = (s, n = 60) => s.length > n ? s.slice(0, n - 1).trimEnd() + '…' : s;
const site = u => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch { return ''; } };
const query = q => q.replace(/\b(site|inurl|intitle|filetype):\S+/g, '').replace(/\s+/g, ' ').trim();     // search codes mean nothing to a person
const about = (verb, thing) => thing ? `${verb} ${short(thing)}` : verb.replace(/ (for|about|on|at)$/, '');

const COMMANDS = [       // his own scripts, by what they are for
  [/critic\.py/, 'Getting a second opinion'], [/promises\.py|promises\.md/, 'Checking your promises'],
  [/morning_brief\.py/, 'Checking your calendar and email'],
  [/code_task\.py/, 'Working on a coding task'],
];
const DOING = {
  read_file: p => about(notes(p) ? 'Reading your note' : 'Reading', file(p)),
  search_files: p => about('Searching your files for', p),
  write_file: p => about('Writing', file(p)),
  patch: p => about('Editing', file(p)),
  terminal: p => COMMANDS.find(([is]) => is.test(p))?.[1] ?? 'Running a command',
  process_manage: () => 'Checking a running command',
  execute_code: () => 'Running some code',
  web_search: p => about('Searching the web for', query(p)),
  web_extract: p => about('Reading a web page at', site(p)),
  session_search: p => about('Looking through past chats for', p),
  memory: () => 'Updating his memory',
  skill_view: p => about('Reading his instructions for', p),
  skills_list: () => 'Looking through his skills',
  skill_manage: () => 'Updating his skills',
  todo_list: () => 'Planning the steps',
  delegate_task: () => 'Giving part of this to a helper',
  cronjob_manage: () => 'Looking at his schedule',
  vision_analyze: () => 'Looking at a picture',
  video_analyze: () => 'Watching a video',
  image_generate: () => 'Making a picture',
  computer_use: () => 'Using your Mac',
};
export function doing(tool, preview = '') {
  if (tool.startsWith('browser_')) return 'Using the browser';
  return DOING[tool]?.(preview ?? '') ?? `Using ${tool.replaceAll('_', ' ')}`;
}

// What to read out loud: no links, source numbers or symbols.
export function speakable(text) {
  return text.replace(/\n\s*Sources?:[\s\S]*$/i, '').replace(/https?:\/\/\S+/g, '').replace(/\[\d+\]/g, '')
    .replace(/\b(?:C|CA|CAD ?)\$ ?([\d,.]*\d)/g, '$1 Canadian dollars').replace(/\bUS\$ ?([\d,.]*\d)/g, '$1 US dollars')
    .replace(/[*_`#>|]+/g, ' ').replace(/^\s*[-•]\s+/gm, '').replace(/\s+/g, ' ').trim();
}

// Cuts a reply into sentences while it is still arriving. Returns [complete sentences, the rest].
export function sentences(text) {
  const done = [];
  let from = 0;
  for (const m of text.matchAll(/([.!?…]["'”’)\]]*)(?=\s)|\n+/g)) {
    const end = m.index + (m[1]?.length ?? 0), piece = text.slice(from, end);
    if (m[1] && (piece.trim().length < 12 || /\b(?:e\.g|i\.e|Mr|Mrs|Ms|Dr|St|vs|etc|[A-Z])\.$/.test(piece))) continue;   // too short, or not an end
    if (piece.trim()) done.push(piece.trim());
    from = m.index + m[0].length;
  }
  return [done, text.slice(from)];
}

// The gestures that fit a sentence, when (0 is its start and 1 its end), how long to hold them in seconds, and for a count how many arms.
const NUMBERS = { two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, 2: 2, 3: 3, 4: 4, 5: 5, 6: 6, 7: 7, 8: 8 };
const GESTURES = [
  [/\b(two|three|four|five|six|seven|eight|(?<![\d.,:$])[2-8](?![\d.,:%]|\s*(?:am|pm)\b))(?= [a-z])/gi, 'count', 1.2],
  [/\b(on the other hand|but|however|instead|although|then again|the other)\b/gi, 'other', 1.1],
  [/(?<=^|[.!?;] )no\b|\b(not at all|none|nothing|never|not one|do not|don't|cannot|can't|won't)\b/gi, 'no', 1.2],
  [/\b(everything|all of|altogether|the whole|both|either|who knows|no idea)\b/gi, 'both', 1.2],
  [/\b(big|bigger|biggest|huge|large|largest|wide|enormous|a lot|most|far more|hours)\b/gi, 'big', 1.0],
  [/\b(small|smaller|smallest|tiny|little|short|only|just one|a bit|barely|minutes?)\b/gi, 'small', 1.0],
  [/\b(the point is|here is|here's|must|right now|remember|you said|exactly|first|now)\b/gi, 'point', 1.4],
];
export function gestures(sentence) {
  const found = GESTURES.flatMap(([is, name, hold]) => [...sentence.matchAll(is)].map(m => ({ at: m.index / sentence.length, name, hold, ...name === 'count' && { n: NUMBERS[m[1].toLowerCase()] } }))).sort((a, b) => a.at - b.at);
  if (sentence.length > 25 && !(found[0]?.at * sentence.length < 12)) found.unshift({ at: 0, name: 'offer', hold: 1 });
  const out = [];
  for (const g of found) if (!out.length || (g.at - out.at(-1).at) * sentence.length > 14 && g.name !== out.at(-1).name) out.push(g);      // time to finish one before the next, and never the same twice in a row
  return out;
}

// Is he bringing up a promise that is late? Then the orb turns red. It needs a real late promise and words about it:
// its number, or at least two of its own words (all of them, if it has fewer).
const keywords = s => new Set((s.toLowerCase().match(/[a-z0-9]{4,}/g) ?? []).filter(w => !/^(with|that|this|from|have|will|your|line|them|then|they|what|when|about|before|after|into)$/.test(w)));
export function callsOut(text, late) {
  const said = keywords(text);
  return late.some(p => {
    if (new RegExp(`(#|promise |number )${p.n}\\b`, 'i').test(text)) return true;
    const its = [...keywords(p.text)], hits = its.filter(w => said.has(w)).length;
    return hits > 0 && hits >= Math.min(2, its.length);
  });
}

// Did you ask him to look at your screen? Only a clear request counts.
export const wantsLook = text => /\b(look at|see|check|read) (this|my screen|the screen|what'?s on my screen)\b(?! (on|in|at) (the web|google))|\bon my screen\b/i.test(text) && !/\b(don'?t|do not|never|stop)\b[^.!?]*\b(look|see|check|read)/i.test(text);

// Did you ask him to do something on your screen? Then the floating bar opens. A question about what is there is only a look.
export const wantsHands = text => !/\b(don'?t|do not|never|stop)\b/i.test(text) && !/^\W*(what|why|how|who|when|is|are|was|did|do you|tell me)\b/i.test(text) && !/^\W*(i|he|she|we|they|it|my|the|there|someone)\b(?!.{0,3}\b(want|need|would like|like) (you|octavian)\b)/i.test(text) && (
  /\b(take over|control) (my|the) (screen|mouse|mac|computer)\b|\b(work|do (this|that|it)|help me) on my (screen|mac|computer)\b|\bshow me where to\b/i.test(text) ||
  /\b(click|press|type|scroll|drag|fill (in|out)|open|close|move|draw|circle|point (at|to)|change|select)\b.*\bon my (screen|mac|computer)\b/i.test(text) ||
  /^\W*((ok|okay|hey|octavian|please|now|then|can you|could you|would you|will you)\W+)*(click|press(?! (release|coverage|kit|conference|statement))|scroll|drag)\b.*\bfor me\b/i.test(text));

// Did you say his name first? Returns what came after it ('' for only the name), or null. Speech recognition spells the name in several ways.
export function called(text) {
  const m = text.match(/^\W*(?:(?:hey|hay|hi|ok|okay|yo)\W+)(?:o[ck]+t[ao]v\w*|act[ao]v[iy]an)\b\W*([\s\S]*)$/i);
  return m ? m[1].trim() : null;
}
