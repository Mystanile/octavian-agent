// What needs you, the jobs that Octavian applies to, and the page where you do a human check. Everything is shown as text, never as HTML.
import { dayName } from './side.js';

const WORDS = ['Nothing', 'One thing', 'Two things', 'Three things', 'Four things', 'Five things', 'Six things', 'Seven things', 'Eight things', 'Nine things'];
export const headline = n => n ? `${WORDS[n] ?? `${n} things`} ${n === 1 ? 'needs' : 'need'} you.` : 'Nothing needs you.';
export const some = names => { const l = [...new Set(names)]; return l.length < 3 ? l.join(' and ') : l.length === 3 ? `${l[0]}, ${l[1]} and ${l[2]}` : `${l[0]}, ${l[1]} and ${l.length - 2} more`; };
const person = from => from.replace(/<.*$/, '').replace(/"/g, '').trim() || from.replace(/[<>]/g, '');

/** What only you can do, the most important first and each kind once: [{ key, title, more, label, to, more_, do }]. */
export function needs(d) {
  const a = d.suite?.apply, mail = d.suite?.mail?.items ?? [], out = [], put = (key, title, more, label, to, at, act) => out.push({ key, title, more, label, to, at, act });
  const open = [...(d.questions ?? []).map(q => q.what), ...(d.asking ?? []).map(q => `Octavian is asking you in ${q.where}`)], notes = d.waiting ?? [];
  if (open.length) put('yesno', open.length === 1 ? 'Octavian needs a yes or no' : `Octavian needs ${open.length} answers`, open[0], 'Look at it', 'waiting');
  const want = (a?.replies ?? []).filter(r => ['interview', 'test', 'offer'].includes(r.kind) && Date.now() - new Date(r.at) < 12096e5);
  for (const r of want) put(`reply ${r.thread}`, `${r.company} wrote back`, `${r.says}. ${r.what}`, 'Read the email', 'mail', { thread: r.thread });
  for (const b of d.broken ?? []) put(`broken ${b.name}`, `${b.name} does not work`, b.bad, 'Open settings', 'settings');
  for (const j of (d.jobs ?? []).filter(j => j.state === 'asks')) put(`job ${j.id} ${j.rounds}`, 'A question about a job you gave him', j.last || j.text, 'Answer', 'today');
  if (a) {
    const of = n => a.waiting.filter(j => j.needs === n), checks = a.on ? of('human') : [], logins = of('login').filter(j => !/Google/.test(j.why));
    if (!a.known) put('basics', 'A few questions about you', 'Answer them once. After that Octavian can apply for jobs.', 'Answer them', 'work', { open: 'basics' });
    else if (a.resume_problem) put('resume', 'Your resume needs a change', `${a.resume_problem}. Until then nothing is sent.`, 'Open Work', 'work', { open: 'papers' });
    else if (a.letters.trained && !a.on) put('start', 'His letters passed', `Five in a row scored ${a.letters.pass} or more. ${a.ready} applications are ready to go.`, 'Start applications', '', null, { do: 'start' });
    if (a.letters.show.length && !a.letters.trained) put('letters', a.letters.show.length === 1 ? 'A letter to score' : `${a.letters.show.length} letters to score`, `${a.letters.row} of ${a.letters.need} in a row passed so far.`, 'Read it', 'work', { open: `letter ${a.letters.show[0].id}` });
    if (checks.length === 1) put(`check ${checks[0].id}`, `A human check at ${checks[0].company}`, /filled in/i.test(checks[0].why) ? 'The form is filled in. Do the check, and Octavian sends it.' : 'The site asks before it shows the form. Do the check, and Octavian does the rest.', 'Open the check', 'check', checks[0]);
    else if (checks.length) put(`checks ${checks.length}`, `${checks.length} human checks`, `At ${some(checks.map(j => j.company))}. Each takes a moment, one after the other.`, 'Open the first', 'check', checks[0]);
    if (a.questions.length) put(`questions ${a.questions.length}`, a.questions.length === 1 ? 'A question from a job form' : `${a.questions.length} questions from job forms`, a.questions[0].q, 'Answer', 'work', { open: 'questions' });
    if (a.known && a.google !== 'in') put('google', 'Sign in with Google once', a.google === 'asked' ? 'The window is open. It closes by itself when you are signed in.' : 'In Octavian’s own browser. After that he signs in to job sites himself.', a.google === 'asked' ? 'Open it again' : 'Sign in', '', null, { do: 'google' });
    if (logins.length) put(`login ${some(logins.map(j => j.company))}`, `Sign in once at ${some(logins.map(j => j.company))}`, 'These have no Google sign-in. Once is enough for all their jobs.', 'Sign in', 'check', logins[0]);
    if (of('transcript').length) put('transcript', 'Your transcript', `${some(of('transcript').map(j => j.company))} asks for it.`, 'Add it', 'work', { open: 'papers' });
    if (a.read_only) put('sheet', 'Let him write in your tracker', `In the sheet, press Share and make ${a.read_only} an Editor.`, 'Open Work', 'work', { part: 'Tracker' });
  }
  const drafts = mail.filter(m => m.kind === 'reply');
  if (drafts.length) put(`drafts ${drafts.map(m => m.thread)}`, drafts.length === 1 ? `A reply to ${person(drafts[0].from)}` : `${drafts.length} replies are written`, drafts.length === 1 ? drafts[0].line : `To ${some(drafts.map(m => person(m.from)))}. Read them and press Send.`, 'Read it', 'mail', { thread: drafts[0].thread });
  if (notes.length) put(`notes ${notes.map(n => n.id)}`, notes.length === 1 ? 'Something he wants to learn' : `${notes.length} things he wants to learn`, notes[0].what, 'Look at it', 'waiting');
  return out;
}

const LATER = 'later', later = () => { try { return JSON.parse(localStorage.getItem(LATER)) ?? {}; } catch { return {}; } };
export const isLater = key => (later()[key] ?? 0) > Date.now();
export function putOff(key, hours = 18) { const all = Object.fromEntries(Object.entries(later()).filter(([, t]) => t > Date.now())); try { localStorage.setItem(LATER, JSON.stringify({ ...all, [key]: Date.now() + hours * 36e5 })); } catch { /* then it comes back sooner */ } }

/** The list of jobs, in the order that matters to you: [{ key, kind, name, role, said, dot, bad, job }]. */
export function rows(a) {
  const of = n => a.waiting.filter(j => j.needs === n), row = (kind, j, said, dot, bad) => ({ key: `${kind} ${j.id ?? j.thread}`, kind, name: j.company, role: j.role, said, dot, bad, job: j });
  const at = t => new Date(t * 1000), when = t => dayName(new Date(t * 1000 - at(t).getTimezoneOffset() * 6e4).toISOString().slice(0, 10), new Date()) === 'Today' ? at(t).toLocaleTimeString('en-CA', { hour: 'numeric', minute: '2-digit' }) : 'later';
  const list = a.replies.filter(r => ['interview', 'test', 'offer'].includes(r.kind)).map(r => row('reply', r, r.says, ''));
  list.push(...a.working.map(j => row('working', j, 'Working on it now', 'sky')), ...a.letters.trained ? [] : a.letters.show.map(j => row('letter', j, 'Letter to score', '')));
  list.push(...of('human').map(j => row('human', j, a.on ? 'A human check' : 'A human check, when it starts', a.on ? '' : 'off')), ...of('login').map(j => row('login', j, 'Sign in once', '')), ...of('look').map(j => row('look', j, 'Look before it goes', '')), ...of('transcript').map(j => row('login', j, 'Needs your transcript', '')));
  if (a.questions.length) list.push({ key: 'questions', kind: 'questions', name: a.questions.length === 1 ? 'A question for you' : `${a.questions.length} questions for you`, role: some(a.questions.flatMap(q => q.for ?? [])), said: 'Answer once', dot: '' });
  list.push(...a.resting.map(j => row('rest', j, j.why ? `${j.why.replace(/\. He tries (again|once).*$/, '')}, again ${when(j.until)}` : `Again ${when(j.until)}`, 'coral', true)), ...a.next.map(j => row('next', j, a.on ? 'Next in line' : 'Ready', 'off')));
  const group = (kind, l, name, role) => l.length && list.push({ key: kind, kind, name: `${l.length} ${name}`, role, said: '', dot: 'off', list: l });
  group('sent', a.sent, 'sent', 'What he answered, for when they ask'); group('failed', a.failed, 'he could not do', 'With the reason'); group('dropped', a.dropped, 'left out', 'Closed, or no match for you');
  list.push({ key: 'papers', kind: 'papers', name: 'What he sends', role: a.transcript ? 'Your resume and transcript' : 'Your resume', said: '', dot: 'off' });
  return list;
}

export function startWork({ get, el, box, button, doer, item, link, say, field, go, refresh, letterText }) {
  const $ = id => document.getElementById(id), app = window.webkit?.messageHandlers?.tell;

  // ---- a human check, or a sign-in: he brings up the page itself, and waits with you
  let watching = 0;
  async function check(job) {
    const panel = $('check'), title = panel.querySelector('h1'), text = panel.querySelector('p'), acts = panel.querySelector('.acts'), mine = ++watching, login = job.needs === 'login';
    const end = () => { if (mine === watching) watching++; document.body.classList.remove('check'); app?.postMessage({ place: 'back' }); refresh(); };
    const show = (a, b, ...more) => { if (title.textContent !== a) { title.textContent = a; title.style.animation = 'none'; title.offsetWidth; title.style.animation = 'rise .6s var(--ease)'; } text.textContent = b; acts.replaceChildren(...more); };
    const skip = button('Skip this job', async () => { try { await get('apply', { do: 'drop', id: job.id }); end(); } catch (e) { text.textContent = e.message; } }, 'pill tall'), back = button('Back to Home', () => { end(); go('home'); }, 'pill tall bare');
    document.body.classList.remove('talk'); document.body.classList.add('check'); dispatchEvent(new CustomEvent('he', { detail: 'working' }));
    show('Getting the page ready.', `Octavian goes to ${job.company} and fills in the form up to the ${login ? 'sign-in' : 'check'}. That can take a few minutes. You can leave this open.`, back);
    let r; try { r = await get('apply', { do: 'show', id: job.id }); } catch (e) { r = { error: e.message }; }
    if (r.gone || r.error) return show('That job is gone.', r.error ?? 'It is no longer in the list, so there is nothing to do.', back);
    let there = false;
    for (;;) {
      await new Promise(f => setTimeout(f, 1200)); if (mine !== watching) return;
      let j; try { j = await get('at', { id: job.id }); } catch { continue; }
      if (mine !== watching) return;
      if (j.seen && !there) { there = true; app?.postMessage({ place: 'left' }); dispatchEvent(new CustomEvent('he', { detail: 'point' })); show(login ? 'Sign in once.' : 'Do this check.\nThat is all.', login ? 'After that he stays signed in, and does all the jobs there. He never sees your password.' : 'Octavian sees the moment you finish. He sends the form and closes the page.', ...login ? [button('I am signed in', async () => { await get('apply', { do: 'go', id: job.id }); done(); }, 'pill tall gold')] : [], skip, back); }
      else if (there && !j.seen && j.state === 'waiting') return show('That page was closed.', 'The job still waits. Nothing was sent.', button('Open it again', () => check(job), 'pill tall gold'), skip, back);
      else if (there && !j.seen || !there && !j.show && !['working', 'ready'].includes(j.state) && j.state !== 'waiting') return done(j);
      else if (!there && j.state === 'waiting' && !j.show && !j.seen) return show('It did not come to that.', `${j.why || 'The page did not open'}. Nothing was sent.`, button('Try again', () => check(job), 'pill tall gold'), skip, back);
    }
    function done(j) {
      if (mine !== watching) return; dispatchEvent(new CustomEvent('he', { detail: 'both' })); app?.postMessage({ place: 'back' });
      show('Thank you.', j?.state === 'dropped' ? 'He leaves this one out.' : 'Octavian goes on from here.'); setTimeout(() => mine === watching && end(), 2600);
    }
  }

  // ---- the Work screen
  const act = (text, body, note, name) => doer(text, note, async () => { const r = await get('apply', body()); if (r.error) throw Error(r.error); if (r.say) say(note, r.say); for (const f of document.querySelectorAll('#main [data-typed]')) delete f.dataset.typed; refresh(); }, name);
  const form = (list, body, name, all, note) => {
    const fields = {}, d = el('div');
    for (const { q, key = q, a = '', options = [], for: who } of list) {
      const label = el('label', q, 'q'), f = field(options.length ? 'select' : 'input', q); f.placeholder = ''; if (options.length) f.append(new Option('Choose', ''), ...options.map(o => new Option(o, o))); f.value = a; fields[key] = f; label.append(f); if (who?.length) label.append(el('small', `For ${some(who)}`)); d.append(label);
    }
    d.append(box('acts', doer(name, note, async () => {
      const empty = Object.values(fields).find(f => !f.value.trim()); if (all && empty) { empty.focus(); throw Error('This answer is still empty. Every one is needed once.'); }
      const r = await get('apply', body(Object.fromEntries(Object.entries(fields).map(([q, f]) => [q, f.value]).filter(([, v]) => v.trim())))); if (r.error) throw Error(r.error);
      for (const f of Object.values(fields)) delete f.dataset.typed; refresh();
    }, 'gold')));
    return d;
  };
  const paper = (name, label, note) => { const f = Object.assign(document.createElement('input'), { type: 'file', accept: 'application/pdf' }); f.onchange = async () => { try { await get.file(`apply/${name}`, f.files[0]); say(note, `${name === 'resume' ? 'The resume' : 'The transcript'} is replaced. The old one is kept.`); refresh(); } catch (e) { say(note, e.message, true); } f.value = ''; }; return box('item', el('p', label), box('acts', button('Choose a PDF', () => f.click())), f); };

  /** Draws the list and the job you opened. Returns a function that takes new data. */
  return { check, applications(where, more) {
    const top = el('div'), list = el('div'), file = box('file glass'), title = el('h1'), note = el('p', '', 'said'); let a, key = '', open = more?.open ?? '', slide = null;
    where.append(top, box('jobs', list, file));
    const letter = j => {
      const out = el('output', '–', 'none'), ticks = box('ticks', ...Array.from({ length: 51 }, () => el('i'))), score = Object.assign(document.createElement('input'), { type: 'range', min: 0, max: 100, value: 50 }), wish = field('input', 'What would make it better?');
      const save = doer('Save the score', note, async () => { const r = await get('apply', { do: 'grade', id: j.id, score: +score.value, note: wish.value }); if (r.error) throw Error(r.error); for (const f of [score, wish]) delete f.dataset.typed; open = ''; key = ''; refresh(); }, 'pill tall gold');
      save.disabled = true; score.setAttribute('aria-label', 'Score out of 100');
      score.oninput = () => { score.dataset.typed = 1; save.disabled = false; out.textContent = score.value; out.className = ''; [...ticks.children].forEach((t, i) => t.classList.toggle('on', i * 2 <= +score.value)); };
      return [j.before && el('p', `Version ${j.round}. The last one got ${j.before.score}${j.before.note ? `: “${j.before.note}”` : '.'}`, 'dim'), box('sheet', ...letterText(j.letter)), box('score', out, box('scale', ticks, box('marks', el('small', '0'), el('small', '50'), el('small', '90'), el('small', '100')), score)), box('speak', wish, save)];
    };
    const drop = j => act('Skip this job', () => ({ do: 'drop', id: j.id }), note), back = (j, name = 'Try again') => act(name, () => ({ do: 'back', id: j.id }), note);
    const shows = { reply: j => [el('p', j.what), box('acts', button('Read the email', () => go('mail', { thread: j.thread }), 'gold'))],
      working: j => [el('p', 'Octavian is on this page now. He reads it, fills it in and checks every answer before it goes.')],
      letter, human: j => [el('p', a.on ? j.why === 'The site wants to know that you are human' ? 'The site asks whether you are human before it shows the form. Do the check, and Octavian does the rest.' : 'The form is filled in. Do the check, and Octavian sends it.' : 'This site asks whether you are human. Applications are paused, so it can wait. Octavian asks you when he gets there.'), box('acts', button('Open the check', () => check(j), 'gold'), drop(j))],
      login: j => j.needs === 'transcript' ? [paper('transcript', 'They ask for your transcript.', note), box('acts', drop(j))] : [el('p', /Google/.test(j.why) ? 'Sign in with Google once, in Octavian’s own browser.' : `${j.company} has its own accounts. Sign in once, and Octavian does all the jobs there. He never sees your password.`), box('acts', button('Sign in', () => check(j), 'gold'), drop(j))],
      look: j => [el('p', j.why), box('acts', button('Show me', () => check(j)), act('It is right, send it', () => ({ do: 'go', id: j.id }), note, 'gold'), drop(j))],
      questions: () => [el('p', 'He uses each answer from now on. Skip what you do not know yet.'), form(a.questions, answers => ({ do: 'answer', answers }), 'Save the answers', false, note)],
      basics: () => [el('p', 'He uses these word for word, so make sure they are true. Never put a password here.'), form(a.basics, answers => ({ do: 'basics', answers }), 'Save and start', true, note)],
      rest: j => [el('p', `${j.why}. Your answers are saved, and you do not have to do anything.`), box('acts', back(j, 'Try now'), drop(j))], next: j => [el('p', a.on ? 'Its turn comes by itself.' : 'It waits until you start applications.'), box('acts', drop(j))],
      papers: () => [a.resume_problem && el('p', `Nothing is sent with this resume: ${a.resume_problem}.`, 'bad'), paper('resume', a.resume ? 'Resume. He has one.' : 'Resume. He has none yet.', note), paper('transcript', a.transcript ? 'Transcript. He has one.' : 'Transcript. He has none yet.', note)] };
    const many = r => [box('list', ...r.list.map(j => { const one = item(`${j.company}, ${j.role}`, j.why, ...r.kind === 'sent' ? [] : [back(j, r.kind === 'dropped' ? 'Bring back' : 'Try again')], link('Posting', j.link)); if (j.gave?.length) { const x = el('details'); x.append(el('summary', 'What he answered'), ...j.gave.map(([q, g]) => item(q, g))); const d = el('div'); d.append(one, x); return d; } return one; }))];
    function draw() {
      const rowsNow = a.known ? rows(a) : [{ key: 'basics', kind: 'basics', name: 'A few questions about you', role: 'Once, and then never again', said: '', dot: '' }], at = rowsNow.find(r => r.key === open) ?? rowsNow.find(r => !['papers'].includes(r.key)) ?? rowsNow[0]; open = at.key;
      const left = a.letters.need - a.letters.row;
      title.textContent = !a.known ? 'Answer these once, and it starts.' : !a.letters.trained ? `${['No', 'One', 'Two', 'Three', 'Four', 'Five'][left] ?? left} more ${left === 1 ? 'letter' : 'letters'} at ${a.letters.pass}, and it starts.` : !a.on ? 'The letters passed. Start when you like.' : a.working[0] ? `Applying at ${a.working[0].company}.` : `${a.sent.length} sent, ${a.ready} to go.`;
      top.replaceChildren(title, box('beads', ...Array.from({ length: a.letters.need }, (_, i) => box(a.beads[i] === undefined ? 'bead' : 'bead full', a.beads[i] ?? '')), el('p', a.letters.trained ? `Five first drafts in a row passed. ${a.on ? `${a.sent.length} sent so far.` : `${a.ready} are ready.`}` : a.letters.show.length ? `${a.letters.row} in a row. Five in a row turns applications on.` : a.letters.left ? 'He is writing the next letter. It shows up here by itself.' : 'No job is left to write for. He goes on when he finds new ones.'), a.known && act(a.on ? 'Pause' : 'Start applications', () => ({ do: a.on ? 'pause' : 'start' }), note, `pill tall${a.on ? '' : ' gold'}`)));
      list.replaceChildren(...rowsNow.map(r => { const b = button('', () => { if (file.querySelector('[data-typed]')) return say(note, 'Save this first, or clear what you wrote.', true); open = r.key; say(note, ''); draw(); }, r.key === open ? 'job at' : 'job'), d = el('div'); d.append(el('b', r.name), el('small', r.role ?? '')); b.append(el('i', '', `dot ${r.dot}`), d, el('small', r.said, r.bad ? 'bad' : '')); return b; }));
      const j = at.job, h = el('div'); h.append(el('h2', at.name), el('p', at.role ?? ''));
      file.replaceChildren(box('head', h, j?.link && link('Read the posting', j.link)), ...(at.list ? many(at) : shows[at.kind](j)).filter(Boolean), note); file.querySelector('.head a')?.classList.add('pill');
      if (slide !== open) { slide = open; for (const x of file.children) { x.style.animation = 'none'; x.offsetWidth; x.style.animation = 'rise .5s var(--ease)'; } }
    }
    return d => { a = d.suite?.apply; if (!a) return; const now = JSON.stringify(a); if (now === key || file.querySelector('[data-typed]')) return; key = now; draw(); };
  } };
}
