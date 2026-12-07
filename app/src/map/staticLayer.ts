/**
 * The Dusk "static": fine, soft, mostly see-through plum-grey TV snow over the whole map, generated in a fragment
 * shader (no texture upload). It clears along the walking routes and stubs and thins around the origin, using a
 * small screen-space mask canvas the engine redraws each frame (routes projected to the screen, stroked in a few
 * widening, fading passes, then bilinearly upscaled and blurred with a few taps here — soft edges, no hard buffers).
 */
import type { CustomLayerInterface, CustomRenderMethodInput, Map as MLMap } from 'maplibre-gl';

/** Mask canvas downscale (CSS px per mask px). */
export const MASK_SCALE = 3;

export type MaskPainter = (ctx: CanvasRenderingContext2D, w: number, h: number) => void;

const VS = `#version 300 es
in vec2 a_pos;
void main() { gl_Position = vec4(a_pos, 0.0, 1.0); }`;

const FS = `#version 300 es
precision highp float;
uniform vec2 u_res;      // drawing buffer size (device px)
uniform float u_grain;   // grain cell size (device px)
uniform float u_alpha;   // overall static strength
uniform vec3 u_color;
uniform sampler2D u_mask;
uniform vec2 u_texel;    // 1 / mask size
out vec4 outColor;

float hash(vec2 p) {
  p = fract(p * vec2(443.897, 441.423));
  p += dot(p, p.yx + 19.19);
  return fract((p.x + p.y) * p.x);
}
float vnoise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = hash(i), b = hash(i + vec2(1, 0)), c = hash(i + vec2(0, 1)), d = hash(i + vec2(1, 1));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}
void main() {
  vec2 fc = gl_FragCoord.xy;
  // soft grain: value noise at the grain size, with a second finer octave so it reads as snow, not blobs
  float g = vnoise(fc / u_grain) * 0.7 + vnoise(fc / (u_grain * 0.55) + 31.7) * 0.3;
  g = smoothstep(0.32, 0.95, g);
  // gentle large-scale breathing so the field isn't uniform
  float big = 0.75 + 0.25 * vnoise(fc / (u_grain * 70.0) + 7.3);
  vec2 uv = vec2(fc.x / u_res.x, 1.0 - fc.y / u_res.y);
  vec2 t = u_texel * 1.6;
  vec4 m = texture(u_mask, uv) * 0.36
    + (texture(u_mask, uv + vec2(t.x, 0.0)) + texture(u_mask, uv - vec2(t.x, 0.0))
     + texture(u_mask, uv + vec2(0.0, t.y)) + texture(u_mask, uv - vec2(0.0, t.y))) * 0.12
    + (texture(u_mask, uv + t) + texture(u_mask, uv - t)
     + texture(u_mask, uv + vec2(t.x, -t.y)) + texture(u_mask, uv + vec2(-t.x, t.y))) * 0.04;
  float clear = clamp(max(m.r, m.g), 0.0, 1.0);
  float a = u_alpha * g * big * (1.0 - clear);
  outColor = vec4(u_color * a, a);
}`;

function compile(gl: WebGL2RenderingContext, type: number, src: string): WebGLShader {
  const s = gl.createShader(type)!;
  gl.shaderSource(s, src);
  gl.compileShader(s);
  if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s) ?? 'shader');
  return s;
}

export class StaticLayer implements CustomLayerInterface {
  readonly id = 'static';
  readonly type = 'custom' as const;
  readonly renderingMode = '2d' as const;
  private map!: MLMap;
  private prog: WebGLProgram | null = null;
  private buf: WebGLBuffer | null = null;
  private tex: WebGLTexture | null = null;
  private vao: WebGLVertexArrayObject | null = null;
  private canvas = document.createElement('canvas');
  private ctx = this.canvas.getContext('2d', { willReadFrequently: false })!;
  private u: Record<string, WebGLUniformLocation | null> = {};
  /** The last frame's mercator → clip matrix (used to project points below the street). */
  matrix: ArrayLike<number> | null = null;
  /** Overall strength (0..1 of the design value), e.g. for an intro fade. */
  strength = 1;

  constructor(private paint: MaskPainter) {}

  onAdd(map: MLMap, gl: WebGL2RenderingContext): void {
    this.map = map;
    const p = gl.createProgram()!;
    gl.attachShader(p, compile(gl, gl.VERTEX_SHADER, VS));
    gl.attachShader(p, compile(gl, gl.FRAGMENT_SHADER, FS));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p) ?? 'link');
    this.prog = p;
    for (const k of ['u_res', 'u_grain', 'u_alpha', 'u_color', 'u_mask', 'u_texel']) this.u[k] = gl.getUniformLocation(p, k);
    this.vao = gl.createVertexArray();
    gl.bindVertexArray(this.vao);
    this.buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, this.buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(p, 'a_pos');
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    gl.bindVertexArray(null);
    this.tex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, this.tex);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  }

  prerender(gl: WebGL2RenderingContext): void {
    const c = this.map.getContainer();
    const w = Math.max(2, Math.ceil(c.clientWidth / MASK_SCALE));
    const h = Math.max(2, Math.ceil(c.clientHeight / MASK_SCALE));
    if (this.canvas.width !== w || this.canvas.height !== h) {
      this.canvas.width = w;
      this.canvas.height = h;
    }
    const ctx = this.ctx;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.globalCompositeOperation = 'source-over';
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, w, h);
    ctx.setTransform(1 / MASK_SCALE, 0, 0, 1 / MASK_SCALE, 0, 0);
    this.paint(ctx, w * MASK_SCALE, h * MASK_SCALE);
    gl.bindTexture(gl.TEXTURE_2D, this.tex);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, this.canvas);
  }

  render(gl: WebGL2RenderingContext, args: CustomRenderMethodInput): void {
    this.matrix = Array.from(args.defaultProjectionData.mainMatrix as ArrayLike<number>);
    if (!this.prog) return;
    const dpr = gl.drawingBufferWidth / Math.max(1, this.map.getContainer().clientWidth);
    gl.useProgram(this.prog);
    gl.bindVertexArray(this.vao);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, this.tex);
    gl.uniform1i(this.u.u_mask, 0);
    gl.uniform2f(this.u.u_res, gl.drawingBufferWidth, gl.drawingBufferHeight);
    gl.uniform2f(this.u.u_texel, 1 / this.canvas.width, 1 / this.canvas.height);
    gl.uniform1f(this.u.u_grain, 1.15 * dpr);
    gl.uniform1f(this.u.u_alpha, 0.42 * this.strength);
    gl.uniform3f(this.u.u_color, 0.62, 0.57, 0.66);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.disable(gl.DEPTH_TEST);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    gl.bindVertexArray(null);
  }

  onRemove(_map: MLMap, gl: WebGL2RenderingContext): void {
    if (this.prog) gl.deleteProgram(this.prog);
    if (this.buf) gl.deleteBuffer(this.buf);
    if (this.tex) gl.deleteTexture(this.tex);
    if (this.vao) gl.deleteVertexArray(this.vao);
  }
}
