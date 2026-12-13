/**
 * Comparación entre estadios (fase 6): siete máscaras manuales de Matula et al. 2021, medidas por el motor.
 *
 * Esta página no calcula ninguna medida: descarga cada máscara engrosada, comprueba su SHA-256 frente al catálogo y
 * pide a `geovida.weblab` (Pyodide, en un worker) la operación `3d.mascara`, que llama a `measure.measure_mask`. Luego
 * compara cada número con el registro que el mismo código produjo en CPython al construir el catálogo.
 */
import { el } from "./dom.js";
import { hex } from "./geometria.js";
import { Motor, type Registro } from "./motor.js";

interface Estadio {
  id: string;
  estadio: string;
  tejido: string;
  voxel_nativo_mm: number;
  factor_engrosado: number;
  voxel_mm: number;
  forma: number[];
  n_voxeles_nativos: number;
  volumen_nativo_mm3: number;
  derivado: { archivo: string; sha256: string; bytes: number };
  referencia_cpython: { id: string; resultado: Resultado; entorno: Record<string, string> };
}

interface Resultado {
  n_voxeles: number;
  medidas: Record<string, number>;
}

interface CatalogoEstadios {
  fuente: { conjunto: string; doi: string; licencia: string; atribucion: string; segmentacion: string; modalidad: string };
  avisos: string[];
  estadios: Estadio[];
  generador: { voxel_objetivo_mm: number; engrosado: string; operacion_navegador: string };
  construccion?: { derivados_incluidos: number; derivados_declarados: number };
}

/** Medidas que se muestran, en el orden de la tabla. β se da con las dos conectividades del motor (26 · 6): a esta
 * escala cambian mucho entre una y otra, y mostrar solo una ocultaría que el número depende de la convención. */
const COLUMNAS: [string[], string, (m: Record<string, number>) => string][] = [
  [["volume"], "Volumen engrosado (mm³)", (m) => m.volume.toFixed(4)],
  [["area_mc"], "Superficie (mm², area_mc del motor)", (m) => m.area_mc.toFixed(3)],
  [["b0_26", "b0_6"], "β₀ (26 · 6)", (m) => `${m.b0_26} · ${m.b0_6}`],
  [["b1_26", "b1_6"], "β₁ (26 · 6)", (m) => `${m.b1_26} · ${m.b1_6}`],
  [["b2_26", "b2_6"], "β₂ (26 · 6)", (m) => `${m.b2_26} · ${m.b2_6}`],
];
const TOLERANCIA = 1e-6;

/** Diferencia relativa de dos números del registro (la misma tolerancia que la prueba de paridad del laboratorio). */
function iguales(a: number, b: number): boolean {
  return a === b || Math.abs(a - b) <= TOLERANCIA * Math.max(Math.abs(a), Math.abs(b));
}

async function montar(raiz: HTMLElement): Promise<void> {
  const estado = el("p", { class: "bv-estado", role: "status" }, "Cargando el catálogo…");
  raiz.replaceChildren(estado);
  let cat: CatalogoEstadios;
  try {
    const r = await fetch(raiz.dataset.catalogo ?? "", { cache: "no-cache" });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    cat = (await r.json()) as CatalogoEstadios;
  } catch (e) {
    estado.className = "bv-estado bv-error";
    estado.textContent = `No se pudo leer el catálogo de estadios (catalogo_no_disponible): ${(e as Error).message}`;
    return;
  }
  const base = raiz.dataset.base ?? "";
  const incluidos = cat.construccion?.derivados_incluidos ?? null;
  const f = cat.fuente;

  const avisos = el("ul", { class: "es-avisos" }, ...cat.avisos.map((a) => el("li", {}, a)));
  const fuente = el("p", { class: "bv-nota" },
    `${f.conjunto}. ${f.atribucion} DOI `, el("a", { href: `https://doi.org/${f.doi}`, rel: "noopener" }, f.doi),
    `. Licencia ${f.licencia}. Segmentación ${f.segmentacion}. ${f.modalidad}.`);

  const cabecera = el("tr", {},
    el("th", { scope: "col" }, "Estadio"), el("th", { scope: "col" }, "Tejido anotado"),
    el("th", { scope: "col" }, "Vóxel (µm)"), el("th", { scope: "col" }, "Volumen nativo (mm³)"),
    ...COLUMNAS.map(([, t]) => el("th", { scope: "col" }, t)),
    el("th", { scope: "col" }, "Frente a CPython"));
  const celdas = new Map<string, HTMLTableCellElement[]>();
  const filas = cat.estadios.map((s) => {
    const motor = COLUMNAS.map(() => el("td", { class: "es-num" }, "—"));
    const par = el("td", {}, "sin medir");
    celdas.set(s.id, [...motor, par]);
    return el("tr", { "data-id": s.id },
      el("th", { scope: "row" }, s.estadio), el("td", { class: "es-tejido" }, s.tejido),
      el("td", { class: "es-num" }, `${(s.voxel_mm * 1000).toFixed(1)} (×${s.factor_engrosado} de ${(s.voxel_nativo_mm * 1000).toFixed(1)})`),
      el("td", { class: "es-num" }, s.volumen_nativo_mm3.toFixed(4)), ...motor, par);
  });
  const explicacion = el("p", { class: "bv-nota" }, "Cada fila es un embrión distinto. «Volumen nativo»: vóxeles de la " +
    "máscara a resolución completa por el vóxel³ del conjunto. Las demás columnas las calcula el motor en este navegador " +
    "sobre la máscara engrosada; β se da con conectividad 26 y 6, que a esta escala difieren mucho: esa diferencia es " +
    "parte del resultado.");
  const tabla = el("table", { class: "bv-tabla es-tabla" },
    el("caption", {}, "Medidas del motor por estadio, frente a la referencia de CPython"),
    el("thead", {}, cabecera), el("tbody", {}, ...filas));

  const boton = el("button", { type: "button", class: "bv-medir-b" }, "Medir los siete estadios con el motor");
  const estMotor = el("p", { class: "bv-estado", role: "status", id: "es-motor-estado" });
  const registros = el("div", { class: "es-registros" });
  raiz.replaceChildren(
    el("div", { class: "es" },
      el("h2", {}, "Antes de comparar"), avisos, fuente,
      el("div", { class: "bv-barra" }, boton), estMotor, explicacion,
      el("div", { class: "es-scroll" }, tabla), registros));

  if (incluidos === 0) {
    boton.disabled = true;
    estMotor.className = "bv-estado bv-error";
    estMotor.textContent = "Esta construcción del sitio no incluye las máscaras engrosadas (derivado_no_generado): " +
      "se generan con scripts/build_estadios.py a partir de los archivos de Matula et al. 2021. El catálogo y sus avisos sí están.";
    return;
  }

  const motor = new Motor(new URL("./motor.worker.js", import.meta.url).href, new URL("/engine/", location.href).href,
    (msg) => { estMotor.className = "bv-estado"; estMotor.textContent = msg; });

  boton.addEventListener("click", async () => {
    boton.disabled = true;
    registros.replaceChildren();
    let ok = 0;
    for (const s of cat.estadios) {
      const cel = celdas.get(s.id) ?? [];
      const par = cel[cel.length - 1];
      try {
        estMotor.className = "bv-estado";
        estMotor.textContent = `${s.estadio}: descargando y comprobando la máscara…`;
        const r = await fetch(base + s.derivado.archivo);
        if (!r.ok) throw new Error(`derivado_no_disponible (HTTP ${r.status})`);
        const buf = await r.arrayBuffer();
        if (hex(await crypto.subtle.digest("SHA-256", buf)) !== s.derivado.sha256) throw new Error("huella_no_coincide");
        estMotor.textContent = `${s.estadio}: midiendo con el motor…`;
        const rec: Registro & { ms: number } = await motor.ejecutar("3d.mascara", {}, buf,
          s.derivado.archivo.split("/").pop());
        const rr = rec.record;
        if (rr.status !== "ok") throw new Error(`${rr.status}: ${(rr.errors ?? []).join("; ")}`);
        const res = rr.result as unknown as Resultado;
        const ref = s.referencia_cpython.resultado;
        const distintos: string[] = [];
        for (const [k, v] of Object.entries(ref.medidas)) {
          if (!iguales(res.medidas[k], v)) distintos.push(k);
        }
        if (res.n_voxeles !== ref.n_voxeles) distintos.push("n_voxeles");
        COLUMNAS.forEach(([, , fmt], i) => { cel[i].textContent = fmt(res.medidas); });
        par.textContent = distintos.length ? `distinto en ${distintos.join(", ")}` : "igual";
        par.className = distintos.length ? "es-mal" : "es-bien";
        if (!distintos.length) ok++;
        registros.append(el("details", { class: "bv-det" },
          el("summary", {}, `${s.estadio}: registro ${rr.id ?? ""} (${Math.round(rec.ms)} ms; CPython: ${s.referencia_cpython.id})`),
          el("pre", { class: "bv-json" }, JSON.stringify({ ...rr, view: undefined }, null, 1))));
      } catch (e) {
        par.textContent = `error: ${(e as Error).message}`;
        par.className = "es-mal";
      }
    }
    estMotor.textContent = `${ok} de ${cat.estadios.length} estadios con los mismos números que CPython ` +
      `(tolerancia relativa ${TOLERANCIA}). ${cat.fuente.licencia}; investigación y educación, no es una medida clínica.`;
    boton.disabled = false;
  });
}

const raiz = document.getElementById("estadios-lab");
if (raiz) void montar(raiz);
