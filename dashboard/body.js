// Octavian's body language. It decides how each of the eight arms and the whole body are held; orb.js draws it. No graphics here.
export const ARMS = 8, TAU = Math.PI * 2;

// Each arm is [lift, reach, curl, swing toward the aim, width of the veil]
const REST = { idle: [0, 0, 0, 0, 1], listening: [.22, .02, -.25, .12, .85], thinking: [.05, -.32, .75, 0, .6], working: [0, -.05, .3, 0, .8], speaking: [.10, .02, 0, 0, 1], callout: [.5, .30, -.45, 0, .32] };
export class Pose {
  constructor() { this.arms = Array.from({ length: ARMS }, () => ({ at: [0, -.6, 1, 0, .4], v: [0, 0, 0, 0, 0], kick: 0 })); this.body = { at: [0, 0, 0, 0, 0], v: [0, 0, 0, 0, 0] }; this.name = 'idle'; this.t = 0; this.usual = 0; this.wait = 0; this.side = 1; this.turned = 0; this.aim = 0; this.aimUp = 0; this.mood = null; this.beat = 0; this.shake = 0; }
  setState(n) { if (n === this.name) return; this.name = n; this.mood = null; }
  // One real step of work: one arm after the other reaches out.
  step() { const arm = this.arms[this.turn = ((this.turn ?? -1) + 3) % ARMS]; arm.v[0] += 3.2; arm.v[1] += 2.4; }
  // how much arm i faces direction a, as you see it: 1 toward it, -1 away
  faces(i, a) { return Math.cos(i * TAU / ARMS + this.turned - a); }
  // A gesture for the words he says: offer, other, both, big, small, no, count (n arms) or point.
  say(name, hold = 1.5, n = 2) {
    if (name === 'other' || name === 'point') this.side = -this.side;
    if (name === 'no') this.shake = 1.15;
    const a = this.side > 0 ? .55 : Math.PI - .55, order = this.arms.map((_, i) => i).sort((x, y) => this.faces(y, a) - this.faces(x, a));
    const pair = this.arms.map((_, i) => i).sort((x, y) => Math.abs(this.faces(y, 0)) - Math.abs(this.faces(x, 0)));
    this.aim = a; this.aimUp = name === 'point' ? .42 : .12;
    const set = i => ({
      offer: () => order.indexOf(i) < 4 ? [.20, .28, -.35, .42, 1.35] : [-.12, -.18, .25, 0, .8],
      other: () => order.indexOf(i) < 4 ? [.20, .28, -.35, .42, 1.35] : [-.12, -.18, .25, 0, .8],
      both: () => [.42, .22, -.55, 0, 1.5],
      big: () => [.30, .62, -.60, 0, 1.9],
      small: () => [.62, -.66, 1.5, 0, .35],
      no: () => [-.30, -.12, .35, 0, .7],
      count: () => pair.indexOf(i) < n ? [1.0, .16, -.55, 0, .42] : [-.42, -.42, .55, 0, .6],
      point: () => order.indexOf(i) < 3 ? [0, .55, -.65, 1, .20] : [-.10, -.42, .7, 0, .55],
    })[name]();
    this.mood = { name, arms: this.arms.map((_, i) => set(i)), left: hold };
  }
  update(dt, level, calm = 1) {
    this.t += dt; this.wait -= dt; this.usual += (level - this.usual) * (1 - Math.exp(-dt * 2.5));
    if (this.mood && (this.mood.left -= dt) < 0) this.mood = null;
    this.shake = Math.max(0, this.shake - dt); level *= calm;
    let hit = false;
    if (this.name === 'speaking' && this.wait < 0 && level > .25 && level - this.usual > .1) { hit = true; this.wait = .26; this.beat++; }
    const m = this.mood?.name, lean = { offer: this.side, other: this.side, point: this.side * 1.5 }[m] ?? 0;
    this.arms.forEach((arm, i) => {
      const goal = (this.mood?.arms[i] ?? REST[this.name]).slice();
      if (this.name === 'idle') goal[0] += .10 * Math.sin(this.t * .8 - i * .7);
      if (this.name === 'thinking') goal[0] += .5 * Math.max(0, Math.sin(this.t * 2.6 - i * TAU / ARMS)) ** 3;
      if (this.name === 'listening') goal[0] += .2 * this.usual;
      if (hit) { const mine = (i + this.beat) % 2 ? .45 : 1, s = (.5 + level) * mine; arm.v[0] += 2.5 * s; arm.v[1] += 1.5 * s; arm.v[4] += 2.2 * s; }      // a stressed word goes through the whole body
      this.spring(arm, goal, m === 'no' || m === 'small' ? 95 : 62, dt);
    });
    if (hit) { this.body.v[0] += .9 * level; this.body.v[4] += .9 * level; }
    this.spring(this.body, [m === 'point' ? .06 : m === 'big' ? -.12 : .02, -lean * .16, Math.sin((1.15 - this.shake) * 15) * .62 * Math.min(1, this.shake * 1.6), lean * .22, m === 'small' ? -.10 : m === 'big' || m === 'both' ? .10 : 0], 70, dt);   // nod, tilt, turn, x, y
  }
  spring(p, goal, k, dt) { for (let n = 0; n < goal.length; n++) { p.v[n] += ((goal[n] - p.at[n]) * k - p.v[n] * 1.25 * Math.sqrt(k)) * dt; p.at[n] += p.v[n] * dt; } }
}
