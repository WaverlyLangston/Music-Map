/**
 * Subway tubes: a three.js custom layer (MapLibre CustomLayerInterface) drawing glossy "Windows Pipes" tubes deep
 * below the street for each train option's stop-to-stop slice, each end curving smoothly up into a vertical shaft
 * of the same diameter (one swept tube, no ball joints). Deeper still: a faint grid floor and a soft glow of the
 * line colour; halfway down: a dark translucent veil so the street reads as the top layer.
 *
 * Geometry is built in local metres around the composition centre (x east, y north, z up) and mapped to MapLibre's
 * mercator world with one model matrix, so float precision stays good. Lazy-loaded (three.js is a separate chunk).
 */
import * as THREE from 'three';
import { MercatorCoordinate, type CustomLayerInterface, type CustomRenderMethodInput, type Map as MLMap } from 'maplibre-gl';
import { M_PER_DEG_LAT, mPerDegLon, type LonLat } from '../logic/geo';

export interface TubeSpec {
  ref: string;
  color: string; // muted line colour
  coords: LonLat[]; // stop-to-stop slice, travel direction
}

export interface TubeFrame {
  center: LonLat;
  /** apparent tube diameter / depth are given in CSS px at the composition zoom; this converts them to metres */
  mPerPx: number;
}

export const TUBE_DIAMETER_PX = 16;
export const TUBE_DEPTH_PX = 150;

const tubeVS = `
varying vec3 vN;
varying vec3 vP;
void main() {
  vN = normal;
  vP = position;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`;

// Glossy shading along the tube: wrapped diffuse from a high north-west key light, a tight specular streak toward
// the tilted camera, a soft rim in the line colour.
const tubeFS = `
uniform vec3 uColor;
uniform float uOpacity;
varying vec3 vN;
varying vec3 vP;
void main() {
  vec3 N = normalize(vN);
  vec3 L = normalize(vec3(-0.35, 0.45, 0.82));
  vec3 V = normalize(vec3(0.0, -0.79, 0.62));
  float diff = 0.30 + 0.70 * max(dot(N, L) * 0.5 + 0.5, 0.0);
  vec3 H = normalize(L + V);
  float spec = pow(max(dot(N, H), 0.0), 48.0);
  float spec2 = pow(max(dot(N, H), 0.0), 8.0) * 0.18;
  float rim = pow(1.0 - max(dot(N, V), 0.0), 2.2);
  vec3 c = uColor * diff * 0.95 + vec3(1.0, 0.97, 0.94) * (spec * 0.85 + spec2) + uColor * rim * 0.35;
  gl_FragColor = vec4(c * uOpacity, uOpacity);
}`;

const haloFS = `
uniform vec3 uColor;
uniform float uOpacity;
varying vec3 vN;
void main() {
  vec3 V = normalize(vec3(0.0, -0.79, 0.62));
  float f = abs(dot(normalize(vN), V));
  float a = pow(f, 2.4) * 0.42 * uOpacity;
  gl_FragColor = vec4(uColor * a, a);
}`;

const ribbonVS = `
varying vec2 vUv;
void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;

const ribbonFS = `
uniform vec3 uColor;
uniform float uOpacity;
uniform float uStrength;
varying vec2 vUv;
void main() {
  float d = abs(vUv.y - 0.5) * 2.0;
  float a = exp(-d * d * 4.0) * uStrength * uOpacity;
  gl_FragColor = vec4(uColor * a, a);
}`;

const gridVS = `
uniform float uRadius;
varying float vFade;
void main() {
  vFade = 1.0 - smoothstep(uRadius * 0.35, uRadius, length(position.xy));
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}`;

const gridFS = `
uniform vec3 uColor;
uniform float uOpacity;
varying float vFade;
void main() {
  float a = 0.22 * vFade * uOpacity;
  gl_FragColor = vec4(uColor * a, a);
}`;

const veilFS = `
uniform float uOpacity;
void main() {
  float a = 0.42 * uOpacity;
  gl_FragColor = vec4(vec3(0.098, 0.082, 0.125) * a, a);
}`;

const premulBlend = {
  blending: THREE.CustomBlending,
  blendSrc: THREE.OneFactor,
  blendDst: THREE.OneMinusSrcAlphaFactor,
  blendEquation: THREE.AddEquation,
} as const;

function local(center: LonLat, p: LonLat): [number, number] {
  return [(p[0] - center[0]) * mPerDegLon(center[1]), (p[1] - center[1]) * M_PER_DEG_LAT];
}

/** Douglas–Peucker on 2D local points. */
function simplify(pts: [number, number][], tol: number): [number, number][] {
  if (pts.length < 3) return pts;
  const keep = new Uint8Array(pts.length);
  keep[0] = keep[pts.length - 1] = 1;
  const stack: [number, number][] = [[0, pts.length - 1]];
  while (stack.length) {
    const [a, b] = stack.pop()!;
    const [ax, ay] = pts[a], [bx, by] = pts[b];
    const dx = bx - ax, dy = by - ay, L = Math.hypot(dx, dy) || 1;
    let best = -1, bd = tol;
    for (let i = a + 1; i < b; i++) {
      const d = Math.abs((pts[i][0] - ax) * dy - (pts[i][1] - ay) * dx) / L;
      if (d > bd) { bd = d; best = i; }
    }
    if (best >= 0) { keep[best] = 1; stack.push([a, best], [best, b]); }
  }
  return pts.filter((_, i) => keep[i]);
}

/** The swept path of one tube: shaft down, bend, the line, bend, shaft up. */
export function tubePath(pts2: [number, number][], depth: number, radius: number): THREE.CurvePath<THREE.Vector3> {
  const pts = simplify(pts2, Math.max(4, radius * 0.6));
  let total = 0;
  for (let i = 1; i < pts.length; i++) total += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
  const bend = Math.min(radius * 3.2, total / 3, depth * 0.45);
  const at = (m: number): [number, number] => {
    let acc = 0;
    for (let i = 1; i < pts.length; i++) {
      const d = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
      if (acc + d >= m) {
        const f = d > 0 ? (m - acc) / d : 0;
        return [pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * f, pts[i - 1][1] + (pts[i][1] - pts[i - 1][1]) * f];
      }
      acc += d;
    }
    return pts[pts.length - 1];
  };
  const z = -depth;
  const p0 = pts[0], pn = pts[pts.length - 1];
  const a0 = at(bend), an = at(total - bend);
  const path = new THREE.CurvePath<THREE.Vector3>();
  path.add(new THREE.LineCurve3(new THREE.Vector3(p0[0], p0[1], 0), new THREE.Vector3(p0[0], p0[1], z + bend)));
  path.add(new THREE.QuadraticBezierCurve3(new THREE.Vector3(p0[0], p0[1], z + bend), new THREE.Vector3(p0[0], p0[1], z), new THREE.Vector3(a0[0], a0[1], z)));
  // the line between the bends, resampled and smoothed
  const mid: THREE.Vector3[] = [new THREE.Vector3(a0[0], a0[1], z)];
  const inner = total - 2 * bend;
  const step = Math.max(radius * 2.5, 12);
  const n = Math.max(1, Math.round(inner / step));
  for (let k = 1; k < n; k++) {
    const q = at(bend + (inner * k) / n);
    mid.push(new THREE.Vector3(q[0], q[1], z));
  }
  mid.push(new THREE.Vector3(an[0], an[1], z));
  if (mid.length > 2) path.add(new THREE.CatmullRomCurve3(mid, false, 'centripetal', 0.5));
  else path.add(new THREE.LineCurve3(mid[0], mid[1]));
  path.add(new THREE.QuadraticBezierCurve3(new THREE.Vector3(an[0], an[1], z), new THREE.Vector3(pn[0], pn[1], z), new THREE.Vector3(pn[0], pn[1], z + bend)));
  path.add(new THREE.LineCurve3(new THREE.Vector3(pn[0], pn[1], z + bend), new THREE.Vector3(pn[0], pn[1], 0)));
  return path;
}

export class TubesLayer implements CustomLayerInterface {
  readonly id = 'tubes';
  readonly type = 'custom' as const;
  readonly renderingMode = '3d' as const;
  private map!: MLMap;
  private renderer: THREE.WebGLRenderer | null = null;
  private scene = new THREE.Scene();
  private camera = new THREE.Camera();
  private group = new THREE.Group();
  private mats: THREE.ShaderMaterial[] = [];
  private frame: TubeFrame | null = null;
  private opacity = 0;
  private target = 0;
  private fadeMs = 300;
  private last = 0;

  constructor() {
    this.scene.add(this.group);
  }

  get depthM(): number {
    return this.frame ? TUBE_DEPTH_PX * this.frame.mPerPx : 0;
  }
  get radiusM(): number {
    return this.frame ? (TUBE_DIAMETER_PX / 2) * this.frame.mPerPx : 0;
  }

  onAdd(map: MLMap, gl: WebGL2RenderingContext): void {
    this.map = map;
    this.renderer = new THREE.WebGLRenderer({ canvas: map.getCanvas(), context: gl, antialias: true });
    this.renderer.autoClear = false;
  }

  onRemove(): void {
    this.clear();
    this.renderer?.dispose();
  }

  /** Fade to visible (1) or hidden (0). */
  fade(to: number, ms: number): void {
    this.target = to;
    this.fadeMs = ms;
    if (ms <= 0) this.opacity = to;
    this.last = performance.now();
    this.map?.triggerRepaint();
  }

  private clear(): void {
    for (const o of [...this.group.children]) {
      this.group.remove(o);
      const m = o as THREE.Mesh;
      m.geometry?.dispose();
    }
    for (const m of this.mats) m.dispose();
    this.mats = [];
  }

  private mat(fs: string, vs: string, uniforms: Record<string, THREE.IUniform>, extra: Partial<THREE.ShaderMaterialParameters> = {}) {
    const m = new THREE.ShaderMaterial({
      vertexShader: vs,
      fragmentShader: fs,
      uniforms: { uOpacity: { value: this.opacity }, ...uniforms },
      transparent: true,
      ...premulBlend,
      ...extra,
    });
    this.mats.push(m);
    return m;
  }

  /** Build the scene for `tubes` (each with an optional [dx, dy] metre nudge). */
  setTubes(frame: TubeFrame, tubes: TubeSpec[], nudges: [number, number][] = []): void {
    this.clear();
    this.frame = frame;
    if (!tubes.length) { this.map?.triggerRepaint(); return; }
    const D = this.depthM, R = this.radiusM;
    let extent = 600;
    tubes.forEach((t, i) => {
      const [dx, dy] = nudges[i] ?? [0, 0];
      const pts = t.coords.map((p) => { const [x, y] = local(frame.center, p); return [x + dx, y + dy] as [number, number]; });
      for (const [x, y] of pts) extent = Math.max(extent, Math.hypot(x, y) + 500);
      const color = new THREE.Color(t.color);
      const path = tubePath(pts, D, R);
      const len = path.getLength();
      const segs = Math.min(900, Math.max(64, Math.round(len / (R * 0.8))));
      const tube = new THREE.Mesh(new THREE.TubeGeometry(path, segs, R, 18, false), this.mat(tubeFS, tubeVS, { uColor: { value: color } }, { depthWrite: true, depthTest: true }));
      tube.renderOrder = 5;
      const halo = new THREE.Mesh(
        new THREE.TubeGeometry(path, segs, R * 2.3, 14, false),
        this.mat(haloFS, tubeVS, { uColor: { value: color } }, { side: THREE.BackSide, depthWrite: false, depthTest: true }),
      );
      halo.renderOrder = 6;
      // the colour glow on the floor beneath the line
      const ribbon = this.ribbon(pts, -D * 1.75, R * 9, color, 0.5);
      const ribbonNear = this.ribbon(pts, -D - R * 1.4, R * 4, color, 0.35);
      this.group.add(ribbon, ribbonNear, tube, halo);
    });
    // grid floor
    const gz = -D * 1.75;
    const step = Math.max(60, Math.round((R * 14) / 10) * 10);
    const n = Math.ceil(extent / step);
    const verts: number[] = [];
    for (let k = -n; k <= n; k++) {
      verts.push(k * step, -n * step, gz, k * step, n * step, gz);
      verts.push(-n * step, k * step, gz, n * step, k * step, gz);
    }
    const gg = new THREE.BufferGeometry();
    gg.setAttribute('position', new THREE.Float32BufferAttribute(verts, 3));
    const grid = new THREE.LineSegments(gg, this.mat(gridFS, gridVS, { uColor: { value: new THREE.Color('#8C7AA6') }, uRadius: { value: extent } }, { depthWrite: false }));
    grid.renderOrder = 1;
    // dark veil halfway down
    const veil = new THREE.Mesh(new THREE.PlaneGeometry(extent * 2.4, extent * 2.4), this.mat(veilFS, ribbonVS, {}, { depthWrite: false, side: THREE.DoubleSide }));
    veil.position.z = -D * 0.5;
    veil.renderOrder = 8;
    this.group.add(grid, veil);
    for (const o of this.group.children) o.frustumCulled = false;
    this.map?.triggerRepaint();
  }

  private ribbon(pts: [number, number][], z: number, width: number, color: THREE.Color, strength: number): THREE.Mesh {
    const p = simplify(pts, 6);
    const pos: number[] = [], uv: number[] = [], idx: number[] = [];
    let acc = 0;
    for (let i = 0; i < p.length; i++) {
      const a = p[Math.max(0, i - 1)], b = p[Math.min(p.length - 1, i + 1)];
      let tx = b[0] - a[0], ty = b[1] - a[1];
      const L = Math.hypot(tx, ty) || 1;
      tx /= L; ty /= L;
      if (i > 0) acc += Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]);
      const nx = -ty * width / 2, ny = tx * width / 2;
      pos.push(p[i][0] + nx, p[i][1] + ny, z, p[i][0] - nx, p[i][1] - ny, z);
      uv.push(acc, 0, acc, 1);
      if (i > 0) { const k = i * 2; idx.push(k - 2, k - 1, k, k - 1, k + 1, k); }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    g.setIndex(idx);
    const m = new THREE.Mesh(g, this.mat(ribbonFS, ribbonVS, { uColor: { value: color }, uStrength: { value: strength } }, { depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending }));
    m.renderOrder = 2;
    return m;
  }

  render(gl: WebGL2RenderingContext, args: CustomRenderMethodInput): void {
    if (!this.renderer || !this.frame || !this.group.children.length) return;
    const now = performance.now();
    if (this.opacity !== this.target) {
      const k = this.fadeMs > 0 ? (now - this.last) / this.fadeMs : 1;
      this.opacity = this.target > this.opacity ? Math.min(this.target, this.opacity + k) : Math.max(this.target, this.opacity - k);
      this.map.triggerRepaint();
    }
    this.last = now;
    if (this.opacity <= 0.001) return;
    for (const m of this.mats) m.uniforms.uOpacity.value = this.opacity;
    const mc = MercatorCoordinate.fromLngLat({ lng: this.frame.center[0], lat: this.frame.center[1] });
    const s = mc.meterInMercatorCoordinateUnits();
    const model = new THREE.Matrix4().makeTranslation(mc.x, mc.y, 0).scale(new THREE.Vector3(s, -s, s));
    this.camera.projectionMatrix = new THREE.Matrix4().fromArray(args.defaultProjectionData.mainMatrix as unknown as number[]).multiply(model);
    this.camera.projectionMatrixInverse.copy(this.camera.projectionMatrix).invert();
    // Own depth for the tube scene only: cleared before (MapLibre's opaque pass wrote depth) and after (so the
    // street layers above are not tested against tube depths).
    gl.depthMask(true);
    gl.clear(gl.DEPTH_BUFFER_BIT);
    this.renderer.resetState();
    this.renderer.render(this.scene, this.camera);
    gl.depthMask(true);
    gl.clear(gl.DEPTH_BUFFER_BIT);
    this.renderer.resetState();
  }
}
