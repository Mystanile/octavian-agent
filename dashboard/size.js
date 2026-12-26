// The edges you can drag, and the button that puts him away. What you choose stays on this Mac.
const root = document.documentElement, $ = id => document.getElementById(id), HIDE = 160;      // dragged narrower than this, he goes away
const read = () => { try { return JSON.parse(localStorage.getItem('sizes')) ?? {}; } catch { return {}; } };
const keep = more => { try { localStorage.setItem('sizes', JSON.stringify({ ...read(), ...more })); } catch { /* it still works until you close the window */ } };

// each edge: what it is called, how big its part is now, how big it would be with the pointer here, and which way makes it bigger
const EDGES = {
  his: { label: 'Width of his panel', now: () => document.querySelector('footer').offsetWidth, at: e => innerWidth - e.clientX, more: 'ArrowLeft', less: 'ArrowRight' },
  list: { label: 'Width of what needs you', now: () => $('main').offsetWidth, at: e => innerWidth - e.clientX, more: 'ArrowLeft', less: 'ArrowRight' },
  orb: { label: 'Height of the orb', across: true, now: () => $('orb').offsetHeight, at: e => e.clientY - $('orb').offsetTop, more: 'ArrowDown', less: 'ArrowUp' },
  split: { label: 'Width of the list', now: g => g.previousElementSibling.offsetWidth, at: (e, g) => e.clientX - g.parentNode.getBoundingClientRect().left, more: 'ArrowRight', less: 'ArrowLeft' },
};
const put = (name, px) => px > 0 && Number.isFinite(px) ? root.style.setProperty(`--set-${name}`, `${Math.round(px)}px`) : root.style.removeProperty(`--set-${name}`);

/** Shows him, or gives the whole window to your work. */
export function showHim(on) {
  document.body.classList.toggle('alone', !on); keep({ alone: !on });
  const b = $('him'); b.setAttribute('aria-pressed', on); b.title = on ? 'Hide Octavian' : 'Show Octavian'; b.setAttribute('aria-label', b.title);
}

/** You need to see him now. On the home page he is there anyway, so what you chose for the other screens stays. */
export const callHim = () => { if (document.body.classList.contains('docked')) showHim(true); };

export function edge(name) {
  const { label, across, now, at, more, less } = EDGES[name], g = document.createElement('hr');
  g.className = `edge ${name}`; g.tabIndex = 0; g.title = 'Drag to resize. Double-click for the usual size.';
  g.setAttribute('aria-label', label); g.setAttribute('aria-orientation', across ? 'horizontal' : 'vertical');
  const tell = () => g.setAttribute('aria-valuenow', now(g));
  // what really fits is kept, not how far you pulled
  const done = () => { put(name, now(g)); keep({ [name]: now(g) }); tell(); };
  let off = null, start = 0, want = 0;
  g.onpointerdown = e => { if (e.button) return; e.preventDefault(); g.setPointerCapture(e.pointerId); start = want = now(g); off = want - at(e, g); document.body.classList.add('sizing', ...across ? ['across'] : []); };
  g.onpointermove = e => { if (off === null) return; want = at(e, g) + off; if (Math.abs(want - start) > 2) { start = -1; put(name, Math.max(1, want)); } };
  g.onpointerup = g.onpointercancel = g.onlostpointercapture = () => {
    if (off === null) return;
    off = null; document.body.classList.remove('sizing', 'across');
    if (start >= 0) return;                        // a click is no new size
    if (name === 'his' && want < HIDE) { put(name, read()[name]); showHim(false); } else done();
  };
  g.ondblclick = () => { put(name); keep({ [name]: undefined }); tell(); };
  g.onkeydown = e => { const way = e.key === more ? 1 : e.key === less ? -1 : 0; if (!way) return; e.preventDefault(); put(name, now(g) + way * 24); done(); };
  g.onfocus = tell; g.setAttribute('aria-valuenow', 0);
  return g;
}

export function startSizes() {
  const kept = read();
  for (const name of Object.keys(EDGES)) put(name, kept[name]);
  document.body.append(edge('his'), edge('list'), edge('orb'));
  $('him').onclick = () => showHim(document.body.classList.contains('alone'));
  showHim(!kept.alone);
}
