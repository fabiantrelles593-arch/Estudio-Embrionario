/**
 * Geometría del visor: funciones puras, sin DOM.
 *
 * Un corte del eje `a` es `np.take(vol, p, axis=a)` en el script que lo generó: sus filas recorren el primer eje
 * restante y sus columnas el segundo. Las coordenadas físicas se cuentan en mm desde el vóxel (0, 0, 0) del arreglo
 * original; no son coordenadas del escáner.
 */

export type Eje = 0 | 1 | 2;

/** Ejes del arreglo que recorren las filas y las columnas de un corte del eje `a`. */
export function ejesDelPlano(a: Eje): [Eje, Eje] {
  return a === 0 ? [1, 2] : a === 1 ? [0, 2] : [0, 1];
}

/** Índice (i, j, k) en vóxeles del original para el píxel (fila, col) del corte `p` (índice original) del eje `a`. */
export function voxelOriginal(a: Eje, p: number, fila: number, col: number, paso: number): [number, number, number] {
  const [ef, ec] = ejesDelPlano(a);
  const v: [number, number, number] = [0, 0, 0];
  v[a] = p;
  v[ef] = fila * paso;
  v[ec] = col * paso;
  return v;
}

/** Posición en mm de un vóxel del original. */
export function mm(voxel: [number, number, number], espaciado: number[]): [number, number, number] {
  return [voxel[0] * espaciado[0], voxel[1] * espaciado[1], voxel[2] * espaciado[2]];
}

/**
 * Distancia en mm entre dos puntos del mismo corte, dados en píxeles de la vista (fracciones admitidas).
 * Usa el espaciado de la vista en cada eje del plano, así que vale también con vóxeles anisótropos.
 */
export function distanciaMm(a: Eje, p0: [number, number], p1: [number, number], espaciadoVista: number[]): number {
  const [ef, ec] = ejesDelPlano(a);
  const df = (p1[0] - p0[0]) * espaciadoVista[ef];
  const dc = (p1[1] - p0[1]) * espaciadoVista[ec];
  return Math.hypot(df, dc);
}

/**
 * Landmarks que caen a ±`grosor` vóxeles de la vista del corte `pVista`, proyectados en (fila, col).
 * No inventa puntos: solo filtra y proyecta los que vienen en la ficha.
 */
export function landmarksEnCorte(
  puntos: [number, number, number][], a: Eje, pVista: number, grosor = 1,
): { fila: number; col: number; indice: number }[] {
  const [ef, ec] = ejesDelPlano(a);
  const out: { fila: number; col: number; indice: number }[] = [];
  puntos.forEach((q, indice) => {
    if (Math.abs(q[a] - pVista) <= grosor) out.push({ fila: q[ef], col: q[ec], indice });
  });
  return out;
}

/** Color categórico estable para una etiqueta (ángulo áureo en el tono). El color nunca es la única pista. */
export function colorEtiqueta(valor: number): [number, number, number] {
  if (valor === 1) return [70, 120, 220];
  if (valor === 2) return [20, 190, 160];
  const h = ((valor * 137.508) % 360) / 360;
  return hslARgb(h, 0.62, 0.55);
}

function hslARgb(h: number, s: number, l: number): [number, number, number] {
  const q = l < 0.5 ? l * (1 + s) : l + s - l * s;
  const p = 2 * l - q;
  const f = (t: number): number => {
    let u = t;
    if (u < 0) u += 1;
    if (u > 1) u -= 1;
    if (u < 1 / 6) return p + (q - p) * 6 * u;
    if (u < 1 / 2) return q;
    if (u < 2 / 3) return p + (q - p) * (2 / 3 - u) * 6;
    return p;
  };
  return [Math.round(f(h + 1 / 3) * 255), Math.round(f(h) * 255), Math.round(f(h - 1 / 3) * 255)];
}

/** Hexadecimal de un resumen SHA-256. */
export function hex(buf: ArrayBuffer): string {
  return Array.from(new Uint8Array(buf), (b) => b.toString(16).padStart(2, "0")).join("");
}
