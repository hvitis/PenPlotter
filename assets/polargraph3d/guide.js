// Interactive version of the Blender film. scene.json holds the same routes, order, cameras and captions
// (written by cad/polargraph_a2/animation/scene.py --export), so the film and this page cannot disagree.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

const $ = id => document.getElementById(id);
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
const store = { get(k) { try { return JSON.parse(localStorage.getItem('polargraph3d-' + k)); } catch { return null; } },
  set(k, v) { try { localStorage.setItem('polargraph3d-' + k, JSON.stringify(v)); } catch { /* private mode */ } } };

const TEXT = {
  en: { guide: 'build guide', follow: 'Back to guided view', build: 'Build steps', cables: 'Cables', hold: 'Stop after each step', trim: 'Show the optional frame and motor caps',
    pick: 'Pick a wire to follow it. Tick it when it is connected.', vstart: 'Start', vall: 'Whole wire', vend: 'End', done: (a, b) => `${a} of ${b} connected`,
    ftitle: 'What was costing accuracy at A2 size', flead: 'Largest error on the sheet from each cause, before and after this update. These figures are calculated and simulated, not measured on a built machine.',
    tick: 'connected', before: 'before', after: 'now' },
  pl: { guide: 'instrukcja budowy', follow: 'Wróć do widoku prowadzonego', build: 'Kroki budowy', cables: 'Kable', hold: 'Zatrzymaj po każdym kroku', trim: 'Pokaż opcjonalną ramkę i osłony silników',
    pick: 'Wybierz przewód, żeby go prześledzić. Odhacz, gdy jest podłączony.', vstart: 'Początek', vall: 'Cały przewód', vend: 'Koniec', done: (a, b) => `podłączone: ${a} z ${b}`,
    ftitle: 'Co psuło dokładność na formacie A2', flead: 'Największy błąd na arkuszu z każdej przyczyny, przed zmianą i po niej. To wartości obliczone i symulowane, a nie zmierzone na gotowej maszynie.',
    tick: 'podłączony', before: 'przed', after: 'teraz' },
};
const FACTS = [
  { en: ['Distances measured by hand', 'Now corrected by calibrate.py from 12 ruler readings (median of 120 simulated builds)'],
    pl: ['Wymiary mierzone ręcznie', 'Teraz koryguje je calibrate.py z 12 pomiarów linijką (mediana 120 symulowanych maszyn)'], v: [2.12, 0.36] },
  { en: ['Belt sag and stretch', 'Now computed for every point'], pl: ['Zwis i rozciąganie pasków', 'Teraz liczone dla każdego punktu'], v: [0.26, 0] },
  { en: ['Pen loose in its sleeve', 'Now pressed into a V by a sprung tongue'], pl: ['Luz pisaka w tulei', 'Teraz sprężysty język dociska go do V'], v: [0.30, 0] },
];

let lang = store.get('lang') || (navigator.language.startsWith('pl') ? 'pl' : 'en');
const L = () => (lang === 'pl' ? 1 : 0);
let D, mode = 'build', time = 0, playing = !calm, free = false, dirty = true, starts = [], total = 0, picked = 'p1', spot = 'all', tween = null, stepShown = -1;
const ticked = new Set(store.get('ticked') || []);

// ---------------------------------------------------------------- scene
const view = $('view'), canvas = $('canvas');
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const scene = new THREE.Scene();
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
scene.environmentIntensity = 0.55;
const key = new THREE.DirectionalLight(0xffffff, 2.1);
key.castShadow = true;
key.shadow.mapSize.set(2048, 2048);
scene.add(key, key.target);
const camera = new THREE.PerspectiveCamera(40, 1, 5, 12000);
const orbit = new OrbitControls(camera, canvas);
orbit.enableDamping = !calm;
orbit.minDistance = 60; orbit.maxDistance = 4500;
orbit.addEventListener('start', () => { free = true; tween = null; $('follow').hidden = false; });
orbit.addEventListener('change', () => { dirty = true; });
let lens = 45;
const part = {}, wire = {};
const pulse = new THREE.Mesh(new THREE.SphereGeometry(1, 16, 12), new THREE.MeshBasicMaterial({ color: 0xffffff }));
pulse.visible = false; scene.add(pulse);

// ---------------------------------------------------------------- geometry shared with firmware/plot.py
const paper = (x, y) => [x + D.const.paper[0], D.const.paper[1] - y];
function arm(side, x, y) {
  const [px, py] = paper(x, y), H = side ? D.const.motorX - px : px + D.const.motorX, V = D.const.motorY - py;
  const d = Math.hypot(H, V), a = Math.atan2(V, H) + Math.asin(D.const.radius / d);
  return { a, pay: Math.sqrt(d * d - D.const.radius ** 2) + D.const.radius * a };
}
const tail = (side, x, y) => D.const.homeTail - (arm(side, x, y).pay - arm(side, 297, 210).pay);

function beltPath(side, x, y) {
  const s = side ? 1 : -1, { a } = arm(side, x, y), R = D.const.radius, [px, py] = paper(x, y), cx = s * D.const.motorX, cy = D.const.motorY;
  const pts = [[cx + s * R, cy - tail(side, x, y) + 8]];
  for (let i = 0; i <= 14; i++) { const t = (Math.PI / 2 + a) * i / 14; pts.push([cx + s * R * Math.cos(t), cy + R * Math.sin(t)]); }
  const dx = -s * Math.cos(a), dy = -Math.sin(a), [ex, ey] = pts.at(-1), run = (px - ex) * dx + (py - ey) * dy - 40;
  pts.push([ex + dx * run, ey + dy * run]);
  return pts.reverse();
}

function catenary(a, b, length, n = 72) {
  const lean = D.const.lean * Math.PI / 180, g = [0, -Math.cos(lean), -Math.sin(lean)];
  const d = a.map((p, i) => b[i] - p), v = d.reduce((s, p, i) => s + p * g[i], 0), side = d.map((p, i) => p - v * g[i]);
  const h = Math.hypot(...side), u = side.map(p => p / h), k = Math.sqrt(length ** 2 - v ** 2) / h;
  let lo = 1e-6, hi = 60;
  for (let i = 0; i < 60; i++) { const t = (lo + hi) / 2; if (Math.sinh(t) / t < k) lo = t; else hi = t; }
  const c = h / (2 * lo), x0 = h / 2 - c * Math.asinh(-v / (2 * c * Math.sinh(lo))), s0 = c * Math.sinh(-x0 / c), out = [];
  for (let i = 0; i <= n; i++) {
    const x = x0 + c * Math.asinh((s0 + length * i / n) / c), drop = c * Math.cosh((x - x0) / c) - c * Math.cosh(x0 / c);
    out.push(a.map((p, j) => p + x * u[j] - drop * g[j]));
  }
  return out;
}

// Tube that can be redrawn in place and revealed along its length.
class Tube {
  constructor(color, r, n, sides = 10) {
    Object.assign(this, { r, n, sides, grow: 1 });
    this.geo = new THREE.BufferGeometry();
    this.pos = new Float32Array(n * sides * 3); this.nor = new Float32Array(n * sides * 3); this.len = new Float32Array(n);
    this.geo.setAttribute('position', new THREE.BufferAttribute(this.pos, 3));
    this.geo.setAttribute('normal', new THREE.BufferAttribute(this.nor, 3));
    const idx = [];
    for (let i = 0; i < n - 1; i++) for (let j = 0; j < sides; j++) { const a = i * sides + j, b = i * sides + (j + 1) % sides; idx.push(a, b, a + sides, b, b + sides, a + sides); }
    this.geo.setIndex(idx);
    this.mat = new THREE.MeshStandardMaterial({ color, roughness: 0.5, transparent: true });
    this.mesh = new THREE.Mesh(this.geo, this.mat);
    this.mesh.castShadow = true; this.mesh.frustumCulled = false;
    scene.add(this.mesh);
  }
  set(pts, scale = 1) {
    this.pts = pts;
    const P = pts.map(p => new THREE.Vector3(...p)), t = new THREE.Vector3(), u = new THREE.Vector3(0.31, 0.87, 0.39), w = new THREE.Vector3();
    let acc = 0;
    P.forEach((p, i) => {
      t.subVectors(P[Math.min(i + 1, P.length - 1)], P[Math.max(i - 1, 0)]).normalize();
      u.addScaledVector(t, -u.dot(t)).normalize(); w.crossVectors(t, u);
      if (i) acc += p.distanceTo(P[i - 1]);
      this.len[i] = acc;
      for (let j = 0; j < this.sides; j++) {
        const c = Math.cos(j / this.sides * 2 * Math.PI), s = Math.sin(j / this.sides * 2 * Math.PI), o = (i * this.sides + j) * 3;
        ['x', 'y', 'z'].forEach((ax, k) => { const n = u[ax] * c + w[ax] * s; this.nor[o + k] = n; this.pos[o + k] = p[ax] + n * this.r * scale; });
      }
    });
    this.geo.attributes.position.needsUpdate = this.geo.attributes.normal.needsUpdate = true;
  }
  reveal(k) {
    this.mesh.visible = k > 0;
    let i = 0; const stop = this.len[this.n - 1] * k;
    while (i < this.n - 1 && this.len[i] < stop) i++;
    this.geo.setDrawRange(0, i * this.sides * 6);
  }
  at(k) {
    const stop = this.len[this.n - 1] * k; let i = 1;
    while (i < this.n - 1 && this.len[i] < stop) i++;
    const f = (stop - this.len[i - 1]) / Math.max(1e-6, this.len[i] - this.len[i - 1]);
    return this.pts[i].map((v, j) => this.pts[i - 1][j] + (v - this.pts[i - 1][j]) * f);
  }
}

const belts = [];
function setBelt(side, x, y, k) {
  const b = belts[side], pts = beltPath(side, x, y);
  b.visible = k > 0.01;
  if (!b.visible) return;
  let left = k * pts.slice(1).reduce((s, p, i) => s + Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]), 0), v = [], end = pts[0];
  for (let i = 1; i < pts.length && left > 0; i++) {
    const a = pts[i - 1], q = pts[i], d = Math.hypot(q[0] - a[0], q[1] - a[1]), f = Math.min(1, left / d);
    end = [a[0] + (q[0] - a[0]) * f, a[1] + (q[1] - a[1]) * f]; left -= d;
    const nx = -(q[1] - a[1]) / d * 0.7, ny = (q[0] - a[0]) / d * 0.7;
    const r = (p, o, z) => [p[0] + nx * o, p[1] + ny * o, z];
    const lo = D.const.beltZ - 3, hi = D.const.beltZ + 3, c = [[1, lo], [1, hi], [-1, hi], [-1, lo]];
    c.forEach(([o, z], j) => { const [o2, z2] = c[(j + 1) % 4], A = r(a, o, z), B = r(a, o2, z2), C = r(end, o2, z2), E = r(end, o, z); v.push(...A, ...B, ...C, ...A, ...C, ...E); });
  }
  b.geometry.dispose();
  b.geometry = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
  b.geometry.computeVertexNormals();
}

// ---------------------------------------------------------------- camera
const ease = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
const outCubic = x => 1 - (1 - Math.min(1, Math.max(0, x))) ** 3;
const ball = (pos, q, ln) => { const d = pos.map((p, i) => p - q[i]), r = Math.hypot(...d); return { q, r, az: Math.atan2(d[0], d[2]), el: Math.asin(d[1] / r), lens: ln }; };
function mix(a, b, k) {
  const da = ((b.az - a.az + Math.PI) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI) - Math.PI;
  return { q: a.q.map((v, i) => v + (b.q[i] - v) * k), r: a.r * (b.r / a.r) ** k, az: a.az + da * k, el: a.el + (b.el - a.el) * k, lens: a.lens + (b.lens - a.lens) * k };
}
function keyed(step, t) {
  const c = step.cams, at = i => ball(c[i].pos, c[i].target, c[i].lens);
  if (t <= c[0].t) return at(0);
  for (let i = 1; i < c.length; i++) if (t <= c[i].t) return mix(at(i - 1), at(i), ease((t - c[i - 1].t) / (c[i].t - c[i - 1].t)));
  return at(c.length - 1);
}
function filmCam(i, t) {
  const now = keyed(D.steps[i], t);
  return i && t < 1.3 ? mix(keyed(D.steps[i - 1], D.steps[i - 1].dur), now, ease(t / 1.3)) : now;
}
function aim(c) {
  lens = c.lens;
  orbit.target.set(...c.q);
  camera.position.set(c.q[0] + c.r * Math.sin(c.az) * Math.cos(c.el), c.q[1] + c.r * Math.sin(c.el), c.q[2] + c.r * Math.cos(c.az) * Math.cos(c.el));
  camera.lookAt(orbit.target);
  frame();
}
const here = () => ball(camera.position.toArray(), orbit.target.toArray(), lens);
function frame() {  // the film frame (1600 x 760) always fits
  const h = 18 / lens, film = 1600 / 760;
  camera.fov = 2 * Math.atan(h / Math.min(camera.aspect, film)) * 180 / Math.PI;
  camera.updateProjectionMatrix();
}

// ---------------------------------------------------------------- state
const stepAt = t => { let i = 0; while (i < starts.length - 1 && starts[i + 1] <= t + 1e-6) i++; return i; };
const prog = ([s, a, b], i, t, all) => (all || i > s ? 1 : i < s || t < a ? -1 : (t - a) / (b - a));

// Bench work: motor, bracket, screws and pulley are shown shaft up, then turned over onto the board.
let turn = 0;
const spin = new THREE.Quaternion(), upAxis = new THREE.Vector3(0, 1, 0);
function place(name, k, off, x = 0, y = 0, z = 0, rz = 0, rx = 0, ry = 0) {
  const o = part[name], m = 1 - outCubic(k), B = D.const.bench;
  if (!o) return;
  o.visible = k >= 0;
  o.position.set(x + off[0] * m, y + off[1] * m, z + off[2] * m);
  o.rotation.set(rx, ry, rz, 'ZXY');
  if (turn && name in B.parts) {
    const cx = B.parts[name];
    spin.setFromAxisAngle(upAxis, Math.PI * turn);
    o.position.x -= cx; o.position.z -= B.z;
    o.position.applyQuaternion(spin);
    o.position.x += cx; o.position.z += B.z + B.lift * turn;
    o.quaternion.premultiply(spin);
  }
}

const rad = Math.PI / 180;
function lifts(deg) {  // same formula as rig.lifts(): how far each pen is raised along its axis
  const { r, z, pin, collar } = D.const.rocker, a = deg * rad, t = D.const.tilt * rad;
  return [-1, 1].map(s => Math.max(0, r * Math.cos(a) * Math.sin(t) + (z + s * r * Math.sin(a)) * Math.cos(t) + pin - collar));
}
function demoDeg(t) {
  const d = D.const.demo;
  for (let i = 1; i < d.length; i++) if (t >= d[i - 1][0] && t <= d[i][0]) return d[i - 1][1] + (d[i][1] - d[i - 1][1]) * (t - d[i - 1][0]) / (d[i][0] - d[i - 1][0]);
  return 0;
}

function pose(i, t, all, hideWall) {
  const id = all ? '' : D.steps[i].id, C = D.const, R = C.rocker;
  let x = 297, y = 210, pen = 0;
  turn = !all && i === C.bench.step ? 1 - ease((t - C.bench.t0) / (C.bench.t1 - C.bench.t0)) : 0;
  ink.forEach(m => { m.visible = false; });
  if (id === 'intro') { [x, y, pen] = drawInk(0.8); all = true; }
  else if (id === 'wall') y = 210 + (C.dock[1] - 210) * ease((t - 3) / 1.4);
  else if (id === 'plot') { if (t < 1) y = C.dock[1] + (420 - C.dock[1]) * ease(t); else [x, y, pen] = drawInk(Math.min(1, (t - 1) / 12.2)); }
  const deg = id === 'carriage' ? demoDeg(t) : [0, R.swing, -R.swing][pen], up = lifts(deg), tilt = C.tilt * rad;
  const [px, py] = paper(x, y), al = arm(0, x, y).a, ar = arm(1, x, y).a, carriage = new Set(D.carriage), z0 = 0.3;
  for (const [name, e] of Object.entries(D.parts)) {
    const k = prog(e, i, t, all);
    if (name === 'belt_screws') { place('belt_screw_l', k, e[3], px, py, z0 + C.lowZ, Math.PI - al); place('belt_screw_r', k, e[3], px, py, z0 + C.upZ, ar, Math.PI); }
    else if (name === 'swivel_low') place(name, k, e[3], px, py, z0 + C.lowZ, Math.PI - al);
    else if (name === 'swivel_up') place(name, k, e[3], px, py, z0 + C.upZ, ar, Math.PI);
    else if (name === 'rocker') place(name, k, e[3], px, py + R.y, z0 + R.z, 0, 0, -deg * rad);
    else if (carriage.has(name) && /[12]$/.test(name)) {
      const n = +name.at(-1) - 1, s = n ? 1 : -1;
      place(name, k, e[3], px + s * up[n] * Math.sin(tilt), py, z0 + up[n] * Math.cos(tilt), 0, 0, s * tilt);
    } else if (carriage.has(name)) place(name, k, e[3], px, py, z0);
    else if (name.startsWith('sled_')) { const s = name.endsWith('l') ? 0 : 1; place(name, k, e[3], (s ? 1 : -1) * C.laneX, C.motorY - tail(s, x, y) - 15, 2); }
    else if (/^(frame|cap_)/.test(name)) place(name, hideWall || !$('trim').checked && id !== 'frame' ? -1 : k, e[3]);  // looks only
    else place(name, hideWall && (name === 'wall' || name === 'cleats') ? -1 : k, e[3]);
  }
  const bk = prog(D.beltTime, i, t, all);
  [0, 1].forEach(s => setBelt(s, x, y, ease(bk)));
  for (const [k, w] of Object.entries(wire)) if (k !== 'loop') w.reveal(ease(prog(D.wires[k].t, i, t, all)));
  const lk = ease(prog(D.loop.t, i, t, all)), T = C.tower;
  const cat = lk > 0 ? catenary([px + T[0], py + T[1], T[2]], C.mast, C.loop) : null;
  loop.forEach((w, j) => {
    const o = (j - 1) * 1.4;
    if (cat) w.set([...C.leadStart.map(p => [px + p[0], py + p[1], p[2] + o]), ...cat.map(p => [p[0] + o, p[1], p[2]])]);
    w.reveal(lk);
  });
}

let ink = [], inkMoves = [], inkTotal = 0;
const loop = [];
function makeInk() {
  const v = [[], []];
  for (const [d, x0, y0, x1, y1] of D.ink) {  // d = pen: 0 travel, 1 white, 2 yellow
    const len = Math.max(Math.hypot(x1 - x0, y1 - y0) * (d ? 1 : 0.2), 1e-6);
    inkMoves.push([inkTotal, len, d, x0, y0, x1, y1]); inkTotal += len;
    if (d) {
      const a = paper(x0, y0), b = paper(x1, y1), q = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, nx = -(b[1] - a[1]) / q * 0.6, ny = (b[0] - a[0]) / q * 0.6;
      const c = [[a[0] + nx, a[1] + ny], [a[0] - nx, a[1] - ny], [b[0] - nx, b[1] - ny], [b[0] + nx, b[1] + ny]];
      for (const j of [0, 1, 2, 0, 2, 3]) v[d - 1].push(...c[j], 0.6);
    }
  }
  ink = v.map((own, i) => {
    const g = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(own, 3));
    const m = new THREE.Mesh(g, new THREE.MeshBasicMaterial({ color: [0xf4f8fa, 0xffc531][i], side: THREE.DoubleSide, toneMapped: false }));
    m.frustumCulled = false; scene.add(m);
    return m;
  });
}
function drawInk(f) {
  const t = f * inkTotal, n = [0, 0]; let last = [297, 420, 0];
  for (const [t0, len, d, x0, y0, x1, y1] of inkMoves) {
    if (t < t0) break;
    const k = Math.min(1, (t - t0) / len);
    last = [x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, d];
    if (d && k === 1) n[d - 1]++;
  }
  ink.forEach((m, i) => { m.visible = true; m.geometry.setDrawRange(0, n[i] * 6); });
  return last;
}

// ---------------------------------------------------------------- callouts
function callouts(list) {
  const W = view.clientWidth, H = view.clientHeight, box = $('labels'), v = new THREE.Vector3();
  while (box.children.length < list.length) box.append(document.createElement('span'));
  [...box.children].forEach((e, i) => { e.hidden = i >= list.length; });
  const items = list.map(({ at, text, alpha }, i) => {
    v.set(...at).project(camera);
    const e = box.children[i];
    if (e.textContent !== text) e.textContent = text;
    return { e, alpha, x: (v.x + 1) / 2 * W, y: (1 - v.y) / 2 * H, w: e.offsetWidth, h: e.offsetHeight, ok: v.z < 1 && Math.abs(v.x) < 1.05 && Math.abs(v.y) < 1.05 };
  });
  const gap = Math.min(70, W * 0.1);
  let svg = '';
  for (const side of [0, 1]) {
    const col = items.filter(p => p.ok && (p.x > W / 2 ? 1 : 0) === side).sort((a, b) => a.y - b.y);
    col.forEach(p => { p.ty = p.y - p.h / 2 - 14; });
    for (let i = 1; i < col.length; i++) col[i].ty = Math.max(col[i].ty, col[i - 1].ty + col[i - 1].h + 6);
    const over = col.length ? Math.max(0, col.at(-1).ty + col.at(-1).h - H + 8) : 0;
    col.forEach(p => {
      const y = Math.max(8, p.ty - over), x = Math.min(W - p.w - 8, Math.max(8, side ? p.x + gap : p.x - gap - p.w));
      p.e.style.transform = `translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`; p.e.style.opacity = p.alpha;
      const ex = side ? x : x + p.w;
      svg += `<g opacity="${p.alpha}"><line x1="${p.x.toFixed(1)}" y1="${p.y.toFixed(1)}" x2="${ex.toFixed(1)}" y2="${(y + p.h / 2).toFixed(1)}"/><circle cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="3.5"/></g>`;
    });
  }
  items.forEach(p => { if (!p.ok) p.e.hidden = true; });
  $('leaders').innerHTML = svg;
}

// ---------------------------------------------------------------- cable mode
const row = k => { for (const c of D.cables) for (const r of c.rows) if (r.wire === k) return r; };
const flipped = k => k === 'usb' || k === 'psu';  // stored from the electronics outwards
const tip = (k, end) => D.wires[k].pts.at(end !== flipped(k) ? -1 : 0);
function cableCam() {
  const at = spot === 'all' ? null : tip(picked, spot === 'end');
  if (at) {
    const motor = spot === 'start' && /^[lr]\d/.test(picked), servo = spot === 'start' && /^s\d/.test(picked), far = spot === 'start' && flipped(picked);
    return servo ? { q: at, r: 330, az: 0.5, el: -0.35, lens: 45 } : { q: at, r: far ? 420 : motor ? 300 : 175, az: motor ? -Math.sign(at[0]) * 0.5 : -0.12, el: motor ? -0.35 : -0.3, lens: 45 };
  }
  const box = new THREE.Box3().setFromPoints(D.wires[picked].pts.map(p => new THREE.Vector3(...p))), c = box.getCenter(new THREE.Vector3()), s = box.getSize(new THREE.Vector3());
  return { q: c.toArray(), r: Math.max(s.x, s.y * 2.1) * 1.35 + 130, az: -0.15, el: -0.22, lens: 45 };
}
function pick(k, where) {
  const big = Math.max(...[0, 1].map(j => Math.max(...D.wires[k].pts.map(p => p[j])) - Math.min(...D.wires[k].pts.map(p => p[j])))) > 200;
  picked = k; spot = where || (big ? 'end' : 'all'); free = false; $('follow').hidden = true;
  fly(cableCam()); paint();
}
function fly(to) { if (calm) aim(to); else tween = { from: here(), to, t: 0 }; dirty = true; }
function paint() {
  for (const [k, w] of Object.entries(wire)) {
    const on = mode === 'cables' && k === picked, dim = mode === 'cables' && !on;
    w.mat.opacity = dim ? 0.22 : 1; w.mat.depthWrite = !dim; w.mesh.castShadow = !dim;
    w.set(D.wires[k].pts, on ? 1.5 : 1);
  }
  document.querySelectorAll('#cables li').forEach(li => { li.classList.toggle('on', li.dataset.k === picked); li.querySelector('button').setAttribute('aria-pressed', li.dataset.k === picked); });
  document.querySelectorAll('#ends button').forEach(b => b.setAttribute('aria-pressed', b.dataset.v === spot));
  dirty = true;
}

// ---------------------------------------------------------------- page
const el = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
function setLang(l) {
  lang = l; store.set('lang', l); document.documentElement.lang = l;
  $('lang-en').setAttribute('aria-pressed', l === 'en'); $('lang-pl').setAttribute('aria-pressed', l === 'pl');
  document.querySelectorAll('[data-t]').forEach(e => { e.textContent = TEXT[l][e.dataset.t]; });
  if (!D) return;
  $('steps').replaceChildren(...D.steps.map((s, i) => {
    const cable = D.cables.find(c => c.step === s.id), b = el('button', { type: 'button' }, el('span', { textContent: s.title[L()] }));
    if (cable) cable.rows.forEach(r => { const d = el('i'); d.style.background = D.wires[r.wire].color; b.append(d); });
    b.onclick = () => { seek(starts[i]); setPlay(true); };
    return el('li', {}, b);
  }));
  $('cables').replaceChildren(...D.cables.map(c => el('section', {}, el('h3', { textContent: c.title[L()] }), el('p', { textContent: c.note[L()] }), el('ul', {}, ...c.rows.map(r => {
    const sw = el('span', { className: 'sw' }); sw.style.background = D.wires[r.wire].color;
    const b = el('button', { type: 'button' }, sw, el('span', { textContent: `${r.start[L()]} → ${r.end[L()]}` }, el('small', { textContent: r.colour[L()] })));
    b.onclick = () => pick(r.wire);
    const box = el('input', { type: 'checkbox', id: 'done-' + r.wire, checked: ticked.has(r.wire), ariaLabel: `${r.start[L()]} → ${r.end[L()]}: ${TEXT[l].tick}` });
    box.onchange = () => { ticked[box.checked ? 'add' : 'delete'](r.wire); store.set('ticked', [...ticked]); count(); };
    const li = el('li', {}, b, el('label', {}, box)); li.dataset.k = r.wire;
    return li;
  })))));
  $('bars').replaceChildren(...FACTS.map(f => el('div', { className: 'bar' }, el('b', { textContent: f[l][0] }), el('br'), el('small', { textContent: f[l][1] }),
    ...f.v.map((v, i) => { const bar = el('i'); bar.style.width = `${v / 2.1 * 60}%`; return el('div', {}, bar, `${v.toLocaleString(l, { minimumFractionDigits: 2 })} mm ${TEXT[l][i ? 'after' : 'before']}`); }))));
  stepShown = -1; count(); paint();
}
function count() { $('count').textContent = TEXT[lang].done(ticked.size, D.cables.flatMap(c => c.rows).length); }
function setPlay(on) {
  if (on && time >= total - 0.01) time = 0;
  playing = on; dirty = true;
  $('play').setAttribute('aria-label', on ? 'Pause' : 'Play');
  $('play-icon').setAttribute('d', on ? 'M8 5v14M16 5v14' : 'M8 5l11 7-11 7z');
}
function seek(t) { time = Math.min(total - 0.001, Math.max(0, t)); free = false; tween = null; $('follow').hidden = true; dirty = true; }
function setMode(m) {
  mode = m; const c = m === 'cables';
  $('mode-build').setAttribute('aria-pressed', !c); $('mode-cables').setAttribute('aria-pressed', c);
  $('panel-build').hidden = c; $('panel-cables').hidden = !c; $('player').hidden = c;
  if (location.hash !== (c ? '#cables' : '') && (c || location.hash)) history.replaceState(null, '', c ? '#cables' : '#build');
  if (c) { playing = false; pick(picked); } else { pulse.visible = false; seek(time); paint(); }
  size();
}

$('lang-en').onclick = () => setLang('en');
$('lang-pl').onclick = () => setLang('pl');
$('mode-build').onclick = () => setMode('build');
$('mode-cables').onclick = () => setMode('cables');
$('play').onclick = () => setPlay(!playing);
$('prev').onclick = () => { const i = stepAt(time); seek(starts[time - starts[i] > 1.5 ? i : Math.max(0, i - 1)]); };
$('next').onclick = () => { const i = stepAt(time); seek(i + 1 < starts.length ? starts[i + 1] : total); };
$('scrub').oninput = e => { setPlay(false); seek(+e.target.value); };
$('hold').checked = !!store.get('hold');
$('hold').onchange = e => store.set('hold', e.target.checked);
$('trim').checked = store.get('trim') !== false;
$('trim').onchange = e => { store.set('trim', e.target.checked); dirty = true; };
$('follow').onclick = () => { if (mode === 'cables') pick(picked, spot); else { const i = stepAt(time); free = false; $('follow').hidden = true; fly(filmCam(i, time - starts[i])); } };
document.querySelectorAll('#ends button').forEach(b => { b.onclick = () => pick(picked, b.dataset.v); });
addEventListener('hashchange', () => { const m = location.hash === '#cables' ? 'cables' : 'build'; if (D && m !== mode) setMode(m); });

// A tap on a wire in the model picks it.
let tap = null;
canvas.addEventListener('pointerdown', e => { tap = [e.clientX, e.clientY]; });
canvas.addEventListener('pointerup', e => {
  if (mode !== 'cables' || !tap || Math.hypot(e.clientX - tap[0], e.clientY - tap[1]) > 6) return;
  const b = canvas.getBoundingClientRect(), v = new THREE.Vector3(); let best = [22, null];
  for (const k of Object.keys(wire)) for (const p of D.wires[k].pts) {
    v.set(...p).project(camera);
    const d = Math.hypot((v.x + 1) / 2 * b.width - (e.clientX - b.left), (1 - v.y) / 2 * b.height - (e.clientY - b.top));
    if (v.z < 1 && d < best[0]) best = [d, k];
  }
  if (best[1]) { pick(best[1], spot); document.querySelector(`#cables li[data-k="${best[1]}"]`).scrollIntoView({ block: 'nearest' }); }
});

function size() {
  const w = view.clientWidth, h = view.clientHeight;
  if (!w || !h) return;
  renderer.setSize(w, h, false); camera.aspect = w / h; frame(); dirty = true;
}
const watcher = new ResizeObserver(size);
watcher.observe(view);

let before = 0;
function tick(now) {
  requestAnimationFrame(tick);
  const dt = Math.min(0.1, (now - before) / 1000); before = now;
  orbit.update();
  if (playing) {
    const i = stepAt(time), end = i + 1 < starts.length ? starts[i + 1] : total;
    time += dt;
    if (time >= end && ($('hold').checked || i + 1 === starts.length)) { time = end - 0.001; setPlay(false); }
    dirty = true;
  }
  if (tween) {
    tween.t += dt / 0.9; aim(mix(tween.from, tween.to, ease(tween.t))); dirty = true;
    if (tween.t >= 1) tween = null;
  }
  if (mode === 'cables' && !calm) dirty = true;
  if (!dirty) return;
  dirty = false;
  let labels = [];
  if (mode === 'cables') {
    pose(0, 0, true, true);
    const r = row(picked), w = wire[picked];
    pulse.visible = !calm;
    if (!calm) {
      const k = (now / Math.max(1600, w.len[w.n - 1] * 3)) % 1;
      pulse.position.set(...w.at(flipped(picked) ? 1 - k : k)); pulse.scale.setScalar(D.wires[picked].r * 2.3);
    }
    labels = [{ at: tip(picked, false), text: r.start[L()], alpha: 1 }, { at: tip(picked, true), text: r.end[L()], alpha: 1 }];
  } else {
    const i = stepAt(time), t = time - starts[i], s = D.steps[i];
    pose(i, t, false, false);
    if (!free && !tween) aim(filmCam(i, t));
    labels = s.labels.map(([a, b, at, ...text]) => ({ at, text: text[L()], alpha: Math.min(ease((t - a) / 0.35), b < s.dur - 0.01 ? ease((b - t) / 0.3) : 1) })).filter(l => l.alpha > 0.01);
    if (i !== stepShown) {
      stepShown = i; $('step-title').textContent = s.title[L()]; $('step-note').textContent = s.note[L()];
      document.querySelectorAll('#steps button').forEach((b, j) => { if (j === i) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current'); });
      const b = document.querySelectorAll('#steps li')[i], a = $('steps');
      if (a.scrollHeight > a.clientHeight + 4) a.scrollTop = b.offsetTop - a.offsetTop - a.clientHeight / 2;
    }
    $('scrub').value = time; $('scrub').setAttribute('aria-valuetext', s.title[L()]);
  }
  const reach = Math.max(180, camera.position.distanceTo(orbit.target)), dir = new THREE.Vector3(-0.75, 0.85, 0.9).applyQuaternion(camera.quaternion).normalize();
  key.target.position.copy(orbit.target); key.position.copy(orbit.target).addScaledVector(dir, reach * 1.6);
  key.shadow.normalBias = reach * 0.0014;
  const sc = key.shadow.camera; sc.left = sc.bottom = -reach * 0.75; sc.right = sc.top = reach * 0.75; sc.near = 1; sc.far = reach * 4; sc.updateProjectionMatrix();
  renderer.render(scene, camera);
  callouts(labels);
}

async function start() {
  setLang(lang);
  const data = await (await fetch('scene.json')).json();
  const res = await fetch('scene.glb');
  if (!res.ok) throw new Error('scene.glb ' + res.status);
  const reader = res.body.getReader(), chunks = []; let got = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    chunks.push(value); got += value.length;
    $('load').textContent = `3D model: ${(got / 1e6).toFixed(1)} / ${(data.bytes / 1e6).toFixed(1)} MB`;
  }
  const gltf = await new GLTFLoader().parseAsync(await new Blob(chunks).arrayBuffer(), '');
  D = data;
  for (const o of [...gltf.scene.children]) { part[o.name] = o; scene.add(o); o.traverse(m => { m.castShadow = m.name !== 'wall'; m.receiveShadow = true; }); }
  for (const [k, w] of Object.entries(D.wires)) { wire[k] = new Tube(w.color, w.r, w.pts.length); wire[k].set(w.pts); }
  D.loop.colors.forEach(c => loop.push(new Tube(c, 0.7, 73 + D.const.leadStart.length, 6)));
  for (let i = 0; i < 2; i++) { const b = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshStandardMaterial({ color: 0x15181b, roughness: 0.7, side: THREE.DoubleSide })); b.frustumCulled = false; b.castShadow = true; belts.push(b); scene.add(b); }
  makeInk();
  D.steps.forEach(s => { starts.push(total); total += s.dur; });
  $('scrub').max = total;
  $('ticks').replaceChildren(...starts.slice(1).map(s => { const i = el('i'); i.style.left = `calc(8px + (100% - 16px) * ${s / total})`; return i; }));
  setLang(lang); $('load').hidden = true;
  aim(filmCam(0, 0));
  setPlay(playing);
  setMode(location.hash === '#cables' ? 'cables' : 'build');
  requestAnimationFrame(t => { before = t; tick(t); });
}
start().catch(e => { $('load').hidden = false; $('load').textContent = (lang === 'pl' ? 'Nie udało się wczytać modelu 3D: ' : 'The 3D model did not load: ') + e.message; });
