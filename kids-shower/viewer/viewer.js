// Walk-through of the kids' shower room.
// The model (assets/model.json + tex_*.jpg) comes from scripts/build_kids_scene.py; its lighting is baked
// by Cycles into assets/lightmap.jpg (second UV set) and assets/env.jpg is a panorama used for reflections.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { Reflector } from 'three/addons/objects/Reflector.js';

// ---- room data (metres; x = cabinet wall→door wall, y = window wall→vanity wall). three: X = x, Y = up, Z = -y
const ROOM = { w: 2.45, d: 2.65, h: 2.5 };
const EYE = 1.55;
const BODY = 0.17;
const OBSTACLES = [                       // [x0, y0, x1, y1]
  [0.0, 0.0, 0.2, 0.72],                  // tall cabinet
  [0.0, 0.72, 0.56, 1.65],                // laundry-shaft box
  [0.0, 2.2, 0.4, 2.65],                  // vanity, tall part
  [0.4, 2.18, 1.3, 2.65],                 // vanity, sink part
  [1.4, 0.72, 2.45, 0.9],                 // L-shaped wall: the part next to the shower
  [2.08, 0.0, 2.45, 0.72],                // L-shaped wall: its return to the window wall
  [1.55, 1.77, 2.45, 1.79],               // shower glass on the entrance-door side
  [1.54, 1.5, 1.56, 1.78],                // shower glass, fixed part facing the room (the door part is left open to walk through)
];
const VIEWS = {
  door:    { pos: [2.2, 2.25],  look: [0.2, 1.5, 1.2] },
  cabinet: { pos: [1.3, 1.45],  look: [0.0, 0.55, 1.25] },
  vanity:  { pos: [1.15, 1.15], look: [0.72, 2.65, 1.15] },
  shower:  { pos: [0.8, 1.9],   look: [2.3, 1.25, 1.2] },
  towel:   { pos: [0.85, 0.45], look: [2.08, 0.38, 1.1] },
};
const RWALL = { face: 0.9, back: 2.08 };  // L-shaped wall: y of the face with the niche, x of the face with the towel
const MIRROR = { x: 0.85, y: 2.6115, z: 1.56, rx: 0.4, rz: 0.26 };   // on the vanity wall, facing -y
const LIGHTMAP_SCALE = 4.0;               // lightmap.jpg stores radiance / 4

const stage = document.getElementById('stage');
const canvas = document.getElementById('scene');
const statusEl = document.getElementById('status');
const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;

let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
} catch (err) {
  fail('הדפדפן הזה לא מצליח להציג תלת־ממד. ההדמיות הריאליסטיות למטה עדיין זמינות.');
  throw err;
}
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.AgXToneMapping;
renderer.toneMappingExposure = 0.86;

const scene = new THREE.Scene();
scene.background = new THREE.Color(0xd9d7d1);
const camera = new THREE.PerspectiveCamera(70, 1, 0.04, 40);
camera.rotation.order = 'YXZ';
camera.layers.enable(1);

// ---- state
const state = {
  mode: 'walk',
  x: VIEWS.door.pos[0], y: VIEWS.door.pos[1], yaw: 0, pitch: 0,
  orbit: { az: -2.41, el: 0.95, dist: 7.6 },   // from above the vanity corner: the shower is not hidden behind the L-shaped wall
  move: { f: 0, s: 0 },                   // joystick / keyboard input, -1..1
  keys: new Set(),
  tween: null,
  dirty: true,
};
let ceilingParts = [];
// parts that hang on a wall: in the view from above they go away together with the wall they belong to
const wallParts = { south: [], east: [], north: [], rwallSouth: [], niche: [], towel: [] };
let reflector = null;
// a little fill light on top of the baked lighting keeps the shaded corners (cabinet niche, under the
// vanity) readable; more of it in the view from above, where faces that touch a wall would be black
const FILL = { walk: 0.3, orbit: 0.55 };
const ambient = new THREE.AmbientLight(0xffffff, FILL.walk);
scene.add(ambient);

function fail(msg) {
  statusEl.textContent = msg;
  statusEl.hidden = false;
  stage.classList.add('failed');
}

// ---- assets
const texLoader = new THREE.TextureLoader();
const loadTex = (url) => new Promise((res, rej) => texLoader.load(url, res, undefined, rej));

function glow(hex, strength) {
  const m = new THREE.MeshBasicMaterial();
  m.color.set(hex).multiplyScalar(strength);
  return m;
}

// assets/model.json is a glTF document whose geometry buffer travels as base64 in "bin"
// (see scripts/pack_web_model.py). Here it is put back together as a binary glTF, in memory.
async function loadModel() {
  const res = await fetch('assets/model.json');
  if (!res.ok) throw new Error(`model.json: ${res.status}`);
  const doc = await res.json();
  const b64 = doc.bin;
  delete doc.bin;
  const raw = atob(b64);
  const bin = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) bin[i] = raw.charCodeAt(i);
  const json = new TextEncoder().encode(JSON.stringify(doc));
  const pad4 = (n) => n + ((4 - (n % 4)) % 4);
  const jsonLen = pad4(json.length), binLen = pad4(bin.length);
  const glb = new ArrayBuffer(28 + jsonLen + binLen);
  const view = new DataView(glb), bytes = new Uint8Array(glb);
  view.setUint32(0, 0x46546c67, true);              // "glTF"
  view.setUint32(4, 2, true);
  view.setUint32(8, glb.byteLength, true);
  view.setUint32(12, jsonLen, true);
  view.setUint32(16, 0x4e4f534a, true);             // "JSON"
  bytes.fill(0x20, 20, 20 + jsonLen);
  bytes.set(json, 20);
  view.setUint32(20 + jsonLen, binLen, true);
  view.setUint32(24 + jsonLen, 0x004e4942, true);   // "BIN"
  bytes.set(bin, 28 + jsonLen);
  return new Promise((resolve, reject) => new GLTFLoader().parse(glb, 'assets/', resolve, reject));
}

async function load() {
  const [lightmap, envTex, gltf] = await Promise.all([
    loadTex('assets/lightmap.jpg'),
    loadTex('assets/env.jpg'),
    loadModel(),
  ]);
  lightmap.flipY = false;
  lightmap.channel = 1;
  lightmap.colorSpace = THREE.SRGBColorSpace;
  envTex.mapping = THREE.EquirectangularReflectionMapping;
  envTex.colorSpace = THREE.SRGBColorSpace;
  const pmrem = new THREE.PMREMGenerator(renderer);
  const env = pmrem.fromEquirectangular(envTex).texture;
  pmrem.dispose();

  const baked = new Map(), unbaked = new Map();
  const special = {
    shower_glass: new THREE.MeshPhysicalMaterial({
      color: 0xe4f1ec, roughness: 0.04, metalness: 0, transparent: true, opacity: 0.17,
      envMap: env, envMapIntensity: 1.3, side: THREE.DoubleSide, depthWrite: false,
    }),
    // light sources are far brighter than white, so they also stay bright inside the mirror's reflection
    window_glass_frosted: glow(0xf3f7fb, 9),
    led_warm: glow(0xffd9a8, 5),
    spot_light: glow(0xfff4e0, 10),
  };

  gltf.scene.traverse((o) => {
    if (!o.isMesh) return;
    const name = o.material.name;
    const part = (re) => re.test(o.name) || re.test(o.parent?.name || '');     // multi-material meshes are groups
    if (part(/^(ceiling$|spot_)/)) ceilingParts.push(o);
    if (part(/^(wall_south$|window_)/)) wallParts.south.push(o);
    if (part(/^(wall_east$|door_|shower_fittings$|shower_hose)/)) wallParts.east.push(o);
    if (part(/^(mirror_|vanity_tap$)/)) wallParts.north.push(o);
    if (part(/^rwall_south$/)) wallParts.rwallSouth.push(o);
    if (part(/^bottle_/)) wallParts.niche.push(o);
    if (part(/^(towel_rail$|towel$)/)) wallParts.towel.push(o);
    if (name === 'mirror') { o.visible = false; return; }
    // what sits right behind the mirror glass is drawn for the viewer only (layer 1), never inside the
    // reflection: from far away the reflection's clipping is not exact enough to cut it off
    if (part(/^mirror_/)) o.layers.set(1);
    if (special[name]) { o.material = special[name]; if (name === 'shower_glass') o.renderOrder = 5; return; }
    const hasLightmap = !!o.geometry.attributes.uv1;
    const cache = hasLightmap ? baked : unbaked;
    if (!cache.has(o.material)) {
      const m = o.material.clone();
      m.envMap = env;
      // room shell is one-sided, so in the view from above the near walls disappear
      m.side = /^(wall_tile|floor_tile|ceiling_paint)$/.test(name) ? THREE.FrontSide : THREE.DoubleSide;
      if (hasLightmap) {
        m.lightMap = lightmap;
        m.lightMapIntensity = Math.PI * LIGHTMAP_SCALE;
        m.envMapIntensity = 0.55;
        // the lightmap already holds all diffuse light: keep only the reflections of the environment map
        m.onBeforeCompile = (shader) => {
          shader.fragmentShader = shader.fragmentShader.replace(
            '#include <lights_fragment_maps>',
            THREE.ShaderChunk.lights_fragment_maps.replace('iblIrradiance += getIBLIrradiance( geometryNormal );', ''));
        };
        m.customProgramCacheKey = () => 'baked';
      } else {
        m.envMapIntensity = 1.0;
      }
      if (m.map) m.map.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
      cache.set(o.material, m);
    }
    o.material = cache.get(o.material);
  });
  scene.add(gltf.scene);

  // real planar reflection for the oval mirror
  const geo = new THREE.CircleGeometry(1, 96);
  geo.scale(MIRROR.rx, MIRROR.rz, 1);
  const res = Math.min(1024, Math.round(640 * Math.min(devicePixelRatio, 2)));
  reflector = new Reflector(geo, { textureWidth: res, textureHeight: res, clipBias: 0.002, color: 0xc4c8c8 });
  reflector.position.set(MIRROR.x, MIRROR.z, -MIRROR.y);      // a circle faces +Z, which is -y of the room
  scene.add(reflector);

  statusEl.hidden = true;
  stage.classList.add('ready');
  setView('door', false);
  resize();
  requestAnimationFrame(frame);
}

// ---- camera helpers
function lookAngles(px, py, target) {
  const dx = target[0] - px, dy = target[1] - py, dz = target[2] - EYE;
  return { yaw: Math.atan2(-dx, dy), pitch: Math.atan2(dz, Math.hypot(dx, dy)) };
}

function setView(name, animate = true) {
  const v = VIEWS[name];
  const a = lookAngles(v.pos[0], v.pos[1], v.look);
  setMode('walk');
  const to = { x: v.pos[0], y: v.pos[1], yaw: a.yaw, pitch: a.pitch };
  if (!animate || reduceMotion) { Object.assign(state, to); state.tween = null; }
  else {
    let dyaw = (to.yaw - state.yaw) % (2 * Math.PI);
    if (dyaw > Math.PI) dyaw -= 2 * Math.PI;
    if (dyaw < -Math.PI) dyaw += 2 * Math.PI;
    state.tween = { t0: performance.now(), dur: 700, from: { x: state.x, y: state.y, yaw: state.yaw, pitch: state.pitch }, to: { ...to, yaw: state.yaw + dyaw } };
  }
  document.querySelectorAll('[data-view]').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.view === name)));
  state.dirty = true;
}

function setMode(mode) {
  state.mode = mode;
  stage.dataset.mode = mode;
  ceilingParts.forEach((o) => { o.visible = mode === 'walk'; });
  ambient.intensity = FILL[mode];
  document.querySelectorAll('[data-view]').forEach((b) => b.setAttribute('aria-pressed', String(mode === 'orbit' && b.dataset.view === 'top')));
  resize();
  state.dirty = true;
}

function collide(x, y) {
  x = Math.min(ROOM.w - BODY, Math.max(BODY, x));
  y = Math.min(ROOM.d - BODY, Math.max(BODY, y));
  for (const [x0, y0, x1, y1] of OBSTACLES) {
    const cx = Math.min(x1, Math.max(x0, x)), cy = Math.min(y1, Math.max(y0, y));
    let dx = x - cx, dy = y - cy;
    const d = Math.hypot(dx, dy);
    if (d >= BODY) continue;
    if (d > 1e-6) { x = cx + dx / d * BODY; y = cy + dy / d * BODY; }
    else {                                  // centre is inside the box: push out through the nearest side
      const out = [x - x0, x1 - x, y - y0, y1 - y];
      const k = out.indexOf(Math.min(...out));
      if (k === 0) x = x0 - BODY; else if (k === 1) x = x1 + BODY; else if (k === 2) y = y0 - BODY; else y = y1 + BODY;
    }
  }
  return [Math.min(ROOM.w - BODY, Math.max(BODY, x)), Math.min(ROOM.d - BODY, Math.max(BODY, y))];
}

function applyCamera() {
  if (state.mode === 'walk') {
    camera.position.set(state.x, EYE, -state.y);
    camera.rotation.set(state.pitch, state.yaw, 0);
  } else {
    const { az, el } = state.orbit;
    const dist = state.orbit.dist * (camera.aspect < 1 ? 1.2 : 1);      // tall phone screen: step back so the room fits
    const t = new THREE.Vector3(ROOM.w / 2, 0.9, -ROOM.d / 2);
    camera.position.set(t.x + dist * Math.cos(el) * Math.sin(az), t.y + dist * Math.sin(el), t.z + dist * Math.cos(el) * Math.cos(az));
    camera.lookAt(t);
  }
}

function resize() {
  const w = stage.clientWidth, h = stage.clientHeight;
  if (!w || !h) return;
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  if (state.mode === 'walk') {              // keep a wide horizontal view on tall phone screens
    const hfov = THREE.MathUtils.degToRad(w < h ? 78 : 92);
    camera.fov = Math.min(98, THREE.MathUtils.radToDeg(2 * Math.atan(Math.tan(hfov / 2) / camera.aspect)));
  } else camera.fov = w < h ? 46 : 32;
  camera.updateProjectionMatrix();
  state.dirty = true;
}

// ---- main loop (renders only when something changed)
let last = performance.now();
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(0.05, (now - last) / 1000);
  last = now;
  if (state.tween) {
    const k = Math.min(1, (now - state.tween.t0) / state.tween.dur);
    const e = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
    for (const p of ['x', 'y', 'yaw', 'pitch']) state[p] = state.tween.from[p] + (state.tween.to[p] - state.tween.from[p]) * e;
    if (k >= 1) state.tween = null;
    state.dirty = true;
  }
  let f = state.move.f, s = state.move.s, turn = 0;
  if (state.keys.has('KeyW') || state.keys.has('ArrowUp')) f += 1;
  if (state.keys.has('KeyS') || state.keys.has('ArrowDown')) f -= 1;
  if (state.keys.has('KeyD')) s += 1;
  if (state.keys.has('KeyA')) s -= 1;
  if (state.keys.has('ArrowLeft')) turn += 1;
  if (state.keys.has('ArrowRight')) turn -= 1;
  if (state.mode === 'walk' && (f || s || turn)) {
    state.tween = null;
    state.yaw += turn * 1.6 * dt;
    const speed = 0.9 * dt;
    const fx = -Math.sin(state.yaw), fy = Math.cos(state.yaw);      // forward in room x / y
    const nx = state.x + (fx * f + fy * s) * speed;
    const ny = state.y + (fy * f - fx * s) * speed;
    [state.x, state.y] = collide(nx, ny);
    state.dirty = true;
  }
  if (!state.dirty) return;
  state.dirty = false;
  applyCamera();
  // seen from outside, a window or a door would stand alone where the near wall is hidden
  const walk = state.mode === 'walk';
  const show = {
    south: walk || camera.position.z < 0, east: walk || camera.position.x < ROOM.w, north: walk || camera.position.z > -ROOM.d,
    // the L-shaped wall is one-sided like the room shell; from the window side its face would stand in front of the shower
    rwallSouth: walk, niche: walk || camera.position.z < -RWALL.face, towel: walk || camera.position.x < RWALL.back,
  };
  for (const side in wallParts) wallParts[side].forEach((o) => { o.visible = show[side]; });
  if (reflector) reflector.visible = show.north;
  renderer.render(scene, camera);
}

// ---- input: drag to look / orbit, pinch or wheel to zoom
const pointers = new Map();
let pinch = 0;
canvas.addEventListener('pointerdown', (e) => {
  canvas.setPointerCapture(e.pointerId);
  pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (pointers.size === 2) { const [a, b] = [...pointers.values()]; pinch = Math.hypot(a.x - b.x, a.y - b.y); }
  state.tween = null;
});
canvas.addEventListener('pointermove', (e) => {
  const p = pointers.get(e.pointerId);
  if (!p) return;
  const dx = e.clientX - p.x, dy = e.clientY - p.y;
  p.x = e.clientX; p.y = e.clientY;
  if (pointers.size === 2) {
    const [a, b] = [...pointers.values()];
    const d = Math.hypot(a.x - b.x, a.y - b.y);
    if (pinch) zoom(pinch / d);
    pinch = d;
  } else if (state.mode === 'walk') {
    const k = THREE.MathUtils.degToRad(camera.fov) / stage.clientHeight;      // "grab the scene" feel
    state.yaw += dx * k;
    state.pitch = THREE.MathUtils.clamp(state.pitch + dy * k, -1.2, 1.2);
  } else {
    state.orbit.az -= dx * 0.006;
    state.orbit.el = THREE.MathUtils.clamp(state.orbit.el + dy * 0.005, 0.12, 1.5);
  }
  state.dirty = true;
});
const release = (e) => { pointers.delete(e.pointerId); pinch = 0; };
canvas.addEventListener('pointerup', release);
canvas.addEventListener('pointercancel', release);
canvas.addEventListener('wheel', (e) => { e.preventDefault(); zoom(Math.exp(e.deltaY * 0.0012)); }, { passive: false });

function zoom(factor) {
  if (state.mode === 'orbit') state.orbit.dist = THREE.MathUtils.clamp(state.orbit.dist * factor, 3, 10);
  else {                                      // walking: step forward / back
    const step = (1 - factor) * 1.2;
    [state.x, state.y] = collide(state.x - Math.sin(state.yaw) * step, state.y + Math.cos(state.yaw) * step);
  }
  state.dirty = true;
}

// ---- input: on-screen joystick
const stick = document.getElementById('stick'), knob = document.getElementById('knob');
let stickId = null;
function stickMove(e) {
  const r = stick.getBoundingClientRect();
  let dx = (e.clientX - (r.left + r.width / 2)) / (r.width / 2), dy = (e.clientY - (r.top + r.height / 2)) / (r.height / 2);
  const m = Math.hypot(dx, dy);
  if (m > 1) { dx /= m; dy /= m; }
  knob.style.transform = `translate(${dx * r.width * 0.28}px, ${dy * r.height * 0.28}px)`;
  state.move.s = Math.abs(dx) > 0.15 ? dx : 0;
  state.move.f = Math.abs(dy) > 0.15 ? -dy : 0;
}
stick.addEventListener('pointerdown', (e) => { stickId = e.pointerId; stick.setPointerCapture(stickId); stickMove(e); });
stick.addEventListener('pointermove', (e) => { if (e.pointerId === stickId) stickMove(e); });
const stickEnd = (e) => { if (e.pointerId !== stickId) return; stickId = null; state.move.f = state.move.s = 0; knob.style.transform = ''; };
stick.addEventListener('pointerup', stickEnd);
stick.addEventListener('pointercancel', stickEnd);

// ---- input: keyboard
const MOVE_KEYS = new Set(['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight']);
stage.addEventListener('keydown', (e) => { if (MOVE_KEYS.has(e.code)) { state.keys.add(e.code); e.preventDefault(); } });
addEventListener('keyup', (e) => state.keys.delete(e.code));
addEventListener('blur', () => state.keys.clear());

// ---- buttons
document.querySelectorAll('[data-view]').forEach((b) => b.addEventListener('click', () => {
  if (b.dataset.view === 'top') setMode('orbit'); else setView(b.dataset.view);
  stage.focus({ preventScroll: true });
}));
document.getElementById('fullscreen').addEventListener('click', async () => {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await stage.requestFullscreen();
  } catch { stage.classList.toggle('tall'); }           // no fullscreen in this frame: just make the view taller
  setTimeout(resize, 60);
});
new ResizeObserver(resize).observe(stage);

load().catch((err) => { console.error(err); fail('טעינת המודל נכשלה. נסו לרענן את הדף. ההדמיות הריאליסטיות למטה עדיין זמינות.'); });
