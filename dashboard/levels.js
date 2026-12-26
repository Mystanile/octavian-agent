// Turns raw sound into the numbers that move the orb. No browser code here, so Node can test it.

// Loudness from 0 to 1. It learns the quiet and loud levels of the room,
// so a quiet laptop mic and a loud headset both use the full range.
export class Meter {
  level = 0; floor = 0.004; peak = 0.03; age = 0;

  update(rms, dt) {
    this.age += dt;
    const learn = rms < this.floor || this.age < 0.5 ? 8 : 0.05;   // first half second: learn the room fast
    this.floor += (rms - this.floor) * Math.min(1, dt * learn);
    this.floor = Math.min(this.floor, 0.02);
    this.peak = Math.max(this.peak * Math.exp(-0.15 * dt), rms, 0.03, this.floor * 4);
    const quiet = this.floor * 1.5;
    const target = Math.max(0, Math.min(1, (rms - quiet) / (this.peak - quiet))) ** 0.7;
    this.level += (target - this.level) * (1 - Math.exp(-dt * (target > this.level ? 35 : 9)));
    return this.level;
  }
}

export function rms(samples) {
  let sum = 0;
  for (const s of samples) sum += s * s;
  return Math.sqrt(sum / samples.length);
}

// Splits the voice range (90 to 6000 Hz) into 8 bands, low to high: one for each tentacle.
export function bands(bytes, sampleRate, out) {
  const hzPerBin = sampleRate / 2 / bytes.length;
  for (let b = 0; b < 8; b++) {
    const from = Math.floor(90 * (6000 / 90) ** (b / 8) / hzPerBin);
    const to = Math.max(from + 1, Math.floor(90 * (6000 / 90) ** ((b + 1) / 8) / hzPerBin));
    let sum = 0;
    for (let i = from; i < to; i++) sum += bytes[i];
    out[b] = sum / (to - from) / 255;
  }
  return out;
}
