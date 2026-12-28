// Where he is in the window, and where his light falls. The page says what it shows, and he moves there.
const body = document.body;
const PLACES = {              // x and y from -1 to 1, and how near
  home: [.72, .16, 1.75], other: [1.02, 1.02, 1.5], talk: [0, .24, 1.3], long: [0, .74, .9], check: [-.9, .44, .95],
};
const SMALL = { home: [0, .62, 1.1], other: [1, 1, .9], talk: [0, .34, 1.1], long: [0, .8, .8], check: [0, .5, 1] };

export function startStage(orb) {
  let at = '';
  const light = () => {        // the bright edge of every piece of glass faces him
    const x = innerWidth / 2 * (1 + orb.view.x), y = innerHeight / 2 * (1 - orb.view.y);
    for (const g of document.querySelectorAll('.glass, #main > .card, .file')) {
      const r = g.getBoundingClientRect(); if (!r.width) continue;
      const a = Math.round(Math.atan2(x - (r.x + r.width / 2), (r.y + r.height / 2) - y) * 180 / Math.PI / 5) * 5, was = parseFloat(g.style.getPropertyValue('--lit'));
      const near = Number.isFinite(was) ? was + ((a - was + 540) % 360 + 360) % 360 - 180 : a;      // the short way round
      if (near !== was) g.style.setProperty('--lit', `${near}deg`);
    }
  };
  function stage(now) {
    const c = body.classList, name = c.contains('check') ? 'check' : c.contains('talk') ? c.contains('long') ? 'long' : 'talk' : body.dataset.screen === 'home' ? 'home' : 'other';
    const [x, y, z] = (innerWidth < 821 ? SMALL : PLACES)[name]; orb.place(name === 'home' && innerWidth < 1180 && innerWidth > 820 ? .95 : x, y, z, now === true || !at); at = name;
  }
  new MutationObserver(stage).observe(body, { attributes: true, attributeFilter: ['class', 'data-screen'] });
  addEventListener('resize', () => stage(true)); setInterval(light, 300); stage(true); light();
}

/** Opens or closes the conversation, over whatever screen you are on. */
export function talking(on) { body.classList.toggle('talk', on); }
