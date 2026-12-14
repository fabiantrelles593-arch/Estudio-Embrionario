/**
 * Geometría del visor volumétrico: cámara ortográfica, recorte por caja y recorrido de un rayo. Funciones puras, sin
 * DOM ni WebGL, para que el sombreador y la lectura del vóxel bajo el puntero usen las mismas cuentas y se puedan
 * probar en Node (test/volgeom.test.mjs).
 *
 * Convenio de ejes. El volumen es el arreglo (i0, i1, i2) tal como está guardado. En el mundo (mm, o vóxeles si no hay
 * escala), x = i2, y = −i1 y z = −i0, con el centro de la caja en el origen. La cámara inicial mira a lo largo del
 * eje 0 desde el corte 0: la pantalla muestra entonces los cortes del eje 0 con la orientación del visor 2D (filas =
 * eje 1 hacia abajo, columnas = eje 2 hacia la derecha). No se nombran planos anatómicos.
 *
 * Nada de esto mide: el resultado es qué vóxel dibuja un píxel, no una medida del espécimen.
 */

export type V3 = [number, number, number];
/** Matriz 3 × 3 por columnas (como la espera `uniformMatrix3fv`). */
export type M3 = [number, number, number, number, number, number, number, number, number];

export interface Camara {
  giro: number;     // radianes alrededor del eje y del mundo
  inclinacion: number; // radianes alrededor del eje x de la cámara
  zoom: number;
}

export interface Caja {
  /** Vóxeles por eje del volumen, en orden (n0, n1, n2). */
  forma: V3;
  /** Tamaño del vóxel por eje (mm), o [1, 1, 1] si no hay escala física. */
  voxel: V3;
}

/** Medio lado de la caja en el mundo, en orden (x, y, z) = (eje 2, eje 1, eje 0). */
export function mitad(c: Caja): V3 {
  return [c.forma[2] * c.voxel[2] / 2, c.forma[1] * c.voxel[1] / 2, c.forma[0] * c.voxel[0] / 2];
}

/** Rotación cámara → mundo: R = Ry(giro) · Rx(inclinación), por columnas. */
export function rotacion(cam: Camara): M3 {
  const cy = Math.cos(cam.giro), sy = Math.sin(cam.giro);
  const cx = Math.cos(cam.inclinacion), sx = Math.sin(cam.inclinacion);
  // Ry = [[cy,0,sy],[0,1,0],[-sy,0,cy]], Rx = [[1,0,0],[0,cx,-sx],[0,sx,cx]]
  // columnas de Ry·Rx: Ry·ex, Ry·(Rx ey), Ry·(Rx ez)
  return [cy, 0, -sy, sy * sx, cx, cy * sx, sy * cx, -sx, cy * cx];
}

export function aplicar(m: M3, v: V3): V3 {
  return [m[0] * v[0] + m[3] * v[1] + m[6] * v[2], m[1] * v[0] + m[4] * v[1] + m[7] * v[2],
    m[2] * v[0] + m[5] * v[1] + m[8] * v[2]];
}

/** Transpuesta (inversa de una rotación): mundo → cámara. */
export function traspuesta(m: M3): M3 {
  return [m[0], m[3], m[6], m[1], m[4], m[7], m[2], m[5], m[8]];
}

/** Vistas que miran a lo largo de cada eje del arreglo, en sentido creciente del índice. */
export const VISTAS: Record<0 | 1 | 2, Pick<Camara, "giro" | "inclinacion">> = {
  0: { giro: 0, inclinacion: 0 },
  1: { giro: 0, inclinacion: -Math.PI / 2 },
  2: { giro: -Math.PI / 2, inclinacion: 0 },
};

/** Semiancho y semialto de la vista en el mundo: con zoom 1 cabe la caja entera sea cual sea el giro. */
export function escala(c: Caja, zoom: number, aspecto: number): [number, number] {
  const h = mitad(c);
  const r = Math.hypot(h[0], h[1], h[2]) * 1.04 / zoom;
  return aspecto >= 1 ? [r * aspecto, r] : [r, r / aspecto];
}

/** Rayo del píxel en coordenadas normalizadas (u, v ∈ [−1, 1], v hacia arriba), en el mundo. */
export function rayo(cam: Camara, c: Caja, u: number, v: number, aspecto: number): { o: V3; d: V3 } {
  const R = rotacion(cam);
  const [ex, ey] = escala(c, cam.zoom, aspecto);
  const lejos = Math.hypot(...mitad(c)) * 2 + 1;
  return { o: aplicar(R, [u * ex, v * ey, lejos]), d: aplicar(R, [0, 0, -1]) };
}

/** Del mundo a coordenadas de textura (0–1 en x = i2, y = i1, z = i0): tc = A·p + 0,5. */
export function aTextura(c: Caja): { A: V3 } {
  const h = mitad(c);
  return { A: [1 / (2 * h[0]), -1 / (2 * h[1]), -1 / (2 * h[2])] };
}

/**
 * Intersección del rayo con la caja de recorte, en coordenadas de textura. `min` y `max` son fracciones por eje del
 * arreglo, en orden (eje 0, eje 1, eje 2). Devuelve [t0, t1] en unidades del mundo, o null si no la corta.
 */
export function cortarCaja(c: Caja, o: V3, d: V3, min: V3, max: V3): [number, number] | null {
  const { A } = aTextura(c);
  const lo: V3 = [min[2], min[1], min[0]];
  const hi: V3 = [max[2], max[1], max[0]];
  let t0 = -Infinity, t1 = Infinity;
  for (let k = 0; k < 3; k++) {
    const ok = A[k] * o[k] + 0.5, dk = A[k] * d[k];
    if (Math.abs(dk) < 1e-12) {
      if (ok < lo[k] || ok > hi[k]) return null;
      continue;
    }
    let a = (lo[k] - ok) / dk, b = (hi[k] - ok) / dk;
    if (a > b) [a, b] = [b, a];
    t0 = Math.max(t0, a);
    t1 = Math.min(t1, b);
  }
  return t1 > t0 ? [t0, t1] : null;
}

/** Paso del recorrido: medio vóxel del eje más fino, en el mundo. */
export function pasoRayo(c: Caja): number {
  return 0.5 * Math.min(c.voxel[0], c.voxel[1], c.voxel[2]);
}

export type Modo = "mip" | "composicion" | "superficie";

export interface Volumen {
  caja: Caja;
  /** Gris 0–255 con la ventana de la ficha, o null si el conjunto solo tiene etiquetas. Orden (i0, i1, i2), i2 rápido. */
  gris: Uint8Array | null;
  etiquetas: Uint8Array;
}

export interface Ajustes {
  modo: Modo;
  /** Ventana del dibujo, en 0–1 del gris publicado. */
  ventana: [number, number];
  densidad: number;
  visibles: Set<number>;
  recorteMin: V3;
  recorteMax: V3;
}

/** Índice del vóxel (i0, i1, i2) de unas coordenadas de textura, como `texture()` con filtro NEAREST. */
export function voxelDe(c: Caja, tc: V3): V3 {
  const f = (x: number, n: number) => Math.min(n - 1, Math.max(0, Math.floor(x * n)));
  return [f(tc[2], c.forma[0]), f(tc[1], c.forma[1]), f(tc[0], c.forma[2])];
}

export interface Lectura {
  voxel: V3;
  gris: number | null;
  etiqueta: number;
}

/**
 * El vóxel que decide el color del píxel, con las mismas reglas que el sombreador:
 * superficie → el primer vóxel con una etiqueta visible; máxima intensidad → el de mayor gris (el primero, si hay
 * empate); composición → donde la opacidad acumulada pasa de 0,5. Null si el rayo no encuentra nada.
 */
export function leer(vol: Volumen, aj: Ajustes, o: V3, d: V3): Lectura | null {
  const c = vol.caja;
  const t = cortarCaja(c, o, d, aj.recorteMin, aj.recorteMax);
  if (!t) return null;
  const { A } = aTextura(c);
  const dt = pasoRayo(c);
  const [, n1, n2] = c.forma;
  const idx = (v: V3) => (v[0] * n1 + v[1]) * n2 + v[2];
  const [lo, hi] = aj.ventana;
  const usarSuperficie = aj.modo === "superficie" || !vol.gris;
  let mejor: V3 | null = null, maxGris = -1, acum = 0;
  for (let s = t[0] + dt * 0.5; s <= t[1]; s += dt) {
    const tc: V3 = [A[0] * (o[0] + d[0] * s) + 0.5, A[1] * (o[1] + d[1] * s) + 0.5, A[2] * (o[2] + d[2] * s) + 0.5];
    const v = voxelDe(c, tc);
    const i = idx(v);
    if (usarSuperficie) {
      if (aj.visibles.has(vol.etiquetas[i])) return { voxel: v, gris: vol.gris ? vol.gris[i] : null, etiqueta: vol.etiquetas[i] };
      continue;
    }
    const g = (vol.gris as Uint8Array)[i] / 255;
    if (aj.modo === "mip") {
      if (g > maxGris) { maxGris = g; mejor = v; }
    } else {
      const w = Math.min(1, Math.max(0, (g - lo) / Math.max(1e-6, hi - lo)));
      const a = Math.min(1, w * aj.densidad * 0.01);   // la misma opacidad por muestra que el sombreador
      acum += (1 - acum) * a;
      if (acum >= 0.5) return { voxel: v, gris: (vol.gris as Uint8Array)[i], etiqueta: vol.etiquetas[i] };
    }
  }
  if (!mejor) return null;
  const i = idx(mejor);
  return { voxel: mejor, gris: (vol.gris as Uint8Array)[i], etiqueta: vol.etiquetas[i] };
}

/** Longitud «redonda» (1, 2 o 5 × 10ⁿ) para una barra de escala de unos `objetivo` de largo. */
export function longitudRedonda(objetivo: number): number {
  const e = 10 ** Math.floor(Math.log10(objetivo));
  const m = objetivo / e;
  return (m >= 5 ? 5 : m >= 2 ? 2 : 1) * e;
}
