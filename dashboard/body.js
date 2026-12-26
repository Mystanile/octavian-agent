// Octavian's body language. It decides how each tentacle and the orb are held; orb.js draws it. No graphics here.
//
// A tentacle's pose is [lift, reach, curl]. lift: raises the outer part. reach: stretches outward.
// curl: wraps further round the orb, or opens away from it when negative.
// The orb's pose is [nod, tilt]: toward you, and to the side like a tilted head.

// rest: how a state holds itself. snap: how quickly it moves. move: what tentacle i does over time.
const POSTURE = {
  // Relaxed: slow breathing, and now and then one tentacle stretches.
  idle:      { rest: [0, 0, 0], head: [0, 0], snap: 9, move: (i, t) => [0.07 * Math.sin(t * 0.9 - i * 0.4), 0, 0] },
  // Attentive: raised, open and very still, with the head tilted. It nods when you pause.
  listening: { rest: [0.26, 0.04, -0.30], head: [0.10, 0.13], snap: 22, move: () => [0, 0, 0] },
  // Thinking: drawn in close, looking away, tentacles drumming one after another like fingers.
  thinking:  { rest: [-0.04, -0.10, 0.35], head: [-0.13, -0.12], snap: 45,
               move: (i, t) => [0.34 * Math.max(0, Math.sin(t * 2.6 - i * Math.PI / 4)) ** 3, 0, 0] },
  // Working: busy hands, neighbours taking turns.
  working:   { rest: [0, 0, 0.1], head: [0.05, 0], snap: 40,
               move: (i, t) => { const s = Math.sin(t * 2.2 + i * Math.PI / 2); return [0.11 * s, 0.07 * s, 0]; } },
  // Speaking: open and loose. The gestures come from the sound of the voice.
  speaking:  { rest: [0.05, 0.02, -0.12], head: [0.03, 0], snap: 50, move: () => [0, 0, 0] },
  // Calling you out: raised, spread wide and leaning in, and it does not fidget.
  callout:   { rest: [0.42, 0.10, -0.40], head: [0.17, 0], snap: 70, move: () => [0, 0, 0] },
};

// What a tentacle does with a stressed word, at full strength.
const GESTURES = [
  [0.62, 0.10, -0.25],    // raise it
  [0.28, 0.24, -0.55],    // open it outward
  [-0.40, 0.12, -0.10],   // press it down
];

// Hands. Three tentacles on one side unwind and act as the fingers of a hand.
// Each finger is [knuckle, tip], as you see it: x outward to that side, y up, z toward you. The orb's radius is 1.
// Fingers go from the one nearest you to the one furthest away.
const HANDS = {
  offer: [[[1.70, -0.75, 1.20], [2.10, -0.42, 1.60]], [[1.95, -0.68, 0.75], [2.55, -0.10, 0.90]], [[1.90, -0.45, 0.25], [2.40, 0.25, 0.20]]],   // palm up
  point: [[[1.60, -0.45, 1.00], [1.15, -0.72, 1.25]], [[1.75, 0.25, 0.70], [2.45, 0.85, 0.85]], [[1.70, -0.30, 0.70], [1.35, -0.62, 1.05]]],   // one finger out, two folded
};

const TUCKED = [-0.10, -0.30, 0.45];    // the other tentacles keep out of the way of a raised hand

export class Body {
  constructor(random = Math.random) {
    this.random = random;
    this.arms = Array.from({ length: 8 }, () => ({ at: [0, 0, 0], speed: [0, 0, 0], add: [0, 0, 0], hold: 0,
      hand: 0, handSpeed: 0, finger: null }));    // hand: 0 in orbit, 1 fully part of a hand
    this.hands = { 1: 0, [-1]: 0 };                // seconds left for the hand on your right and on your left
    this.side = 1; this.turned = 0; this.scripted = false; this.pause = 1; // turned: how far the orb has spun
    this.head = { at: [0, 0], speed: [0, 0], add: [0, 0], hold: 0 };
    this.name = 'idle';
    this.time = 0; this.usual = 0; this.wait = 0; this.talked = 0; this.quiet = 0; this.turn = 0;
  }

  setState(name) { this.name = name; this.wait = 0.4; this.talked = 0; this.quiet = 0; this.pause = 1; this.scripted = false;
    this.drop(1); this.drop(-1);
  }

  // Hold a gesture for a moment. The spring carries the part there and back.
  gesture(part, pose, strength, seconds) { part.add = pose.map(v => v * strength); part.hold = seconds; }

  // A gesture whose neighbours follow partway, like the fingers of a hand.
  sweep(i, pose, strength, seconds) {
    for (const [by, share] of [[7, 0.45], [1, 0.45], [0, 1]]) this.gesture(this.arms[(i + by) % 8], pose, strength * share, seconds);
  }

  // Make a hand on one side from the three tentacles that already face that way.
  raise(shape, side, seconds) {
    const at = i => { const a = i * Math.PI / 4 + this.turned; return { i, z: -Math.sin(a), near: Math.cos(a) * side * 0.85 - Math.sin(a) * 0.5 }; };
    if (!(this.hands[side] > 0)) {
      this.arms.forEach(a => { if (a.finger?.side === side) a.finger = null; });
      const free = this.arms.map((_, i) => at(i)).filter(f => !this.arms[f.i].finger);
      free.sort((a, b) => b.near - a.near).slice(0, 3).sort((a, b) => b.z - a.z)
        .forEach((f, n) => { this.arms[f.i].finger = { side, n }; });
    }
    for (const a of this.arms) if (a.finger?.side === side) [a.finger.knuckle, a.finger.tip] = HANDS[shape][a.finger.n].map(([x, y, z]) => [x * side, y, z]);
    this.hands[side] = seconds;
    this.side = side;
  }
  drop(side) { this.hands[side] = 0; }

  // A gesture that goes with the meaning of the words: offer, other (the other hand), both, or point.
  say(name, scripted = true) {
    this.scripted = scripted; this.pause = 0;
    const side = name === 'other' || name === 'point' ? -this.side : this.side;
    if (name !== 'both') this.drop(-side);
    this.raise(name === 'point' ? 'point' : 'offer', side, 3.5);
    if (name === 'both') this.raise('offer', -side, 3.5);
  }

  // One real step of work: the next tentacle reaches out and comes back.
  step() { this.gesture(this.arms[this.turn = (this.turn + 3) % 8], [0.40, 0.30, -0.45], 1, 0.35); }

  update(dt, level, calm = 1) {
    this.time += dt; this.wait -= dt;
    this.usual += (level - this.usual) * (1 - Math.exp(-dt * 2.5));
    const pick = n => Math.floor(this.random() * n);

    for (const side of [1, -1]) this.hands[side] -= dt;
    if (this.name === 'speaking') {
      // Without the words, the sound still shows where a phrase begins. Each phrase goes to the other hand.
      if (level < 0.12) {
        this.pause += dt;
        if (this.pause > 0.8) { this.drop(1); this.drop(-1); }
      } else if (level > 0.25) {
        if (this.pause > 0.2 && !this.scripted) this.say(this.random() < 0.3 ? 'point' : 'other', false);
        this.pause = 0;
      }
    }
    if (this.name === 'speaking' && this.wait < 0 && level > 0.25 && level - this.usual > 0.12) {
      // A stressed word. One tentacle gestures, or an opposite pair on a loud one.
      const strength = 0.6 + 0.5 * level, hold = 0.30 + 0.25 * level;
      const fingers = this.arms.filter(a => a.finger && this.hands[a.finger.side] > 0);
      if (fingers.length) for (const a of fingers) this.gesture(a, [0.20, 0.04, 0], strength, 0.16);   // the raised hand beats time
      else {
        const pose = GESTURES[pick(GESTURES.length)];
        this.turn = (this.turn + 1 + pick(7)) % 8;             // never the same one twice in a row
        this.sweep(this.turn, pose, strength, hold);
        if (level > 0.8) this.sweep(this.turn + 4, pose, strength, hold);
      }
      this.gesture(this.head, [0.07, (this.random() - 0.5) * 0.16], strength, 0.25);
      this.wait = 0.32 + 0.35 * this.random();
    }
    if (this.name === 'listening') {
      // Nod when you pause after saying something.
      if (level > 0.15) { this.talked += dt; this.quiet = 0; } else this.quiet += dt;
      if (this.talked > 0.5 && this.quiet > 0.35) { this.gesture(this.head, [0.20, 0], 1, 0.22); this.talked = 0; }
    }
    if (this.name === 'idle' && this.wait < 0) {
      this.gesture(this.arms[pick(8)], [0.34, 0.14, -0.45], 1, 1.3);
      this.wait = 4 + 4 * this.random();
    }

    const { rest, head, snap, move } = POSTURE[this.name];
    const perk = this.name === 'listening' ? 0.16 * this.usual : 0;    // it lifts a little while you talk
    const talking = this.name === 'speaking' && (this.hands[1] > 0 || this.hands[-1] > 0);
    this.arms.forEach((arm, i) => {
      const m = talking && !arm.finger ? TUCKED : move(i, this.time);
      this.spring(arm, rest.map((v, k) => v + (m[k] + (k === 0 ? perk : 0)) * calm), snap, dt, calm);
      const up = arm.finger && this.hands[arm.finger.side] > 0 ? 1 : 0;
      arm.handSpeed += ((up - arm.hand) * 55 - arm.handSpeed * 11.5) * dt;
      arm.hand += arm.handSpeed * dt;
      if (!up && Math.abs(arm.hand) < 0.01) arm.finger = null;
    });
    this.spring(this.head, head, Math.max(snap, 20), dt, calm);
  }

  // Slightly loose, so a movement settles softly and does not stop dead.
  spring(part, goal, snap, dt, calm) {
    part.hold -= dt;
    for (let k = 0; k < goal.length; k++) {
      const to = goal[k] + (part.hold > 0 ? part.add[k] * calm : 0);
      part.speed[k] += ((to - part.at[k]) * snap - part.speed[k] * 1.35 * Math.sqrt(snap)) * dt;
      part.at[k] += part.speed[k] * dt;
    }
  }
}
