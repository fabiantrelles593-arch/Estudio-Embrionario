/**
 * Laboratorio 5 de GEOVIDA 2.0: modelos morfológicos sintéticos (página /morfogenesis/).
 *
 * Editor de parámetros para los tres modelos de `geovida.morphogen`. Todo el cálculo lo hace el motor de Python en el
 * navegador (`weblab` ops `sint.*`); este archivo solo recoge parámetros, dibuja fotogramas y curvas y muestra el
 * registro. Cada fotograma lleva la etiqueta del modelo sintético grabada en la propia imagen.
 */
import { el } from "./dom.js";
import { Motor, type Registro } from "./motor.js";

const ETIQUETA = "MODELO MORFOLÓGICO SINTÉTICO — SIMULACIÓN COMPUTACIONAL";

interface Campo { k: string; l: string; d: number | string; min?: number; max?: number; step?: number; o?: [string, string][] }
interface Modelo { op: string; nombre: string; pregunta: string; verdad: string; campos: Campo[] }

const MODELOS: Modelo[] = [
  {
    op: "sint.flujo", nombre: "Flujo por curvatura (level set)",
    pregunta: "¿Respeta la discretización las verdades del flujo por curvatura, también la topológica?",
    verdad: "Círculo: r² = r0² − 2t. Anillo: el agujero se cierra en t = ri²/2 y el área se conserva hasta entonces. " +
      "Pesa: una curva cerrada simple no se divide (Grayson, 1987); si β0 pasa a 2, es un artefacto numérico.",
    campos: [
      { k: "forma", l: "Forma inicial", d: "anillo", o: [["circulo", "círculo"], ["anillo", "anillo"], ["pesa", "pesa (dos discos y un cuello)"]] },
      { k: "n", l: "Rejilla n × n", d: 96, min: 32, max: 160, step: 8 },
      { k: "r0", l: "r0 (radio exterior; en la pesa, separación)", d: 30, min: 4, max: 70, step: 1 },
      { k: "ri", l: "ri (agujero del anillo)", d: 12, min: 2, max: 60, step: 1 },
      { k: "cuello", l: "Anchura del cuello (pesa)", d: 5, min: 1, max: 30, step: 0.5 },
      { k: "dt", l: "Paso dt (estable si ≤ 0,25)", d: 0.2, min: 0.01, max: 0.25, step: 0.01 },
    ],
  },
  {
    op: "sint.rd", nombre: "Reacción-difusión de Gray-Scott",
    pregunta: "¿Tiene el patrón una topología estable, o sus β0 y β1 dependen del umbral con que se mira?",
    verdad: "Sin reacción la masa se conserva y u = 1, v = 0 es un estado fijo (comprobado en tests/test_morphogen.py). " +
      "La topología se mide a tres umbrales de v; si difieren, el número de «piezas» no es una propiedad del patrón.",
    campos: [
      { k: "F", l: "Alimentación F", d: 0.037, min: 0, max: 0.1, step: 0.001 },
      { k: "k", l: "Eliminación k", d: 0.06, min: 0, max: 0.1, step: 0.001 },
      { k: "pasos", l: "Pasos (dt = 1)", d: 3000, min: 100, max: 8000, step: 100 },
      { k: "n", l: "Rejilla n × n", d: 96, min: 32, max: 128, step: 8 },
      { k: "semilla", l: "Semilla del ruido", d: 1, min: 0, max: 9999, step: 1 },
    ],
  },
  {
    op: "sint.deformacion", nombre: "Deformación por un campo de desplazamiento",
    pregunta: "¿Cuándo deja el área medida en la imagen de seguir al área que predice el campo, ∫ det J?",
    verdad: "Una aplicación afín multiplica el área por det A. ∫ det J y el área del contorno transformado son la misma " +
      "integral (Green). El área de la imagen solo coincide con ellas si el campo no pliega (det J > 0 en toda la forma).",
    campos: [
      { k: "forma", l: "Forma", d: "circulo", o: [["circulo", "círculo"], ["elipse", "elipse"], ["anillo", "anillo"]] },
      { k: "n", l: "Rejilla n × n", d: 96, min: 32, max: 160, step: 8 },
      { k: "radio", l: "Radio", d: 22, min: 4, max: 48, step: 1 },
      { k: "sx", l: "Escala x", d: 1.2, min: 0.25, max: 2.5, step: 0.05 },
      { k: "sy", l: "Escala y", d: 0.9, min: 0.25, max: 2.5, step: 0.05 },
      { k: "cizalla", l: "Cizalla", d: 0, min: -1.5, max: 1.5, step: 0.05 },
      { k: "angulo", l: "Giro (grados)", d: 0, min: -180, max: 180, step: 5 },
      { k: "amplitud", l: "Amplitud a del campo", d: 2, min: 0, max: 24, step: 0.5 },
      { k: "lambda", l: "Longitud de onda λ", d: 24, min: 4, max: 128, step: 1 },
    ],
  },
];

interface Img { h: number; w: number; b64: string }

function color(nombre: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(nombre).trim() || "#888";
}

/** Imagen uint8 del motor en un lienzo, con la etiqueta del modelo grabada en los píxeles y el instante. */
function lienzo(img: Img, pie: string, contornos?: number[][][]): HTMLCanvasElement {
  const escala = Math.max(1, Math.floor(240 / img.w));
  const c = el("canvas", { width: String(img.w * escala), height: String(img.h * escala + 30), class: "mg-lienzo" });
  const g = c.getContext("2d");
  if (!g) return c;
  const bin = atob(img.b64);
  const datos = g.createImageData(img.w, img.h);
  for (let i = 0; i < bin.length; i++) {
    const v = bin.charCodeAt(i);
    datos.data.set([v * 0.35, v * 0.8, v * 0.75, 255], i * 4);
  }
  const tmp = el("canvas", { width: String(img.w), height: String(img.h) });
  tmp.getContext("2d")?.putImageData(datos, 0, 0);
  g.imageSmoothingEnabled = false;
  g.drawImage(tmp, 0, 0, img.w * escala, img.h * escala);
  if (contornos) {
    g.strokeStyle = color("--warn");
    g.lineWidth = 1.5;
    for (const [xs, ys] of contornos) {
      g.beginPath();
      xs.forEach((x, i) => (i ? g.lineTo : g.moveTo).call(g, (x + 0.5) * escala, (ys[i] + 0.5) * escala));
      g.closePath();
      g.stroke();
    }
  }
  g.fillStyle = "#000";
  g.fillRect(0, img.h * escala, c.width, 30);
  g.fillStyle = "#fff";
  g.font = "9px monospace";
  g.fillText("MODELO SINTÉTICO · SIMULACIÓN", 4, img.h * escala + 12);
  g.fillText(pie, 4, img.h * escala + 25);
  c.setAttribute("role", "img");
  c.setAttribute("aria-label", `${ETIQUETA}. ${pie}`);
  return c;
}

interface Serie { nombre: string; xs: number[]; ys: (number | null)[]; color: string; discontinua?: boolean; escalon?: boolean }

/** Gráfica de líneas mínima: un eje y, rejilla tenue, leyenda debajo (más de una serie). */
function grafica(titulo: string, ejeX: string, ejeY: string, series: Serie[]): HTMLElement {
  const W = 520, H = 220, m = { l: 64, r: 12, t: 12, b: 34 };
  const c = el("canvas", { width: String(W), height: String(H), class: "mg-grafica", role: "img", "aria-label": titulo });
  const g = c.getContext("2d");
  const xs = series.flatMap((s) => s.xs), ys = series.flatMap((s) => s.ys.filter((y): y is number => y !== null));
  if (g && xs.length && ys.length) {
    const enteros = ys.every((y) => Number.isInteger(y));     // recuentos (β0, β1): marcas enteras
    const x0 = Math.min(...xs), x1 = Math.max(...xs) || 1, y0 = Math.min(0, ...ys);
    const y1 = enteros ? Math.max(4, Math.ceil(Math.max(...ys) / 4) * 4) : Math.max(...ys) * 1.05 || 1;
    const X = (x: number) => m.l + ((x - x0) / (x1 - x0 || 1)) * (W - m.l - m.r);
    const Y = (y: number) => H - m.b - ((y - y0) / (y1 - y0 || 1)) * (H - m.t - m.b);
    g.font = "11px sans-serif";
    g.fillStyle = color("--mineral");
    g.strokeStyle = color("--line");
    g.lineWidth = 1;
    for (let i = 0; i <= 4; i++) {
      const y = y0 + ((y1 - y0) * i) / 4;
      g.beginPath(); g.moveTo(m.l, Y(y)); g.lineTo(W - m.r, Y(y)); g.stroke();
      g.fillText(enteros || Math.abs(y) >= 1000 ? y.toFixed(0) : y.toPrecision(3), 20, Y(y) + 4);
    }
    g.fillText(`${ejeX} →`, W - m.r - 110, H - 6);
    g.fillText(`${x0.toPrecision(3)}`, m.l, H - 18);
    g.fillText(`${x1.toPrecision(4)}`, W - m.r - 40, H - 18);
    g.save(); g.translate(12, H / 2 + 30); g.rotate(-Math.PI / 2); g.fillText(ejeY, 0, 0); g.restore();
    for (const s of series) {
      g.strokeStyle = s.color;
      g.lineWidth = 2;
      g.setLineDash(s.discontinua ? [5, 4] : []);
      g.beginPath();
      let abierta = false, py = 0;
      s.xs.forEach((x, i) => {
        const y = s.ys[i];
        if (y === null) { abierta = false; return; }
        if (!abierta) { g.moveTo(X(x), Y(y)); abierta = true; }
        else { if (s.escalon) g.lineTo(X(x), Y(py)); g.lineTo(X(x), Y(y)); }
        py = y;
      });
      g.stroke();
    }
    g.setLineDash([]);
  }
  // el color de la muestra se pone por el DOM: la CSP del sitio no admite atributos style
  const muestra = (s: Serie) => { const sw = el("span", { class: "mg-sw" }); sw.style.borderTop = `2px ${s.discontinua ? "dashed" : "solid"} ${s.color}`; return sw; };
  const leyenda = series.length > 1 ? el("ul", { class: "mg-leyenda" }, ...series.map((s) => el("li", {}, muestra(s), s.nombre))) : null;
  return el("figure", { class: "mg-fig" }, el("figcaption", {}, titulo), c, leyenda);
}

function tabla(filas: [string, string][], titulo: string): HTMLTableElement {
  return el("table", { class: "bv-tabla" }, el("caption", {}, titulo),
    el("tbody", {}, ...filas.map(([a, b]) => el("tr", {}, el("th", { scope: "row" }, a), el("td", { class: "es-num" }, b)))));
}

const f = (x: unknown, d = 4) => (typeof x === "number" ? (Number.isInteger(x) ? String(x) : x.toPrecision(d)) : x === null || x === undefined ? "—" : String(x));

type Hist = Record<string, number[]>;

function resultadoFlujo(r: Record<string, unknown>, p: Record<string, number | string>, vista: Record<string, unknown>): HTMLElement[] {
  const h = r.historia as Hist, chk = r.comprobacion as Record<string, unknown>;
  const forma = String(p.forma), r0 = Number(p.r0), ri = Number(p.ri);
  const series: Serie[] = [{ nombre: "área medida", xs: h.t, ys: h.area, color: color("--signal") }];
  if (forma === "circulo") series.push({ nombre: "teoría π(r0² − 2t)", xs: h.t, ys: h.t.map((t) => Math.max(0, Math.PI * (r0 * r0 - 2 * t))), color: color("--violet"), discontinua: true });
  if (forma === "anillo") series.push({ nombre: "teoría π(r0² − ri²) hasta ri²/2", xs: h.t, ys: h.t.map((t) => (t <= ri * ri / 2 ? Math.PI * (r0 * r0 - ri * ri) : null)), color: color("--violet"), discontinua: true });
  const filas: [string, string][] = Object.entries(chk).filter(([k]) => k !== "forma").map(([k, v]) => [k.replace(/_/g, " "), Array.isArray(v) ? v.map((x) => f(x)).join(" – ") : f(v)]);
  const eventos = (r.eventos_topologicos as { t: number; de: number[]; a: number[] }[]);
  return [
    el("div", { class: "mg-frames" }, ...(vista.fotogramas as { t: number; img: Img }[]).map((x) => lienzo(x.img, `t = ${f(x.t, 4)}`))),
    el("div", { class: "mg-graficas" },
      grafica("Área de {φ < 0} frente al tiempo", "t", "área (u²)", series),
      grafica("Topología: β0 (componentes) y β1 (agujeros)", "t", "número", [
        { nombre: "β0", xs: h.t, ys: h.b0, color: color("--signal"), escalon: true },
        { nombre: "β1", xs: h.t, ys: h.b1, color: color("--violet"), escalon: true }])),
    tabla(filas, "Comprobación frente a la verdad analítica"),
    el("p", { class: "bv-nota" }, eventos.length ? `Cambios de topología (β0, β1): ${eventos.map((e) => `t ≈ ${f(e.t)}: (${e.de.join(", ")}) → (${e.a.join(", ")})`).join("; ")}. ${r.nota_eventos as string}.` : `Sin cambios de topología en el tramo simulado. ${r.nota_eventos as string}.`),
  ];
}

function resultadoRD(r: Record<string, unknown>, vista: Record<string, unknown>): HTMLElement[] {
  const h = r.historia as Hist;
  const cols = [color("--signal"), color("--violet"), color("--mineral")];
  const ths = ["0.2", "0.25", "0.3"];
  const fin = r.topologia_final as Record<string, { b0: number; b1: number }>;
  return [
    el("div", { class: "mg-frames" }, ...(vista.fotogramas as { t: number; img: Img }[]).map((x) => lienzo(x.img, `v, paso ${f(x.t, 5)}`))),
    el("div", { class: "mg-graficas" },
      grafica("β0 de {v > umbral}", "paso", "componentes", ths.map((t, i) => ({ nombre: `umbral ${t}`, xs: h.t, ys: h[`b0@${t}`], color: cols[i], escalon: true }))),
      grafica("β1 de {v > umbral}", "paso", "agujeros", ths.map((t, i) => ({ nombre: `umbral ${t}`, xs: h.t, ys: h[`b1@${t}`], color: cols[i], escalon: true })))),
    tabla(ths.map((t) => [`umbral ${t}`, `β0 = ${fin[t].b0}, β1 = ${fin[t].b1}`]), "Topología al final"),
    el("p", { class: r.topologia_estable_frente_al_umbral ? "bv-nota" : "bv-aviso" }, r.topologia_estable_frente_al_umbral
      ? "La topología final es la misma con los tres umbrales."
      : "La topología final cambia con el umbral: a esta resolución el patrón no tiene un número de piezas o agujeros bien definido."),
  ];
}

function resultadoDef(r: Record<string, unknown>, vista: Record<string, unknown>): HTMLElement[] {
  const an = r.medidas_antes as Record<string, number>, de = r.medidas_despues as Record<string, number>;
  return [
    el("div", { class: "mg-frames" }, lienzo(vista.antes as Img, "forma inicial"),
      lienzo(vista.despues as Img, "T(forma), contorno T(∂forma)", vista.contornos as number[][][])),
    tabla([
      ["área inicial (analítica)", f(r.area_inicial)], ["det A", f(r.det_A)], ["det A · área inicial", f((r.det_A as number) * (r.area_inicial as number))],
      ["∫ det J (campo)", f(r.area_campo)], ["área del contorno transformado (Green)", f(r.area_contorno)],
      ["área de la imagen de T(forma)", f(r.area_imagen)], ["diferencia imagen − campo (relativa)", f(r.diferencia_imagen_campo_relativa, 3)],
      ["mínimo de det J en la forma", f(r.det_J_min)], ["¿pliega?", r.pliega ? "sí (det J ≤ 0 en parte de la forma)" : "no"],
      ["β0, β1 antes", `${an.b0}, ${an.b1}`], ["β0, β1 después", `${de.b0}, ${de.b1}`],
      ["perímetro (Crofton) antes → después", `${f(an.perim_crofton)} → ${f(de.perim_crofton)}`],
    ], "Áreas en unidades de rejilla²"),
    el("p", { class: r.pliega ? "bv-aviso" : "bv-nota" }, r.pliega
      ? "El campo pliega la forma: dos zonas caen en el mismo sitio, la imagen las cuenta una vez y su área se separa de ∫ det J."
      : "El campo no pliega: el área de la imagen sigue a ∫ det J, salvo el error del rasterizado."),
  ];
}

function montar(raiz: HTMLElement): void {
  const motor = new Motor(new URL("./motor.worker.js", import.meta.url).href, new URL("/engine/", location.href).href,
    (msg) => { estado.className = "bv-estado"; estado.textContent = msg; });
  const banda = el("p", { class: "mg-banda", role: "note" }, ETIQUETA,
    el("span", {}, "Objetos matemáticos en una rejilla adimensional. No son embriones, no son imágenes experimentales y no se usan como evidencia biológica."));
  const pestanas = el("div", { class: "mg-pestanas", role: "tablist" });
  const panel = el("div", { class: "mg-panel" });
  const estado = el("p", { class: "bv-estado", role: "status", id: "mg-estado" });
  const salida = el("div", { class: "mg-salida" });
  raiz.replaceChildren(el("div", { class: "mg" }, banda, pestanas, panel, estado, salida));

  const elegir = (m: Modelo, boton: HTMLButtonElement) => {
    for (const b of pestanas.querySelectorAll("button")) b.setAttribute("aria-selected", String(b === boton));
    const entradas = new Map<string, HTMLInputElement | HTMLSelectElement>();
    const campos = m.campos.map((c) => {
      const id = `mg-${m.op}-${c.k}`.replace(/\./g, "-");
      const inp = c.o ? el("select", { id }, ...c.o.map(([v, t]) => { const o = el("option", { value: v }, t); if (v === c.d) o.selected = true; return o; }))
        : el("input", { id, type: "number", value: String(c.d), min: String(c.min), max: String(c.max), step: String(c.step) });
      entradas.set(c.k, inp);
      return el("label", { class: "mg-campo", for: id }, el("span", {}, c.l), inp);
    });
    const ejecutar = el("button", { type: "button", class: "bv-medir-b", id: "mg-ejecutar" }, "Ejecutar con el motor");
    panel.replaceChildren(
      el("h2", {}, m.nombre), el("p", {}, el("strong", {}, "Pregunta: "), m.pregunta),
      el("p", { class: "bv-nota" }, el("strong", {}, "Verdad con la que se comprueba: "), m.verdad),
      el("div", { class: "mg-campos" }, ...campos), el("div", { class: "bv-barra" }, ejecutar));
    salida.replaceChildren();
    estado.textContent = "";
    ejecutar.addEventListener("click", async () => {
      const p: Record<string, number | string> = {};
      for (const [k, inp] of entradas) p[k] = inp instanceof HTMLSelectElement ? inp.value : Number(inp.value);
      ejecutar.disabled = true;
      salida.replaceChildren();
      estado.className = "bv-estado";
      estado.textContent = "Cargando el motor de Python en este navegador…";
      try {
        const res: Registro & { ms: number } = await motor.ejecutar(m.op, p, new ArrayBuffer(0));
        const rec = res.record;
        if (rec.status !== "ok") {
          estado.className = "bv-estado bv-error";
          estado.textContent = `${rec.status}: ${(rec.errors ?? []).join("; ")}`;
          return;
        }
        const r = rec.result ?? {};
        const v = res.view;
        const partes = m.op === "sint.flujo" ? resultadoFlujo(r, p, v) : m.op === "sint.rd" ? resultadoRD(r, v) : resultadoDef(r, v);
        salida.replaceChildren(el("p", { class: "mg-banda mg-banda-mini" }, ETIQUETA), ...partes,
          el("details", { class: "bv-det" }, el("summary", {}, `Registro ${rec.id ?? ""} (${Math.round(res.ms)} ms en este navegador)`),
            el("pre", { class: "bv-json" }, JSON.stringify(rec, null, 1))));
        estado.textContent = `Hecho en ${Math.round(res.ms)} ms. Unidades de rejilla (h = 1); ninguna cifra es una medida de un embrión.`;
      } catch (e) {
        estado.className = "bv-estado bv-error";
        estado.textContent = `El motor no pudo ejecutar el modelo (motor_no_disponible): ${(e as Error).message}`;
      } finally {
        ejecutar.disabled = false;
      }
    });
  };
  MODELOS.forEach((m, i) => {
    const b = el("button", { type: "button", role: "tab", "aria-selected": "false", "data-op": m.op }, m.nombre);
    b.addEventListener("click", () => elegir(m, b));
    pestanas.append(b);
    if (i === 0) elegir(m, b);
  });
}

const raiz = document.getElementById("morfogenesis-lab");
if (raiz) montar(raiz);
