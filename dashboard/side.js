// The quiet lines beside the orb. Each opens when you click it. Everything is shown as text, never as HTML.
const $ = id => document.getElementById(id);
const el = (tag, text = '', name = '') => Object.assign(document.createElement(tag), { textContent: text, className: name });
const two = n => String(n).padStart(2, '0');
export const isoDay = d => `${d.getFullYear()}-${two(d.getMonth() + 1)}-${two(d.getDate())}`;
const clock = d => `${two(d.getHours())}:${two(d.getMinutes())}`;

export function dayName(iso, now) {
  const days = Math.round((new Date(`${iso}T12:00`) - new Date(`${isoDay(now)}T12:00`)) / 864e5);
  if (Math.abs(days) < 2) return ['Yesterday', 'Today', 'Tomorrow'][days + 1];
  return new Date(`${iso}T12:00`).toLocaleDateString('en-CA', days > 0 && days < 7 ? { weekday: 'long' } : { month: 'short', day: 'numeric' });
}
export function dueIn(days) {
  if (days < 0) return days === -1 ? '1 day late' : `${-days} days late`;
  return days === 0 ? 'due today' : days === 1 ? 'due tomorrow' : `due in ${days} days`;
}
// Where an event is: over, now, or still to come. One that ends after midnight ends "before" it starts.
export function phase(e, now) {
  const today = isoDay(now), t = clock(now);
  if (e.day !== today) return e.day < today ? 'over' : 'later';
  if (!e.from) return 'all day';
  if (t < e.from) return 'later';
  return t < e.to || e.to < e.from ? 'now' : 'over';
}
export function todayLine(events, now) {
  if (!events) return 'reading your calendars';
  const timed = events.filter(e => e.day === isoDay(now) && e.from), on = timed.find(e => phase(e, now) === 'now'), next = timed.find(e => phase(e, now) === 'later');
  if (on) return `${on.title}, until ${on.to}`;
  if (next) return `${next.from} ${next.title}`;
  return events.some(e => phase(e, now) === 'all day') ? events.find(e => phase(e, now) === 'all day').title : timed.length ? 'nothing else today' : 'nothing today';
}

// Turns a list of changed lines into pieces to read: [text, 'new' | 'gone' | '']. In a rewritten line only the words that differ are marked.
export function changes(diff) {
  const lines = diff.split('\n').filter(l => !/^(## op |--- |\+\+\+ |@@|\\ No newline)/.test(l)), out = [];
  for (let i = 0; i < lines.length; i++) {
    const gone = [], fresh = [];
    while (lines[i]?.[0] === '-') gone.push(lines[i++].slice(1));
    while (lines[i]?.[0] === '+') fresh.push(lines[i++].slice(1));
    if (!gone.length && !fresh.length) continue;                       // unchanged lines around it
    i--;
    const a = gone.join('\n').split(/(?<=\s)/), b = fresh.join('\n').split(/(?<=\s)/);
    let from = 0, end = 0;
    while (from < Math.min(a.length, b.length) && a[from] === b[from]) from++;
    while (end < Math.min(a.length, b.length) - from && a.at(-1 - end) === b.at(-1 - end)) end++;
    const cut = (l, x, y) => l.slice(x, y).join('');
    out.push([cut(b, 0, from), ''], [cut(a, from, a.length - end), 'gone'], [cut(b, from, b.length - end), 'new'], [`${cut(b, b.length - end)}\n\n`, '']);
  }
  return out.filter(p => p[0]);
}

export function startSide(get, chat, seen = () => {}) {
  let shown = {}, busy = false;
  const fill = (id, line, rows, data, warm = false) => {
    const box = $(id), key = JSON.stringify([line, data]);
    box.querySelector('summary span').textContent = line;
    box.classList.toggle('warm', warm);
    if (shown[id] === key) return;                       // leave it alone while you read it
    shown[id] = key;
    box.querySelector('div').replaceChildren(...rows());
  };
  const row = (main, small, name = '') => { const p = el('p', '', name); p.append(el('span', main)); if (small) p.append(el('small', small)); return p; };
  const button = (text, act) => { const b = el('button', text); b.type = 'button'; b.onclick = act; return b; };

  function today({ events, problems }, now) {
    fill('today', todayLine(events, now), () => {
      const out = [];
      let day;
      for (const e of events ?? []) {
        if (e.day !== day) out.push(el('h3', dayName(day = e.day, now)));
        out.push(row(e.title, [e.from ? `${e.from} to ${e.to}` : 'all day', e.place].filter(Boolean).join(', '), { over: 'over', now: 'on' }[phase(e, now)]));
      }
      if (events && !events.length) out.push(row('Nothing in the next three days.'));
      for (const p of problems) out.push(row(p[0].toUpperCase() + p.slice(1), 'What you see may be out of date.', 'bad'));
      return out;
    }, [events, problems, events?.map(e => phase(e, now))]);
  }

  function promises(list) {
    const late = list.filter(p => p.days < 0);
    fill('promises', late.length ? `${late.length} late` : list.length ? `${list[0].text}, ${dueIn(list[0].days)}` : 'none open', () => list.length ? list.map(p => {
      const d = row(p.text, `${dueIn(p.days)}, said ${dayName(p.said, new Date()).replace(/^[YT]o?\w*day$/, w => w.toLowerCase())}${p.slipped ? `, slipped ${p.slipped} ${p.slipped === 1 ? 'time' : 'times'}` : ''}`, p.days < 0 ? 'late' : '');
      const acts = el('div', '', 'acts');
      // The last two only put words in the box, so he can argue.
      const did = button('Done', async () => { did.disabled = true; try { await get('promise', { do: 'done', n: p.n }); refresh(); } catch (e) { did.disabled = false; did.textContent = e.message; } });
      acts.append(did, button('Tell him about it', () => chat.draft(`I finished promise #${p.n}, "${p.text}".`)), button('Move it', () => chat.draft(`Move promise #${p.n}, "${p.text}", to `)));
      d.append(acts);
      return d;
    }) : [row('Tell him what you will do and by when, and he will hold you to it.')], list, late.length > 0);
    chat.overdue(late);
  }

  function waiting(list, asking, open) {
    const count = list.length + asking.length + open.length;
    $('waiting').hidden = !count;
    fill('waiting', open.length ? open[0].what : asking.length ? `He is asking you in ${asking[0].where}` : count === 1 ? list[0].what : `${count} things need a yes or no`, () => [...open.map(q => {
      const d = row(q.what, '', 'on'), acts = el('div', '', 'acts'), said = el('small');
      if (q.text) d.append(el('pre', q.text));
      const settle = choice => async () => {
        for (const b of acts.children) b.disabled = true;
        try { await get(`settle/${encodeURIComponent(q.id)}`, { choice }); refresh(); } catch (e) { said.textContent = e.message; for (const b of acts.children) b.disabled = false; }
      };
      acts.append(button(q.kind === 'mail' ? 'Yes, send it' : 'Yes, once', settle('yes')), button('No', settle('no'))); d.append(acts, said);
      return d;
    }), ...asking.map(q => {
      const p = row(`He is waiting for your answer in ${q.where}. It closes by itself after a while.`, '', 'on');
      if (q.command) p.append(el('pre', q.command));
      if (q.where === 'Discord') p.append(Object.assign(el('a', 'Open Discord'), { href: 'https://discord.com/channels/@me', target: '_blank', rel: 'noopener noreferrer' }));
      return p;
    }), ...list.map(w => {
      const d = el('details'), s = el('summary', w.what), pre = el('pre', 'One moment'), acts = el('div', '', 'acts');
      d.append(s, pre, acts);
      const answer = choice => async () => {
        for (const b of acts.children) b.disabled = true;
        try {
          const r = await get(`decide/${w.kind}/${w.id}`, { choice });
          if (r.gone || r.ok) return refresh();
          pre.textContent = r.text;
        } catch (e) { pre.textContent = e.message; }
        for (const b of acts.children) b.disabled = false;
      };
      d.ontoggle = async () => {                          // the buttons come with the change, so you always see what you agree to
        if (!d.open || acts.children.length) return;
        try {
          const { text, gone } = await get(`pending/${w.kind}/${w.id}`);
          if (gone) return refresh();
          const stuck = /^\(patch would fail/m.test(text);
          const parts = changes(text);
          if (stuck || !parts.length) pre.textContent = stuck ? 'This change no longer fits. The text it wanted to replace is not there any more, so it can only be cleared.' : text.replace(/^## op .*\n+/gm, '');
          else pre.replaceChildren(...parts.map(([t, kind]) => el({ new: 'ins', gone: 'del' }[kind] ?? 'span', t)));
          acts.append(...stuck ? [button('Clear it', answer('no'))] : [button('Yes, do it', answer('yes')), button('No', answer('no'))]);
        } catch (e) { pre.textContent = e.message; }
      };
      return d;
    })], [list, asking, open], asking.length + open.length > 0);
  }

  const typing = id => $(id).querySelector('[data-typed]');      // you are writing there: leave it alone
  const writer = (label, value, rows = 3) => { const t = Object.assign(document.createElement('textarea'), { value, rows }); t.setAttribute('aria-label', label); t.oninput = () => { t.value === value ? delete t.dataset.typed : t.dataset.typed = 1; }; return t; };
  function jobs(list) {
    if (typing('jobs')) return;
    const now = list.filter(j => ['working', 'waiting'].includes(j.state)), asks = list.filter(j => j.state === 'asks'), NAMES = { working: 'working on it', waiting: 'starts soon', asks: 'asks you something', done: 'done', failed: 'did not work', stopped: 'stopped' };
    const act = (path, body, said) => async () => { try { const r = await get(path, body()); if (r.error) { said.textContent = r.error; return; } for (const t of $('jobs').querySelectorAll('[data-typed]')) delete t.dataset.typed; shown.jobs = ''; refresh(); } catch (e) { said.textContent = e.message; } };
    fill('jobs', asks.length ? 'He asks you something' : now.length ? now[0].text : list[0] ? `${NAMES[list[0].state]}: ${list[0].text}` : 'nothing running', () => {
      const t = writer('A big task for him', ''), said = el('small'), first = el('div', '', 'acts');
      t.placeholder = 'A big task. He keeps at it until it is done.';
      first.append(button('Start', act('job', () => ({ text: t.value }), said)));
      return [t, first, said, ...list.map(j => {
        const d = el('details'), acts = el('div', '', 'acts'), note = el('small'), body = el('p', j.last || (j.state === 'working' ? 'He is on it.' : ''));
        d.open = j.state === 'asks';
        d.append(el('summary', j.text.slice(0, 160)), el('small', `${NAMES[j.state]}${j.rounds > 1 ? `, turn ${j.rounds}` : ''}`), body);
        if (['working', 'waiting'].includes(j.state)) acts.append(button('Stop', act(`job/${j.id}`, () => ({ do: 'stop' }), note)));
        else {
          const more = writer('Your answer', '', 2); more.placeholder = j.state === 'asks' ? 'Your answer' : 'Anything more?'; d.append(more);
          acts.append(button(j.state === 'asks' ? 'Answer' : 'Go on', act(`job/${j.id}`, () => ({ do: 'say', text: more.value }), note)), button('Clear', act(`job/${j.id}`, () => ({ do: 'clear' }), note)));
        }
        d.append(acts, note);
        return d;
      })];
    }, list, asks.length > 0);
  }

  function memory(list) {
    if (typing('memory')) return;
    fill('memory', list.length ? `${list.length} ${list.length === 1 ? 'thing' : 'things'} he keeps` : 'nothing yet', () => [el('small', 'What he saved about you. Change it or delete it. New things he wants to keep show on the home page. Your own notes are in Obsidian.'), ...list.map(m => {
      const d = el('details'), t = writer('What he remembers', m.text), acts = el('div', '', 'acts'), said = el('small');
      const put = text => async () => { try { await get('memory', { where: m.where, old: m.text, new: text() }); delete t.dataset.typed; shown.memory = ''; refresh(); } catch (e) { said.textContent = e.message; } };
      acts.append(button('Save', put(() => t.value)), button('Delete', put(() => '')));
      d.append(el('summary', m.text.replace(' (from Octavian)', '')), t, acts, said);
      return d;
    })], list);
  }

  function recent({ recent: list, coding, next, problems }, now) {
    const when = at => `${dayName(at.slice(0, 10), now)} ${at.slice(11, 16)}`;
    const bad = coding.find(c => c.bad), top = list[0];
    fill('recent', problems.length ? 'some of it could not be read' : bad ? `${bad.name} failed` : top ? top.text : 'nothing yet', () => [
      ...problems.map(p => row(p, '', 'bad')),
      ...coding.length ? [el('h3', 'Coding')] : [],
      ...coding.map(c => { const d = el('details'); d.append(el('summary', `${c.name}, ${c.state}`, c.bad ? 'bad' : ''), el('pre', c.says)); return d; }),
      ...list.length ? [el('h3', 'Done lately')] : [],
      ...list.map(i => { const p = row(i.text + (i.times ? `, ${i.times} times` : ''), when(i.at), i.bad ? 'bad' : ''); if (i.why) p.title = i.why; return p; }),
      ...next.length ? [el('h3', 'Coming up')] : [],
      ...[...next].sort((a, b) => a.at < b.at ? -1 : 1).map(n => row(n.name, n.often ? 'every few minutes' : when(n.at))),
    ], [list, coding, next.map(n => n.often ? n.name : n), problems, isoDay(now)]);
  }

  const people = from => from.replace(/<.*$/, '').replace(/"/g, '').trim() || from.replace(/[<>]/g, '');
  function projects({ list, problem }, now) {
    const failed = list.find(p => p.failed), when = p => dayName(isoDay(new Date(p.at)), now).toLowerCase();
    fill('projects', failed ? `${failed.name}: checks failed` : list[0] ? `${list[0].name}, ${when(list[0])}` : problem ? 'could not be read' : 'nothing lately', () => [...problem ? [row(problem, '', 'bad')] : [], ...list.map(p => {
      const d = row(p.name, `${p.last} (${p.branch}, ${when(p)})`, p.failed ? 'bad' : '');
      for (const t of [p.failed && 'The last checks failed', p.pulls.length && `Waiting to merge: ${p.pulls.join(', ')}`, p.issues && `${p.issues} open ${p.issues === 1 ? 'issue' : 'issues'}`, p.branches.length > 1 && `Also moving: ${p.branches.filter(b => b !== p.branch).join(', ')}`].filter(Boolean)) d.append(el('br'), el('small', t));
      const acts = el('div', '', 'acts');
      acts.append(button('What next?', () => chat.draft(`Look at my notes on ${p.name} and its latest commits on ${p.branch}. What is stuck, and what should I do next?`)));
      d.append(acts);
      return d;
    })], [list, problem, isoDay(now)]);
  }

  function school(list, mails, now) {
    $('school').hidden = !list.length && !mails.length;
    const begin = list.filter(s => s.start <= isoDay(now));
    fill('school', begin[0] ? `Start: ${begin[0].title}` : list[0] ? `${list[0].title}, ${dueIn(list[0].days)}` : mails[0]?.line ?? '', () => [...list.map(s => {
      const d = row(s.title, `${dueIn(s.days)}, start ${dayName(s.start, now).replace(/^(To|Yes)/, w => w.toLowerCase())}`, s.start <= isoDay(now) ? 'on' : ''), acts = el('div', '', 'acts'), said = el('small');
      acts.append(button('Block time', async () => { try { said.textContent = (await get('plan', { title: s.title, due: s.due })).text; } catch (e) { said.textContent = e.message; } }));
      d.append(acts, said);
      return d;
    }), ...fromMail(mails)], [list, mails, isoDay(now)]);
  }
  const fromMail = l => l.length ? [el('h3', 'From your mail'), ...l.map(m => row(m.line, people(m.from)))] : [];

  function adder(what) {
    const label = el('label', '', 'acts'), input = Object.assign(document.createElement('input'), { type: 'file', accept: '.csv,text/csv' }), said = el('small', what), b = button('Add a file', () => input.click());
    input.onchange = async () => {
      try { const r = await get('file', { text: await input.files[0].text() }); said.textContent = r.error ?? r.text; if (r.text) setTimeout(refresh, 2500); } catch (e) { said.textContent = e.message; }
      input.value = '';
    };
    const box = el('div'); label.append(b, input); box.append(label, said);
    return box;
  }
  function career(c, mails, now) {
    const yours = [];
    for (const t of c?.todo.filter(t => t.yours) ?? []) {                  // one line for each company
      const same = yours.find(y => y.company === t.company);
      if (same) same.role = `${same.count = (same.count ?? 1) + 1} roles`; else yours.push({ ...t });
    }
    const soon = c?.todo.filter(t => !t.yours) ?? [];
    const job = t => row(`${t.company}, ${t.role}`, [t.due && `due ${dayName(t.due, now)}`, t.status, t.next].filter(Boolean).join(', '));
    const old = c && (Date.now() / 1000 - c.read) / 86400;
    const news = mails.find(m => m.kind !== 'know');
    fill('career', news?.line ?? (yours.length ? `${yours.length} ${yours.length === 1 ? 'company waits' : 'companies wait'} for you` : mails[0] ? mails[0].line : soon[0] ? `${soon[0].company}, due ${dayName(soon[0].due, now)}` : c ? `${c.counts.applied ?? 0} applied, nothing due` : 'no news'), () => [...yours.length ? [el('h3', 'Waits for you'), ...yours.map(job)] : [], ...fromMail(mails), ...soon.length ? [el('h3', 'Coming up'), ...soon.map(job)] : [],
      ...c ? [el('h3', 'So far'), row(`${c.total} rows in the tracker`, Object.entries(c.counts).map(([k, n]) => `${n} ${k}`).join(', '))] : [],
      ...c?.problem ? [row('Your tracker sheet could not be read just now', 'This is the last copy.', 'bad')] : [],
      c?.live ? el('small', 'Read from your sheet every half hour.') : adder(c ? `The tracker is from ${old < 1 ? 'today' : `${Math.round(old)} days ago`}.` : 'Download your tracker sheet as CSV and add it, and he will watch the deadlines.')], [c, mails, isoDay(now)]);
  }
  const dollars = c => (c / 100).toLocaleString('en-CA', { style: 'currency', currency: 'CAD' });
  function money(m, mails, now) {
    fill('money', m ? `${dollars(m.month)} this month` : mails[0]?.line ?? 'no statements yet', () => [...m ? [row(`${dollars(m.month)} this month`, `${dollars(m.before)} by this day last month. Newest payment ${dayName(m.newest, now).toLowerCase()}.`), ...m.top.map(t => row(t.what, dollars(t.cents)))] : [], ...fromMail(mails),
      adder('Add a statement from your bank as CSV. It stays on this Mac, unless you ask him about your money.')], [m, mails, isoDay(now)]);
  }

  function apply(a) {
    const tell = (body, said, fields) => async () => {
      const empty = Object.values(fields ?? {}).find(f => !f.value.trim());
      if (empty) { said.textContent = 'Fill in every answer. This is the first empty one.'; empty.focus(); empty.scrollIntoView({ block: 'center' }); return; }
      try { const r = await get('apply', body()); if (r.error || r.say) said.textContent = r.error ?? r.say; else { document.activeElement?.blur(); shown.apply = ''; refresh(); } } catch (e) { said.textContent = e.message; }
    };
    const ask = (list, send, name, some) => {      // questions with a box or a list, and one button. some: the empty ones may wait
      const box = el('div'), said = el('p'), fields = {};
      for (const { q, key = q, a = '', options = [], for: who } of list) {
        const label = el('label', q, 'q'), f = document.createElement(options.length ? 'select' : 'input');
        if (options.length) f.append(new Option('Choose', ''), ...options.map(o => new Option(o, o)));
        f.value = a; f.oninput = () => { f.dataset.typed = 1; }; fields[key] = f; label.append(f); if (who) label.append(el('small', `For ${who.join(', ')}`)); box.append(label);
      }
      const acts = el('div', '', 'acts');
      acts.append(button(name, tell(() => send(Object.fromEntries(Object.entries(fields).map(([q, f]) => [q, f.value]).filter(([, v]) => !some || v.trim()))), said, some ? undefined : fields)));
      box.append(acts, said);
      return box;
    };
    const paper = (name, label) => {
      const box = el('div', label, 'q'), f = Object.assign(document.createElement('input'), { type: 'file', accept: 'application/pdf' }), said = el('small');
      f.onchange = async () => { try { await get.file(`apply/${name}`, f.files[0]); shown.apply = ''; refresh(); } catch (e) { said.textContent = e.message; } }; const acts = el('div', '', 'acts'); acts.append(button('Choose the PDF', () => f.click())); box.append(f, acts, said); return box;
    };
    const wait = j => {
      const d = row(`${j.company}, ${j.role}`, [j.due && `Due ${dayName(j.due, new Date()).replace(/^(To|Yes)/, w => w.toLowerCase())}`, j.needs === 'look' && j.why].filter(Boolean).join('. ')), acts = el('div', '', 'acts'), said = el('small');
      if (j.needs === 'transcript') d.append(paper('transcript', 'Transcript, as a PDF'));
      else if (!['answers', 'letter'].includes(j.needs)) acts.append(button('Show me', tell(() => ({ do: 'show', id: j.id }), said)), button('Done, go on', tell(() => ({ do: 'go', id: j.id }), said)));
      acts.append(button('Drop it', tell(() => ({ do: 'drop', id: j.id }), said)));
      const box = el('div', '', 'item'); box.append(d, acts, said);
      return box;
    };
    const folded = (name, parts) => { const d = el('details'); d.append(el('summary', name), ...parts); return d; };
    const over = (name, list, act, label) => { const d = el('details'); d.append(el('summary', `${list.length} ${name}`), ...list.map(j => { const p = row(`${j.company}, ${j.role}`, j.why), acts = el('div', '', 'acts'), said = el('small'); if (j.gave?.length) p.append(folded('What he answered', j.gave.map(([q, g]) => row(q, g)))); if (act) acts.append(button(label, tell(() => ({ do: act, id: j.id }), said))); acts.append(Object.assign(el('a', 'Open'), { href: j.link, target: '_blank', rel: 'noopener noreferrer' })); p.append(acts, said); return p; })); return d; };
    const todo = () => {                         // what only you can do: the quick things first, each thing once
      const of = (...n) => a.waiting.filter(j => n.includes(j.needs)), letters = of('letter'), full = of('human').filter(j => /filled in/i.test(j.why)), rest = of('human').filter(j => !full.includes(j));
      const part = (name, why, list) => list.length ? [el('h3', name), ...why ? [el('p', why)] : [], ...list] : [];
      const stuck = of('look'), asks = of('answers');
      const answer = r => row([r.company, r.role].filter(Boolean).join(', '), `${r.says}, ${dayName(r.at.slice(0, 10), new Date()).replace(/^(To|Yes)/, w => w.toLowerCase())}. ${r.what}`), hot = a.replies.filter(r => ['interview', 'test', 'offer'].includes(r.kind)), cold = a.replies.filter(r => !hot.includes(r));
      return [
        ...part('They want to talk to you', '', hot.map(answer)),
        ...cold.length ? [folded(`${cold.length} ${hot.length ? 'other ' : ''}${cold.length === 1 ? 'reply' : 'replies'}`, cold.map(answer))] : [],
        ...a.read_only ? part('Let him write in your tracker', `In the sheet press Share and make ${a.read_only} an Editor. He changes only the status of applications that he sent.`, [el('span')]) : [],
        ...part('Answer these once', 'He uses your answers from now on. Skip any that you do not know yet.', a.questions.length ? [ask(a.questions, answers => ({ do: 'answer', answers }), 'Save what I filled in', true), ...asks.length ? [folded(`The ${asks.length} jobs behind these`, asks.map(wait))] : []] : []),
        ...part('Only the "are you human" check is left', 'The form is filled in. Do the check, then press Done and he sends it.', full.map(wait)),
        ...part('Sign in once', 'In his Chrome window. After that he stays logged in.', [...of('login'), ...of('transcript')].map(wait)),
        ...part('A human check before he can start', 'Do it in his Chrome window, then press Done.', rest.map(wait)),
        ...letters.length ? [folded(`${letters.length} wait until his letters are good enough`, letters.map(wait))] : [],
        ...stuck.length ? [folded(`${stuck.length} where he is stuck`, stuck.map(wait))] : []];
    };
    if (shown.apply && $('apply').querySelector('[data-typed]')) return;      // you started answering: leave it alone until you save
    const { waiting: w, working: now, sent } = a;
    fill('apply', !a.known ? 'needs your answers once' : w.length ? `${w.length} ${w.length === 1 ? 'needs' : 'need'} you` : now[0] ? `working on ${now[0].company}` : a.on ? `${sent.length} sent` : 'paused', () => {
      const said = el('small');
      if (!a.known) return [row('Answer these once, and he does the rest.', 'He uses them word for word, so make sure they are true. Never put a password here.'), ask(a.basics, answers => ({ do: 'basics', answers }), 'Save and start')];
      const acts = el('div', '', 'acts');
      acts.append(button(a.on ? 'Pause' : 'Start', tell(() => ({ do: a.on ? 'pause' : 'start' }), said)));
      return [...a.resume_problem ? [row('He sends nothing with this resume.', `${a.resume_problem}. Choose a better one below.`, 'on')] : [], acts, said, ...now.map(j => row(`${j.company}, ${j.role}`, 'He is on this one now')), ...todo(), row(`${a.ready} still to do`), folded('What he sends', [paper('resume', a.resume ? 'Resume: he has one. Choose a PDF to replace it' : 'Resume, as a PDF'), paper('transcript', a.transcript ? 'Transcript: he has one. Choose a PDF to replace it' : 'Transcript, as a PDF')]), ...[['sent', sent], ['did not work', a.failed, 'back', 'Try again'], ['left out', a.dropped, 'back', 'Bring back']].filter(([, l]) => l.length).map(([n, l, x, y]) => over(n, l, x, y))];
    }, [a], w.length > 0);
  }

  async function refresh() {
    if (busy || (document.hidden && !window.webkit?.messageHandlers?.tell)) return;      // the app keeps looking, so it can tell you
    busy = true;
    try {
      const d = await get('side'), now = new Date();
      today(d.calendar, now); promises(d.promises); waiting(d.waiting, d.asking, d.questions ?? []); jobs(d.jobs ?? []); memory(d.memory ?? []); recent(d, now);
      if (d.suite) {
        const { mail: m, projects: p, school: s, career: c, money: b } = d.suite, about = area => m.items.filter(i => i.area === area && !(i.by && i.by < isoDay(now)));
        if (d.suite.apply) { apply(d.suite.apply); if (d.suite.apply.known && c) c.todo = c.todo.filter(t => !t.yours); }
        projects(p, now); school(s, about('school'), now); career(c, about('career'), now); money(b, about('money'), now);
      }
      seen(d);
      if (get.old && !$('text').value && !document.querySelector('[data-typed]') && !chat.busy()) location.reload();      // the server restarted, so there may be a new page too
      if (!d.calendar.events && !d.calendar.problems.length) setTimeout(refresh, 3000);      // still reading the calendars
    } catch (e) { if (e.status === 401 && !$('text').value && !document.querySelector('[data-typed]')) location.reload(); }      // the server restarted, so this page needs its new token
    finally { busy = false; }
  }
  document.addEventListener('visibilitychange', refresh);
  setInterval(refresh, 20000);
  refresh();
  return refresh;
}
