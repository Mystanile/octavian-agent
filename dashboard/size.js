// The edge between a list and what you opened from it: you can drag it, and the size stays on this Mac.
const root = document.documentElement, KEY = 'sizes';
const read = () => { try { const w = JSON.parse(localStorage.getItem(KEY))?.split; return w > 0 && Number.isFinite(w) ? w : 0; } catch { return 0; } };
const put = px => px > 0 ? root.style.setProperty('--set-split', `${Math.round(px)}px`) : root.style.removeProperty('--set-split');
const keep = px => { try { localStorage.setItem(KEY, JSON.stringify({ split: px })); } catch { /* it still works until you close the window */ } };

export function edge() {
  const g = document.createElement('hr'), now = () => g.getBoundingClientRect().left - g.parentElement.getBoundingClientRect().left - 8;      // the column, not the list: its rows stick out a little
  g.className = 'edge'; g.tabIndex = 0; g.title = 'Drag to resize. Double-click for the usual size.';
  g.setAttribute('aria-label', 'Width of the list'); g.setAttribute('aria-orientation', 'vertical'); g.setAttribute('aria-valuenow', 0);
  const tell = () => g.setAttribute('aria-valuenow', Math.round(now())), done = () => { put(now()); keep(now()); tell(); };      // what really fits is kept, not how far you pulled
  let off = null, moved = false;
  g.onpointerdown = e => { if (e.button) return; e.preventDefault(); g.setPointerCapture(e.pointerId); off = now() - e.clientX; moved = false; document.body.classList.add('sizing'); };
  g.onpointermove = e => { if (off === null) return; const want = e.clientX + off; if (moved ||= Math.abs(want - now()) > 2) put(Math.max(1, want)); };
  g.onpointerup = g.onpointercancel = g.onlostpointercapture = () => { if (off === null) return; off = null; document.body.classList.remove('sizing'); if (moved) done(); };      // a click is no new size
  g.ondblclick = () => { put(0); keep(0); tell(); };
  g.onkeydown = e => { const way = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (!way) return; e.preventDefault(); put(now() + way * 24); done(); };
  g.onfocus = tell;
  return g;
}
export const startSizes = () => put(read());
