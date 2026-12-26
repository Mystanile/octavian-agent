// The orb and its eight tentacles of light. It knows nothing about microphones or Hermes:
// call setState(), step() and frame(dt, level, bands).
import * as THREE from 'three';
import { Body } from './body.js';

// spin: orbit speed. radius: how far out the tentacles reach. wrap: how far round they go (radians).
// lean: tips reach toward you. flex: idle drift. glow: base light. heat: 0 gold, 1 red.
const STATES = {
  idle:      { spin: 0.16, radius: 1.00, wrap: 3.1, lean: 0.0, flex: 1.0, glow: 0.55, heat: 0 },
  listening: { spin: 0.03, radius: 0.90, wrap: 2.8, lean: 0.5, flex: 0.4, glow: 0.65, heat: 0 },
  thinking:  { spin: 0.45, radius: 0.78, wrap: 3.5, lean: 0.0, flex: 0.6, glow: 0.85, heat: 0 },
  working:   { spin: 0.55, radius: 0.82, wrap: 3.4, lean: 0.0, flex: 0.6, glow: 0.70, heat: 0 },
  speaking:  { spin: 0.20, radius: 0.95, wrap: 3.1, lean: 0.1, flex: 0.6, glow: 0.55, heat: 0 },
  callout:   { spin: 0.36, radius: 0.86, wrap: 3.1, lean: 0.3, flex: 0.4, glow: 1.10, heat: 1 },
};

const TENTACLES = 8;
const WAVE = 64;                 // recent history of sound and steps. It travels from root to tip.

const SHARED = /* glsl */`
  uniform float uTime, uGlow, uHeat, uLevel, uVoice;
  uniform float uBands[8];
  uniform vec2 uWave[${WAVE}];
  // Where tentacle "id" leaves the orb: angle round it, and height as an angle.
  vec2 root(float id) { return vec2(id * 0.7853982, 0.22 * cos(id * 3.1415927)); }
  vec3 rootWay(float id) { vec2 at = root(id); return vec3(cos(at.x) * cos(at.y), sin(at.y), -sin(at.x) * cos(at.y)); }
  float nearRoots(vec3 way, float tight) {
    float sum = 0.0;
    for (int i = 0; i < 8; i++) sum += exp((dot(way, rootWay(float(i))) - 1.0) * tight);
    return min(sum, 1.0);
  }
  vec3 lightColor() { return mix(vec3(1.0, 0.60, 0.18), vec3(1.0, 0.13, 0.03), uHeat); }
`;

const NOISE = /* glsl */`
  float hash(vec3 p) { p = fract(p * vec3(0.1031, 0.1030, 0.0973)); p += dot(p, p.yxz + 33.33); return fract((p.x + p.y) * p.z); }
  float noise(vec3 p) {
    vec3 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(hash(i), hash(i + vec3(1,0,0)), f.x), mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y),
               mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x), mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z);
  }
  float fbm(vec3 p);
  // The gold light in the black glass. The orb and the tentacle shells use the same pattern.
  float veins(vec3 p) {
    vec3 q = p * vec3(1.5, 3.4, 1.5);                       // stretched sideways, like bands on a planet
    vec3 drift = vec3(0.0, uTime * 0.05, uTime * 0.03);
    float bend = fbm(q + drift);
    float n = fbm(q * 1.2 + bend * 2.2 - drift);
    float deep = smoothstep(0.42, 0.75, bend);
    return pow(1.0 - min(1.0, abs(n - 0.5) * 7.0), 7.0) * 3.0 * (0.10 + deep) + deep * deep * 0.045;
  }
  float fbm(vec3 p) { return 0.55 * noise(p) + 0.28 * noise(p * 2.1 + 7.0) + 0.17 * noise(p * 4.3 + 3.0); }
`;

// The metal reflects this small room: a cold window on the left and a warm lamp on the right, as in the portrait.
function room(renderer) {
  const scene = new THREE.Scene();
  const panel = (color, power, w, h, x, y, z) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(power), side: THREE.DoubleSide }));
    m.position.set(x, y, z); m.lookAt(0, 0, 0); scene.add(m);
  };
  scene.background = new THREE.Color(0x0a0b10);
  panel('#7f9fd0', 5, 3, 5, -6, 2.5, 2);
  panel('#7f9fd0', 3, 3, 4, -5, 2, -4);
  panel('#ffc878', 11, 2, 2.4, 5.5, 3.5, 3);
  panel('#ffb050', 3, 6, 1, 3, -4, 3);
  panel('#ffffff', 4, 5, 0.6, 0, 6.5, 0);
  const pmrem = new THREE.PMREMGenerator(renderer);
  const texture = pmrem.fromScene(scene, 0.02).texture;
  pmrem.dispose();
  return texture;
}

// A grid copied eight times, once for each tentacle. x: from root (0) to tip (1). y: around or across.
function gridGeometry(long, wide, from, to) {
  const at = [], index = [];
  for (let i = 0; i <= long; i++) for (let j = 0; j <= wide; j++) at.push(i / long, from + (to - from) * j / wide, 0);
  for (let i = 0; i < long; i++) for (let j = 0; j < wide; j++) {
    const a = i * (wide + 1) + j, b = a + wide + 1;
    index.push(a, a + 1, b, b, a + 1, b + 1);
  }
  const g = new THREE.InstancedBufferGeometry();
  g.instanceCount = TENTACLES;
  g.setAttribute('position', new THREE.Float32BufferAttribute(at, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(at, 3));   // unused, but without it Three.js shades flat
  g.setAttribute('aId', new THREE.InstancedBufferAttribute(Float32Array.from({ length: TENTACLES }, (_, i) => i), 1));
  g.setIndex(index);
  return g;
}

// The path and thickness of a tentacle. The glass tube and the glow around it both use this.
const TENTACLE = /* glsl */`
  uniform float uRadius, uWrap, uLean, uFlex, uMotion;
  uniform vec3 uToCam;
  uniform vec3 uPose[8];                   // lift, reach and curl of each tentacle, from body.js
  uniform vec4 uKnuckle[8];                // as part of a hand: angle, distance and height of the knuckle. w: how much
  uniform vec3 uTip[8];                    // and of the fingertip
  attribute float aId;
  varying float vT, vId;
  varying vec2 vWave;

  vec2 waveAt(float x) {
    x = clamp(x, 0.0, 61.0);
    int i = int(x);
    return mix(uWave[i], uWave[i + 1], fract(x));
  }
  vec2 wave(float t) {                     // smoothed, so the glass bends and never wrinkles
    float x = t * 46.0;
    return (waveAt(x - 5.0) + 2.0 * waveAt(x - 2.5) + 3.0 * waveAt(x) + 2.0 * waveAt(x + 2.5) + waveAt(x + 5.0)) / 9.0;
  }
  vec3 line(float t) {
    vec3 pose = uPose[int(aId + 0.5)];
    float bend = t * t * (1.5 - 0.5 * t);    // nothing at the collar, most at the tip: one clean bend
    vec4 knuckle = uKnuckle[int(aId + 0.5)];
    float a = root(aId).x + uWrap * (t - 0.10 * (1.0 - exp(-t / 0.10))) + pose.z * bend * (1.0 - knuckle.w);
    float push = wave(t).x * (0.3 + uBands[int(aId + 0.5)]) * smoothstep(0.1, 0.6, t) * uMotion;
    float r = 1.10 + 0.30 * uRadius + t * 0.95 * uRadius + push * 0.16 + pose.y * bend * 1.6;
    float tilt = 0.05 * sin(a + aId * 0.7853982) + 0.03 * cos(aId * 3.1415927);   // all share one spiral, so they never cross
    float y = pose.x * bend * 1.7 + r * tilt + push * 0.12 * sin(a * 2.0 + aId);
    y += sin(uTime * 0.5 + aId * 1.7 + t * 1.5) * 0.09 * t * uFlex * uMotion;   // one slow sway, never a wriggle
    // Into a hand: angle, distance and height change separately, so it unwinds round the orb and never cuts through it.
    vec3 hand = mix(mix(vec3(root(aId).x, 1.05, 0.0), knuckle.xyz, t), mix(knuckle.xyz, uTip[int(aId + 0.5)], t), t);
    a = mix(a, hand.x, knuckle.w);
    r = mix(r, hand.y + pose.y * bend, knuckle.w);
    y = mix(y, hand.z + pose.x * bend, knuckle.w);
    vec3 orbit = vec3(cos(a) * r, y, -sin(a) * r) + uToCam * uLean * t * t * 0.55;
    // It leaves the orb straight out of its collar, then bends into its orbit.
    return mix(rootWay(aId) * (0.92 + t * 2.6), orbit, smoothstep(0.03, 0.24, t));
  }
  float thickness(float t) {
    float body = 0.112 * pow(max(1.0 - t, 0.0), 0.7);
    return body * (1.0 + wave(t).x * 0.25 * uMotion);
  }
`;

// Ribbons that always face you. A narrow one is the light inside the shell, a wide one is the glow around it.
const GLOW_VERTEX = /* glsl */`
  uniform float uWide;
  varying float vAcross;
  varying vec3 vFromOrb;
  void main() {
    float t = position.x;
    vec3 at = (modelViewMatrix * vec4(line(t), 1.0)).xyz;
    vec3 along = mat3(modelViewMatrix) * (line(t + 0.014) - line(t - 0.014));
    vec2 side = normalize(vec2(-along.y, along.x) + 1e-5);
    at.xy += side * thickness(t) * uWide * position.y * mix(0.4, 1.0, smoothstep(0.0, 0.55, length(along.xy) / length(along)));
    vFromOrb = (at - modelViewMatrix[3].xyz) / length(modelViewMatrix[0].xyz);
    vT = t; vAcross = position.y; vId = aId; vWave = wave(t);
    gl_Position = projectionMatrix * vec4(at, 1.0);
  }
`;
const TENTACLE_COLOR = /* glsl */`
  varying float vT, vId;
  varying vec2 vWave;
  // Gold and silver run lengthwise, side by side. Never as bands along it: that looked like a snake.
  vec3 tentacleColor(float silver) {
    vec3 color = mix(vec3(1.0, 0.54, 0.14), vec3(0.74, 0.79, 0.92), silver * 0.95);
    return mix(color, vec3(1.0, 0.15, 0.03), uHeat * 0.85);
  }
  float tentaclePower() { return 0.25 + uGlow + vWave.x * (0.15 + 0.5 * uBands[int(vId + 0.5)]) + vWave.y * 3.0; }
`;
const LIGHT_FRAGMENT = /* glsl */`
  varying float vAcross;
  void main() {
    // Three strands, two gold and one silver, that wind loosely across each other in the dark. Bright pulses run outward along each.
    float x = (vAcross - 0.22) / 0.50;                                   // -1 to 1 across the window
    vec3 light = vec3(0.0);
    for (int k = 0; k < 3; k++) {
      float n = float(k);
      float place = 0.50 * sin(vT * 30.0 - uTime * 1.5 + n * 2.1 + vId * 1.3)
                  + 0.55 * (noise(vec3(vT * 13.0 - uTime * 0.7, n * 9.0, vId * 4.0)) - 0.5);
      float phase = fract(vT * 3.2 - uTime * (0.42 + 0.06 * n) + n * 0.37 + vId * 0.23);
      float pulse = pow(phase, 3.0) * (1.0 - smoothstep(0.94, 1.0, phase));     // a sharp head and a long tail
      float off = x - place;
      float strand = exp(-off * off * 60.0) * (0.22 + 2.6 * pulse) + exp(-off * off * 9.0) * (0.03 + 0.42 * pulse);
      light += tentacleColor(k == 1 ? 1.0 : 0.0) * strand * (k == 1 ? 0.7 : 1.0);
    }
    gl_FragColor = vec4(light * smoothstep(0.05, 0.16, vT) * (1.0 - 0.35 * vT) * tentaclePower() * 1.1, 0.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;
const GLOW_FRAGMENT = /* glsl */`
  varying float vAcross;
  varying vec3 vFromOrb;
  void main() {
    float shape = pow(1.0 - vAcross * vAcross, 3.0) * 0.06 * (1.0 - vT);
    // Fade in just above the surface, so the glow does not cut into the orb.
    float inside = 1.0 - dot(vFromOrb.xy, vFromOrb.xy);
    if (inside > 0.0) shape *= smoothstep(0.0, 0.2, vFromOrb.z - sqrt(inside));
    gl_FragColor = vec4(tentacleColor(0.35) * tentaclePower() * shape, 0.0);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
  }
`;

export function createOrb(canvas) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.setClearColor(0x07070a);
  const scene = new THREE.Scene();
  scene.environment = room(renderer);
  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 60);
  const key = new THREE.DirectionalLight(0xffd9a0, 1.6);
  key.position.set(4, 4, 5);
  scene.add(key);

  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const u = {
    uTime: { value: 0 }, uGlow: { value: 0 }, uHeat: { value: 0 }, uLevel: { value: 0 }, uVoice: { value: 0 },
    uRadius: { value: 1 }, uWrap: { value: 3.3 }, uLean: { value: 0 }, uToCam: { value: new THREE.Vector3() }, uFlex: { value: 1 }, uMotion: { value: 1 },
    uBands: { value: new Float32Array(8) },
    uKnuckle: { value: Array.from({ length: TENTACLES }, () => new THREE.Vector4()) },
    uTip: { value: Array.from({ length: TENTACLES }, () => new THREE.Vector3()) },
    uPose: { value: Array.from({ length: TENTACLES }, () => new THREE.Vector3()) },
    uWave: { value: Array.from({ length: WAVE }, () => new THREE.Vector2()) },
  };

  // Two groups: "axis" tips the planet over, "spin" turns it.
  const axis = new THREE.Group(), spin = new THREE.Group();
  axis.rotation.set(0.30, 0, -0.24);
  axis.add(spin); scene.add(axis);

  // One smooth ball of black glass. The voice makes its surface swell: low notes in broad waves, high notes in finer ones.
  const ball = new THREE.MeshStandardMaterial({ color: 0x050507, metalness: 0.4, roughness: 0.2 });
  ball.onBeforeCompile = s => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader
      .replace('#include <common>', /* glsl */`#include <common>
        ${SHARED}
        varying vec3 vP;
        float swell(vec3 p) {
          float low = sin(p.x * 3.1 + uTime * 2.3) * sin(p.y * 3.7 - uTime * 1.9) * sin(p.z * 3.3 + uTime * 1.4 + 1.0);
          float high = sin(p.x * 7.3 - uTime * 3.1) * sin(p.y * 6.7 + uTime * 2.7) * sin(p.z * 7.9 + 2.0);
          float still = 1.0 - nearRoots(p, 22.0);               // stay put under the collars
          return uVoice * still * (0.03 + low * (0.02 + 0.05 * uBands[1]) + high * (0.006 + 0.024 * uBands[4]));
        }`)
      .replace('#include <beginnormal_vertex>', /* glsl */`
        vec3 t1 = normalize(cross(position, abs(position.y) > 0.9 ? vec3(1.0, 0.0, 0.0) : vec3(0.0, 1.0, 0.0)));
        vec3 t2 = cross(position, t1);
        float here = swell(position);
        vec3 objectNormal = normalize(position - t1 * (swell(normalize(position + t1 * 0.02)) - here) / 0.02
                                               - t2 * (swell(normalize(position + t2 * 0.02)) - here) / 0.02);`)
      .replace('#include <begin_vertex>', 'vP = position;\nvec3 transformed = position * (1.0 + here);');
    s.fragmentShader = s.fragmentShader
      .replace('#include <common>', `#include <common>\nvarying vec3 vP;\n${SHARED}${NOISE}`)
      .replace('#include <emissivemap_fragment>', /* glsl */`
        float power = uGlow + uLevel * 0.9 + uWave[0].y * 0.9;
        float rim = pow(1.0 - max(dot(normal, normalize(vViewPosition)), 0.0), 4.0);
        totalEmissiveRadiance += lightColor() * power * (veins(vP) + rim * 0.35 + nearRoots(normalize(vP), 45.0) * 0.35);`);
  };
  spin.add(new THREE.Mesh(new THREE.SphereGeometry(1, 192, 128), ball));

  // Each tentacle is a shell of the orb's own black glass, with the same gold veins. One side of it is a clear
  // window that runs from root to tip, and through it you see the light that streams inside.
  function tube(options, fragment) {
    const m = new THREE.MeshStandardMaterial({ color: 0x050507, metalness: 0.4, roughness: 0.2, ...options });
    m.onBeforeCompile = s => {
      Object.assign(s.uniforms, u);
      s.vertexShader = s.vertexShader
        .replace('#include <common>', `#include <common>\n${SHARED}${TENTACLE}\nvarying float vAround;\nvarying vec3 vP, vAxis;`)
        .replace('#include <beginnormal_vertex>', /* glsl */`
          vT = position.x; vId = aId; vAround = position.y; vWave = wave(vT);
          vec3 along = normalize(line(vT + 0.008) - line(vT - 0.008));
          vAxis = normalMatrix * along;
          vec3 side = normalize(cross(vec3(0.0, 1.0, 0.0), along));
          vec3 objectNormal = side * cos(position.y) + cross(along, side) * sin(position.y);`)
        .replace('#include <begin_vertex>', 'vec3 transformed = line(vT) + objectNormal * thickness(vT);\nvP = transformed;');
      s.fragmentShader = s.fragmentShader
        .replace('#include <common>', `#include <common>\nvarying float vAround;\nvarying vec3 vP, vAxis;\n${SHARED}${NOISE}${TENTACLE_COLOR}`)
        .replace('#include <emissivemap_fragment>', /* glsl */`
          // Position across the tube as you see it: -1 at one edge, 1 at the other.
          vec3 view = normalize(vViewPosition), axis = normalize(vAxis);
          float across = dot(normal, normalize(cross(axis, view) + 1e-4));
          float fromMiddle = abs(across + 0.22), soft = max(0.04, fwidth(across) * 1.5);   // soft edge, also on thin tips
          float window = 1.0 - smoothstep(0.48 - soft * 0.5, 0.48 + soft * 0.5, fromMiddle);
          float lip = (1.0 - window) * (1.0 - smoothstep(0.50, 0.57, fromMiddle)) * (1.0 - smoothstep(0.6, 0.9, vT));
          float open = smoothstep(0.09, 0.13, vT) * (1.0 - smoothstep(0.86, 0.95, vT));   // closed at the collar and at the thin tip
          window *= open; lip *= open;
          ${fragment}`)
        .replace('#include <premultiplied_alpha_fragment>', 'gl_FragColor.rgb *= mix(0.25, 1.0, gl_FragColor.a);');   // a faint shine stays on the clear part
    };
    m.customProgramCacheKey = () => 'tube' + fragment;
    const mesh = new THREE.Mesh(tubeGrid, m);
    mesh.frustumCulled = false;
    spin.add(mesh);
    return mesh;
  }
  const tubeGrid = gridGeometry(260, 28, 0, Math.PI * 2);

  // The far wall of the shell: dark.
  tube({ side: THREE.BackSide, envMapIntensity: 0 }, '');
  // The near wall: black like the orb, except for the window and the thin gold line around it.
  const near = tube({ transparent: true, depthWrite: false, premultipliedAlpha: true }, /* glsl */`
    diffuseColor.a = 1.0 - 0.95 * window;
    float power = uGlow + uLevel * 0.6 + vWave.y * 0.9;
    float rim = pow(1.0 - max(dot(normal, view), 0.0), 4.0);
    totalEmissiveRadiance += lightColor() * power * (1.0 - window) * (veins(vP * 1.5) * 0.8 + rim * 0.2 + lip * 0.25);`);
  near.renderOrder = 1;

  function ribbon(wide, fragment) {
    const mesh = new THREE.Mesh(gridGeometry(260, 10, -1, 1), new THREE.ShaderMaterial({
      uniforms: { ...u, uWide: { value: wide } }, vertexShader: SHARED + TENTACLE + GLOW_VERTEX,
      fragmentShader: SHARED + NOISE + TENTACLE_COLOR + fragment,
      side: THREE.DoubleSide, transparent: true, depthWrite: false,
      blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,   // light adds to light
    }));
    mesh.frustumCulled = false;
    spin.add(mesh);
  }
  ribbon(0.92, LIGHT_FRAGMENT);
  ribbon(2.8, GLOW_FRAGMENT);

  // The collar where each tentacle joins the orb: a black glass foot with a gold ring on each end.
  const turned = points => new THREE.LatheGeometry(points.map(p => new THREE.Vector2(...p)), 48);
  const foot = turned([[0.245, 0.95], [0.243, 0.985], [0.225, 1.005], [0.185, 1.022], [0.158, 1.05], [0.146, 1.085], [0.142, 1.12], [0.128, 1.125]]);
  const ring = (radius, thick, up) => new THREE.TorusGeometry(radius, thick, 14, 56).rotateX(Math.PI / 2).translate(0, up, 0);
  const black = new THREE.MeshStandardMaterial({ color: 0x050507, metalness: 0.4, roughness: 0.2 });
  const gold = new THREE.MeshStandardMaterial({ color: new THREE.Color(0.90, 0.58, 0.22), metalness: 1, roughness: 0.28, emissive: 0x3a1c05 });
  for (let i = 0; i < TENTACLES; i++) {                       // the same numbers as root() in the shader
    const a = i * Math.PI / 4, up = 0.22 * Math.cos(i * Math.PI);
    const way = new THREE.Vector3(Math.cos(a) * Math.cos(up), Math.sin(up), -Math.sin(a) * Math.cos(up));
    const collar = new THREE.Group();
    collar.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), way);
    collar.add(new THREE.Mesh(foot, black), new THREE.Mesh(ring(0.232, 0.012, 1.0), gold), new THREE.Mesh(ring(0.140, 0.013, 1.12), gold));
    const plug = new THREE.Mesh(new THREE.SphereGeometry(0.118, 24, 16), new THREE.MeshBasicMaterial({ color: 0x000000 }));
    plug.position.y = 1.06;   // hides the lit orb when you look straight down a tube
    collar.add(plug);
    collar.scale.set(0.88, 1, 0.88);
    spin.add(collar);
  }

  // Soft light in the air around the orb. The tiny noise stops visible bands in the dark.
  const halo = new THREE.Mesh(new THREE.PlaneGeometry(14, 14), new THREE.ShaderMaterial({
    uniforms: u, depthWrite: false, depthTest: false,   // drawn first, so it stays behind the orb
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv * 2.0 - 1.0; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: `varying vec2 vUv; ${SHARED}
      void main() {
        float d = length(vUv) * 7.0;
        float air = exp(-max(d - 0.95, 0.0) * 1.7) * 0.36 + exp(-d * 0.75) * 0.11;
        air *= smoothstep(7.0, 4.0, d) * (uGlow + uLevel * 1.1 + uWave[0].y * 0.4);
        float dither = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) / 255.0;
        gl_FragColor = vec4(vec3(0.027, 0.027, 0.039) + lightColor() * air + dither, 1.0);
      }`,
  }));
  halo.renderOrder = -1;
  scene.add(halo);

  function resize() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;                         // hidden on a small window
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    // Fit the rings (about 5.5 wide, 4.6 tall with the controls below) in any window shape.
    camera.position.set(0, 0, Math.max(4.6, 5.5 / camera.aspect) / 2 / Math.tan(Math.PI / 12));
    camera.setViewOffset(w, h, 0, h * 0.12, w, h);   // lift the orb clear of the buttons
    camera.updateProjectionMatrix();
  }
  new ResizeObserver(resize).observe(canvas);
  resize();


  let target = STATES.idle, now = { ...STATES.idle, glow: 0 }, pulse = 0, clock = 0;
  const body = new Body(), spot = new THREE.Vector3(), aim = new THREE.Vector3();

  // A point as you see it, turned into angle, distance and height round the spinning orb.
  function round(point, i) {
    spin.worldToLocal(spot.fromArray(point).add(axis.position));
    const root = i * Math.PI / 4, a = Math.atan2(-spot.z, spot.x) - root;
    return aim.set(root + Math.atan2(Math.sin(a), Math.cos(a)), Math.hypot(spot.x, spot.z), spot.y);
  }

  return {
    setState(name) { target = STATES[name]; body.setState(name); canvas.dataset.state = name; },
    step() { pulse = 1; body.step(); },   // one real step of work: light runs down the tentacles and one reaches out
    say(name) { body.say(name); },        // a hand gesture for the words being spoken: offer, other, both or point
    frame(dt, level, bands) {
      const calm = reduced.matches ? 0.12 : 1;
      const ease = 1 - Math.exp(-dt * 2.6);
      for (const k in now) now[k] += (target[k] - now[k]) * ease;

      u.uTime.value += dt * calm;
      u.uGlow.value = now.glow; u.uHeat.value = now.heat;
      u.uRadius.value = now.radius; u.uWrap.value = now.wrap; u.uLean.value = now.lean; u.uFlex.value = now.flex;
      u.uLevel.value = level; u.uMotion.value = calm;
      u.uVoice.value = level * calm;
      u.uBands.value.set(bands);

      body.turned = spin.rotation.y;
      body.update(dt, level, calm);
      body.arms.forEach((arm, i) => u.uPose.value[i].fromArray(arm.at));

      // Move the wave along at a fixed 60 steps a second, whatever the screen's refresh rate.
      for (clock += dt; clock >= 1 / 60; clock -= 1 / 60) {
        const w = u.uWave.value, last = w.pop();
        w.unshift(last.set(level, pulse));
        pulse *= 0.86;
      }

      // The whole orb moves with the voice too: it swells, lifts, and nods with the low notes.
      spin.rotation.y += now.spin * dt * calm;
      axis.scale.setScalar(1 + level * 0.05 * calm);
      axis.position.y = (Math.sin(u.uTime.value * 0.5) * 0.035 * now.flex + level * 0.06) * calm;
      axis.rotation.x = 0.30 + body.head.at[0] + bands[1] * level * 0.10 * calm;
      axis.rotation.z = -0.24 + body.head.at[1];
      halo.position.copy(axis.position);
      axis.updateMatrixWorld();
      body.arms.forEach((arm, i) => {
        const knuckle = u.uKnuckle.value[i], tip = u.uTip.value[i];
        if (arm.finger) {
          const follow = arm.hand < 0.02 ? 1 : 1 - Math.exp(-dt * 9);      // a raised hand changes shape smoothly
          round(arm.finger.knuckle, i);
          knuckle.x += (aim.x - knuckle.x) * follow; knuckle.y += (aim.y - knuckle.y) * follow; knuckle.z += (aim.z - knuckle.z) * follow;
          tip.lerp(round(arm.finger.tip, i), follow);
        }
        knuckle.w = arm.hand;
      });
      spin.worldToLocal(u.uToCam.value.copy(camera.position)).normalize();
      if (canvas.clientWidth) renderer.render(scene, camera);
    },
  };
}
