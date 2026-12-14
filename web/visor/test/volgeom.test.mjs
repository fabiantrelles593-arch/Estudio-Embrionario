// Pruebas de la geometría del visor volumétrico sobre el módulo compilado (dist/). Ejecutar: npm run build && npm test
import { test } from "node:test";
import assert from "node:assert/strict";
import {
  aplicar, cortarCaja, escala, leer, longitudRedonda, mitad, rayo, rotacion, traspuesta, VISTAS,
} from "../dist/volgeom.js";

const forma = [6, 8, 10];
const caja = { forma, voxel: [1, 1, 1] };
const N = forma[0] * forma[1] * forma[2];
const idx = (i0, i1, i2) => (i0 * forma[1] + i1) * forma[2] + i2;
const lleno = () => ({ caja, gris: new Uint8Array(N).fill(10), etiquetas: new Uint8Array(N).fill(1) });
const ajustes = (o = {}) => ({ modo: "superficie", ventana: [0, 1], densidad: 12, visibles: new Set([1]),
  recorteMin: [0, 0, 0], recorteMax: [1, 1, 1], ...o });
const cam = (v, zoom = 1) => ({ ...VISTAS[v], zoom });

/** Píxel (u, v) que apunta al centro del vóxel con coordenadas de mundo (x, y) en la vista inicial. */
function uv(c, x, y, aspecto = 1) {
  const [ex, ey] = escala(c, 1, aspecto);
  return [x / ex, y / ey];
}

test("la rotación es ortonormal y la traspuesta la deshace", () => {
  const R = rotacion({ giro: 0.7, inclinacion: -1.1, zoom: 1 });
  const v = [0.3, -2, 5];
  const w = aplicar(traspuesta(R), aplicar(R, v));
  v.forEach((x, i) => assert.ok(Math.abs(x - w[i]) < 1e-12));
});

test("la vista inicial mira a lo largo del eje 0 con la orientación del visor 2D", () => {
  const vol = lleno();
  const h = mitad(caja);                                         // (x, y, z) = (eje 2, eje 1, eje 0)
  // arriba a la izquierda de la caja: filas (eje 1) y columnas (eje 2) pequeñas
  const [u, v] = uv(caja, -h[0] + 0.5, h[1] - 0.5);
  const { o, d } = rayo(cam(0), caja, u, v, 1);
  assert.deepEqual(leer(vol, ajustes(), o, d).voxel, [0, 0, 0]);
  // abajo a la derecha: eje 1 y eje 2 al final; sigue siendo el primer corte del eje 0
  const [u2, v2] = uv(caja, h[0] - 0.5, -h[1] + 0.5);
  const r2 = rayo(cam(0), caja, u2, v2, 1);
  assert.deepEqual(leer(vol, ajustes(), r2.o, r2.d).voxel, [0, forma[1] - 1, forma[2] - 1]);
});

test("las vistas por eje entran por el índice 0 de su eje", () => {
  const vol = lleno();
  for (const a of [0, 1, 2]) {
    const { o, d } = rayo(cam(a), caja, 0, 0, 1);
    assert.equal(leer(vol, ajustes(), o, d).voxel[a], 0, `eje ${a}`);
  }
});

test("el recorte mueve la entrada del rayo", () => {
  const vol = lleno();
  const { o, d } = rayo(cam(0), caja, 0, 0, 1);
  assert.equal(leer(vol, ajustes({ recorteMin: [0.5, 0, 0] }), o, d).voxel[0], 3);
  assert.equal(cortarCaja(caja, o, d, [0.5, 0, 0], [0.5, 1, 1]), null);
});

test("las etiquetas ocultas no se dibujan ni se leen", () => {
  const vol = lleno();
  vol.etiquetas.fill(0);
  vol.etiquetas[idx(4, 3, 4)] = 2;
  const h = mitad(caja);
  const [u, v] = uv(caja, -h[0] + 4.5, h[1] - 3.5);
  const { o, d } = rayo(cam(0), caja, u, v, 1);
  assert.equal(leer(vol, ajustes(), o, d), null);                        // solo la 1 es visible
  assert.deepEqual(leer(vol, ajustes({ visibles: new Set([2]) }), o, d).voxel, [4, 3, 4]);
});

test("la máxima intensidad lee el vóxel más brillante del rayo", () => {
  const vol = lleno();
  vol.gris[idx(2, 3, 4)] = 200;
  vol.gris[idx(5, 3, 4)] = 120;
  const h = mitad(caja);
  const [u, v] = uv(caja, -h[0] + 4.5, h[1] - 3.5);
  const { o, d } = rayo(cam(0), caja, u, v, 1);
  const r = leer(vol, ajustes({ modo: "mip" }), o, d);
  assert.deepEqual(r.voxel, [2, 3, 4]);
  assert.equal(r.gris, 200);
});

test("la composición se detiene donde la opacidad pasa de 0,5", () => {
  const vol = lleno();
  vol.gris.fill(0);
  for (let i0 = 3; i0 < forma[0]; i0++) vol.gris[idx(i0, 0, 0)] = 255;
  const h = mitad(caja);
  const [u, v] = uv(caja, -h[0] + 0.5, h[1] - 0.5);
  const { o, d } = rayo(cam(0), caja, u, v, 1);
  // opacidad por muestra 0,6 (densidad 60): la primera muestra opaca ya pasa de 0,5
  assert.equal(leer(vol, ajustes({ modo: "composicion", densidad: 60 }), o, d).voxel[0], 3);
});

test("con zoom 1 la caja entera cabe en la vista con cualquier giro y aspecto", () => {
  const anis = { forma: [20, 50, 30], voxel: [0.2, 0.05, 0.1] };
  const h = mitad(anis);
  for (const [g, i] of [[0, 0], [0.4, 1.2], [2.5, -0.7], [-1.3, 3.1]]) {
    for (const asp of [0.5, 1, 2.3]) {
      const Rt = traspuesta(rotacion({ giro: g, inclinacion: i, zoom: 1 }));
      const [ex, ey] = escala(anis, 1, asp);
      for (const sx of [-1, 1]) for (const sy of [-1, 1]) for (const sz of [-1, 1]) {
        const p = aplicar(Rt, [sx * h[0], sy * h[1], sz * h[2]]);
        assert.ok(Math.abs(p[0]) <= ex && Math.abs(p[1]) <= ey);
      }
    }
  }
});

test("la barra de escala usa 1, 2 o 5 × 10ⁿ", () => {
  assert.equal(longitudRedonda(0.37), 0.2);
  assert.equal(longitudRedonda(1.9), 1);
  assert.equal(longitudRedonda(7), 5);
  assert.equal(longitudRedonda(23), 20);
});
