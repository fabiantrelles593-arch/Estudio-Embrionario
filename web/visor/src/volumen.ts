/**
 * Visor volumétrico 3D de GEOVIDA (GEOVIDA 2.0, criterio 4).
 *
 * Dibuja con WebGL2 el volumen entero de cada espécimen del visor: `assets/volumen3d/volumen3d.json`, que escribe
 * `scripts/build_volumen3d.py` submuestreando el original por un paso entero, sin interpolar, con la ventana de
 * intensidad y las etiquetas de las tiras del visor. Tres modos: proyección de máxima intensidad, composición por
 * opacidad y superficie de las etiquetas; recorte por caja en los tres ejes, giro, zoom, vistas por eje y lectura del
 * vóxel bajo el puntero (índice, índice del original, posición en mm, gris y etiqueta).
 *
 * No mide nada ni calcula nada biológico: es una forma de mirar el mismo derivado. Las medidas están en los
 * laboratorios. La textura se lee con filtro NEAREST: cada vóxel dibujado es un vóxel publicado.
 *
 * Se monta en `<div id="volumen3d" data-catalogo="…" data-volumenes="…" data-base="…" data-visor="…">`.
 */
import type { Catalogo, Especimen } from "./tipos.js";
import { el } from "./dom.js";
import { colorEtiqueta } from "./geometria.js";
import { bajar, ErrorVisor } from "./red.js";
import {
  aTextura, escala, longitudRedonda, leer, mitad, pasoRayo, rayo, rotacion, traspuesta, aplicar, VISTAS,
  type Ajustes, type Camara, type Caja, type Modo, type V3, type Volumen,
} from "./volgeom.js";

interface Archivo { archivo: string; bytes: number; sha256: string; mosaico: { columnas: number; filas: number } }
interface FichaVol {
  id: string; paso: number; forma: V3; espaciado_mm: V3 | null; valores: number[];
  imagen: Archivo | null; etiquetas: Archivo;
  comprobacion: { cortes_comparados: number; coinciden: boolean; regla: string };
}
interface Manifiesto {
  generado: string; generador: { script: string; blob: string }; regla_paso: string; aviso: string;
  especimenes: FichaVol[];
  construccion?: { incluidos: number; declarados: number };
}

const MODOS: [Modo, string][] = [["mip", "Máxima intensidad"], ["composicion", "Composición"], ["superficie", "Superficie de etiquetas"]];
const PASOS_MAX = 1600;

const VERT = `#version 300 es
in vec2 aPos;
out vec2 vUv;
void main() { vUv = aPos; gl_Position = vec4(aPos, 0.0, 1.0); }`;

// Recorrido del rayo en coordenadas de textura: las mismas cuentas que volgeom.ts (leer).
const FRAG = `#version 300 es
precision highp float;
precision highp int;
precision highp sampler3D;
precision highp usampler3D;
uniform sampler3D uGris;
uniform usampler3D uEtq;
uniform sampler2D uTabla;
uniform mat3 uRot;
uniform vec2 uEsc;
uniform float uLejos;
uniform vec3 uA;
uniform vec3 uMin;
uniform vec3 uMax;
uniform vec3 uDim;
uniform vec3 uVox;
uniform float uDt;
uniform int uModo;
uniform int uConGris;
uniform int uSuperponer;
uniform float uOpEtq;
uniform vec2 uVentana;
uniform float uDens;
in vec2 vUv;
out vec4 color;

bool visible(ivec3 v) {
  ivec3 d = ivec3(uDim);
  if (any(lessThan(v, ivec3(0))) || any(greaterThanEqual(v, d))) return false;
  uint e = texelFetch(uEtq, v, 0).r;
  return texelFetch(uTabla, ivec2(int(e), 0), 0).a > 0.5;
}

vec3 normal(ivec3 v, vec3 dir) {
  vec3 g = vec3(0.0);
  for (int x = -1; x <= 1; x++) for (int y = -1; y <= 1; y++) for (int z = -1; z <= 1; z++) {
    if (x == 0 && y == 0 && z == 0) continue;
    if (visible(v + ivec3(x, y, z))) g += vec3(float(x), float(y), float(z));
  }
  // de índices (x = i2, y = i1, z = i0) al mundo (x = i2, y = -i1, z = -i0): normal hacia fuera = -gradiente
  vec3 n = vec3(-g.x / uVox.x, g.y / uVox.y, g.z / uVox.z);
  float l = length(n);
  return l > 1e-6 ? n / l : -dir;
}

void main() {
  vec3 o = uRot * vec3(vUv.x * uEsc.x, vUv.y * uEsc.y, uLejos);
  vec3 d = uRot * vec3(0.0, 0.0, -1.0);
  vec3 ot = uA * o + 0.5;
  vec3 dtc = uA * d;
  // sin componentes nulas (vista exacta a lo largo de un eje): 1/0 no está definido en GLSL ES
  vec3 inv = 1.0 / (dtc + vec3(1e-7) * (1.0 - step(vec3(1e-7), abs(dtc))));
  vec3 a = (uMin - ot) * inv;
  vec3 b = (uMax - ot) * inv;
  vec3 lo = min(a, b);
  vec3 hi = max(a, b);
  float t0 = max(max(lo.x, lo.y), lo.z);
  float t1 = min(min(hi.x, hi.y), hi.z);
  color = vec4(0.0, 0.0, 0.0, 1.0);
  if (!(t1 > t0)) return;
  float mx = 0.0;
  vec4 acc = vec4(0.0);
  vec4 sup = vec4(0.0);
  bool buscarSup = uModo == 2 || uConGris == 0 || uSuperponer == 1;
  bool hecho = false;
  float t = t0 + uDt * 0.5;
  for (int i = 0; i < ${PASOS_MAX}; i++) {
    if (t > t1) break;
    vec3 tc = ot + dtc * t;
    ivec3 v = clamp(ivec3(floor(tc * uDim)), ivec3(0), ivec3(uDim) - 1);
    if (buscarSup && sup.a == 0.0) {
      uint e = texelFetch(uEtq, v, 0).r;
      vec4 c = texelFetch(uTabla, ivec2(int(e), 0), 0);
      if (c.a > 0.5) {
        float luz = 0.3 + 0.7 * max(dot(normal(v, d), -d), 0.0);
        sup = vec4(c.rgb * luz, 1.0);
        if (uModo == 2 || uConGris == 0) break;
      }
    }
    if (uConGris == 1 && uModo != 2 && !hecho) {
      float g = texelFetch(uGris, v, 0).r;
      if (uModo == 0) {
        mx = max(mx, g);
      } else {
        float w = clamp((g - uVentana.x) / max(1e-6, uVentana.y - uVentana.x), 0.0, 1.0);
        float al = min(1.0, w * uDens * 0.01);
        acc.rgb += (1.0 - acc.a) * al * vec3(w);
        acc.a += (1.0 - acc.a) * al;
        if (acc.a > 0.98) hecho = true;
      }
    }
    if (hecho && (!buscarSup || sup.a > 0.0)) break;
    t += uDt;
  }
  vec3 base = vec3(0.0);
  if (uConGris == 1 && uModo == 0) base = vec3(clamp((mx - uVentana.x) / max(1e-6, uVentana.y - uVentana.x), 0.0, 1.0));
  if (uConGris == 1 && uModo == 1) base = acc.rgb;
  if (uModo == 2 || uConGris == 0) { color = vec4(sup.a > 0.0 ? sup.rgb : vec3(0.0), 1.0); return; }
  float op = uSuperponer == 1 ? uOpEtq * sup.a : 0.0;
  color = vec4(mix(base, sup.rgb, op), 1.0);
}`;

/** Descodifica el mosaico PNG (cortes del eje 0 en cuadrícula) a un arreglo (i0, i1, i2) con i2 rápido. */
async function desmosaico(buf: ArrayBuffer, a: Archivo, forma: V3): Promise<Uint8Array> {
  const bmp = await createImageBitmap(new Blob([buf], { type: "image/png" }),
    { colorSpaceConversion: "none", premultiplyAlpha: "none" });
  const [n0, n1, n2] = forma;
  const { columnas, filas } = a.mosaico;
  if (bmp.width !== columnas * n2 || bmp.height !== filas * n1) {
    throw new ErrorVisor("mosaico", `${a.archivo}: ${bmp.width} × ${bmp.height} px, la ficha dice ${columnas * n2} × ${filas * n1}`);
  }
  const c = document.createElement("canvas");
  c.width = bmp.width;
  c.height = bmp.height;
  const cx = c.getContext("2d", { willReadFrequently: true });
  if (!cx) throw new ErrorVisor("lienzo", "El navegador no ofrece un lienzo 2D");
  cx.drawImage(bmp, 0, 0);
  const rgba = cx.getImageData(0, 0, c.width, c.height).data;
  const out = new Uint8Array(n0 * n1 * n2);
  for (let z = 0; z < n0; z++) {
    const fy = Math.floor(z / columnas) * n1, fx = (z % columnas) * n2;
    for (let y = 0; y < n1; y++) {
      const src = ((fy + y) * c.width + fx) * 4, dst = (z * n1 + y) * n2;
      for (let x = 0; x < n2; x++) out[dst + x] = rgba[src + x * 4];
    }
  }
  return out;
}

class Dibujo {
  private gl: WebGL2RenderingContext;
  private tex: { gris: WebGLTexture | null; etq: WebGLTexture | null; tabla: WebGLTexture | null } = { gris: null, etq: null, tabla: null };
  private u: Record<string, WebGLUniformLocation | null> = {};

  constructor(public lienzo: HTMLCanvasElement, gl: WebGL2RenderingContext) {
    this.gl = gl;
    const sh = (tipo: number, src: string): WebGLShader => {
      const s = gl.createShader(tipo);
      if (!s) throw new ErrorVisor("webgl", "No se pudo crear un sombreador");
      gl.shaderSource(s, src);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new ErrorVisor("webgl", `Sombreador: ${gl.getShaderInfoLog(s)}`);
      return s;
    };
    const p = gl.createProgram();
    if (!p) throw new ErrorVisor("webgl", "No se pudo crear el programa");
    gl.attachShader(p, sh(gl.VERTEX_SHADER, VERT));
    gl.attachShader(p, sh(gl.FRAGMENT_SHADER, FRAG));
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new ErrorVisor("webgl", `Programa: ${gl.getProgramInfoLog(p)}`);
    gl.useProgram(p);
    const b = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, b);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    const loc = gl.getAttribLocation(p, "aPos");
    gl.enableVertexAttribArray(loc);
    gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    for (const n of ["uGris", "uEtq", "uTabla", "uRot", "uEsc", "uLejos", "uA", "uMin", "uMax", "uDim", "uVox", "uDt", "uModo",
      "uConGris", "uSuperponer", "uOpEtq", "uVentana", "uDens"]) this.u[n] = gl.getUniformLocation(p, n);
    gl.uniform1i(this.u.uGris, 0);
    gl.uniform1i(this.u.uEtq, 1);
    gl.uniform1i(this.u.uTabla, 2);
  }

  static maxTextura3D(gl: WebGL2RenderingContext): number {
    return gl.getParameter(gl.MAX_3D_TEXTURE_SIZE) as number;
  }

  private textura3D(unidad: number, datos: Uint8Array, forma: V3, entero: boolean): WebGLTexture {
    const gl = this.gl;
    const t = gl.createTexture();
    if (!t) throw new ErrorVisor("webgl", "No se pudo crear la textura");
    gl.activeTexture(gl.TEXTURE0 + unidad);
    gl.bindTexture(gl.TEXTURE_3D, t);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
    gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    for (const w of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T, gl.TEXTURE_WRAP_R]) gl.texParameteri(gl.TEXTURE_3D, w, gl.CLAMP_TO_EDGE);
    gl.texImage3D(gl.TEXTURE_3D, 0, entero ? gl.R8UI : gl.R8, forma[2], forma[1], forma[0], 0,
      entero ? gl.RED_INTEGER : gl.RED, gl.UNSIGNED_BYTE, datos);
    return t;
  }

  cargar(vol: Volumen): void {
    const gl = this.gl;
    for (const t of Object.values(this.tex)) if (t) gl.deleteTexture(t);
    const f = vol.caja.forma;
    // Sin imagen se sube una textura de 1 vóxel: el sombreador no la lee (uConGris = 0).
    this.tex.gris = this.textura3D(0, vol.gris ?? new Uint8Array(1), vol.gris ? f : [1, 1, 1], false);
    this.tex.etq = this.textura3D(1, vol.etiquetas, f, true);
    const t = gl.createTexture();
    gl.activeTexture(gl.TEXTURE2);
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA8, 256, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array(256 * 4));
    this.tex.tabla = t;
  }

  tabla(visibles: Set<number>): void {
    const gl = this.gl;
    const d = new Uint8Array(256 * 4);
    for (const v of visibles) {
      if (v <= 0 || v > 255) continue;
      d.set([...colorEtiqueta(v), 255], v * 4);
    }
    gl.activeTexture(gl.TEXTURE2);
    gl.bindTexture(gl.TEXTURE_2D, this.tex.tabla);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, 256, 1, gl.RGBA, gl.UNSIGNED_BYTE, d);
  }

  pintar(vol: Volumen, cam: Camara, aj: Ajustes, superponer: boolean, opEtq: number, factor: number): void {
    const gl = this.gl, u = this.u, c = vol.caja;
    const dpr = Math.min(devicePixelRatio || 1, 1.5) * factor;
    const W = Math.max(1, Math.round(this.lienzo.clientWidth * dpr));
    const H = Math.max(1, Math.round(this.lienzo.clientHeight * dpr));
    if (this.lienzo.width !== W || this.lienzo.height !== H) { this.lienzo.width = W; this.lienzo.height = H; }
    gl.viewport(0, 0, W, H);
    const asp = W / H;
    const [ex, ey] = escala(c, cam.zoom, asp);
    gl.uniformMatrix3fv(u.uRot, false, rotacion(cam));
    gl.uniform2f(u.uEsc, ex, ey);
    gl.uniform1f(u.uLejos, Math.hypot(...mitad(c)) * 2 + 1);
    gl.uniform3fv(u.uA, aTextura(c).A);
    gl.uniform3f(u.uMin, aj.recorteMin[2], aj.recorteMin[1], aj.recorteMin[0]);
    gl.uniform3f(u.uMax, aj.recorteMax[2], aj.recorteMax[1], aj.recorteMax[0]);
    gl.uniform3f(u.uDim, c.forma[2], c.forma[1], c.forma[0]);
    gl.uniform3f(u.uVox, c.voxel[2], c.voxel[1], c.voxel[0]);
    gl.uniform1f(u.uDt, pasoRayo(c));
    gl.uniform1i(u.uModo, aj.modo === "mip" ? 0 : aj.modo === "composicion" ? 1 : 2);
    gl.uniform1i(u.uConGris, vol.gris ? 1 : 0);
    gl.uniform1i(u.uSuperponer, superponer ? 1 : 0);
    gl.uniform1f(u.uOpEtq, opEtq);
    gl.uniform2f(u.uVentana, aj.ventana[0], aj.ventana[1]);
    gl.uniform1f(u.uDens, aj.densidad);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
}

export function montar(raiz: HTMLElement): void {
  const urlCat = raiz.dataset.catalogo ?? "";
  const urlVol = raiz.dataset.volumenes ?? "";
  const base = raiz.dataset.base ?? "";
  const visor = raiz.dataset.visor ?? "../visor/";
  const fallo = (msg: string) => raiz.replaceChildren(el("p", { class: "bv-estado bv-error", role: "alert" }, msg));
  Promise.all([urlCat, urlVol].map((u) => fetch(u).then((r) => {
    if (!r.ok) throw new Error(`${u} respondió HTTP ${r.status}`);
    return r.json();
  }))).then(([cat, man]) => construir(raiz, cat as Catalogo, man as Manifiesto, base, visor))
    .catch((e: Error) => fallo(`No se pudo cargar la ficha de los volúmenes: ${e.message}. Los cortes siguen en el visor 2D.`));
}

function construir(raiz: HTMLElement, cat: Catalogo, man: Manifiesto, base: string, visor: string): void {
  const porId = new Map(cat.especimenes.map((e) => [e.id, e]));
  const fichas = man.especimenes.filter((f) => porId.has(f.id));
  const estado = el("p", { class: "bv-estado", role: "status" });
  const lectura = el("p", { class: "bv-lectura", "aria-live": "polite" });
  const lienzo = el("canvas", { class: "bv-lienzo vo-lienzo", tabindex: "0", role: "img", "aria-label": "Volumen" });
  const capa = el("canvas", { class: "vo-capa", "aria-hidden": "true" });
  const escena = el("div", { class: "bv-escena vo-escena" }, lienzo, capa);
  const ficha = el("dl", { class: "bv-ficha" });
  const selEsp = el("select", { id: "vo-esp" });
  const grupos = new Map<string, HTMLOptGroupElement>();
  for (const f of fichas) {
    const e = porId.get(f.id) as Especimen;
    let g = grupos.get(e.conjunto);
    if (!g) {
      g = el("optgroup", { label: cat.conjuntos.find((c) => c.id === e.conjunto)?.nombre ?? e.conjunto });
      grupos.set(e.conjunto, g);
      selEsp.append(g);
    }
    g.append(el("option", { value: f.id }, `${e.estadio} · ${f.id}`));
  }
  const bModos = MODOS.map(([m, t]) => el("button", { type: "button", "data-modo": m, "aria-pressed": "false" }, t));
  const rango = (min: number, max: number, paso: number, v: number, nombre: string) =>
    el("input", { type: "range", min: String(min), max: String(max), step: String(paso), value: String(v), "aria-label": nombre });
  const rLo = rango(0, 255, 1, 20, "Ventana del dibujo: inicio");
  const rHi = rango(0, 255, 1, 255, "Ventana del dibujo: final");
  const rDens = rango(1, 60, 1, 12, "Densidad de la composición");
  const oVent = el("output", {}), oDens = el("output", {});
  const cSup = el("input", { type: "checkbox", id: "vo-sup" });
  const rOp = rango(0, 1, 0.05, 0.6, "Opacidad de las etiquetas");
  const recortes = [0, 1, 2].map((a) => [rango(0, 1, 0.01, 0, `Recorte del eje ${a}: desde`), rango(0, 1, 0.01, 1, `Recorte del eje ${a}: hasta`)]);
  const oRec = recortes.map(() => el("output", {}));
  const bVistas = ([0, 1, 2] as const).map((a) => el("button", { type: "button", "data-eje": String(a) }, `Eje ${a}`));
  const bReset = el("button", { type: "button", class: "vo-b" }, "Restablecer");
  const listaEtq = el("div", { class: "vo-etq" });
  const enlace2D = el("a", { href: visor }, "Ver los cortes en el visor 2D");

  raiz.replaceChildren(el("div", { class: "vo" },
    el("div", { class: "bv-barra" }, el("label", { for: "vo-esp" }, "Espécimen ", selEsp), enlace2D),
    el("div", { class: "bv-barra" }, el("span", {}, "Modo"), el("span", { class: "bv-seg" }, ...bModos)),
    el("div", { class: "bv-barra vo-gris" },
      el("label", {}, "Ventana", rLo, rHi, oVent), el("label", {}, "Densidad", rDens, oDens)),
    el("div", { class: "bv-barra" },
      el("label", { for: "vo-sup" }, cSup, "Superponer las etiquetas"), el("label", {}, "Opacidad", rOp)),
    el("details", { class: "bv-det" }, el("summary", {}, "Recorte por ejes y etiquetas visibles"),
      el("div", { class: "vo-recorte" }, ...recortes.map(([a, b], i) =>
        el("div", { class: "bv-barra" }, el("span", {}, `Eje ${i}`), a, b, oRec[i]))),
      listaEtq),
    el("div", { class: "bv-barra" }, el("span", {}, "Mirar a lo largo del"), el("span", { class: "bv-seg" }, ...bVistas), bReset,
      el("span", { class: "bv-nota" }, "Arrastre para girar · rueda o +/− para acercar · flechas para girar con el teclado")),
    escena, lectura, estado, ficha));

  let gl: WebGL2RenderingContext | null = null;
  try {
    gl = lienzo.getContext("webgl2", { preserveDrawingBuffer: true, antialias: false });
  } catch {
    gl = null;
  }
  let dib: Dibujo | null = null;
  let errorGl = "";
  if (!gl) errorGl = "Este navegador no ofrece WebGL2: el volumen no se puede dibujar aquí.";
  else {
    try { dib = new Dibujo(lienzo, gl); } catch (e) { errorGl = `No se pudo preparar WebGL2 (${(e as ErrorVisor).codigo ?? "error"}): ${(e as Error).message}.`; }
  }

  const cam: Camara = { giro: 0, inclinacion: 0, zoom: 1 };
  const aj: Ajustes = { modo: "mip", ventana: [20 / 255, 1], densidad: 12, visibles: new Set(), recorteMin: [0, 0, 0], recorteMax: [1, 1, 1] };
  let vol: Volumen | null = null;
  let fic: FichaVol | null = null;
  let esp: Especimen | null = null;
  let factor = 1;
  let pendiente = false;
  const cache = new Map<string, Promise<Volumen>>();

  function pedir(): void {
    if (pendiente) return;
    pendiente = true;
    requestAnimationFrame(() => { pendiente = false; pintar(); });
  }

  function pintar(): void {
    if (!vol || !dib || !fic || !esp) return;
    dib.pintar(vol, cam, aj, cSup.checked && !!vol.gris && aj.modo !== "superficie", Number(rOp.value), factor);
    guias();
    const modo = MODOS.find(([m]) => m === aj.modo)?.[1] ?? aj.modo;
    lienzo.setAttribute("aria-label", `Volumen de ${esp.id}, ${modo.toLowerCase()}, ${fic.forma.join(" × ")} vóxeles ` +
      `(paso ${fic.paso}); giro ${Math.round(cam.giro * 180 / Math.PI)}°, inclinación ${Math.round(cam.inclinacion * 180 / Math.PI)}°`);
  }

  /** Ejes del arreglo proyectados y barra de escala (proyección ortográfica: vale en el plano de la pantalla). */
  function guias(): void {
    if (!vol || !fic) return;
    const dpr = devicePixelRatio || 1;
    const W = Math.round(capa.clientWidth * dpr), H = Math.round(capa.clientHeight * dpr);
    if (capa.width !== W || capa.height !== H) { capa.width = W; capa.height = H; }
    const g = capa.getContext("2d");
    if (!g) return;
    g.clearRect(0, 0, W, H);
    const Rt = traspuesta(rotacion(cam));
    const ox = 64 * dpr, oy = H - 52 * dpr, L = 30 * dpr;
    g.font = `${11 * dpr}px ui-monospace, monospace`;
    g.lineWidth = 2 * dpr;
    const dirs: V3[] = [[0, 0, -1], [0, -1, 0], [1, 0, 0]];   // sentido creciente de i0, i1, i2 en el mundo
    dirs.forEach((w, a) => {
      const s = aplicar(Rt, w);
      const x = ox + s[0] * L, y = oy - s[1] * L;
      g.strokeStyle = "rgba(255,255,255,.85)";
      g.setLineDash(a === 0 ? [] : a === 1 ? [4 * dpr, 3 * dpr] : [1.5 * dpr, 2.5 * dpr]);
      g.beginPath(); g.moveTo(ox, oy); g.lineTo(x, y); g.stroke();
      g.fillStyle = "#fff";
      // un eje casi paralelo a la vista se marca ⊗ (entra en la pantalla) o ⊙ (sale), y su rótulo no tapa a los otros
      const corto = Math.hypot(s[0], s[1]) < 0.25;
      const texto = corto ? `eje ${a} ${s[2] < 0 ? "⊗" : "⊙"}` : `eje ${a}`;
      const n = Math.hypot(s[0], s[1]) || 1;
      const tx = corto ? ox + 8 * dpr : x + (s[0] / n) * 8 * dpr - (s[0] < 0 ? g.measureText(texto).width : 0);
      const ty = corto ? oy + 20 * dpr : y - (s[1] / n) * 8 * dpr + 4 * dpr;
      g.fillText(texto, tx, ty);
    });
    g.setLineDash([]);
    if (fic.espaciado_mm) {
      const [, ey] = escala(vol.caja, cam.zoom, W / H);
      const mmPorPx = (2 * ey) / H;
      const lmm = longitudRedonda(110 * dpr * mmPorPx);
      const px = lmm / mmPorPx;
      const x0 = W - 16 * dpr - px, y0 = H - 18 * dpr;
      g.fillStyle = "#ffd24a";
      g.fillRect(x0, y0, px, 3 * dpr);
      g.fillText(`${lmm.toLocaleString("es")} mm`, x0, y0 - 5 * dpr);
    }
  }

  function cargarVolumen(f: FichaVol): Promise<Volumen> {
    if (man.construccion && man.construccion.incluidos === 0) {
      return Promise.reject(new ErrorVisor("derivado_no_generado", "Esta construcción del sitio no incluye los volúmenes " +
        "(se generan en local con scripts/build_volumen3d.py a partir de los originales, que no se versionan)"));
    }
    const bajarUno = (a: Archivo) => bajar(base + a.archivo, a.sha256).then((b) => desmosaico(b, a, f.forma));
    return Promise.all([f.imagen ? bajarUno(f.imagen) : Promise.resolve(null), bajarUno(f.etiquetas)]).then(([gris, etiquetas]) => ({
      caja: { forma: f.forma, voxel: f.espaciado_mm ?? [1, 1, 1] } as Caja, gris, etiquetas }));
  }

  function rellenarEtiquetas(e: Especimen, f: FichaVol): void {
    const nombre = (v: number) => e.etiquetas.find((x) => x.valor === v)?.nombre ?? `Etiqueta ${v}`;
    aj.visibles = new Set(f.valores);
    const cajas = f.valores.map((v) => {
      const c = el("input", { type: "checkbox", value: String(v) });
      c.checked = true;
      c.addEventListener("change", () => {
        if (c.checked) aj.visibles.add(v); else aj.visibles.delete(v);
        dib?.tabla(aj.visibles);
        pedir();
      });
      const [r, g, b] = colorEtiqueta(v);
      return el("label", {}, c, el("span", { class: "vo-sw", style: `background: rgb(${r},${g},${b})` }), `${v} · ${nombre(v)}`);
    });
    const todas = el("button", { type: "button", class: "vo-b" }, "Todas");
    const ninguna = el("button", { type: "button", class: "vo-b" }, "Ninguna");
    const marcar = (on: boolean) => {
      cajas.forEach((l) => { const c = l.querySelector("input") as HTMLInputElement; c.checked = on; });
      aj.visibles = on ? new Set(f.valores) : new Set();
      dib?.tabla(aj.visibles);
      pedir();
    };
    todas.addEventListener("click", () => marcar(true));
    ninguna.addEventListener("click", () => marcar(false));
    listaEtq.replaceChildren(el("p", { class: "bv-nota" }, `Etiquetas visibles (${f.valores.length})`),
      el("div", { class: "bv-barra" }, todas, ninguna), el("div", { class: "vo-etq-l" }, ...cajas));
  }

  function rellenarFicha(e: Especimen, f: FichaVol): void {
    const malas = e.etiquetas.filter((x) => x.cabecera?.coincide === false);
    const archivos = [f.imagen, f.etiquetas].filter((a): a is Archivo => !!a);
    const filas: [string, Node | string][] = [
      ["Espécimen", `${e.especie} · ${e.estadio} · ${e.modalidad}`],
      ...(e.muestra === "atlas_poblacion" ? [["Tipo", "Atlas promedio de población: no es un espécimen ni un embrión concreto"] as [string, string]] : []),
      ["Volumen", `${f.forma.join(" × ")} vóxeles; paso ${f.paso} sobre el original (${e.forma.join(" × ")}), sin interpolar. ${man.regla_paso}.`],
      ["Vóxel dibujado", f.espaciado_mm ? `${f.espaciado_mm.map((x) => x.toFixed(3)).join(" × ")} mm` : "Sin escala física declarada: el volumen se dibuja con vóxeles cúbicos, sin mm ni barra de escala"],
      ["Imagen", f.imagen ? `Gris de las tiras del visor (ventana de percentiles ${e.ventana?.percentiles.join("–") ?? "—"} de la ficha)` :
        "No descargada: solo etiquetas. No se dibuja ninguna imagen en su lugar"],
      ["Etiquetas", `${f.valores.length} valores. ${e.etiquetas[0]?.nota ?? ""}`],
      ...(malas.length ? [["Aviso", `${malas.map((x) => `«${x.nombre}»`).join(" y ")} no coincide con la cabecera de la imagen ` +
        `(${malas[0].cabecera?.motivo ?? ""}). Se dibuja tal como se publicó, sin corregir, y no se mide.`] as [string, string]] : []),
      ["Comprobación", `${f.comprobacion.cortes_comparados} cortes de las tiras del visor coinciden vóxel a vóxel con el volumen (${f.comprobacion.regla}).`],
      ["Archivos", el("ul", { class: "bv-hash" }, ...archivos.map((a) => el("li", {}, el("code", {}, a.archivo.split("/").pop() ?? a.archivo),
        ` · ${(a.bytes / 1e6).toFixed(2)} MB · SHA-256 `, el("code", { title: a.sha256 }, a.sha256.slice(0, 16) + "…"))))],
      ["Licencia", el("span", {}, `${e.licencia} · ${e.atribucion} · `, el("a", { href: `https://doi.org/${e.doi}`, rel: "noopener", target: "_blank" }, e.doi))],
      ["Generado", `${man.generado} con ${man.generador.script} (blob ${man.generador.blob.slice(0, 10)}…)`],
    ];
    ficha.replaceChildren(...filas.flatMap(([k, v]) => [el("dt", {}, k), el("dd", {}, v)]));
  }

  function controles(): void {
    bModos.forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.modo === aj.modo)));
    const conGris = !!vol?.gris || (!!fic && !!fic.imagen);
    bModos.forEach((b) => { b.disabled = !conGris && b.dataset.modo !== "superficie"; });
    for (const x of [rLo, rHi, rDens, cSup, rOp]) x.disabled = !conGris || aj.modo === "superficie";
    if (!cSup.checked) rOp.disabled = true;
    oVent.textContent = `${rLo.value}–${rHi.value}`;
    oDens.textContent = rDens.value;
    recortes.forEach(([a, b], i) => { oRec[i].textContent = `${Math.round(Number(a.value) * 100)}–${Math.round(Number(b.value) * 100)} %`; });
  }

  function elegir(id: string): void {
    const f = fichas.find((x) => x.id === id);
    const e = porId.get(id);
    if (!f || !e) return;
    fic = f; esp = e; vol = null;
    selEsp.value = id;
    enlace2D.setAttribute("href", `${visor}#${encodeURIComponent(id)}`);
    if (location.hash.slice(1) !== id) history.replaceState(null, "", "#" + encodeURIComponent(id));
    if (!f.imagen) aj.modo = "superficie";
    rellenarFicha(e, f);
    rellenarEtiquetas(e, f);
    controles();
    lectura.textContent = "";
    if (errorGl) {
      estado.className = "bv-estado bv-error";
      estado.setAttribute("role", "alert");
      estado.textContent = `${errorGl} La ficha y los cortes del visor 2D siguen disponibles.`;
      return;
    }
    if (dib && Math.max(...f.forma) > Dibujo.maxTextura3D(gl as WebGL2RenderingContext)) {
      estado.className = "bv-estado bv-error";
      estado.textContent = `El volumen (${f.forma.join(" × ")}) supera la textura 3D máxima de este navegador. Los cortes siguen en el visor 2D.`;
      return;
    }
    estado.className = "bv-estado";
    estado.setAttribute("role", "status");
    estado.textContent = "Cargando el volumen y comprobando sus huellas SHA-256…";
    let p = cache.get(id);
    if (!p) { p = cargarVolumen(f); cache.set(id, p); }
    p.then((v) => {
      if (fic !== f) return;
      vol = v;
      dib?.cargar(v);
      dib?.tabla(aj.visibles);
      controles();
      estado.textContent = `Volumen dibujado: ${f.forma.join(" × ")} vóxeles, huellas SHA-256 comprobadas.` +
        (e.muestra === "atlas_poblacion" ? " Atlas promedio de población: no es un embrión concreto." : "");
      pedir();
    }).catch((err: ErrorVisor) => {
      cache.delete(id);
      if (fic !== f) return;
      estado.className = "bv-estado bv-error";
      estado.textContent = `Volumen no disponible (${err.codigo ?? "error"}): ${err.message}. La ficha sigue visible.`;
    });
  }

  // ── interacción ──
  selEsp.addEventListener("change", () => elegir(selEsp.value));
  bModos.forEach((b) => b.addEventListener("click", () => { aj.modo = b.dataset.modo as Modo; controles(); pedir(); }));
  const ventana = () => {
    let lo = Number(rLo.value), hi = Number(rHi.value);
    if (hi <= lo) { hi = Math.min(255, lo + 1); rHi.value = String(hi); lo = Math.min(lo, hi - 1); }
    aj.ventana = [lo / 255, hi / 255];
    controles(); pedir();
  };
  rLo.addEventListener("input", ventana);
  rHi.addEventListener("input", ventana);
  rDens.addEventListener("input", () => { aj.densidad = Number(rDens.value); controles(); pedir(); });
  cSup.addEventListener("change", () => { controles(); pedir(); });
  rOp.addEventListener("input", pedir);
  recortes.forEach(([a, b], i) => {
    const f = () => {
      if (Number(b.value) - Number(a.value) < 0.02) {
        if (document.activeElement === a) a.value = String(Number(b.value) - 0.02); else b.value = String(Number(a.value) + 0.02);
      }
      aj.recorteMin[i] = Number(a.value);
      aj.recorteMax[i] = Number(b.value);
      controles(); pedir();
    };
    a.addEventListener("input", f);
    b.addEventListener("input", f);
  });
  bVistas.forEach((b) => b.addEventListener("click", () => {
    const v = VISTAS[Number(b.dataset.eje) as 0 | 1 | 2];
    cam.giro = v.giro; cam.inclinacion = v.inclinacion;
    pedir();
  }));
  bReset.addEventListener("click", () => {
    Object.assign(cam, { giro: 0, inclinacion: 0, zoom: 1 });
    recortes.forEach(([a, b], i) => { a.value = "0"; b.value = "1"; aj.recorteMin[i] = 0; aj.recorteMax[i] = 1; });
    controles(); pedir();
  });

  let arrastre: { x: number; y: number; movido: boolean } | null = null;
  lienzo.addEventListener("pointerdown", (ev) => {
    arrastre = { x: ev.clientX, y: ev.clientY, movido: false };
    lienzo.setPointerCapture(ev.pointerId);
  });
  lienzo.addEventListener("pointermove", (ev) => {
    if (!arrastre) return;
    const dx = ev.clientX - arrastre.x, dy = ev.clientY - arrastre.y;
    if (!arrastre.movido && Math.hypot(dx, dy) < 3) return;
    arrastre.movido = true;
    cam.giro -= dx * 0.01;
    cam.inclinacion -= dy * 0.01;
    arrastre.x = ev.clientX; arrastre.y = ev.clientY;
    factor = 0.5;   // durante el giro se dibuja a media resolución
    pedir();
  });
  const soltar = (ev: PointerEvent) => {
    if (!arrastre) return;
    const movido = arrastre.movido;
    arrastre = null;
    if (factor !== 1) { factor = 1; pedir(); }
    if (!movido) leerEn(ev);
  };
  lienzo.addEventListener("pointerup", soltar);
  lienzo.addEventListener("pointercancel", () => { arrastre = null; factor = 1; pedir(); });
  lienzo.addEventListener("wheel", (ev) => {
    ev.preventDefault();
    cam.zoom = Math.min(12, Math.max(0.5, cam.zoom * Math.exp(-ev.deltaY * 0.0015)));
    pedir();
  }, { passive: false });
  lienzo.addEventListener("keydown", (ev) => {
    const k = ev.key;
    const giro = Math.PI / 36;
    if (k === "ArrowLeft") cam.giro += giro;
    else if (k === "ArrowRight") cam.giro -= giro;
    else if (k === "ArrowUp") cam.inclinacion += giro;
    else if (k === "ArrowDown") cam.inclinacion -= giro;
    else if (k === "+" || k === "=") cam.zoom = Math.min(12, cam.zoom * 1.15);
    else if (k === "-") cam.zoom = Math.max(0.5, cam.zoom / 1.15);
    else if (k === "0") Object.assign(cam, { giro: 0, inclinacion: 0, zoom: 1 });
    else return;
    ev.preventDefault();
    pedir();
  });
  new ResizeObserver(pedir).observe(escena);
  lienzo.addEventListener("webglcontextlost", (ev) => {
    ev.preventDefault();
    estado.className = "bv-estado bv-error";
    estado.textContent = "El navegador retiró el contexto WebGL2 (memoria de vídeo): recargue la página. La ficha sigue visible.";
  });

  /** El vóxel que decide el color del píxel pulsado, con las reglas del sombreador (volgeom.leer). */
  function leerEn(ev: PointerEvent): void {
    if (!vol || !fic) return;
    const r = lienzo.getBoundingClientRect();
    const u = ((ev.clientX - r.left) / r.width) * 2 - 1;
    const v = 1 - ((ev.clientY - r.top) / r.height) * 2;
    const { o, d } = rayo(cam, vol.caja, u, v, r.width / r.height);
    const sup = aj.modo === "superficie" || !vol.gris;
    const res = leer(vol, aj, o, d);
    if (!res) { lectura.textContent = "Fuera del volumen visible."; return; }
    const orig = res.voxel.map((x) => x * fic!.paso);
    const pos = fic.espaciado_mm ? res.voxel.map((x, i) => (x * (fic!.espaciado_mm as V3)[i]).toFixed(3)).join(", ") + " mm" : "sin escala física";
    const et = res.etiqueta ? (esp?.etiquetas.find((x) => x.valor === res.etiqueta)?.nombre ?? `etiqueta ${res.etiqueta}`) : "sin etiqueta";
    lectura.textContent = `${sup ? "Primer vóxel con etiqueta visible" : aj.modo === "mip" ? "Vóxel de máxima intensidad" : "Vóxel donde la opacidad pasa de 0,5"}: ` +
      `(${res.voxel.join(", ")}) del volumen = (${orig.join(", ")}) del original · ${pos} desde el vóxel (0, 0, 0)` +
      (res.gris === null ? "" : ` · gris ${res.gris} de 255 (ventana de visualización, no una unidad física)`) + ` · ${et}`;
  }

  if (!fichas.length) {
    estado.className = "bv-estado bv-error";
    estado.textContent = "La ficha de volúmenes no tiene ningún espécimen del catálogo del visor.";
    return;
  }
  const inicial = decodeURIComponent(location.hash.slice(1));
  elegir(fichas.some((f) => f.id === inicial) ? inicial : fichas[0].id);
  window.addEventListener("hashchange", () => {
    const id = decodeURIComponent(location.hash.slice(1));
    if (id !== fic?.id && fichas.some((f) => f.id === id)) elegir(id);
  });
}

const raiz = document.getElementById("volumen3d");
if (raiz) montar(raiz);
