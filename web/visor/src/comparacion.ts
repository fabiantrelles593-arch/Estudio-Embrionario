/**
 * Laboratorio 4 de GEOVIDA 2.0: comparación morfológica entre estadios, con el embrión como unidad.
 *
 * Dibuja `assets/comparacion/comparacion.json`, que genera `scripts/build_comparacion.py` con `geovida.stagecomp` a
 * partir de los 231 perfiles de Qiu 2021. Esta página no calcula ninguna cifra: medianas, cuartiles, intervalos y
 * exclusiones vienen del archivo. Solo elige qué medida se muestra y la dibuja.
 */
import { el } from "./dom.js";

type IC = [number, number] | null;

interface FilaEstadio {
  estadio: string;
  n_embriones: number;
  n_embriones_sin_medida_fiable: number;
  n_fechas: number;
  valores: { v: number; fecha: string }[];
  mediana?: number;
  q1?: number;
  q3?: number;
  ic95_embrion?: IC;
  ic95_fecha?: IC;
}

interface Medida { etiqueta: string; unidad: string; estadios: FilaEstadio[] }

interface Cociente {
  de: string; a: string; cociente_medianas: number; n: [number, number]; fechas: [number, number];
  ic95_embrion: IC; ic95_fecha: IC;
}

interface Topo { etiqueta: string; estadios: { estadio: string; medidos: number; fiables: number; fraccion_fiable: number | null; topologias_fiables: Record<string, number> }[] }

interface Comparacion {
  fuente: Record<string, string>;
  reglas: Record<string, string>;
  perfiles_leidos: number;
  embriones: number;
  por_estadio: Record<string, { embriones: number; fechas: number }>;
  exclusiones: Record<string, number>;
  medidas: Record<string, Medida>;
  cocientes_consecutivos: Record<string, Cociente[]>;
  topologia: Record<string, Topo>;
  avisos: string[];
}

const color = (v: string) => getComputedStyle(document.documentElement).getPropertyValue(v).trim() || "#888";

/** Cifras con 3 significativas; los cocientes pequeños con más decimales. */
function num(x: number | undefined | null): string {
  if (x === undefined || x === null || !Number.isFinite(x)) return "—";
  if (Math.abs(x) >= 100) return x.toFixed(0);
  return x.toPrecision(3);
}
/** Las tablas anchas se desplazan dentro de su caja, nunca la página entera. */
const desliza = (t: HTMLElement) => el("div", { class: "es-scroll" }, t);
const ic = (c: IC | undefined) => (c ? `${num(c[0])} – ${num(c[1])}` : "no calculado");

/** Gráfico de puntos por estadio: cada embrión un punto, la mediana una raya, el IC por embrión una línea continua y
 *  el IC por fecha (posible camada) una discontinua al lado. Sin hover: la tabla de debajo tiene todas las cifras. */
function grafico(m: Medida): HTMLElement {
  const filas = m.estadios.filter((f) => f.n_embriones > 0);
  const W = 640, H = 300, mg = { l: 64, r: 16, t: 14, b: 40 };
  const titulo = `${m.etiqueta}${m.unidad ? ` (${m.unidad})` : ""} por estadio; cada punto es un embrión`;
  const c = el("canvas", { width: String(W), height: String(H), class: "mg-grafica", role: "img",
    "aria-label": `${titulo}. Las cifras están en la tabla siguiente.` });
  const g = c.getContext("2d");
  const todos = filas.flatMap((f) => [...f.valores.map((v) => v.v), ...(f.ic95_embrion ?? []), ...(f.ic95_fecha ?? [])]);
  if (g && todos.length) {
    // marcas redondas: paso de 1, 2 o 5 × 10^k, unas 4 divisiones
    const bruto = Math.max(...todos) / 4, e = 10 ** Math.floor(Math.log10(bruto));
    const paso_y = ([1, 2, 5, 10].find((k) => k * e >= bruto) ?? 10) * e;
    const y0 = 0, y1 = Math.ceil(Math.max(...todos) / paso_y) * paso_y;
    const paso = (W - mg.l - mg.r) / filas.length;
    const X = (i: number) => mg.l + paso * (i + 0.5);
    const Y = (y: number) => H - mg.b - ((y - y0) / (y1 - y0)) * (H - mg.t - mg.b);
    g.font = "11px sans-serif";
    g.lineWidth = 1;
    for (let y = y0; y <= y1 + paso_y / 2; y += paso_y) {
      g.strokeStyle = color("--line");
      g.beginPath(); g.moveTo(mg.l, Y(y)); g.lineTo(W - mg.r, Y(y)); g.stroke();
      g.fillStyle = color("--mineral");
      g.fillText(Number(y.toPrecision(6)).toString(), 8, Y(y) + 4);
    }
    filas.forEach((f, i) => {
      const x = X(i);
      g.fillStyle = color("--mineral");
      g.fillText(f.estadio, x - 12, H - mg.b + 16);
      g.fillText(`n=${f.n_embriones}`, x - 14, H - mg.b + 30);
      // puntos con un desplazamiento horizontal fijo (no aleatorio) para que no se tapen
      const pts = f.valores.map((v) => v.v).sort((a, b) => a - b);
      g.fillStyle = color("--signal");
      g.globalAlpha = 0.55;
      pts.forEach((v, k) => {
        const dx = ((k % 7) - 3) * 4 - 10;
        g.beginPath(); g.arc(x + dx, Y(v), 3, 0, 2 * Math.PI); g.fill();
      });
      g.globalAlpha = 1;
      g.strokeStyle = color("--paper");
      g.lineWidth = 2;
      if (f.ic95_embrion) { g.beginPath(); g.moveTo(x + 18, Y(f.ic95_embrion[0])); g.lineTo(x + 18, Y(f.ic95_embrion[1])); g.stroke(); }
      if (f.ic95_fecha) {
        g.setLineDash([4, 3]);
        g.beginPath(); g.moveTo(x + 26, Y(f.ic95_fecha[0])); g.lineTo(x + 26, Y(f.ic95_fecha[1])); g.stroke();
        g.setLineDash([]);
      }
      if (f.mediana !== undefined) { g.beginPath(); g.moveTo(x - 32, Y(f.mediana)); g.lineTo(x + 30, Y(f.mediana)); g.stroke(); }
      g.lineWidth = 1;
    });
  }
  const sw = (cls: string) => el("span", { class: `mg-sw ${cls}` });
  const leyenda = el("ul", { class: "mg-leyenda" },
    el("li", {}, sw("cm-sw-punto"), "un embrión (medida fiable)"),
    el("li", {}, sw("cm-sw-mediana"), "mediana"),
    el("li", {}, sw("cm-sw-ic"), "IC 95 % por embrión"),
    el("li", {}, sw("cm-sw-icf"), "IC 95 % por fecha (posible camada)"));
  return el("figure", { class: "mg-fig" }, el("figcaption", {}, titulo), c, leyenda);
}

function tablaMedida(m: Medida): HTMLTableElement {
  const u = m.unidad ? ` (${m.unidad})` : "";
  return el("table", { class: "bv-tabla" },
    el("caption", {}, `${m.etiqueta}: cifras por estadio`),
    el("thead", {}, el("tr", {}, ...["Estadio", "Embriones", "Fechas", `Mediana${u}`, "Cuartiles", "IC 95 % por embrión", "IC 95 % por fecha", "Sin medida fiable"]
      .map((t) => el("th", { scope: "col" }, t)))),
    el("tbody", {}, ...m.estadios.map((f) => el("tr", {},
      el("th", { scope: "row" }, f.estadio),
      el("td", { class: "es-num" }, String(f.n_embriones)),
      el("td", { class: "es-num" }, String(f.n_fechas)),
      el("td", { class: "es-num" }, num(f.mediana)),
      el("td", { class: "es-num" }, f.q1 === undefined ? "—" : `${num(f.q1)} – ${num(f.q3)}`),
      el("td", { class: "es-num" }, f.n_embriones ? ic(f.ic95_embrion) : "—"),
      el("td", { class: "es-num" }, f.n_embriones ? ic(f.ic95_fecha) : "—"),
      el("td", { class: "es-num" }, String(f.n_embriones_sin_medida_fiable))))));
}

function tablaCocientes(cs: Cociente[], titulo: string): HTMLTableElement {
  return el("table", { class: "bv-tabla" }, el("caption", {}, titulo),
    el("thead", {}, el("tr", {}, ...["De → a", "Cociente de medianas", "IC 95 % por embrión", "IC 95 % por fecha", "Embriones", "Fechas"]
      .map((t) => el("th", { scope: "col" }, t)))),
    el("tbody", {}, ...cs.map((c) => el("tr", {},
      el("th", { scope: "row" }, `${c.de} → ${c.a}`),
      el("td", { class: "es-num" }, num(c.cociente_medianas)),
      el("td", { class: "es-num" }, ic(c.ic95_embrion)),
      el("td", { class: "es-num" }, ic(c.ic95_fecha)),
      el("td", { class: "es-num" }, c.n.join(" / ")),
      el("td", { class: "es-num" }, c.fechas.join(" / "))))));
}

function tablaTopologia(t: Topo): HTMLTableElement {
  return el("table", { class: "bv-tabla" }, el("caption", {}, `${t.etiqueta}: topología (β0, β1, β2) fiable por estadio`),
    el("thead", {}, el("tr", {}, ...["Estadio", "Medidos", "Fiables", "Valores fiables (embriones)"].map((x) => el("th", { scope: "col" }, x)))),
    el("tbody", {}, ...t.estadios.filter((f) => f.medidos > 0).map((f) => el("tr", {},
      el("th", { scope: "row" }, f.estadio),
      el("td", { class: "es-num" }, String(f.medidos)),
      el("td", { class: "es-num" }, String(f.fiables)),
      el("td", {}, Object.entries(f.topologias_fiables).map(([k, n]) => `${k} × ${n}`).join("; ") || "—")))));
}

function montar(raiz: HTMLElement, d: Comparacion): void {
  const claves = Object.keys(d.medidas);
  const salida = el("div", { class: "mg-panel" });
  const botones = claves.map((k) => el("button", { type: "button", role: "tab", "data-medida": k, "aria-selected": "false" }, d.medidas[k].etiqueta));
  const mostrar = (k: string) => {
    botones.forEach((b) => b.setAttribute("aria-selected", String(b.dataset.medida === k)));
    const m = d.medidas[k];
    const extra = d.cocientes_consecutivos[k]
      ? [tablaCocientes(d.cocientes_consecutivos[k], `${m.etiqueta}: cociente entre estadios consecutivos`)] : [];
    salida.replaceChildren(grafico(m), desliza(tablaMedida(m)), ...extra.map(desliza));
  };
  botones.forEach((b) => b.addEventListener("click", () => mostrar(b.dataset.medida!)));

  const excl = Object.entries(d.exclusiones).sort((a, b) => b[1] - a[1]);
  raiz.replaceChildren(
    el("p", { class: "cm-resumen" },
      `${d.embriones} embriones de control, de ${d.perfiles_leidos} perfiles. `,
      `Fuente: ${d.fuente.conjunto} (${d.fuente.licencia}), ${d.fuente.segmentacion}.`),
    el("ul", { class: "cm-avisos" }, ...d.avisos.map((a) => el("li", {}, a))),
    el("div", { class: "mg-pestanas", role: "tablist", "aria-label": "Medida" }, ...botones),
    salida,
    el("h2", {}, "Topología"),
    el("p", { class: "bv-nota" }, "La topología solo cuenta si es igual con las dos adyacencias y no cambia al engrosar. Casi nunca lo es a esta resolución: por eso no hay gráfico."),
    ...Object.values(d.topologia).map((x) => desliza(tablaTopologia(x))),
    el("h2", {}, "Qué entra y qué no"),
    el("table", { class: "bv-tabla" }, el("caption", {}, "Reglas, fijadas en geovida.stagecomp antes de calcular"),
      el("tbody", {}, ...Object.entries(d.reglas).map(([k, v]) => el("tr", {}, el("th", { scope: "row" }, k), el("td", {}, v))))),
    el("table", { class: "bv-tabla" }, el("caption", {}, "Perfiles o exploraciones que no entran, por motivo"),
      el("tbody", {}, ...excl.map(([k, n]) => el("tr", {}, el("th", { scope: "row" }, k), el("td", { class: "es-num" }, String(n)))))),
    el("p", { class: "bv-nota" }, `Huella SHA-256 de los perfiles: `, el("code", {}, d.fuente.perfiles_sha256 ?? "—")),
  );
  mostrar(claves[0]);
}

async function iniciar(): Promise<void> {
  const raiz = document.getElementById("comparacion-lab");
  if (!raiz) return;
  const url = raiz.dataset.datos;
  if (!url) { raiz.textContent = "Falta la ruta de los datos en la página."; return; }
  try {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`HTTP ${r.status} al pedir ${url}`);
    montar(raiz, await r.json() as Comparacion);
  } catch (e) {
    raiz.replaceChildren(el("p", { class: "bv-aviso", role: "alert" }, `No se pudieron cargar las cifras: ${(e as Error).message}`));
  }
}

void iniciar();
