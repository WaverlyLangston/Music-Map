/**
 * The orb view's 3D scene (three.js, loaded on demand): a dusk-coloured haze, drifting dust, and glowing orbs drawn as
 * shaded billboards, sorted back to front. Draws only while something moves.
 *
 * One finger / left drag turns the space, two fingers / right drag / trackpad slide travel through it, pinch / wheel
 * goes nearer or farther (past the pivot it flies on). A tap reports the orb under it.
 */
import * as THREE from 'three';
import { HOME_DIST, HOME_PITCH, HOME_YAW, dirOf, type OrbSpot, type Vec3 } from '../logic/orbs';

const rgb = (h: string): Vec3 => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16) / 255) as Vec3;
export const COLORS = { main: rgb('#ab9ac6'), event: rgb('#efe8e4'), touched: rgb('#d68e86') };

const FOV = 66;
const TAN = Math.tan((FOV / 2) * (Math.PI / 180));
const MAIN_R = 0.62;
const ORB_R = 0.56;
const HALO = 4.6; // billboard half-size in orb radii
const NEAR_FADE = [2.5, 6]; // orbs this close to the camera fade out
const DUST_BOX = 70;
const MIN_DIST = 5;
const IDLE_MS = 3500;
const DRIFT = 0.03; // rad/s

export interface SceneHooks {
  onTap: (id: string | null) => void;
  /** The user turned, travelled or zoomed. */
  onMove: () => void;
}
interface Orb { id: string; pos: Vec3; r: number; color: Vec3; ring: number }
interface Cam { t: Vec3; yaw: number; pitch: number; dist: number }

const mix = (a: number, b: number, k: number) => a + (b - a) * k;
const clamp = (x: number, a: number, b: number) => Math.min(b, Math.max(a, x));

export class OrbScene {
  private renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(FOV, 1, 0.1, 400);
  private cam: Cam = { t: [0, 0, 0], yaw: HOME_YAW, pitch: HOME_PITCH, dist: 26 };
  private orbs: Orb[] = [];
  private touched = new Set<string>();
  private selected: string | null = null;
  private geo = new THREE.InstancedBufferGeometry();
  private data = new THREE.InstancedInterleavedBuffer(new Float32Array(0), 9);
  private dust: THREE.ShaderMaterial;
  private sky: THREE.Mesh;
  private W = 1;
  private H = 1;
  private raf = 0;
  private last = 0;
  private lastInput = performance.now();
  private running = false;
  private dirty = true;
  private vel = { yaw: 0, pitch: 0 };
  private anim: { from: Cam; to: Cam; t0: number; ms: number } | null = null;
  private pointers = new Map<number, { x: number; y: number }>();
  private press: { x: number; y: number; t: number; moved: boolean; multi: boolean; pan: boolean } | null = null;
  private wheel: { kind: 'pan' | 'zoom'; t: number } = { kind: 'zoom', t: -1e9 };
  private off = new AbortController();
  private uH = { value: 800 }; // drawing height in device pixels
  private maxR = 10;
  private frames = 0;

  constructor(private canvas: HTMLCanvasElement, private hooks: SceneHooks, private calm: boolean) {
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, powerPreference: 'low-power' });
    this.renderer.setPixelRatio(Math.min(2, devicePixelRatio || 1));
    this.renderer.setClearColor(0x15111c, 1);
    this.sky = makeSky();
    const dust = makeDust(this.renderer.getPixelRatio());
    this.dust = dust.material as THREE.ShaderMaterial;
    this.scene.add(this.sky, makeMist(), dust, this.makeOrbMesh());
    this.listen();
  }

  // ---- content

  setOrbs(spots: OrbSpot[]): void {
    const old = new Map(this.orbs.map((o) => [o.id, o]));
    const main: Orb = { id: '', pos: [0, 0, 0], r: MAIN_R, color: COLORS.main, ring: -1 };
    this.orbs = [main, ...spots.map((s) => ({ id: s.id, pos: s.pos, r: ORB_R, color: old.get(s.id)?.color ?? [...this.colorOf(s.id)] as Vec3, ring: 0 }))];
    this.maxR = Math.max(10, ...spots.map((s) => s.radius));
    this.geo.dispose(); // the instance buffer may change size
    this.data = new THREE.InstancedInterleavedBuffer(new Float32Array(this.orbs.length * 9), 9);
    this.data.setUsage(THREE.DynamicDrawUsage);
    this.geo.setAttribute('aPos', new THREE.InterleavedBufferAttribute(this.data, 3, 0));
    this.geo.setAttribute('aColor', new THREE.InterleavedBufferAttribute(this.data, 3, 3));
    this.geo.setAttribute('aR', new THREE.InterleavedBufferAttribute(this.data, 1, 6));
    this.geo.setAttribute('aRing', new THREE.InterleavedBufferAttribute(this.data, 1, 7));
    this.geo.setAttribute('aGlow', new THREE.InterleavedBufferAttribute(this.data, 1, 8));
    this.geo.instanceCount = this.orbs.length;
    this.wake();
  }

  setState(touched: Set<string>, selected: string | null): void {
    this.touched = touched;
    this.selected = selected;
    if (selected) { this.vel.yaw = this.vel.pitch = 0; this.anim = null; }
    this.lastInput = performance.now();
    this.wake();
  }

  private colorOf(id: string): Vec3 {
    if (!id) return COLORS.main;
    return this.touched.has(id) && id !== this.selected ? COLORS.touched : COLORS.event;
  }

  /** The opening view: close to the main orb. */
  private home(): Cam {
    return { t: [0, 0, 0], yaw: HOME_YAW, pitch: HOME_PITCH, dist: HOME_DIST };
  }

  reset(opts: { intro?: boolean } = {}): void {
    const to = this.home();
    this.vel.yaw = this.vel.pitch = 0;
    const turn = 2 * Math.PI;
    if (opts.intro) this.cam = { t: [0, 0, 0], yaw: to.yaw - 0.5, pitch: to.pitch + 0.12, dist: to.dist * 1.7 };
    this.cam.yaw = to.yaw + ((((this.cam.yaw - to.yaw + Math.PI) % turn) + turn) % turn) - Math.PI; // the short way round
    if (this.calm) this.cam = to;
    else this.anim = { from: { ...this.cam }, to, t0: performance.now(), ms: opts.intro ? 1600 : 900 };
    this.lastInput = performance.now();
    this.wake();
  }

  /** Where an orb is drawn (canvas px) and its radius; null when out of view. */
  project(id: string): { x: number; y: number; r: number } | null {
    this.applyCamera();
    const o = this.orbs.find((x) => x.id === id);
    const p = o && this.toScreen(o);
    return p && p.fade > 0.35 ? p : null;
  }

  private toScreen(o: Orb): { x: number; y: number; r: number; depth: number; fade: number } | null {
    const v = new THREE.Vector3(...o.pos).applyMatrix4(this.camera.matrixWorldInverse);
    const depth = -v.z;
    if (depth < 0.5) return null;
    const k = this.H / 2 / TAN / depth;
    const fade = o.id ? clamp((depth - NEAR_FADE[0]) / (NEAR_FADE[1] - NEAR_FADE[0]), 0, 1) : 1;
    return { x: this.W / 2 + v.x * k, y: this.H / 2 - v.y * k, r: o.r * k, depth, fade };
  }

  private pick(x: number, y: number): string | null {
    this.applyCamera();
    let best: string | null = null;
    let score = Infinity;
    for (const o of this.orbs) {
      const p = this.toScreen(o);
      if (!p || p.fade < 0.35) continue;
      const d = Math.hypot(p.x - x, p.y - y);
      if (d > Math.max(p.r + 8, 24)) continue;
      // inside an orb the front one wins; around orbs the closest does
      const s = d <= p.r ? p.depth / 1000 : 1 + d - p.r;
      if (s < score) { score = s; best = o.id || null; }
    }
    return best;
  }

  // ---- loop

  setRunning(on: boolean): void {
    if (this.running === on) return;
    this.running = on;
    this.last = 0;
    if (on) { this.lastInput = performance.now(); this.wake(); } else cancelAnimationFrame(this.raf), (this.raf = 0);
  }

  private wake(): void {
    this.dirty = true;
    if (this.running && !this.raf) this.raf = requestAnimationFrame(this.tick);
  }

  private tick = (now: number): void => {
    this.raf = 0;
    const dt = this.last ? Math.min(0.05, (now - this.last) / 1000) : 0.016;
    this.last = now;
    let busy = false;
    if (this.anim) {
      const { from, to, t0, ms } = this.anim;
      const u = clamp((now - t0) / ms, 0, 1);
      const k = u < 0.5 ? 4 * u * u * u : 1 - (2 - 2 * u) ** 3 / 2;
      this.cam = { t: from.t.map((x, i) => mix(x, to.t[i], k)) as Vec3, yaw: mix(from.yaw, to.yaw, k), pitch: mix(from.pitch, to.pitch, k), dist: mix(from.dist, to.dist, k) };
      if (u >= 1) { this.anim = null; this.lastInput = now; }
      busy = true;
    } else if (!this.pointers.size) {
      if (Math.abs(this.vel.yaw) + Math.abs(this.vel.pitch) > 0.01) {
        this.turn(this.vel.yaw * dt, this.vel.pitch * dt);
        const f = Math.exp(-3.2 * dt);
        this.vel.yaw *= f;
        this.vel.pitch *= f;
        this.lastInput = now;
        busy = true;
      } else if (!this.calm && !this.selected) {
        // idle: the space turns very slowly, easing in
        this.cam.yaw += DRIFT * clamp((now - this.lastInput - IDLE_MS) / 2500, 0, 1) * dt;
        busy = true;
      }
    }
    // colours ease to their state
    const k = this.calm ? 1 : 1 - Math.exp(-5 * dt);
    for (const o of this.orbs) {
      const c = this.colorOf(o.id);
      const ring = !o.id ? -1 : o.id === this.selected ? 1 : 0; // -1: the main orb, drawn more defined
      const gap = Math.abs(c[0] - o.color[0]) + Math.abs(c[1] - o.color[1]) + Math.abs(c[2] - o.color[2]) + Math.abs(ring - o.ring);
      if (gap < 0.004) continue;
      o.color = o.color.map((x, i) => mix(x, c[i], k)) as Vec3;
      o.ring = mix(o.ring, ring, k);
      busy = true;
    }
    if (busy || this.dirty) this.draw();
    this.dirty = false;
    if (busy && this.running && !this.raf) this.raf = requestAnimationFrame(this.tick);
    else if (!busy) this.last = 0;
  };

  private applyCamera(): void {
    const { t, yaw, pitch, dist } = this.cam;
    const d = dirOf(yaw, pitch);
    this.camera.position.set(t[0] + d[0] * dist, t[1] + d[1] * dist, t[2] + d[2] * dist);
    this.camera.lookAt(t[0], t[1], t[2]);
    this.camera.updateMatrixWorld();
  }

  private draw(): void {
    this.applyCamera();
    this.sky.position.copy(this.camera.position);
    this.dust.uniforms.uCam.value.copy(this.camera.position);
    const seen = this.orbs.map((o) => ({ o, p: this.toScreen(o) })).sort((a, b) => (b.p?.depth ?? -1) - (a.p?.depth ?? -1));
    const a = this.data.array as Float32Array;
    seen.forEach(({ o, p }, i) => a.set([...o.pos, ...o.color, o.r, o.ring, p?.fade ?? 0], i * 9));
    this.data.needsUpdate = true;
    this.renderer.render(this.scene, this.camera);
    this.frames++;
  }

  resize(w: number, h: number): void {
    if (!w || !h) return;
    this.W = w;
    this.H = h;
    this.renderer.setSize(w, h, false);
    this.uH.value = h * this.renderer.getPixelRatio();
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.draw();
    this.wake();
  }

  // ---- movement

  private turn(yaw: number, pitch: number): void {
    this.cam.yaw += yaw;
    this.cam.pitch = clamp(this.cam.pitch + pitch, -1.45, 1.45);
  }

  /** Slide through space: what is under the fingers follows them. */
  private slide(dx: number, dy: number): void {
    this.applyCamera();
    const k = ((2 * this.cam.dist * TAN) / this.H) * 1.4;
    const e = this.camera.matrixWorld.elements;
    this.moveTarget([0, 1, 2].map((i) => -dx * k * e[i] + dy * k * e[4 + i]) as Vec3);
  }

  private moveTarget(d: Vec3): void {
    const t = this.cam.t.map((x, i) => x + d[i]) as Vec3;
    const far = Math.hypot(...t);
    const lim = this.maxR + 6;
    this.cam.t = far > lim ? (t.map((x) => (x * lim) / far) as Vec3) : t;
  }

  /** f < 1 goes nearer. Past the closest distance the pivot moves on, so one can fly through the orbs. */
  private zoom(f: number): void {
    const want = this.cam.dist * f;
    const dist = clamp(want, MIN_DIST, 75);
    if (want < MIN_DIST) {
      const d = dirOf(this.cam.yaw, this.cam.pitch);
      this.moveTarget(d.map((x) => -x * (MIN_DIST - want) * 1.5) as Vec3);
    }
    this.cam.dist = dist;
  }

  private moved(): void {
    this.anim = null;
    this.lastInput = performance.now();
    this.hooks.onMove();
    this.wake();
  }

  private at(e: PointerEvent): { x: number; y: number } {
    const b = this.canvas.getBoundingClientRect();
    return { x: e.clientX - b.left, y: e.clientY - b.top };
  }

  private listen(): void {
    const c = this.canvas;
    const o = { signal: this.off.signal };
    let lastT = 0;
    c.addEventListener('contextmenu', (e) => e.preventDefault(), o);
    c.addEventListener('pointerdown', (e) => {
      c.setPointerCapture(e.pointerId);
      const p = this.at(e);
      this.pointers.set(e.pointerId, p);
      this.vel.yaw = this.vel.pitch = 0;
      this.lastInput = lastT = performance.now();
      if (this.pointers.size === 1) this.press = { ...p, t: lastT, moved: false, multi: false, pan: e.button === 2 || e.shiftKey };
      else if (this.press) this.press.multi = true;
    }, o);
    c.addEventListener('pointermove', (e) => {
      const prev = this.pointers.get(e.pointerId);
      const press = this.press;
      if (!prev || !press) return;
      const p = this.at(e);
      if (this.pointers.size >= 2) {
        const other = [...this.pointers].find(([id]) => id !== e.pointerId)![1];
        const before = Math.hypot(prev.x - other.x, prev.y - other.y);
        const after = Math.hypot(p.x - other.x, p.y - other.y);
        this.pointers.set(e.pointerId, p);
        this.slide((p.x - prev.x) / 2, (p.y - prev.y) / 2);
        if (before > 20 && after > 20) this.zoom(before / after);
        press.moved = true;
        return this.moved();
      }
      if (!press.moved && Math.hypot(p.x - press.x, p.y - press.y) < (e.pointerType === 'mouse' ? 4 : 9)) return;
      this.pointers.set(e.pointerId, p);
      if (press.multi) return; // one finger left over from a two-finger slide
      const dx = p.x - prev.x;
      const dy = p.y - prev.y;
      const first = !press.moved;
      press.moved = true;
      if (press.pan) this.slide(dx, dy);
      else {
        const s = Math.PI / Math.max(480, Math.min(this.W, this.H));
        const now = performance.now();
        const dt = Math.max(0.008, (now - lastT) / 1000);
        lastT = now;
        this.turn(-dx * s, dy * s);
        if (!first && !this.calm) {
          this.vel.yaw = clamp(mix(this.vel.yaw, (-dx * s) / dt, 0.4), -4, 4);
          this.vel.pitch = clamp(mix(this.vel.pitch, (dy * s) / dt, 0.4), -4, 4);
        }
      }
      this.moved();
    }, o);
    const up = (e: PointerEvent) => {
      if (!this.pointers.delete(e.pointerId)) return;
      const press = this.press;
      if (this.pointers.size || !press) return;
      this.press = null;
      const now = performance.now();
      if (now - lastT > 90) this.vel.yaw = this.vel.pitch = 0; // held still before letting go
      if (e.type === 'pointerup' && !press.moved && !press.multi && !press.pan && now - press.t < 600) {
        this.anim = null;
        this.hooks.onTap(this.pick(press.x, press.y));
      }
      this.wake();
    };
    c.addEventListener('pointerup', up, o);
    c.addEventListener('pointercancel', up, o);
    c.addEventListener('wheel', (e) => {
      e.preventDefault();
      const now = performance.now();
      // a trackpad's two-finger slide travels; a mouse wheel and a trackpad pinch (ctrlKey) zoom
      if (e.ctrlKey) this.wheel.kind = 'zoom';
      else if (now - this.wheel.t > 250) this.wheel.kind = e.deltaMode !== 0 || (e.deltaX === 0 && Math.abs(e.deltaY) >= 50) ? 'zoom' : 'pan';
      this.wheel.t = now;
      const unit = e.deltaMode === 1 ? 30 : e.deltaMode === 2 ? 400 : 1;
      if (this.wheel.kind === 'zoom') this.zoom(Math.exp(clamp(e.deltaY * unit, -200, 200) * (e.ctrlKey ? 0.01 : 0.0015)));
      else this.slide(-e.deltaX, -e.deltaY);
      this.moved();
    }, { ...o, passive: false });
    c.addEventListener('keydown', (e) => {
      const step = 0.12;
      const k = e.key;
      const pan = e.shiftKey;
      const dx = k === 'ArrowLeft' ? 1 : k === 'ArrowRight' ? -1 : 0;
      const dy = k === 'ArrowUp' ? 1 : k === 'ArrowDown' ? -1 : 0;
      if (dx || dy) pan ? this.slide(dx * 40, dy * 40) : this.turn(-dx * step, dy * step);
      else if (k === '+' || k === '=') this.zoom(0.88);
      else if (k === '-') this.zoom(1.14);
      else return;
      e.preventDefault();
      this.moved();
    }, o);
  }

  /** Turn so that an orb is in view (choosing one from the list, without pointing at it). */
  face(id: string): void {
    const o = this.orbs.find((x) => x.id === id);
    if (!o || this.project(id)) return;
    this.anim = null;
    const r = Math.hypot(...o.pos);
    // look past the main orb from the other side, a little off axis so that they don't overlap
    this.cam = { t: [0, 0, 0], yaw: Math.atan2(-o.pos[0], -o.pos[2]) + 0.25, pitch: clamp(Math.asin(clamp(-o.pos[1] / r, -1, 1)) + 0.15, -1.45, 1.45), dist: this.home().dist };
    this.wake();
  }

  debug() {
    this.applyCamera();
    return {
      frames: this.frames,
      cam: { ...this.cam },
      orbs: this.orbs.map((o) => ({ id: o.id, pos: o.pos, color: o.color, at: this.toScreen(o) })),
    };
  }

  dispose(): void {
    this.setRunning(false);
    this.off.abort();
    this.scene.traverse((x) => {
      const m = x as THREE.Mesh;
      m.geometry?.dispose();
      (m.material as THREE.Material | undefined)?.dispose();
    });
    this.renderer.dispose();
  }

  private makeOrbMesh(): THREE.Mesh {
    this.geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3));
    this.geo.setIndex([0, 1, 2, 0, 2, 3]);
    this.geo.instanceCount = 0;
    const mat = new THREE.ShaderMaterial({
      uniforms: { uH: this.uH },
      transparent: true,
      depthTest: false,
      depthWrite: false,
      blending: THREE.CustomBlending,
      blendSrc: THREE.OneFactor,
      blendDst: THREE.OneMinusSrcAlphaFactor,
      vertexShader: `
        attribute vec3 aPos, aColor; attribute float aR, aRing, aGlow; uniform float uH;
        varying vec2 vP; varying vec3 vC; varying float vRing, vFade, vHaze, vPx;
        void main() {
          vec4 c = modelViewMatrix * vec4(aPos, 1.0);
          float z = -c.z;
          vP = position.xy * ${HALO.toFixed(1)};
          vC = aColor; vRing = aRing; vFade = aGlow;
          vHaze = clamp((z - 9.0) / 52.0, 0.0, 1.0);
          c.xy += position.xy * aR * ${HALO.toFixed(1)};
          gl_Position = projectionMatrix * c;
          vPx = 0.75 * z / aR * ${(2 * TAN).toFixed(4)} / uH; // three quarters of a pixel, in orb radii
        }`,
      fragmentShader: `
        precision highp float;
        varying vec2 vP; varying vec3 vC; varying float vRing, vFade, vHaze, vPx;
        void main() {
          float d = length(vP);
          // matte and misty: a wide soft edge (wider with distance), gentle light, no highlight
          float main = max(0.0, -vRing);
          float blur = mix(0.29 + 0.18 * vHaze, 0.18, main) + vPx;
          float body = (1.0 - smoothstep(1.0 - blur, 1.0 + blur, d)) * (0.94 - 0.24 * vHaze + 0.05 * main);
          vec3 n = vec3(vP, sqrt(max(0.0, 1.0 - d * d)));
          float lit = 0.5 + 0.5 * dot(n, normalize(vec3(-0.4, 0.65, 0.65)));
          vec3 col = vC * mix(mix(vec3(0.60, 0.54, 0.64), vec3(0.50, 0.44, 0.58), main), vec3(0.96 + 0.1 * main), smoothstep(0.15, 1.0, lit));
          col = mix(col, vec3(0.33, 0.27, 0.38), vHaze * 0.46 * (1.0 - main));
          float edge = 1.0 - smoothstep(2.0, ${HALO.toFixed(1)}, d);
          float halo = (0.34 * exp(-1.25 * max(0.0, d - 0.8)) + 0.045) * edge * (1.0 - 0.45 * vHaze);
          float ring = max(0.0, vRing) * 0.5 * (1.0 - smoothstep(0.0, 0.16, abs(d - 1.85)));
          vec3 glow = vC * (halo + ring) * (1.0 - body);
          gl_FragColor = vec4(col * body + glow, body) * vFade;
        }`,
    });
    const mesh = new THREE.Mesh(this.geo, mat);
    mesh.frustumCulled = false;
    mesh.renderOrder = 3;
    return mesh;
  }
}

/** Smooth 3D noise, 0–1. */
function noise(x: number, y: number, z: number): number {
  const h = (i: number, j: number, k: number) => {
    const s = Math.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453;
    return s - Math.floor(s);
  };
  const [i, j, k] = [x, y, z].map(Math.floor);
  const [u, v, w] = [x - i, y - j, z - k].map((t) => t * t * (3 - 2 * t));
  let s = 0;
  for (let a = 0; a < 2; a++) for (let b = 0; b < 2; b++) for (let c = 0; c < 2; c++) s += h(i + a, j + b, k + c) * (a ? u : 1 - u) * (b ? v : 1 - v) * (c ? w : 1 - w);
  return s;
}

/** Far haze: plum night with slow banks of ember and rose. Worked out once per vertex; dithered against banding. */
function makeSky(): THREE.Mesh {
  const geo = new THREE.SphereGeometry(200, 72, 48);
  const p = geo.attributes.position;
  const col = new Float32Array(p.count * 3);
  const [deep, plum, rose, ember] = ['#110e18', '#241d31', '#54303f', '#6b3f30'].map(rgb);
  for (let i = 0; i < p.count; i++) {
    const [x, y, z] = [p.getX(i) / 200, p.getY(i) / 200, p.getZ(i) / 200];
    const f = (s: number, o: number) => 0.6 * noise(x * s + o, y * s + o, z * s + o) + 0.28 * noise(x * s * 2 + o, y * s * 2, z * s * 2) + 0.12 * noise(x * s * 4, y * s * 4 + o, z * s * 4);
    const a = clamp((f(1.7, 11) - 0.32) / 0.4, 0, 1);
    const b = clamp((f(1.5, 37) - 0.5) / 0.3, 0, 1) * 0.75;
    const c = clamp((f(1.9, 71) - 0.54) / 0.28, 0, 1) * 0.65;
    for (let k = 0; k < 3; k++) col[i * 3 + k] = mix(mix(mix(deep[k], plum[k], a), rose[k], b), ember[k], c);
  }
  geo.setAttribute('aColor', new THREE.BufferAttribute(col, 3));
  const mesh = new THREE.Mesh(geo, new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthTest: false,
    depthWrite: false,
    vertexShader: 'attribute vec3 aColor; varying vec3 vC; void main() { vC = aColor; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'precision highp float; varying vec3 vC; void main() { float n = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453); gl_FragColor = vec4(vC + (n - 0.5) / 128.0, 1.0); }',
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = 0;
  return mesh;
}

/** Banks of mist hung through the space: very large, very faint, sliding past each other as the view moves. */
function makeMist(): THREE.Mesh {
  const N = 22;
  const pos = new Float32Array(N * 4);
  const col = new Float32Array(N * 3);
  const tints = ['#6d5688', '#8a5a66', '#7d6a80', '#805c50'].map(rgb);
  let s = 41;
  const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < N; i++) {
    const y = 2 * rnd() - 1, a = 2 * Math.PI * rnd(), r = 12 + 34 * rnd(), h = Math.sqrt(1 - y * y);
    pos.set([r * h * Math.cos(a), r * y, r * h * Math.sin(a), 11 + 12 * rnd()], i * 4);
    col.set(tints[i % tints.length], i * 3);
  }
  const geo = new THREE.InstancedBufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 1, -1, 0, 1, 1, 0, -1, 1, 0]), 3));
  geo.setIndex([0, 1, 2, 0, 2, 3]);
  geo.setAttribute('aPos', new THREE.InstancedBufferAttribute(pos, 4));
  geo.setAttribute('aColor', new THREE.InstancedBufferAttribute(col, 3));
  geo.instanceCount = N;
  const mesh = new THREE.Mesh(geo, new THREE.ShaderMaterial({
    transparent: true,
    depthTest: false,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    vertexShader: `
      attribute vec4 aPos; attribute vec3 aColor; varying vec2 vP; varying vec3 vC;
      void main() {
        vec4 c = modelViewMatrix * vec4(aPos.xyz, 1.0);
        vP = position.xy;
        vC = aColor * smoothstep(5.0, 18.0, -c.z);
        c.xy += position.xy * aPos.w;
        gl_Position = projectionMatrix * c;
      }`,
    fragmentShader: `
      precision highp float; varying vec2 vP; varying vec3 vC;
      void main() {
        float f = max(0.0, 1.0 - dot(vP, vP));
        float n = fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453);
        gl_FragColor = vec4(vC, 0.155 * f * f + (n - 0.5) / 90.0 * f);
      }`,
  }));
  mesh.frustumCulled = false;
  mesh.renderOrder = 1;
  return mesh;
}

/** Dust that fills the space around the camera wherever it goes (each speck wraps to the other side of a box). */
function makeDust(ratio: number): THREE.Points {
  const N = 1500;
  const pos = new Float32Array(N * 3);
  const size = new Float32Array(N);
  let s = 7;
  const rnd = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < N; i++) {
    for (let k = 0; k < 3; k++) pos[i * 3 + k] = rnd() * DUST_BOX;
    size[i] = 0.5 + rnd() ** 3 * 1.3;
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setAttribute('aSize', new THREE.BufferAttribute(size, 1));
  const pts = new THREE.Points(geo, new THREE.ShaderMaterial({
    transparent: true,
    depthTest: false,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    uniforms: { uCam: { value: new THREE.Vector3() }, uRatio: { value: ratio } },
    vertexShader: `
      attribute float aSize; uniform vec3 uCam; uniform float uRatio; varying float vA;
      void main() {
        vec3 rel = mod(position - uCam, ${DUST_BOX.toFixed(1)}) - ${(DUST_BOX / 2).toFixed(1)};
        vec4 v = viewMatrix * vec4(uCam + rel, 1.0);
        float z = -v.z, r = length(rel);
        vA = smoothstep(1.5, 5.0, z) * (1.0 - smoothstep(20.0, ${(DUST_BOX / 2).toFixed(1)}, r)) * 0.5;
        gl_PointSize = uRatio * clamp(aSize * 32.0 / max(z, 0.1), 1.2, 7.0);
        gl_Position = projectionMatrix * v;
      }`,
    fragmentShader: `
      precision highp float; varying float vA;
      void main() { float a = vA * (1.0 - smoothstep(0.15, 0.5, length(gl_PointCoord - 0.5))); gl_FragColor = vec4(vec3(0.95, 0.82, 0.72), a); }`,
  }));
  pts.frustumCulled = false;
  pts.renderOrder = 2;
  return pts;
}
