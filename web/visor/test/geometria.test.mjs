// Pruebas de la geometría del visor sobre el módulo compilado (dist/). Ejecutar: npm run build && node --test test/
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  colorEtiqueta, distanciaMm, ejesDelPlano, hex, landmarksEnCorte, mm, voxelOriginal,
} from "../dist/geometria.js";

test("los ejes del plano coinciden con np.take(vol, p, axis=a)", () => {
  assert.deepEqual(ejesDelPlano(0), [1, 2]);
  assert.deepEqual(ejesDelPlano(1), [0, 2]);
  assert.deepEqual(ejesDelPlano(2), [0, 1]);
});

test("el vóxel del original multiplica por el paso solo los ejes del plano", () => {
  assert.deepEqual(voxelOriginal(0, 40, 3, 5, 2), [40, 6, 10]);
  assert.deepEqual(voxelOriginal(1, 40, 3, 5, 2), [6, 40, 10]);
  assert.deepEqual(voxelOriginal(2, 40, 3, 5, 1), [3, 5, 40]);
});

test("mm usa el espaciado de cada eje", () => {
  assert.deepEqual(mm([10, 20, 30], [0.5, 0.25, 1]), [5, 5, 30]);
});

test("la distancia respeta el espaciado anisótropo del plano", () => {
  // eje 0: filas = eje 1 (0,2 mm), columnas = eje 2 (0,1 mm)
  assert.ok(Math.abs(distanciaMm(0, [0, 0], [3, 4], [9, 0.2, 0.1]) - Math.hypot(0.6, 0.4)) < 1e-12);
  assert.equal(distanciaMm(2, [0, 0], [3, 4], [1, 1, 99]), 5);
  assert.equal(distanciaMm(1, [2, 2], [2, 2], [1, 1, 1]), 0);
});

test("los landmarks se filtran por cercanía al corte y no se inventan", () => {
  const pts = [[10, 1, 2], [11, 3, 4], [13, 5, 6], [9.5, 7, 8]];
  const r = landmarksEnCorte(pts, 0, 10, 1);
  assert.deepEqual(r.map((q) => q.indice), [0, 1, 3]);
  assert.deepEqual(r[0], { fila: 1, col: 2, indice: 0 });
  const r2 = landmarksEnCorte(pts, 2, 6, 0);
  assert.deepEqual(r2, [{ fila: 13, col: 5, indice: 2 }]);
  assert.deepEqual(landmarksEnCorte([], 1, 0), []);
});

test("los colores de etiqueta son estables y válidos", () => {
  for (let v = 1; v < 256; v++) {
    const c = colorEtiqueta(v);
    assert.equal(c.length, 3);
    for (const x of c) assert.ok(Number.isInteger(x) && x >= 0 && x <= 255);
    assert.deepEqual(colorEtiqueta(v), c);
  }
  assert.notDeepEqual(colorEtiqueta(1), colorEtiqueta(2));
});

test("hex da el resumen en hexadecimal", () => {
  assert.equal(hex(new Uint8Array([0, 15, 255]).buffer), "000fff");
});
