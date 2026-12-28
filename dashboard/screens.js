// The screens beside the orb, the search box (Command K), and notices from the Mac. Everything is shown as text, never as HTML.
import { dayName, dueIn, isoDay } from './side.js';
import { edge } from './size.js';
import { talking } from './stage.js';
import { headline, isLater, needs, putOff, startWork } from './work.js';

const $ = id => document.getElementById(id);
const el = (tag, text = '', name = '') => Object.assign(document.createElement(tag), { textContent: text, className: name });
const button = (text, act, name = '') => { const b = el('button', text, name); b.type = 'button'; b.onclick = act; return b; };
const box = (name, ...inside) => { const d = el('div', '', name); d.append(...inside.filter(Boolean)); return d; };
const field = (tag, label, more = {}) => { const f = Object.assign(document.createElement(tag), more); f.setAttribute('aria-label', label); f.placeholder ||= label; f.addEventListener('input', () => { f.dataset.typed = 1; }); return f; };
const link = (text, href) => Object.assign(el('a', text), { href, target: '_blank', rel: 'noopener noreferrer' });
const person = from => from.replace(/<.*$/, '').replace(/"/g, '').trim() || from.replace(/[<>]/g, '');
const letters = name => name.replace(/[^\p{L}\d ]/gu, '').split(' ').filter(Boolean).slice(0, 2).map(w => w[0].toUpperCase()).join('') || '?';
const item = (title, more, ...acts) => { const d = el('div', '', 'item'), t = el('p'); t.append(el('b', title)); if (more) t.append(el('small', more)); d.append(t); if (acts.length) d.append(box('acts', ...acts)); return d; };
const minutes = t => +t.slice(0, 2) * 60 + +t.slice(3, 5);

export const SCREENS = [['home', 'Home'], ['today', 'Today'], ['mail', 'Mail'], ['work', 'Work'], ['notes', 'Notes'], ['chats', 'Chats'], ['desk', 'His desk'], ['settings', 'Settings']];
const BAR = 6, OLD = { calendar: 'today', tasks: 'today' };      // the first six are in the bar, the others are reached from Work, Settings and the search. OLD: names from notices and bookmarks

// Events that overlap stand side by side: gives each one its lane and how many lanes there are.
export function lanes(events) {
  const out = [];
  let group = [], end = -1;
  const close = () => { const n = Math.max(0, ...group.map(g => g.lane)) + 1; for (const g of group) out.push({ ...g, of: n }); group = []; };
  for (const e of [...events].sort((a, b) => a.start - b.start || b.end - a.end)) {
    if (e.start >= end) { close(); end = -1; }
    let lane = 0;
    while (group.some(g => g.lane === lane && g.end > e.start)) lane++;
    group.push({ ...e, lane }); end = Math.max(end, e.end);
  }
  close();
  return out;
}

// The Markdown that your notes use, as a list of [kind, text] lines. Kinds: h1 to h4, li, todo, done, code, p.
export function lines(text) {
  const out = [];
  let code = false;
  for (const line of text.replace(/^---\n[\s\S]*?\n---\n/, '').split('\n')) {
    if (/^\s*```/.test(line)) { code = !code; continue; }
    const m = code ? null : line.match(/^(#{1,6}) +(.*)$/), t = code ? null : line.match(/^(\s*)[-*+] \[(.)\] (.*)$/), l = code ? null : line.match(/^(\s*)(?:[-*+]|\d+[.)]) +(.*)$/);
    if (code) out.push(['code', line]);
    else if (m) out.push([`h${Math.min(4, m[1].length)}`, m[2]]);
    else if (t) out.push([t[2] === ' ' ? 'todo' : 'done', t[3], t[1].length]);
    else if (l) out.push(['li', l[2], l[1].length]);
    else if (line.trim()) out.push(['p', line]);
  }
  return out;
}

export function startScreens(get, chat) {
  const main = $('main'), nav = $('nav'), sides = [...document.querySelectorAll('.side')].map(s => [s, [...s.children]]);
  const app = window.webkit?.messageHandlers?.tell;             // only the app can show a notice from the Mac
  let screen = 'home', visit = 0, last = null, refresh = () => {};

  const say = (where, text, bad) => { where.textContent = text; where.classList.toggle('bad', !!bad); };
  // Runs a button: greys it out, shows what went wrong, gives back whether it worked.
  const doing = (b, note, act) => async () => { b.disabled = true; say(note, ''); try { await act(); return true; } catch (e) { say(note, e.message, true); return false; } finally { b.disabled = false; } };
  const doer = (text, note, act, name) => { const b = button(text, null, name); b.onclick = doing(b, note, act); return b; };
  // The first click asks, the second one does it.
  const sure = (text, note, act) => { const b = button(text); let ready; b.onclick = () => { if (ready) return doing(b, note, act)(); ready = true; b.textContent = 'Sure?'; b.classList.add('bad'); setTimeout(() => { ready = false; b.textContent = text; b.classList.remove('bad'); }, 4000); }; return b; };
  const clean = () => { for (const f of main.querySelectorAll('[data-typed]')) delete f.dataset.typed; };
  const head = (title, ...more) => box('head', el('h1', title), ...more);
  const jobs = startWork({ get, el, box, button, doer, item, link, say, field, go, refresh: () => refresh(), letterText: t => t.split(/\n\s*\n/).map(p => el('p', p)) });
  const slot = (...ids) => { const s = box('slot'); for (const id of ids) { const p = $(id); p.open = true; s.append(p); } return s; };
  const stay = v => v === visit;                                 // you may have gone to another screen while it loaded

  for (const [i, [id, name]] of SCREENS.slice(0, BAR).entries()) { const b = button(name, () => go(id)); b.dataset.to = id; b.title = `Command ${i + 1}`; b.setAttribute('aria-pressed', id === 'home'); nav.append(b); }
  $('gear').onclick = () => go(screen === 'settings' ? 'home' : 'settings'); $('past').onclick = () => go('chats');

  function go(to, more) {
    to = OLD[to] ?? to;
    if (!SCREENS.some(s => s[0] === to)) return;
    if (main.querySelector('[data-typed]') && !go.sure) { go.sure = true; $('note').textContent = 'You have not saved what you wrote. Click again to leave it.'; setTimeout(() => { go.sure = false; }, 4000); return; }
    if (go.sure) $('note').textContent = '';
    go.sure = false; screen = to; visit++;
    for (const [side, all] of sides) side.append(...all);
    for (const p of document.querySelectorAll('.panel')) p.open = false;
    $('voices').open = false; $('more').append(...['model', 'effort', 'input', 'wake', 'voices'].map($));
    document.body.dataset.screen = to; document.body.classList.remove('check'); talking(false);
    main.hidden = false;
    history.replaceState(null, '', to === 'home' ? location.pathname : `#${to}`);
    for (const b of [...nav.children, $('gear')]) { const on = b.dataset.to === to; b.setAttribute('aria-pressed', on); if (on) b.scrollIntoView({ block: 'nearest', inline: 'nearest' }); }
    main.replaceChildren(); main.scrollTop = 0;
    DRAW[to](visit, more);
    $('log').scrollTop = $('log').scrollHeight;
  }

  // ---- home: what needs you, your day, and below them what he decided and what he is doing
  const HOW = ['at night', 'in the morning', 'in the afternoon', 'in the evening'];
  function home() {
    const hero = el('div', '', 'hero'), when = el('p'), title = el('h1'), lead = el('p', '', 'lead'), need = box('need glass'), note = el('p', '', 'said'), day = box('day glass'), chose = box('card'), now = box('card'), next = box('card'); let key = '', dayKey = '';
    hero.append(when, title, lead, need); const below = box('duo below', now, next, chose), asks = slot('waiting'); asks.classList.add('below'); main.append(hero, day, asks, below);
    const run = n => n.do ? doer(n.label, note, async () => { const r = await get('apply', n.do); if (r.error) throw Error(r.error); refresh(); }, 'pill tall gold')
      : button(n.label, () => n.to === 'check' ? jobs.check(n.at) : n.to === 'waiting' ? $('waiting').scrollIntoView({ behavior: 'smooth', block: 'center' }) : go(n.to, n.at), 'pill tall gold');
    home.draw = d => {
      const at = new Date(), hour = at.getHours(), list = needs(d).filter(n => !isLater(n.key)), a = d.suite?.apply, today = isoDay(at), t = `${String(hour).padStart(2, '0')}:${String(at.getMinutes()).padStart(2, '0')}`;
      when.textContent = `${at.toLocaleDateString('en-CA', { weekday: 'long' })}, ${at.toLocaleTimeString('en-CA', { hour: 'numeric', minute: '2-digit' }).replace(/ ?[ap]\.?m\.?/i, '')} ${HOW[hour < 5 ? 0 : hour < 12 ? 1 : hour < 18 ? 2 : 3]}`;
      const events = (d.calendar?.events ?? []).filter(e => e.day > today || e.day === today && (!e.from || e.to > t || e.to < e.from)), first = events.find(e => e.from), due = (d.promises ?? []).filter(p => p.days <= 0);
      title.textContent = headline(list.length);
      lead.textContent = [a?.working[0] ? `Octavian is applying at ${a.working[0].company}.` : list.length ? 'Everything else is done or moving.' : '', due.length ? `You promised “${due[0].text}”, ${dueIn(due[0].days)}.` : first ? `Next is ${first.title}, ${dayName(first.day, at).replace(/^(To)/, w => w.toLowerCase())} at ${first.from}.` : d.calendar?.events && !d.calendar.problems?.length ? 'Your calendar is clear.' : ''].filter(Boolean).join(' ');
      const fresh = JSON.stringify(list);
      if (fresh !== key && !need.querySelector(':disabled')) {
        key = fresh; need.hidden = !list.length; const [n, ...rest] = list;
        if (n) {
          const later = button('Later', () => { putOff(n.key); home.draw(d); }, 'pill tall bare'); later.title = 'It comes back tomorrow';
          const line = x => { const b = button('', () => run(x).click()); b.append(el('span', x.title), el('small', x.label)); return b; };
          const more = box('rest', ...rest.slice(0, 1).map(line), rest.length > 1 && button(`and ${rest.length - 1} more after that`, () => { more.replaceChildren(...rest.map(line)); }, 'andmore'));
          const what = box('what', el('i', '', 'dot'), el('h2', n.title)); need.replaceChildren(what, el('p', n.more, 'more'), box('acts', run(n), later), note, ...rest.length ? [more] : []);
        }
      }
      strip(d, at, today);
      const made = d.decided ?? []; chose.hidden = !made.length;
      chose.replaceChildren(el('h2', 'He decided for you'), ...made.slice(0, 4).map(c => item(c.what, c.why, ...c.undo ? [doer('Undo', $('note'), async () => { await get('undo', { id: c.id }); refresh(); })] : [])));
      next.replaceChildren(el('h2', 'Next'), ...events.length ? events.slice(0, 4).map(e => item(e.title, `${dayName(e.day, at)}${e.from ? ` ${e.from}` : ''}`)) : [el('p', 'Nothing in the next three days.', 'dim')]);
      const busy = [...(a?.working ?? []).map(j => item(`Applying at ${j.company}`, j.role)), ...(d.jobs ?? []).filter(j => j.state === 'working').map(j => item(j.text.slice(0, 120), 'A big job')), ...(d.schedules ?? []).filter(x => x.now).map(x => item(x.name, 'By the clock'))];
      if (a?.letters.writing) busy.push(item('Rewriting a cover letter', 'With what you said about it'));
      now.replaceChildren(el('h2', 'Doing now'), ...busy.length ? busy : [el('p', a && !a.on ? 'Nothing right now. Applications are paused.' : 'Nothing right now.', 'dim')]);
    };
    // The day as one line, with the light where you are now
    function strip(d, at, today) {
      const mine = (d.calendar?.events ?? []).filter(e => e.day === today && e.from), min = at.getHours() * 60 + at.getMinutes(), k = JSON.stringify([mine, Math.floor(min / 5), d.calendar?.problems]); if (k === dayKey) return; dayKey = k;
      const end = e => minutes(e.to) > minutes(e.from) ? minutes(e.to) : 1440, from = Math.floor(Math.min(9 * 60, min, ...mine.map(e => minutes(e.from))) / 120) * 120 + (min < 540 ? 0 : 60), to = Math.max(22 * 60, min + 60, ...mine.map(end)), x = m => `${(m - from) / (to - from) * 100}%`;
      const hours = box('hours'), track = box('track'); for (let h = from; h <= to - 30; h += 120) { const s = el('small', `${Math.round(h / 60) % 12 || 12}`); s.style.left = x(h); if (h === from) s.style.transform = 'none'; hours.append(s); }
      for (const e of lanes(mine.map(e => ({ e, start: Math.max(from, minutes(e.from)), end: end(e) })))) { const b = button('', () => go('today', { day: today }), e.end < min ? 'ev past' : 'ev'); b.append(el('b', e.e.title), el('small', `${e.e.from} to ${e.e.to}`)); b.title = [e.e.title, `${e.e.from} to ${e.e.to}`, e.e.place].filter(Boolean).join('\n'); Object.assign(b.style, { left: x(e.start), width: `calc(${(e.end - e.start) / (to - from) * 100}% - 4px)`, ...e.of > 1 && { height: `${64 / e.of - 2}px`, top: `${64 / e.of * e.lane}px`, borderRadius: '8px', padding: '2px 8px' } }); track.append(b); }
      if (!mine.length) track.append(el('p', d.calendar?.events ? 'Nothing planned today.' : d.calendar?.problems?.length ? 'Your calendars could not be read just now. Octavian tries again in ten minutes.' : 'Reading your calendars', 'dim'));
      const line = el('i', '', 'nowline'); line.style.left = x(min); track.append(line); day.replaceChildren(hours, track);
    }
    if (last) home.draw(last);
  }

  // ---- today: your day, what you promised, and what he does by the clock
  async function today(v, more) {
    const note = el('p', '', 'said'), what = field('input', 'What will you do?'), due = field('input', 'By when', { type: 'date' }), times = box('card'), wk = el('div'), left = slot('today'), right = slot('promises');
    right.append(box('form', what, due, doer('Promise it', note, async () => { say(note, (await get('promise', { do: 'add', text: what.value, due: due.value })).text); what.value = due.value = ''; clean(); refresh(); })), note);
    main.append(head(new Date().toLocaleDateString('en-CA', { weekday: 'long', month: 'long', day: 'numeric' })), box('duo', left, right), slot('school'), wk, slot('jobs'), times, slot('recent'));
    today.draw = () => {
      times.hidden = !last?.schedules?.length;
      times.replaceChildren(el('h2', 'What he does by the clock'), ...(last?.schedules ?? []).map(s => {
        const said = el('small'), text = el('div', '', 'said'), when = at => `${dayName(at.slice(0, 10), new Date())} ${at.slice(11, 16)}`;
        const r = item(s.name, s.now ? 'Working on it now' : s.bad ? `The last time it did not finish: ${s.bad}` : s.on ? s.next && `Next: ${when(s.next)}` : 'Paused',
          doer('Read the last one', said, async () => { const r = await get(`schedule/${s.id}`, { do: 'last' }); text.replaceChildren(r.text ? box('letter', el('small', r.at ? when(r.at) : ''), ...paper(r.text)) : el('p', 'It has not said anything yet.', 'dim')); }),
          doer('Do it now', said, async () => { await get(`schedule/${s.id}`, { do: 'run' }); say(said, 'Started. The result also goes to Discord.'); setTimeout(refresh, 2000); }), doer(s.on ? 'Pause' : 'Switch on', said, async () => { await get(`schedule/${s.id}`, { do: s.on ? 'pause' : 'resume' }); refresh(); }));
        const all = el('div'); all.append(r, said, text); return all;
      }));
    };
    today.key = ''; if (last) seen(last);
    await calendar(v, more, wk);
  }

  // ---- calendar: a week from today, or a list on a small window
  let week = 0;
  async function calendar(v, more, where) {
    const note = el('p', '', 'said'), wall = el('div', 'Reading your calendars', 'week'), detail = el('div'), title = el('h2', 'The week');
    const form = () => {
      const what = field('input', 'What'), day = field('input', 'Day', { type: 'date', value: isoDay(new Date()) }), from = field('input', 'From', { type: 'time' }), to = field('input', 'To', { type: 'time' }), place = field('input', 'Where (optional)');
      from.onchange = () => { if (from.value && !to.value) { const m = Math.min(1439, minutes(from.value) + 60); to.value = `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`; } };
      const f = box('form', what, day, from, to, place, doer('Add', note, async () => { const r = await get('event', { title: what.value, day: day.value, from: from.value, to: to.value, place: place.value }); clean(); detail.replaceChildren(); say(note, r.text); await draw(); }, 'gold'));
      detail.replaceChildren(f); what.focus();
    };
    const step = n => () => { week = Math.max(0, Math.min(5, week + n)); draw(); };
    where.append(box('head', title, button('Earlier', step(-1)), button('Later', step(1)), button('Add an event', form, 'gold')), note, detail, wall);
    const open = e => {
      const day = field('input', 'New day', { type: 'date', value: e.day }), at = field('input', 'New start', { type: 'time', value: e.from });
      detail.replaceChildren(box('card', el('h2', e.title), el('p', [dayName(e.day, new Date()), e.from ? `${e.from} to ${e.to}` : 'all day', e.place, e.calendar].filter(Boolean).join(', ')),
        e.from && box('form', day, at, doer('Move it', note, async () => { const r = await get('event', { title: e.title, old: e.day, day: day.value, from: at.value }); clean(); detail.replaceChildren(); say(note, r.text); await draw(); })),
        box('acts', button('Get me ready for it', () => chat.draft(`Get me ready for "${e.title}" on ${e.day}${e.from ? ` at ${e.from}` : ''}. What do I need to know, bring or finish first?`)), button('Close', () => { clean(); detail.replaceChildren(); }))));
      detail.scrollIntoView({ block: 'nearest' });
    };
    let small = null;
    new ResizeObserver((_, eye) => { if (!stay(v)) eye.disconnect(); else if (small !== null && small !== main.offsetWidth < 720) draw(); }).observe(main);      // the list becomes a week, and back, as you make room
    async function draw() {
      let d;
      try { d = await get('calendar'); } catch (e) { return say(note, e.message, true); }
      if (!stay(v)) return;
      if (!d.events) { if (d.problems.length) return wall.replaceChildren(el('p', 'Your calendars could not be read.', 'bad')); setTimeout(() => stay(v) && draw(), 2500); return; }
      if (d.problems.length) say(note, `${d.problems.join(', ')}. What you see may be out of date.`, true);
      small = main.offsetWidth < 720;
      const now = new Date(), days = [...Array(7)].map((_, i) => { const x = new Date(now); x.setDate(x.getDate() + week * 7 + i); return isoDay(x); });
      title.textContent = new Date(`${days[0]}T12:00`).toLocaleDateString('en-CA', { month: 'long', year: 'numeric' });
      const promises = (last?.promises ?? []).map(p => ({ day: p.due, from: '', title: p.text, promise: true }));
      const on = [...d.events, ...promises].filter(e => days.includes(e.day)), timed = on.filter(e => e.from);
      const first = Math.min(8, ...timed.map(e => Math.floor(minutes(e.from) / 60))), hours = 24 - first, tag = e => { const b = button(e.title, () => e.promise ? main.scrollTo(0, 0) : open(e), e.promise ? 'event promise' : 'event'); b.title = [e.title, e.from && `${e.from} to ${e.to}`, e.place].filter(Boolean).join('\n'); return b; };
      if (small) return wall.replaceChildren(...days.flatMap(day => [el('h2', dayName(day, now)), ...on.filter(e => e.day === day).map(e => { const b = tag(e); if (e.from) b.prepend(el('small', `${e.from} `)); return b; }), !on.some(e => e.day === day) && el('p', 'Nothing.', 'dim')].filter(Boolean)));
      const scale = box('hours', ...[...Array(hours)].map((_, i) => el('span', `${first + i}:00`)));
      wall.replaceChildren(box('days', el('span'), ...days.map(day => { const h = box(day === isoDay(now) ? 'day now' : 'day', el('b', new Date(`${day}T12:00`).toLocaleDateString('en-CA', { weekday: 'short', day: 'numeric' })), ...on.filter(e => e.day === day && !e.from).map(tag)); return h; })),
        box('grid', scale, ...days.map(day => {
          const col = el('div', '', 'col');
          for (const e of lanes(timed.filter(e => e.day === day).map(e => ({ e, start: minutes(e.from), end: Math.max(minutes(e.from) + 25, minutes(e.to) > minutes(e.from) ? minutes(e.to) : 1440) })))) {
            const b = tag(e.e), at = m => `${(m - first * 60) / (hours * 60) * 100}%`;
            Object.assign(b.style, { top: at(e.start), height: `${(e.end - e.start) / (hours * 60) * 100}%`, left: `${e.lane / e.of * 100}%`, width: `${100 / e.of}%` });
            if (e.end - e.start > 40) b.append(el('small', e.e.from));
            col.append(b);
          }
          if (day === isoDay(now)) { const line = el('i'), m = now.getHours() * 60 + now.getMinutes(); line.style.top = `${(m - first * 60) / (hours * 60) * 100}%`; col.append(line); }
          return col;
        })));
    }
    if (more?.day) week = Math.max(0, Math.min(5, Math.floor((new Date(`${more.day}T12:00`) - Date.now()) / 6048e5)));
    if (more?.add) form();
    await draw();
  }

  // ---- mail: what he sorted, and all of it
  async function mail(v, more) {
    const note = el('p', '', 'said'), list = el('div', 'Reading your mail', 'list'), view = el('div'), search = field('input', 'Search all mail', { type: 'search', value: more?.q ?? '' });
    const compose = ({ to = '', subject = '', text = '', message = '', refs = '' } = {}, where = view) => {
      const a = field('input', 'To', { value: to }), b = field('input', 'Subject', { value: subject }), t = field('textarea', 'Your message', { value: text, rows: 8 }), said = el('p', '', 'said'), files = [], pick = Object.assign(document.createElement('input'), { type: 'file', multiple: true, hidden: true }), clips = el('div', '', 'acts');
      pick.onchange = async () => { for (const f of [...pick.files]) try { say(said, `Adding ${f.name}.`, ''); const got = await get.file('attach', f); files.push(got.path); const b = button(`${got.name}, remove`, () => { files.splice(files.indexOf(got.path), 1); b.remove(); }); clips.append(b); say(said, ''); } catch (e) { say(said, e.message, true); } pick.value = ''; };
      const send = what => async () => { await get('write', { do: what, to: a.value, subject: b.value, text: t.value, message, refs, files }); clean(); card.replaceChildren(el('p', what === 'send' ? 'Sent.' : 'It is in your Gmail drafts.')); };
      const card = box('card', !message && a, !message && b, message && el('small', `To ${to}`), t, clips, pick, box('acts', doer('Send', said, send('send'), 'gold'), doer('Save as draft', said, send('draft')), button('Attach', () => pick.click()), button('Let him write it', () => chat.draft(message ? `Write a reply to the email "${subject}" from ${person(to)}. I want to say: ` : 'Write an email to ')), button('Cancel', () => { clean(); card.remove(); })), said);
      where.append(card); (message || to ? t : a).focus(); card.scrollIntoView({ block: 'nearest' });
    };
    search.onkeydown = e => { if (e.key === 'Enter') { delete search.dataset.typed; load(); } };
    const sorted = el('div'), left = el('div'), nobody = () => view.replaceChildren(el('p', 'Pick an email on the left.', 'empty'));
    let at = more?.thread, key = '';
    left.append(note, sorted, el('h2', 'Everything'), list); view.className = 'view'; nobody();
    main.append(head('Mail', search, button('Write', () => { view.replaceChildren(); compose(); }, 'gold')), box('panes', left, edge(), view));
    const line = (from, text, when, thread, extra, bold) => {
      const b = button('', () => { b.classList.remove('new'); open(thread, extra); }, bold ? 'mail new' : 'mail'), t = el('div'); t.append(el('b', person(from)), el('span', text));
      b.dataset.thread = thread; b.append(el('i', letters(person(from))), t, el('small', when)); return b;
    };
    const day = iso => iso.slice(0, 10) === isoDay(new Date()) ? iso.slice(11, 16) : dayName(iso.slice(0, 10), new Date());
    mail.draw = d => {                          // what he sorted for you
      const m = d.suite?.mail, now = JSON.stringify(m); if (!m || now === key) return; key = now;
      const group = (name, kind) => { const l = m.items.filter(i => i.kind === kind); return l.length ? [el('h2', name), ...l.map(i => line(i.from, i.line || i.subject, i.by ? `by ${dayName(i.by, new Date()).replace(/^(To|Yes)/, w => w.toLowerCase())}` : day(i.at), i.thread, i))] : []; };
      sorted.replaceChildren(...m.problem ? [el('p', m.problem, 'bad')] : [], ...m.reading ? [el('p', 'He is reading your mail.', 'dim')] : [], ...group('Needs a reply', 'reply'), ...group('To do', 'do'), ...group('Good to know', 'know')); mark();
    };
    const mark = () => { for (const b of left.querySelectorAll('.mail')) b.classList.toggle('at', b.dataset.thread === at); };
    async function open(id, sort = last?.suite?.mail?.items.find(i => i.thread === id)) {
      if (view.querySelector('[data-typed]') && !open.sure) { open.sure = true; setTimeout(() => { open.sure = false; }, 4000); return say(note, 'You have not sent what you wrote. Click again to leave it.', true); }
      say(note, ''); open.sure = false; at = id; mark(); view.replaceChildren(el('p', 'Opening.', 'empty')); if (getComputedStyle(view).position === 'static') main.scrollTop = 0;      // it opens above the list
      let d;
      try { d = await get(`thread/${id}`); } catch (e) { return view.replaceChildren(el('p', e.message, 'bad')); }
      if (!stay(v)) return;
      const end = d.mails.at(-1), said = el('p', '', 'said'), below = el('div');
      if (at !== id) return;
      if (!end) return view.replaceChildren(el('p', 'That one is gone.', 'dim'));
      const other = [...d.mails].reverse().find(m => !m.from.includes(d.mine)) ?? end;
      let back;
      const away = doer('Archive', said, async () => { await get(`thread/${id}`, { back: !!back }); back = !back; away.textContent = back ? 'Put it back' : 'Archive'; say(said, back ? 'Out of your inbox. It is still in All Mail.' : 'Back in your inbox.'); });
      const settle = what => async () => { await get(`mail/${sort.id}`, { do: what, text: draft?.value }); clean(); if (what === 'done') { nobody(); at = ''; } else say(said, what === 'send' ? 'Sent.' : 'It is in your Gmail drafts.'); if (what === 'send') below.replaceChildren(); setTimeout(refresh, what === 'done' ? 0 : 2500); };
      const draft = sort?.kind === 'reply' && field('textarea', `Draft to ${person(other.from)}`, { value: sort.draft, rows: 7 });
      const older = d.mails.slice(0, -1), show = m => [el('div', m.text.replace(/^[ \t]*[*•][ \t]*\n+/gm, '• ').replace(/\n{3,}/g, '\n\n') || '(No text in this one.)', 'letter'), m.files.length ? el('small', `Attached: ${m.files.join(', ')}. Open it in Gmail to get the files.`) : ''];
      view.replaceChildren(box('card', el('h2', end.subject || '(no subject)'), el('small', `${person(end.from)}, ${day(end.at)}`), ...show(end),
        older.length && (() => { const x = el('details'); x.append(el('summary', older.length === 1 ? 'The one before it' : `The ${older.length} before it`), ...older.reverse().flatMap(m => [el('small', `${person(m.from)}, ${day(m.at)}`), ...show(m)])); return x; })(),
        draft && box('draft', el('small', 'His draft. Change what you like.'), draft, box('acts', doer('Send', said, settle('send'), 'gold'), doer('Save as draft', said, settle('draft')))),
        box('acts', !draft && button('Reply', () => compose({ to: other.answer, subject: end.subject, message: end.message, refs: end.refs }, below), 'gold'), sort && doer('Done with it', said, settle('done')), away, button('What does this want?', () => chat.draft(`Read the email "${end.subject}" from ${person(other.from)} and tell me what it wants from me, and by when.`)), link('Gmail', `https://mail.google.com/mail/u/0/#all/${BigInt(id).toString(16)}`)), said, below));
    }
    async function load() {
      const q = search.value.trim();
      list.replaceChildren(el('p', q ? 'Searching.' : 'Reading your mail.', 'dim')); sorted.hidden = !!q;
      let mails;
      try { ({ mails } = await get('mails', { q })); } catch (e) { return list.replaceChildren(el('p', e.message, 'bad')); }
      if (!stay(v)) return;
      list.replaceChildren(...mails.map(m => line(m.from, m.subject || '(no subject)', `${m.n > 1 ? `${m.n}, ` : ''}${day(m.at)}`, m.thread, undefined, m.new)), ...mails.length ? [] : [el('p', 'Nothing found.', 'dim')]); mark();
    }
    if (last) mail.draw(last);
    if (more?.thread) open(more.thread);
    if (more?.write) { view.replaceChildren(); compose(); }
    await load();
  }

  // ---- past chats
  async function chats(v, more) {
    const search = field('input', 'Search what you both said', { type: 'search' }), list = el('div', '', 'list'), view = el('div'), auto = Object.assign(document.createElement('input'), { type: 'checkbox' }), label = el('label', '', 'check');
    label.append(auto, ' Also the ones he had without you');
    let wait;
    search.oninput = () => { clearTimeout(wait); wait = setTimeout(load, 250); }; auto.onchange = () => load();
    view.className = 'view'; view.append(el('p', 'Pick a conversation on the left.', 'empty')); const left = el('div'); left.append(label, list);
    main.append(head('Past chats', search, button('New conversation', () => $('new').click(), 'gold')), box('panes', left, edge(), view));
    const WHERE = { api_server: 'here', discord: 'Discord', cron: 'by the clock', oneshot: 'in the background', local: 'terminal', gui: 'Hermes' };
    async function open(c) {
      view.replaceChildren(el('p', 'Opening.', 'dim')); main.scrollTop = 0;
      let items;
      try { ({ items } = await get(`chat/${encodeURIComponent(c.id)}`)); } catch (e) { return view.replaceChildren(el('p', e.message, 'bad')); }
      if (!stay(v)) return;
      const said = el('p', '', 'said'), name = field('input', 'Its name', { value: c.title }), here = c.id.startsWith('dashboard-');
      view.replaceChildren(box('card', box('head', name, doer('Rename', said, async () => { await get(`chat/${c.id}`, { do: 'name', title: name.value }); clean(); say(said, 'Renamed.'); load(); })),
        box('letter', ...items.flatMap(m => m.tool ? [] : [box(m.you ? 'you' : 'him', ...paper(m.you ?? m.him))])),
        box('acts', here ? doer('Go on with it', said, async () => { await get(`chat/${c.id}`, { do: 'open' }); clean(); chat.reopen(); }, 'gold') : button('Ask him about it', () => chat.draft(`Look up our earlier conversation "${c.title}" and pick it up from there: `), 'gold'),
          button('Copy it', async () => { try { await navigator.clipboard.writeText(items.filter(m => !m.tool).map(m => m.you ? `Me: ${m.you}` : `Octavian: ${m.him}`).join('\n\n')); say(said, 'Copied.'); } catch { say(said, 'It could not be copied.', true); } }),
          sure('Delete it for good', said, async () => { await get(`chat/${c.id}`, { do: 'delete' }); clean(); view.replaceChildren(); load(); }), button('Close', () => { clean(); view.replaceChildren(); })), said));
    }
    async function load() {
      let d;
      try { d = await get('chats', { q: search.value, auto: auto.checked }); } catch (e) { return list.replaceChildren(el('p', e.message, 'bad')); }
      if (!stay(v)) return;
      delete search.dataset.typed;
      list.replaceChildren(...d.chats.map(c => { const b = button('', () => open(c), 'line'); b.append(el('b', c.title), el('span', c.hit ?? ''), el('small', `${c.id === d.now ? 'open now' : WHERE[c.source] ?? c.source}, ${dayName(isoDay(new Date(c.last * 1000)), new Date())}`)); return b; }), ...d.chats.length ? [] : [el('p', 'Nothing found.', 'dim')]);
      if (more?.id) { const c = d.chats.find(c => c.id === more.id) ?? { id: more.id, title: more.title ?? '' }; more = null; open(c); }
    }
    await load();
  }

  // ---- notes
  function inline(text) {                    // bold, code, links between notes and links to the web
    const out = [];
    for (const part of text.split(/(\*\*[^*]+\*\*|`[^`]+`|\[\[[^\]]+\]\]|\[[^\]]+\]\(https?:\/\/[^)\s]+\)|https?:\/\/[^\s)>\]]*[^\s)>\].,;:!?])/)) {
      let m;
      if (!part) continue;
      if ((m = part.match(/^\*\*(.+)\*\*$/))) out.push(el('b', m[1]));
      else if ((m = part.match(/^`(.+)`$/))) out.push(el('code', m[1]));
      else if ((m = part.match(/^\[\[([^|\]#]*)[^|\]]*\|?([^\]]*)\]\]$/))) { const to = m[1]; out.push(button(m[2] || to, () => go('notes', { find: to }), 'inline')); }
      else if ((m = part.match(/^\[(.+)\]\((.+)\)$/))) out.push(link(m[1], m[2]));
      else if (/^https?:/.test(part)) out.push(link(part, part));
      else out.push(document.createTextNode(part));
    }
    return out;
  }
  const paper = text => lines(text).map(([kind, t, deep]) => { const x = el({ li: 'p', todo: 'p', done: 'p', code: 'pre' }[kind] ?? kind, '', kind); x.append(...kind === 'code' ? [t || ' '] : inline(t)); if (deep) x.style.marginLeft = `${1 + deep / 3}em`; return x; });
  async function notes(v, more) {
    const quick = field('input', 'A thought, a fact, anything. Enter puts it in your Inbox.', { className: 'wide' }), note = el('p', '', 'said'), search = field('input', 'Find a note', { type: 'search' }), list = el('div', '', 'list'), view = el('div');
    let all = [];
    quick.onkeydown = async e => { if (e.key !== 'Enter' || e.isComposing) return; try { await get('note', { capture: quick.value }); quick.value = ''; delete quick.dataset.typed; say(note, 'It is in your Inbox.'); } catch (x) { say(note, x.message, true); } };
    const add = () => { const name = field('input', 'Folder and name, like Projects/idea'), said = el('p', '', 'said'); view.replaceChildren(box('card', name, box('acts', doer('Make it', said, async () => { const file = `${name.value.trim().replace(/\.md$/, '')}.md`; await get('note', { name: file, text: `# ${file.split('/').pop().replace('.md', '')}\n` }); clean(); await load(); open(file, true); }, 'gold')), said)); name.focus(); };
    view.className = 'view'; view.append(el('p', 'Pick a note on the left.', 'empty')); const left = el('div'); left.append(el('h2', 'Newest first'), list);
    main.append(head('Notes', search, button('New note', add, 'gold')), quick, note, box('panes', left, edge(), view), slot('memory'));
    async function open(name, edit = false) {
      let n;
      try { n = await get('note', { name }); } catch (e) { return view.replaceChildren(el('p', e.message, 'bad')); }
      if (!stay(v)) return;
      const said = el('p', '', 'said'), text = field('textarea', 'The note', { value: n.text, rows: 22, className: 'page' });
      const save = doer('Save', said, async () => { await get('note', { name, text: text.value, at: n.at }); clean(); await open(name); }, 'gold');
      text.onkeydown = e => { if (e.metaKey && e.key === 's') { e.preventDefault(); save.click(); } };
      view.replaceChildren(box('card', box('head', el('h2', name.replace(/\.md$/, '')), n.fixed && el('small', 'only to read here')), edit ? text : box('paper', ...paper(n.text)),
        box('acts', edit ? save : !n.fixed && button('Edit', () => open(name, true), 'gold'), edit && button('Cancel', () => { clean(); open(name); }), !edit && button('Talk about it', () => chat.draft(`About my note "${name.replace(/\.md$/, '')}": `)), !edit && link('Open in Obsidian', `obsidian://open?path=${encodeURIComponent(`${root}/${name}`)}`), button('Close', () => { clean(); view.replaceChildren(); })), said));
      main.scrollTop = 0; if (edit) text.focus();
    }
    let root = '';
    const draw = () => { delete search.dataset.typed; const q = search.value.toLowerCase(); const some = all.filter(n => q ? n.name.toLowerCase().includes(q) : !n.name.startsWith('Octavian/') && !n.name.startsWith('Lumen/')); list.replaceChildren(...some.slice(0, 60).map(n => { const b = button('', () => open(n.name), 'line'), at = n.name.lastIndexOf('/'); b.append(el('b', n.name.slice(at + 1).replace(/\.md$/, '')), el('span', n.name.slice(0, Math.max(0, at))), el('small', dayName(isoDay(new Date(n.at * 1000)), new Date()))); return b; }), ...some.length ? [] : [el('p', 'No note with that name. Command K also looks inside them.', 'dim')]); };
    search.oninput = draw;
    async function load() { try { const d = await get('notes'); all = d.notes; root = d.root; } catch (e) { return say(note, e.message, true); } if (stay(v)) draw(); }
    if (more?.add) quick.focus();
    await load();
    const want = more?.name ?? (more?.find && all.find(n => n.name.replace(/\.md$/, '') === more.find || n.name.endsWith(`/${more.find}.md`))?.name);
    if (want && stay(v)) open(want); else if (more?.find) say(note, `There is no note called ${more.find}.`, true);
  }

  function work(v, more) {
    const card = el('div'), apps = el('div'), draw_ = jobs.applications(apps, more); work.draw = d => draw_(d);
    const parts = { Applications: [apps], Tracker: [slot('career')], Projects: [slot('projects')], Money: [card, slot('money')] }, bar = box('tabs');
    const turn = to => { for (const [name, l] of Object.entries(parts)) for (const x of l) x.hidden = name !== to; for (const b of bar.children) b.setAttribute('aria-pressed', b.textContent === to); work.at = to; };
    for (const name in parts) bar.append(button(name, () => turn(name))); bar.append(button('His desk', () => go('desk')));
    main.append(bar, ...Object.values(parts).flat()); turn(more?.part ?? (more?.open ? 'Applications' : work.at ?? 'Applications')); if (last) work.draw(last);
    const cash = c => `US$${(c / 100).toFixed(2)}`, time = m => `${Math.floor(m / 60)} h ${Math.round(m % 60)} min`;
    const draw = p => {
      if (!stay(v)) return;
      const said = el('p', '', 'said'), what = field('input', 'Project'), rate = field('input', 'US$ for one hour', { type: 'number', min: 1, step: 'any' }), mins = field('input', 'Minutes', { type: 'number', min: 1 });
      const act = (name, body, c) => doer(name, said, async () => { const r = await get('paid', body()); if (r.error) throw new Error(r.error); clean(); draw(r); }, c), known = document.createElement('datalist');
      known.id = 'paid-projects'; known.append(...p.projects.map(([n]) => new Option(n))); what.setAttribute('list', known.id); what.onchange = () => { const r = p.projects.find(([n]) => n === what.value); if (r) rate.value = r[1]; };
      const fields = () => ({ project: what.value, rate: rate.value, minutes: mins.value }), past = el('details');
      past.append(el('summary', `${p.work.length} times you worked`), ...p.work.map(w => { const r = el('p', `${w.day}, ${w.project}: ${time(w.minutes)} at US$${w.rate}, ${w.paid ? 'paid' : 'not paid yet'} `); r.append(act('Remove', () => ({ do: 'drop', id: w.id }))); return r; }));
      card.replaceChildren(box('card', el('h2', 'Paid work'), el('p', `This week ${time(p.week.minutes)}, ${cash(p.week.cents)}. Not paid yet: ${cash(p.unpaid)}. Since the start: ${cash(p.all)}.`),
        p.running ? box('form', el('b', `${p.running.project}, since ${new Date(p.running.at * 1000).toTimeString().slice(0, 5)}`), act('Stop', () => ({ do: 'stop', minutes: mins.value }), 'gold'), mins) : box('form', what, known, rate, act('Start the timer', () => ({ do: 'start', ...fields(), minutes: 0 }), 'gold'), mins, act('Add these minutes', () => ({ do: 'add', ...fields() }))),
        box('acts', p.unpaid ? act('It was all paid', () => ({ do: 'paid' })) : '', button('Keep time free for it', () => go('today')), p.link ? link(`Open ${p.name}`, p.link) : ''), said, p.work.length ? past : '', el('small', 'He keeps the hours and tells you when they write. The tasks themselves stay yours: they pay for your own judgment.')));
    };
    get('paid').then(draw).catch(e => card.append(el('p', e.message, 'bad')));
  }

  // ---- settings, and whether everything works
  async function settings(v) {
    const checks = el('div', 'Checking.', 'checks'), used = el('div'), notices = Object.assign(document.createElement('input'), { type: 'checkbox', checked: localStorage.getItem('notices') !== 'off' }), label = el('label', '', 'check');
    label.append(notices, ' Tell me on the Mac when he asks something, finishes a job, or answers while I am elsewhere'); notices.onchange = () => localStorage.setItem('notices', notices.checked ? 'on' : 'off');
    const loud = el('div'), hour = (now, name) => { const s = document.createElement('select'); s.append(...Array.from({ length: 24 }, (_, h) => new Option(`${h % 12 || 12} ${h < 12 ? 'AM' : 'PM'}`, h))); s.value = now; s.setAttribute('aria-label', name); return s; };
    get('herald').then(h => {
      const on = Object.assign(document.createElement('input'), { type: 'checkbox', checked: h.on }), text = el('label', '', 'check'), from = hour(h.from, 'From'), to = hour(h.to % 24, 'Until'), said = el('small');
      text.append(on, ' Speak up out loud by himself: what starts soon, what he finished, what he needs, and good morning');
      on.onchange = from.onchange = to.onchange = async () => { try { await get('herald', { on: on.checked, from: +from.value, to: +to.value }); said.textContent = 'Saved.'; } catch (e) { said.textContent = e.message; } };
      loud.append(text, box('set', el('span', 'Between'), from, 'and', to, button('Let me hear it', async () => { try { await get('herald/try', {}); } catch (e) { said.textContent = e.message; } })), said);
    }).catch(() => {});
    const look = async () => {
      checks.replaceChildren(el('p', 'Checking.', 'dim'));
      try { const d = await get('health'); if (stay(v)) checks.replaceChildren(...d.checks.map(c => { const p = el('p', '', c.bad ? 'bad' : 'good'); p.append(el('b', c.name), ` ${c.bad || 'works'}`); return p; })); } catch (e) { checks.replaceChildren(el('p', e.message, 'bad')); }
    };
    const row = (name, ...x) => box('set', el('span', name), ...x);
    const card = (title, ...x) => box('card', el('h2', title), ...x);
    main.append(head('Settings'), box('duo wide2',
      card('Him', row('Model', $('model')), row('Thinking', $('effort')), row('How he sounds', $('voices'))),
      card('Talking', row('Microphone', $('input')), row('Say his name to talk', $('wake')), loud, app ? label : ''),
      box('card', box('head', el('h2', 'Is everything connected?'), button('Check again', look)), checks), card('How much he used', used),
      card('What he may do', el('p', 'On his own: browse, run code, change files, fill in forms, edit your calendar.'), el('p', 'After your yes: spend money, delete something for good, message a person, change security.'), el('p', 'Only you: "are you human" checks and your passwords.')),
      card('Keys', box('keys', ...[['Command K', 'search everything, or tell him something'], ['Command 1 to 6', 'the screens'], ['Command N', 'new conversation'], ['Hold Space', 'talk'], ['Up arrow', 'your last message again'], ['Escape', 'stop him, or close'], ...app ? [['Control Option Space', 'bring him up from any app'], ['Control Option Return', 'let him work on your screen'], ['Escape or your mouse', 'stop or pause him while he works there']] : []].map(([k, t]) => { const p = el('p'); p.append(el('b', k), ` ${t}`); return p; })))));
    look();
    try {
      const u = await get('usage'); if (!stay(v)) return;
      const most = Math.max(1, ...u.days.map(d => d.new)), n = x => x >= 1e6 ? `${(x / 1e6).toFixed(1)} million` : x >= 1000 ? `${Math.round(x / 1000)} thousand` : `${x}`;
      const NAMES = { discord: 'Discord', api_server: 'here and jobs', cron: 'by the clock', oneshot: 'sorting mail and checks', local: 'terminal', gui: 'Hermes' };
      used.replaceChildren(box('bars', ...u.days.map(d => { const b = box('bar', el('i')); b.title = `${d.day}: ${n(d.new)}`; b.firstChild.style.height = `${d.new / most * 100}%`; return b; })), el('p', `${n(u.days.reduce((a, d) => a + d.new, 0))} tokens in two weeks, most on one day ${n(most)}. A token is about three quarters of a word.`), el('p', u.source.map(s => `${NAMES[s.name] ?? s.name}: ${n(s.new)}`).join(', ')), el('small', u.cost ? `About US$${u.cost} by Hermes's count.` : 'Hermes counts no extra cost: the models he used are part of a subscription, or have no known price.'));
    } catch (e) { used.replaceChildren(el('p', e.message, 'bad')); }
  }
  // ---- his own computer, to watch, or to take over for a moment
  async function desk(v) {
    const note = el('p', '', 'said'), asks = el('div'), view = el('div', '', 'desk'), acts = el('div', '', 'acts'); let mine = false, key = '';
    main.append(head('His desk', acts), el('p', 'This is his own computer. What he does here never shows up on your screen, and none of your files or logins are on it.', 'dim'), asks, note, view);
    let shown = '';
    const question = a => {
      if ((a?.request ?? '') === shown) return; shown = a?.request ?? ''; if (!a) return asks.replaceChildren();
      const said = el('p', '', 'said'), text = el('input'); text.placeholder = 'Your answer'; text.setAttribute('aria-label', 'Your answer to him');
      const answer = d => async () => { try { await get('desk', { do: d, request: a.request, text: text.value }); question(null); } catch (e) { say(said, e.message, true); } };
      const yes = el('div', '', 'acts'); yes.append(button(a.calls.length ? 'Yes, do it' : 'Send', answer('yes'), 'gold')); if (a.calls.length) yes.append(button('No', answer('no')));
      asks.replaceChildren(box('card', el('h2', 'He needs a yes'), el('p', `For: ${a.what}`, 'dim'), a.question && el('p', a.question), ...a.calls.map(c => el('p', c)), !a.calls.length && text, yes, said));
    };
    const look = setInterval(async () => { if (!stay(v)) return clearInterval(look); if (document.hidden) return; try { const d = await get('desk', {}); if (stay(v)) question(d.ask); } catch { } }, 5000);
    const show = () => {
      const f = document.createElement('iframe'); f.title = 'His desktop';
      f.src = `http://127.0.0.1:6080/vnc.html#autoconnect=true&resize=scale&reconnect=true&view_only=${!mine}&password=${encodeURIComponent(key)}`; view.replaceChildren(f);
      acts.replaceChildren(button(mine ? 'Just watch' : 'Take over', () => { mine = !mine; show(); }), button('Switch it off', () => go_('down')));
    };
    const go_ = async what => {
      if (what) { say(note, what === 'up' ? 'Starting. This takes up to a minute.' : 'Switching it off.', ''); acts.replaceChildren(); view.replaceChildren(); }
      try { const d = await get('desk', { do: what }); if (!stay(v)) return; say(note, ''); question(d.ask); key = d.key; if (d.on) show(); else acts.replaceChildren(button('Switch it on', () => go_('up'), 'gold')); } catch (e) { say(note, e.message, true); acts.replaceChildren(button('Try again', () => go_('up'))); }
    };
    await go_('');
  }
  const DRAW = { home, today, mail, work, notes, desk, chats, settings };

  // ---- Command K: go somewhere, find something, or tell him something
  const palette = $('palette'), ask = $('query'), found = $('found');
  let options = [], at = 0, asked = 0;
  function show() {
    found.replaceChildren(...options.map((o, i) => { const b = button('', () => choose(i), i === at ? 'line at' : 'line'); b.append(el('b', o.text), el('span', o.more ?? ''), el('small', o.kind)); return b; }));
    found.children[at]?.scrollIntoView({ block: 'nearest' });
  }
  function choose(i) { const o = options[i]; if (!o) return; palette.close(); o.act(); }
  const OPEN = { note: f => go('notes', { name: f.id }), chat: f => go('chats', { id: f.id, title: f.text }), mail: f => go('mail', { thread: f.id }), event: f => go('today', { day: f.id }) };
  async function search() {
    const q = ask.value.trim(), mine = ++asked, has = s => s.toLowerCase().includes(q.toLowerCase());
    const things = [...SCREENS.map(([id, name]) => ({ text: name, kind: 'screen', act: () => go(id) })), { text: 'New conversation', kind: 'do', act: () => $('new').click() }, { text: 'Add an event', kind: 'do', act: () => go('today', { add: true }) }, { text: 'Write an email', kind: 'do', act: () => go('mail', { write: true }) },
      ...window.webkit?.messageHandlers?.tell ? [{ text: 'Work on my screen', kind: 'do', act: () => chat.hands('') }] : [],
      { text: 'Hey Octavian on or off', kind: 'do', act: () => $('wake').click() }, ...(last?.schedules ?? []).map(s => ({ text: `Do now: ${s.name}`, kind: 'do', act: async () => { try { await get(`schedule/${s.id}`, { do: 'run' }); $('note').textContent = `${s.name} started. The result also goes to Discord.`; } catch (e) { $('note').textContent = e.message; } } }))].filter(o => !q || has(o.text));
    const tell = q ? [{ text: `Ask him: ${q}`, kind: 'Octavian', act: () => chat.say(q) }, { text: `Big job: ${q}`, kind: 'background', act: async () => { try { await get('job', { text: q }); go('today'); refresh(); } catch (e) { $('note').textContent = e.message; } } }, { text: `Keep it: ${q}`, kind: 'Inbox', act: async () => { try { await get('note', { capture: q }); $('note').textContent = 'It is in your Inbox.'; } catch (e) { $('note').textContent = e.message; } } }] : [];
    at = 0; options = [...things.slice(0, q ? 5 : 20), ...tell]; show();
    if (q.length < 2) return;
    try { const d = await get('find', { q }); if (mine !== asked) return; options = [...things.slice(0, 5), ...tell.slice(0, 1), ...d.found.map(f => ({ ...f, act: () => OPEN[f.kind](f) })), ...tell.slice(1)]; show(); } catch { /* the rest still works */ }
  }
  let wait;
  ask.oninput = () => { clearTimeout(wait); wait = setTimeout(search, 120); };
  ask.onkeydown = e => {
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); at = (at + (e.key === 'ArrowDown' ? 1 : -1) + options.length) % options.length; show(); }
    if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); clearTimeout(wait); if (options.length && ask.value.trim() === search.for) choose(at); else { search(); search.for = ask.value.trim(); choose(at); } }
  };
  const summon = () => { if (palette.open) return palette.close(); ask.value = ''; palette.showModal(); search(); ask.focus(); };
  palette.onclick = e => { if (e.target === palette) palette.close(); };
  $('search').onclick = summon;
  addEventListener('keydown', e => {
    if (!e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === 'k') { e.preventDefault(); summon(); }
    else if (e.key === 'n' && !e.shiftKey) { e.preventDefault(); $('new').click(); }
    else if (SCREENS[e.key - 1]) { e.preventDefault(); go(SCREENS[e.key - 1][0]); }
  });

  // ---- notices. The page looks every 20 seconds, and the app shows what is new when you are somewhere else.
  const told = new Set();
  let started = false;
  const away = () => document.hidden || !document.hasFocus();
  function notice(title, text, to) { if (app && away() && localStorage.getItem('notices') !== 'off') app.postMessage({ title, text: String(text).slice(0, 300), to }); }
  function seen(d) {
    last = d;
    const open = [...(d.questions ?? []).map(q => [`q${q.id}`, 'He needs a yes or no', q.what]), ...(d.jobs ?? []).filter(j => ['asks', 'done', 'failed'].includes(j.state)).map(j => [`${j.id}${j.state}${j.rounds}`, { asks: 'He asks you something', done: 'A job is done', failed: 'A job did not work' }[j.state], j.last || j.text])];
    for (const [id, title, text] of open) { if (!told.has(id) && started) notice(title, text, 'today'); told.add(id); }
    started = true;
    if (screen === 'home') home.draw?.(d);
    if (screen === 'mail') mail.draw?.(d);
    if (screen === 'work') work.draw?.(d);
    const key = JSON.stringify(d.schedules);
    if (screen === 'today' && today.draw && key !== today.key) { today.key = key; today.draw(); }
  }
  addEventListener('hashchange', () => go(location.hash.slice(1) || 'home'));
  go(location.hash.slice(1) || 'home');
  window.octavianGo = go;                    // the app calls this when you click a notice
  return { seen, notice, go, check: jobs.check, onRefresh(r) { refresh = r; } };
}
