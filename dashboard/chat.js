// The conversation: what you both said, what he is doing now, yes or no questions, and stop.
import { callsOut, doing, sentences, speakable, wantsHands, wantsLook } from './words.js';
import { createVoice } from './voice.js';
import { talking } from './stage.js';

const $ = id => document.getElementById(id);
let TOKEN = document.querySelector('meta[name=token]').content;
const DONE = ['completed', 'failed', 'cancelled', 'interrupted', 'lost'];
const sleep = ms => new Promise(r => setTimeout(r, ms));

export async function api(path, body, again) {
  let r;
  try { r = await fetch(`/api/${path}`, { method: body ? 'POST' : 'GET', headers: { 'X-Token': TOKEN }, body: body && (ArrayBuffer.isView(body) ? body : JSON.stringify(body)) }); }
  catch { throw Object.assign(new Error('The dashboard server is not running.'), { status: 0 }); }
  if (r.ok) return r;
  if (r.status === 401 && !again) {           // the server restarted: get the new token and do it after all
    const page = new DOMParser().parseFromString(await (await fetch('/')).text(), 'text/html').querySelector('meta[name=token]')?.content;
    if (page && page !== TOKEN) { TOKEN = document.querySelector('meta[name=token]').content = page; get.old = true; return api(path, body, true); }
  }
  throw Object.assign(new Error((await r.json().catch(() => ({}))).error ?? 'Something went wrong.'), { status: r.status });
}
export const get = async (path, body) => (await api(path, body)).json();
get.file = async (path, file) => { const r = await fetch(`/api/${path}`, { method: 'POST', headers: { 'X-Token': TOKEN, 'X-Name': encodeURIComponent(file.name || 'file') }, body: file }), d = await r.json(); if (!r.ok || d.error) throw new Error(d.error || 'That did not work.'); return d; };

export function startChat(orb, setSource) {
  const log = $('log'), box = $('text'), send = $('send'), note = $('note');
  // His panel can change size or be hidden while he writes. If you were at the newest words, you stay there.
  let end = true, tall = 0;
  const see = e => { if (log.clientHeight && (e?.type !== 'scroll' || log.clientHeight === tall)) end = log.scrollHeight - log.scrollTop - log.clientHeight < 40; };
  log.addEventListener('scroll', see); log.addEventListener('toggle', see, true);      // a step that you open can push the newest words away
  new ResizeObserver(() => { tall = log.clientHeight; if (end && tall) log.scrollTop = log.scrollHeight; }).observe(log);
  let run = null, words = null, resting, aloud = false, unsaid = '', muted = false, late = [], done = () => {};      // run: the reply in progress. words: the paragraph he is writing.

  const ASK = box.placeholder, UNSAID = globalThis.Highlight && CSS.highlights;
  // The words he has not said yet are dim, and they light up as he gets to them.
  let from = 0, saying = 0;
  function unsaidPart(sentence, seconds) {
    const p = words ?? [...log.querySelectorAll('.him')].at(-1); if (!UNSAID || !p) return;
    clearInterval(saying); box.placeholder = 'Just talk to interrupt';
    const all = document.createTreeWalker(p, NodeFilter.SHOW_TEXT), nodes = []; while (all.nextNode()) if (!all.currentNode.parentElement.closest('.copy')) nodes.push(all.currentNode);
    const text = nodes.map(n => n.data).join(''), start = text.indexOf(sentence.slice(0, 12), from), at = start < 0 ? from : start, began = performance.now();
    if (at < from || !text) return; from = at;
    const show = () => {
      const part = Math.min(1, (performance.now() - began) / 1000 / seconds); let cut = Math.round(at + sentence.length * part); while (cut < text.length && /\S/.test(text[cut])) cut++;
      let n = 0; const node = nodes.find(x => (n += x.data.length) > cut);
      if (!node?.isConnected) UNSAID.delete('unsaid'); else { const range = new Range(); range.setStart(node, cut - (n - node.data.length)); range.setEndAfter(p.lastChild); UNSAID.set('unsaid', new Highlight(range)); }
      if (part === 1) { from = Math.min(text.length, at + sentence.length); clearInterval(saying); }
    };
    saying = setInterval(show, 60); show();
  }
  const allSaid = () => { clearInterval(saying); UNSAID?.delete('unsaid'); from = 0; if (!voice.listening) box.placeholder = ASK; };
  // How large his newest words are: a line or two fill the window, a long answer reads like a page.
  function fit() {
    const p = words ?? [...log.querySelectorAll('.him')].at(-1), n = p?.textContent.length ?? 0, list = /\n\s*([-•*\d]|$)/m.test(p?.textContent ?? '');
    for (const old of log.querySelectorAll('[data-size]')) if (old !== p) delete old.dataset.size;
    if (p) p.dataset.size = n < 150 && !list ? 'l' : n < 380 && !list ? 'm' : 's';
    document.body.classList.toggle('long', p?.dataset.size === 's' || !!p?.matches('.him[data-size=m]') && log.scrollHeight > innerHeight * .5);
  }

  const mood = name => { clearTimeout(resting); orb.setState(name); };
  const rest = () => { resting = setTimeout(() => orb.setState(box.value ? 'listening' : 'idle'), 2500); };

  const tone = text => callsOut(text, late) ? 'callout' : 'speaking';
  const voice = createVoice({
    api, orb, mood, tone, setSource,
    onWords: text => say(text, true),
    onProblem: text => { note.textContent = text; },
    onState: s => {
      $('talk').setAttribute('aria-pressed', s === 'listening');
      box.placeholder = { listening: 'Listening. Go on.', opening: 'Opening the microphone', reading: 'One moment' }[s] ?? (voice?.talking ? 'Just talk to interrupt' : ASK);
      if (s === 'listening') { note.textContent = ''; talking(true); }
    },
    onSaying: unsaidPart,
  });
  // Read a spoken reply out loud, sentence by sentence, as it arrives.
  function utter(text, last) {
    if (!aloud) return;
    unsaid += text;
    let ready;
    [ready, unsaid] = last ? [[unsaid], ''] : sentences(unsaid);
    for (const s of ready) {
      if (/^\s*Sources?:/i.test(s)) muted = true;
      const clean = muted ? '' : speakable(s);
      if (/[a-z0-9]/i.test(clean)) voice.say(clean);
    }
  }

  // One look at the screen. Only the app can do this, only when you ask, and it goes with your next message.
  const eyes = window.webkit?.messageHandlers?.look;
  let picture = null;
  const unsee = () => { picture = null; $('seen').hidden = true; $('shot').removeAttribute('src'); $('look').setAttribute('aria-pressed', 'false'); };
  async function look() {
    try { picture = await eyes.postMessage(''); }
    catch (e) { note.textContent = String(e.message ?? e); return false; }
    $('shot').src = `data:image/jpeg;base64,${picture}`; $('seen').hidden = false; $('look').setAttribute('aria-pressed', 'true');
    return true;
  }
  $('look').hidden = !eyes;
  $('look').onclick = async () => { if (picture) unsee(); else await look(); box.focus(); };
  $('unsee').onclick = () => { unsee(); box.focus(); };

  function add(kind, text) {
    const atEnd = log.scrollHeight - log.scrollTop - log.clientHeight < 40;
    const p = document.createElement('p');
    p.className = kind; p.textContent = text;      // always as text, never as HTML
    log.append(p);
    if (kind === 'you') { end = true; for (const old of log.querySelectorAll('[data-size]')) delete old.dataset.size; }                // you asked, so you want to see what comes, also when he was hidden
    if (atEnd || kind === 'you') log.scrollTop = log.scrollHeight;
    return p;
  }
  // When a message is complete: links can be clicked, and there is a button to copy it.
  function complete(p) {
    const text = p.textContent;
    p.replaceChildren(...text.split(/(\*\*[^*\n]+\*\*|\[[^\]\n]+\]\(https?:\/\/[^)\s]+\)|https?:\/\/[^\s)>\]]*[^\s)>\].,;:!?])/).map(t => {      // bold and links
      const l = t.match(/^\[(.+)\]\((.+)\)$/) ?? (/^https?:/.test(t) && [0, t, t]);
      return l ? Object.assign(document.createElement('a'), { textContent: l[1], href: l[2], target: '_blank', rel: 'noopener noreferrer' }) : /^\*\*.+\*\*$/.test(t) ? Object.assign(document.createElement('b'), { textContent: t.slice(2, -2) }) : document.createTextNode(t);
    }));
    const b = Object.assign(document.createElement('button'), { type: 'button', className: 'copy', textContent: 'Copy' });
    b.onclick = async () => { try { await navigator.clipboard.writeText(text); b.textContent = 'Copied'; } catch { b.textContent = 'No'; } setTimeout(() => { b.textContent = 'Copy'; }, 1500); };
    p.append(b);
  }
  function write(text) {
    if (!words) { text = text.trimStart(); if (!text) return; words = add('him', ''); }
    const atEnd = log.scrollHeight - log.scrollTop - log.clientHeight < 40;
    words.append(text); fit();
    if (atEnd) log.scrollTop = log.scrollHeight;
  }
  function addStep(tool, preview, id) {
    const d = document.createElement('details'), s = document.createElement('summary');
    let pre;
    s.textContent = doing(tool, preview);
    d.append(s);
    d.ontoggle = async () => {
      if (!pre) { pre = document.createElement('pre'); pre.textContent = preview || tool; d.append(pre); see(); }     // only when opened, so copying the chat stays clean
      if (!d.open || d.dataset.full || d.classList.contains('now')) return;
      try { const { text } = await get(`result/${encodeURIComponent(id)}`); if (text) { pre.textContent = `${preview || tool}\n\n${text}`; d.dataset.full = 1; see(); } }
      catch (e) { note.textContent = e.message; }
    };
    const atEnd = log.scrollHeight - log.scrollTop - log.clientHeight < 40;
    let g = log.lastElementChild;                       // steps in a row are one line: the newest, and how many
    if (!g?.matches('.steps')) { g = Object.assign(document.createElement('details'), { className: 'steps' }); g.append(document.createElement('summary')); log.append(g); }
    g.append(d); const n = g.children.length - 1; g.firstChild.textContent = n > 1 ? `${s.textContent}, ${n} steps` : s.textContent;
    if (atEnd) log.scrollTop = log.scrollHeight;
    return d;
  }

  function question(p) {
    $('ask').hidden = false;
    talking(true); $('what').textContent = `He wants to run this and needs your yes${p.description ? ` (${p.description})` : ''}:`;
    $('command').textContent = p.command ?? '';
    const answer = choice => async () => {
      $('ask').hidden = true;
      try { await get(`answer/${run}`, { prompt_id: p.prompt_id, generation: p.execution_generation, choice }); mood('working'); }
      catch (e) { note.textContent = e.status === 409 ? 'That question is no longer open.' : e.message; }
    };
    $('yes').onclick = answer('once'); $('no').onclick = answer('deny');
    mood('listening');
    if (aloud) voice.say('I need your permission for something. It is on the screen.');
  }

  const stopper = on => { send.classList.toggle('stop', on); send.setAttribute('aria-label', on ? 'Stop' : 'Send'); send.title = send.getAttribute('aria-label'); };
  function busy(id) {
    run = id;
    stopper(!!id);
    if (!id) { $('ask').hidden = true; for (const d of log.querySelectorAll('.now')) d.classList.remove('now'); }
  }

  function finish(status, output) {
    if (output && !words) { write(output); utter(output); }
    utter('', true);
    const text = words?.textContent ?? '';
    for (const p of log.querySelectorAll('.him:not(:has(.copy))')) complete(p);
    note.textContent = { cancelled: 'Stopped.', interrupted: 'Hermes restarted, so that reply was cut off. Send it again.',
      lost: 'Hermes restarted, so that reply was cut off. Send it again.', failed: 'He could not finish that. Try again.' }[status] ?? '';
    busy(null);
    if (aloud && status === 'completed') voice.finish(() => { allSaid(); rest(); }); else { voice.hush(); allSaid(); rest(); }
    aloud = false;
    done(status === 'completed' ? text : '');
  }

  // Follow one reply to its end, even if Hermes restarts in the middle.
  async function follow(id, spoken = false) {
    let after = '';
    aloud = spoken; unsaid = ''; muted = false;
    words = null; busy(id); mood('thinking');
    const steps = {};
    const on = {
      'message.delta': e => { write(e.delta); if (e.delta.trim() && !aloud) mood(tone(words?.textContent ?? '')); utter(e.delta); },
      'tool.started': e => { utter('', true); words = null; const d = steps[e.tool_call_id] = addStep(e.tool, e.preview, e.tool_call_id); d.classList.add('now'); if (!voice.talking) mood('working'); orb.step(); },
      'tool.completed': e => { const d = steps[e.tool_call_id]; d?.classList.remove('now'); d?.classList.toggle('failed', !!e.error); if (!voice.talking) mood('thinking'); },
      'approval.request': question,
      'approval.settled': () => { $('ask').hidden = true; },
    };
    while (run === id) {
      try {
        const reader = (await api(`events/${id}${after}`)).body.pipeThrough(new TextDecoderStream()).getReader();
        for (let text = ''; ;) {
          const { done, value } = await reader.read();
          if (done || run !== id) break;
          const lines = (text += value).split('\n');
          text = lines.pop();
          for (const line of lines) {
            if (!line.startsWith('data:')) continue;
            const e = JSON.parse(line.slice(5));
            if (e.seq !== undefined) after = `?after=${e.seq}`;
            note.textContent = '';
            on[e.event]?.(e);
            if (DONE.includes(e.event.slice(4)) && e.event.startsWith('run.')) return finish(e.event.slice(4), e.output);
          }
        }
      } catch { /* the check below says what happened */ }
      if (run !== id) return;
      try {
        const r = await get(`run/${id}`);
        if (DONE.includes(r.status)) return finish(r.status, r.output);
      } catch (e) { note.textContent = `${e.message} Trying again.`; if (e.status === 401) return location.reload(); }
      await sleep(1500);
    }
  }

  async function stop() {
    voice.hush(); allSaid(); aloud = false;
    if (!run) { rest(); return; }
    try { await get(`stop/${run}`, {}); }
    catch (e) { note.textContent = e.message; }
  }

  // The floating bar of the Mac app. In a browser there is none, so he answers in words.
  const hands = text => { const app = window.webkit?.messageHandlers?.tell; app?.postMessage({ screen: text }); return !!app; };

  async function say(heard, spoken = false) {
    let text = (heard ?? box.value).trim() || (picture || files.length ? 'Look at this.' : '');
    if (!text || say.sending) return;
    say.sending = true;
    try {
      if (!picture && !files.length && wantsHands(text) && hands(text)) { if (!heard) box.value = ''; note.textContent = 'He works on your screen now. The bar at the top shows each step.'; return; }
      if (eyes && !picture && wantsLook(text) && !await look()) { if (heard) box.value = heard; return; }
      if (run || voice.talking) await stop();     // talking over him stops him
      if (files.length) text += `\n\nFrom me:\n${files.map(f => f.path).join('\n')}`;
      const { run: id } = await get('say', { text, spoken, ...picture && { look: picture } });
      busy(null);
      if (!heard) box.value = '';
      note.textContent = '';
      add('you', text + (picture ? ' (with your screen)' : ''));
      unsee(); files = []; showFiles(); talking(true);      // you asked, so you want to see the answer
      follow(id, spoken);
    } catch (e) { note.textContent = e.message; if (heard) box.value = heard; if (e.status === 401) location.reload(); }   // your words stay in the box
    finally { say.sending = false; }
  }

  // Files: drop them on the window, paste them, or choose them. They are kept on this Mac, and he gets their place with your next message.
  let files = [];
  function showFiles() {
    $('files').hidden = !files.length;
    $('files').replaceChildren(...files.map(f => { const b = Object.assign(document.createElement('button'), { type: 'button', textContent: `${f.name}  ×`, title: 'Leave it out' }); b.onclick = () => { files = files.filter(x => x !== f); showFiles(); }; return b; }));
  }
  async function attach(list) {
    for (const f of list) {
      if (f.size > 25e6) { note.textContent = `${f.name} is larger than 25 MB.`; continue; }
      note.textContent = `Adding ${f.name}.`;
      try {
        const r = await fetch('/api/attach', { method: 'POST', headers: { 'X-Token': TOKEN, 'X-Name': encodeURIComponent(f.name || 'picture.png') }, body: f }), d = await r.json();
        if (!r.ok) throw new Error(d.error);
        files.push(d); note.textContent = '';
      } catch (e) { note.textContent = `${f.name} was not added. ${e.message}`; }
    }
    showFiles(); box.focus();
  }
  $('attach').onclick = () => $('pick').click();
  $('pick').onchange = () => { attach([...$('pick').files]); $('pick').value = ''; };
  addEventListener('dragover', e => { if (e.dataTransfer?.types.includes('Files')) { e.preventDefault(); document.body.classList.add('drop'); } });
  addEventListener('dragleave', e => { if (!e.relatedTarget) document.body.classList.remove('drop'); });
  addEventListener('drop', e => { document.body.classList.remove('drop'); if (e.dataTransfer?.files.length) { e.preventDefault(); attach([...e.dataTransfer.files]); } });
  box.addEventListener('paste', e => { const got = [...e.clipboardData.files]; if (got.length) { e.preventDefault(); attach(got); } });

  $('form').onsubmit = e => { e.preventDefault(); run && !box.value.trim() ? stop() : say(); };
  box.onkeydown = e => { if (e.key === 'ArrowUp' && !box.value) { const mine = [...log.querySelectorAll('.you')].at(-1)?.textContent; if (mine) { e.preventDefault(); box.value = mine.split('\n\nFrom me:')[0]; box.oninput(); } } if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); say(); } };
  box.oninput = () => {
    stopper(!!run && !box.value.trim());
    if (!run) mood(box.value ? 'listening' : 'idle');
  };
  addEventListener('keydown', e => { if (e.key === 'Escape' && !$('palette').open) { if (voice.listening) voice.stop(); else if (run || voice.talking) stop(); else talking(false); } });
  $('close').onclick = () => { if (voice.talking) stop(); talking(false); };

  // Talk: hold and speak, or tap and speak. Space (when the box is empty), the orb, or the button.
  let pressed = 0;
  const press = () => { if (voice.listening) { pressed = 0; voice.stop(); } else { pressed = performance.now(); voice.start(true); } };
  const release = () => { if (!pressed) return; if (performance.now() - pressed < 400) voice.handsFree(); else voice.stop(); pressed = 0; };
  const canTalk = e => e.code === 'Space' && !e.ctrlKey && !e.metaKey && !e.altKey && !e.isComposing
    && (e.target === box ? !box.value : e.target === document.body || e.target === log);
  addEventListener('keydown', e => { if (canTalk(e)) { e.preventDefault(); if (!e.repeat) press(); } });
  addEventListener('keyup', e => { if (e.code === 'Space') release(); });
  addEventListener('blur', release);
  for (const el of [$('orb'), $('talk')]) {
    el.onpointerdown = e => { if (e.button) return; e.preventDefault(); el.setPointerCapture(e.pointerId); press(); };
    el.onpointerup = el.onpointercancel = release;
  }
  $('talk').onclick = e => { if (e.detail === 0) { press(); release(); } };       // from the keyboard

  $('voices').ontoggle = async () => {
    if (!$('voices').open) return;
    try {
      const { chosen, voices } = await get('voices');
      $('list').replaceChildren(...voices.map(v => {
        const row = document.createElement('div'), hear = document.createElement('button'), use = document.createElement('button');
        const name = Object.assign(document.createElement('span'), { textContent: v.name });
        hear.textContent = 'Hear'; hear.type = use.type = 'button';
        hear.onclick = () => voice.sample(v.id).catch(e => { note.textContent = e.message; });
        use.textContent = v.id === chosen ? 'In use' : 'Use'; use.setAttribute('aria-pressed', v.id === chosen);
        use.onclick = async () => { try { await get('voice', { voice: v.id }); $('voices').ontoggle(); } catch (e) { note.textContent = e.message; } };
        row.append(name, hear, use);
        return row;
      }));
    } catch (e) { note.textContent = e.message; }
  };
  // Which model he uses, and how long he thinks
  async function models() {
    const box = $('model'), { groups, chosen, effort } = await get('models'), key = m => `${m.provider} ${m.model}`;
    box.replaceChildren(...groups.map(g => { const o = document.createElement('optgroup'); o.label = g.name; o.append(...g.models.map(m => new Option(m.name, key(m)))); return o; }));
    box.value = key(chosen); $('effort').value = effort;
    box.onchange = async () => {
      const [provider, model] = box.value.split(' ');
      box.disabled = true; note.textContent = 'Trying that model.';
      try { await get('model', { provider, model }); note.textContent = 'He uses it from your next message.'; chosen.provider = provider; chosen.model = model; }
      catch (e) { note.textContent = e.message; box.value = key(chosen); }
      box.disabled = false;
    };
    $('effort').onchange = () => get('model', { effort: $('effort').value }).catch(e => { note.textContent = e.message; });
  }
  models().catch(() => { $('model').hidden = true; });

  // Hey Octavian. Always off when the page opens: the microphone starts only when you ask for it.
  async function wake(on) {
    try { await voice.wait(on); } catch { on = false; note.textContent = 'He cannot listen for his name: the microphone is blocked.'; }
    $('wake').setAttribute('aria-pressed', on); $('wakes').hidden = !on;
  }
  $('wakes').onclick = $('wake').onclick = () => { const on = $('wake').getAttribute('aria-pressed') !== 'true'; wake(on); };

  // Which microphone
  const saved = () => { try { return JSON.parse(localStorage.getItem('mic')); } catch { return null; } };
  function mics(list) {
    const now = saved(), all = now && !list?.some(m => m.label === now.label) ? [now, ...(list ?? [])] : list ?? [];
    $('input').replaceChildren(new Option('Default microphone', ''), ...all.map(m => new Option(m.label, m.id)), new Option(list ? 'Look again' : 'Show all microphones', '?'));
    $('input').value = all.find(m => m.label === now?.label)?.id ?? '';
    $('input').onchange = async () => {
      const id = $('input').value;
      try {
        if (id === '?') { mics(await voice.mics()); note.textContent = 'Now pick one from the list.'; return; }
        if (id) localStorage.setItem('mic', JSON.stringify(all.find(m => m.id === id))); else localStorage.removeItem('mic');
        note.textContent = ''; await voice.changed();
      } catch { note.textContent = 'The microphone did not open. Check that macOS allows it for Octavian.'; mics(list); }
    };
  }
  mics();

  $('new').onclick = async () => {
    if (run || voice.talking) await stop();
    try { await get('new', {}); busy(null); words = null; files = []; showFiles(); log.replaceChildren(); note.textContent = ''; mood('idle'); talking(true); box.focus(); }
    catch (e) { note.textContent = e.message; }
  };

  async function open() {
    log.replaceChildren(); words = null;
    for (;;) {
      try {
        const { items, run: live } = await get('state');
        if (live) { const i = items.findLastIndex(m => m.you === live.text); if (i >= 0) items.length = i; items.push({ you: live.text }); }
        for (const m of items) if (m.tool) addStep(m.tool, m.preview, m.id); else { const p = add(m.you ? 'you' : 'him', m.you ?? m.him); if (m.him) complete(p); }
        fit();
        log.scrollTop = log.scrollHeight;
        note.textContent = '';
        if (live) follow(live.id);
        return box.focus();
      } catch (e) { note.textContent = `${e.message} Trying again.`; await sleep(2000); }
    }
  }
  open();

  return {
    hands,
    draft(text) { box.value = text; box.focus(); box.setSelectionRange(text.length, text.length); box.oninput(); },     // you still press Send
    say(text) { say(text); },
    busy: () => !!run,
    reopen() { talking(true); return open(); },
    overdue(list) { late = list; },
    whenDone(then) { done = then; },
  };
}
