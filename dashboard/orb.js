// Octavian's body: a small dark heart, and eight veils of gold thread that grow out of it. body.js decides how it is held; the shaders here draw it.
import * as THREE from 'three';
import { ARMS, Pose } from './body.js';
const LONG = 84;

const ARM = /* glsl */`
  uniform float uT, uV, uGlow, uHeat, uAim, uAimUp; uniform vec4 uA[8]; uniform float uFan[8], uB[8]; uniform float uWave[48];
  float sent(float t) { float x = clamp(t * 40., 0., 46.); int i = int(x); return mix(uWave[i], uWave[i + 1], fract(x)); }
  vec3 line(float id, float t) {
    vec4 p = uA[int(id + .5)]; float a0 = id * .7853982, up = mod(id, 2.) < .5 ? 1. : -1.;
    float k = p.w, da = atan(sin(uAim - a0), cos(uAim - a0));
    float a = a0 + da * k * smoothstep(0., .38, t) + ((.75 + p.z * 1.25) * pow(t, 1.5) + .10 * sin(uT * .7 + id * 1.9 - t * 3.) * t) * (1. - k * .96);
    float e = mix(up * .42 + .06, uAimUp, k * smoothstep(0., .5, t)) + p.x * 1.15 * smoothstep(0., .85, t) - .42 * t * t * (1. - k) * (1. - min(p.x, .8)) + .09 * sin(uT * .9 + id * 2.4 - t * 3.5) * t * (1. - k);
    float r = .30 + t * 1.95 * max(1. + p.y, .2);
    return vec3(cos(a) * cos(e), sin(e), -sin(a) * cos(e)) * r;
  }`;
const VEIL = ARM + /* glsl */`
  attribute vec3 aWho; varying float vT, vS, vR, vId, vSide, vLit, vEdge, vIn; uniform float uThick;
  void main() {
    float id = aWho.x, s = aWho.y, rnd = aWho.z, t = position.x * (.93 + .07 * fract(rnd * 7.3)) * (1. - .16 * s * s);
    vec3 c = line(id, t), al = normalize(line(id, t + .012) - line(id, max(t - .012, 0.)) + 1e-5), out1 = normalize(c + 1e-4);
    vec3 d1 = normalize(cross(al, vec3(.13, 1., .21))), d2 = cross(al, d1);
    float turn = .75 + t * .9 + .18 * sin(uT * .5 + id); vec3 e1 = d1 * cos(turn) + d2 * sin(turn), e2 = cross(al, e1);
    float fan = uFan[int(id + .5)], band = uB[int(id + .5)], w = sent(t);
    float W = mix(.03, .34, smoothstep(.0, .5, t)) * (1. - .62 * smoothstep(.62, 1., t)) * fan * (1. + band * .35);
    c += e1 * s * W + e2 * (sin(s * 2.0 + t * 3. - uT * .9 + id) * .20 * W + (rnd - .5) * .03 * W);
    c += e2 * w * .15 * min(fan, 1.2) * sin(t * 9. - uT * 6. + s * 1.2) * smoothstep(.1, .6, t);                       // the voice runs out along the veil
    // The veil grows out of the heart: a wide base, threads side by side in the same order as further out, so none cross.
    vec3 root = normalize(normalize(line(id, .03)) + e1 * s * .50);
    c = normalize(mix(root, normalize(c), smoothstep(0., .42, t))) * mix(.362, max(length(c), .362), smoothstep(.0, .36, t));
    vec4 v = modelViewMatrix * vec4(c, 1.); float face = dot(normalize(normalMatrix * normalize(c)), normalize(-v.xyz)); float f = clamp(face, 0., 1.); vIn = mix(smoothstep(.92, .12, face), 1., smoothstep(.10 + .10 * f, .44 + .30 * f, t)); /* an arm that lifts in front of the heart fades in slowly, so no edge shows */ vec3 dir = mat3(modelViewMatrix) * al; vec2 n = normalize(vec2(-dir.y, dir.x) + 1e-5);
    float thick = (.0040 * (1. - .5 * t) + .0012) * uThick; v.xy += n * position.y * thick;
    vec3 N = normalize(mat3(modelViewMatrix) * e2); vLit = abs(dot(N, normalize(vec3(.6, .55, .6))));
    vT = t; vS = s; vR = rnd; vId = id; vSide = position.y; vEdge = 1. - position.x; gl_Position = projectionMatrix * v;
  }`;
const VEILF = /* glsl */`
  varying float vT, vS, vR, vId, vSide, vLit, vEdge, vIn; uniform float uT, uV, uGlow, uHeat; uniform float uB[8];
  void main() {
    float ph = fract(vT * 1.5 - uT * (.20 + .12 * vR) + vR * 7.), pulse = pow(ph, 9.) * (1. - smoothstep(.95, 1., ph));
    vec3 warm = mix(vec3(1., .42, .09), vec3(1., .70, .34), smoothstep(-.2, 1., vS + vR * .4)), cool = vec3(.52, .66, 1.);
    vec3 col = mix(warm, cool, smoothstep(.55, 1.05, vT + abs(vS) * .25) * .55); col = mix(col, vec3(1., .16, .05), uHeat);
    float p = (.16 + .42 * pow(vLit, 1.6) + pulse * .55) * (uGlow + uV * .5 + uB[int(vId + .5)] * .3) * vIn * mix(.55, 1., smoothstep(.0, .3, vT)) * smoothstep(0., .22, vEdge) * mix(1.25, .8, vT);
    float soft = 1. - vSide * vSide; gl_FragColor = vec4(col * p * soft * .62, .30 * soft * vIn * smoothstep(0., .3, vEdge));
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }`;

// thin: fewer and thicker threads, for a body of a few dozen pixels
export function createOrb(canvas, { thin = false, clear = 0x07070a, alpha = false } = {}) {
  const reduced = matchMedia('(prefers-reduced-motion: reduce)'), THREADS = thin ? 26 : 132;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha, preserveDrawingBuffer: alpha }); renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = .95; renderer.setClearColor(clear, alpha ? 0 : 1);
  const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(30, 1, .1, 60), axis = new THREE.Group(), spin = new THREE.Group(); axis.add(spin); scene.add(axis);
  const u = { uT: { value: 0 }, uV: { value: 0 }, uGlow: { value: .5 }, uHeat: { value: 0 }, uAim: { value: 0 }, uAimUp: { value: 0 }, uA: { value: Array.from({ length: 8 }, () => new THREE.Vector4()) }, uFan: { value: new Float32Array(8) }, uB: { value: new Float32Array(8) }, uWave: { value: new Float32Array(48) }, uThick: { value: thin ? 6 : 1 } };
  const g = new THREE.InstancedBufferGeometry(), at = [], ix = [], who = [];
  for (let i = 0; i <= LONG; i++) at.push(i / LONG, -1, 0, i / LONG, 1, 0);
  for (let i = 0; i < LONG; i++) { const a = i * 2; ix.push(a, a + 1, a + 2, a + 2, a + 1, a + 3); }
  let seed = 7; const rand = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  for (let a = 0; a < ARMS; a++) for (let n = 0; n < THREADS; n++) who.push(a, (n / (THREADS - 1)) * 2 - 1, rand());
  g.setAttribute('position', new THREE.Float32BufferAttribute(at, 3)); g.setAttribute('aWho', new THREE.InstancedBufferAttribute(new Float32Array(who), 3)); g.setIndex(ix); g.instanceCount = ARMS * THREADS;
  const veil = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: u, vertexShader: VEIL, fragmentShader: VEILF, side: THREE.DoubleSide, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor })); veil.frustumCulled = false; spin.add(veil);
  // The heart: black, with light round its edge like an eclipse
  const heart = new THREE.Mesh(new THREE.SphereGeometry(.36, 96, 64), new THREE.ShaderMaterial({ uniforms: u, vertexShader: 'varying vec3 n, v; void main() { n = normalMatrix * normal; vec4 p = modelViewMatrix * vec4(position, 1.); v = -p.xyz; gl_Position = projectionMatrix * p; }',
    fragmentShader: /* glsl */`varying vec3 n, v; uniform float uV, uGlow, uHeat; void main() { vec3 N = normalize(n), V = normalize(v); float f = 1. - max(dot(N, V), 0.); vec3 gold = mix(vec3(1., .62, .22), vec3(1., .15, .04), uHeat);
      vec3 c = vec3(.004, .004, .007) + gold * (pow(f, 4.) * 1.3 + pow(f, 2.) * .12) * (.6 + uGlow + uV * 1.6);
      gl_FragColor = vec4(c, 1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
      }` })); axis.add(heart);
  const halo = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.ShaderMaterial({ uniforms: u, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, vertexShader: 'varying vec2 q; void main() { q = position.xy; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: 'varying vec2 q; uniform float uV, uGlow, uHeat; void main() { float d = length(q); vec3 g = mix(vec3(1., .60, .24), vec3(1., .16, .06), uHeat); float a = exp(-max(d - .34, 0.) * 3.4) * .40 + exp(-d * 1.05) * .17; a *= (.35 + uGlow * .6 + uV * 1.0) * smoothstep(14., 6., d); float k = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) / 255.; gl_FragColor = vec4(g * a + k, 1.); }' })); halo.renderOrder = -1; scene.add(halo);
  const pose = new Pose(), GLOW = { idle: .42, listening: .5, thinking: .62, working: .55, speaking: .46, callout: .9 };
  // Where he is in the window: x and y from -1 to 1, z how near. He glides there.
  const view = { x: 0, y: 0, z: 1 }, goal = { ...view }, speed = { x: 0, y: 0, z: 0 };
  let clock = 0, rest = 0;

  function resize() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.setSize(w, h, false); cam.aspect = w / h; rest = 0;
  }
  new ResizeObserver(resize).observe(canvas); resize();

  return {
    pose, view,
    setState(name) { pose.setState(name); canvas.dataset.state = name; },
    step() { pose.step(); },
    say(name, hold, n) { pose.say(name, hold, n); },
    place(x, y, z, now) { Object.assign(goal, { x, y, z }); if (now || reduced.matches) Object.assign(view, goal); },
    frame(dt, level, bands) {
      const calm = reduced.matches ? .12 : 1;
      if ((rest += dt) < 1 / (document.hasFocus() ? 31 : 21) && (pose.name === 'idle' || !document.hasFocus()) && !level && Object.keys(goal).every(k => Math.abs(goal[k] - view[k]) < .001)) return;      // at rest half as many pictures, and fewer still while you are in another app: that leaves the graphics to what you do
      dt = Math.min(rest, .05); rest = 0;
      for (const k in goal) { speed[k] += ((goal[k] - view[k]) * 42 - speed[k] * 13) * dt; view[k] += speed[k] * dt; }
      u.uT.value += dt * calm; u.uV.value = level * calm; u.uGlow.value += (GLOW[pose.name] - u.uGlow.value) * (1 - Math.exp(-dt * 3)); u.uHeat.value += ((pose.name === 'callout' ? 1 : 0) - u.uHeat.value) * (1 - Math.exp(-dt * 4)); u.uB.value.set(bands);
      spin.rotation.y += dt * calm * (pose.mood ? .02 : pose.name === 'speaking' ? .06 : .13); pose.turned = spin.rotation.y; pose.update(dt, level, calm);
      const b = pose.body.at; axis.rotation.set(.34 + b[0], b[2], b[1]); axis.position.set(b[3], b[4] + .05 * calm * Math.sin(u.uT.value * .8), 0); axis.scale.setScalar(1 + level * .05 * calm); halo.position.copy(axis.position);
      pose.arms.forEach((a, i) => { u.uA.value[i].set(...a.at.slice(0, 4)); u.uFan.value[i] = Math.max(.08, a.at[4]); }); u.uAim.value = pose.aim - spin.rotation.y; u.uAimUp.value = pose.aimUp;
      for (clock += dt; clock > 1 / 60; clock -= 1 / 60) { const w = u.uWave.value; w.copyWithin(1, 0); w[0] = level * calm; }
      const dist = 9.4 / view.z * Math.max(1, .82 / cam.aspect), half = Math.tan(Math.PI / 12) * dist; cam.position.set(-view.x * half, -view.y * half, dist); cam.updateProjectionMatrix();
      if (canvas.clientWidth) renderer.render(scene, cam);
    },
  };
}
