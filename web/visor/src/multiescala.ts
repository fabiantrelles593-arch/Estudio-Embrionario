/**
 * Laboratorio 6 de GEOVIDA 2.0: validación multiescala sobre los especímenes reales del visor.
 *
 * Dibuja `assets/multiescala/multiescala.json`, que escribe `scripts/build_multiescala.py` con `geovida.multiscale`
 * (eje de escala de `scaleaxis` + `certificate`). Esta página no calcula ninguna medida: elige un espécimen y muestra
 * sus cifras. La escala es una dimensión de la medición, no del espécimen.
 */
import { el } from "./dom.js";

type Luz = "verde" | "amarillo" | "rojo";
interface NivelMascara {
  k: number; voxel_mm: number[]; volumen_mm3: number | null; superficie_mm2: number | null; beta: number[];
  cambio_volumen: number | null; cambio_superficie: number | null; beta_igual_inicial: boolean;
}
interface Mascara { id: string; nombre: string; origen: string; niveles: NivelMascara[]; topologia_es_evidencia: boolean; topologia_nota?: string }
interface FilaCert {
  segmentador: string; segmentador_nombre: string; volumen_mm3: number | null; diferencia_referencia: number | null;
  beta: number[]; luz_volumen: Luz; luz_volumen_sin_guardia: Luz; luz_topologia: Luz; luz_topologia_sin_guardia: Luz;
  dentro_volumen: boolean; dentro_topologia: boolean; fuera_volumen: string[]; fuera_topologia: string[]; cambio_volumen: number | null;
}
interface NivelImagen { k: number; voxel_mm: number[]; forma: number[]; filas: FilaCert[] }
interface Especimen {
  id: string; conjunto: string; estadio: string;
  imagen: { archivo: string; forma: number[]; voxel_mm: number[]; paso_inicial: number; nota?: string };
  mascaras: Mascara[]; mascaras_excluidas: { id: string; nombre: string; motivo: string }[];
  referencia_imagen: { nombre?: string; volumen_mm3?: number; motivo?: string };
  imagen_escalas: NivelImagen[];
  certificado_resumen: { cambios: { k: number; segmentador: string; medida: string; luz: Luz[]; dentro: boolean[] }[]; verdes: number };
}
interface Cuartiles { n: number; q1: number; mediana: number; q3: number; max: number }
interface FilaConjunto {
  estadio: string; estructura: string; exploraciones: number;
  deriva_volumen_x2: Cuartiles | null; deriva_superficie_x2: Cuartiles | null; beta_estable_x2: number;
}
interface Documento {
  aviso: string; limites: string[]; generado_por: string;
  fuente: { ficha_visor_sha256: string; perfiles_sha256: string; perfil_declarado: string; factores: number[]; operacion: string };
  especimenes: Especimen[]; sin_imagen: { id: string; motivo: string }[];
  conjunto_qiu: { perfiles: number; unidad: string; regla: string; filas: FilaConjunto[] };
}

const FUENTE: Record<string, string> = { qiu2021: "Qiu 2021 · ecografía 3D", musmorph_impc: "MusMorph · micro-TC" };
const ESTRUCTURA: Record<string, string> = { organismo: "Cuerpo", ventriculos_cerebrales: "Ventrículos cerebrales" };
const color = (v: string) => getComputedStyle(document.documentElement).getPropertyValue(v).trim() || "#888";
const n3 = (x: number | null | undefined, d = 3) => (x === null || x === undefined || !Number.isFinite(x) ? "—" : x.toLocaleString("es", { maximumFractionDigits: d }));
/** Cambio relativo a partir del logaritmo del cociente: e^d − 1, en %. */
const pct = (d: number | null) => (d === null ? "—" : `${d > 0 ? "+" : ""}${((Math.exp(d) - 1) * 100).toLocaleString("es", { maximumFractionDigits: 1 })} %`);
const pctRel = (r: number | null) => (r === null ? "—" : `${r > 0 ? "+" : ""}${(r * 100).toLocaleString("es", { maximumFractionDigits: 0 })} %`);
const um = (mm: number[]) => `${n3(mm[0] * 1000, 0)} µm`;
const beta = (b: number[]) => `(${b.join(", ")})`;
const luz = (l: Luz) => el("span", { class: `fb-luz fb-${l}` }, l);
const desliza = (t: HTMLElement) => el("div", { class: "es-scroll" }, t);

function tabla(titulo: string, cab: string[], filas: (string | Node)[][]): HTMLElement {
  return desliza(el("table", { class: "bv-tabla" }, el("caption", {}, titulo),
    el("thead", {}, el("tr", {}, ...cab.map((c) => el("th", { scope: "col" }, c)))),
    el("tbody", {}, ...filas.map((f) => el("tr", {}, ...f.map((c, i) => (i === 0 ? el("th", { scope: "row" }, c) : el("td", {}, c))))))));
}

interface Serie { nombre: string; puntos: (number | null)[]; color: string; discontinua: boolean }

/** Cambio de volumen (%) frente al tamaño de vóxel. Las cifras exactas están en las tablas. */
function grafico(e: Especimen): HTMLElement {
  const ks = e.imagen_escalas.map((n) => n.k);
  const paleta = ["--signal", "--ok", "--warn", "--bad", "--mineral"];
  const series: Serie[] = [
    ...e.mascaras.map((m) => ({ nombre: `Máscara: ${m.nombre}`, puntos: m.niveles.map((n) => n.cambio_volumen), discontinua: false, color: "" })),
    ...(e.imagen_escalas[0]?.filas ?? []).map((f) => ({ nombre: `Imagen resegmentada: ${f.segmentador_nombre}`, discontinua: true, color: "",
      puntos: e.imagen_escalas.map((n) => n.filas.find((x) => x.segmentador === f.segmentador)?.cambio_volumen ?? null) })),
  ].map((s, i) => ({ ...s, color: color(paleta[i % paleta.length]) }));
  const W = 640, H = 280, mg = { l: 60, r: 20, t: 14, b: 40 };
  const titulo = "Cambio de volumen respecto a la escala inicial, según el tamaño del vóxel";
  const c = el("canvas", { width: String(W), height: String(H), class: "mg-grafica", role: "img",
    "aria-label": `${titulo}. Las cifras están en las tablas siguientes.` });
  const g = c.getContext("2d");
  const vals = series.flatMap((s) => s.puntos.filter((p): p is number => p !== null).map((d) => (Math.exp(d) - 1) * 100));
  if (g && vals.length) {
    const lo = Math.min(0, ...vals), hi = Math.max(0, ...vals);
    const bruto = (hi - lo || 1) / 4, ex = 10 ** Math.floor(Math.log10(bruto));
    const paso = ([1, 2, 5, 10].find((k) => k * ex >= bruto) ?? 10) * ex;
    const y0 = Math.floor(lo / paso) * paso, y1 = Math.ceil(hi / paso) * paso || paso;
    const X = (i: number) => mg.l + ((W - mg.l - mg.r) * (i + 0.5)) / ks.length;
    const Y = (y: number) => H - mg.b - ((y - y0) / (y1 - y0)) * (H - mg.t - mg.b);
    g.font = "11px sans-serif";
    for (let y = y0; y <= y1 + paso / 2; y += paso) {
      g.strokeStyle = color("--line"); g.lineWidth = Math.abs(y) < paso / 1e6 ? 2 : 1;
      g.beginPath(); g.moveTo(mg.l, Y(y)); g.lineTo(W - mg.r, Y(y)); g.stroke();
      g.fillStyle = color("--mineral"); g.fillText(`${Number(y.toPrecision(6))} %`, 6, Y(y) + 4);
    }
    e.imagen_escalas.forEach((n, i) => {
      g.fillStyle = color("--mineral");
      g.fillText(`×${n.k}`, X(i) - 8, H - mg.b + 16);
      g.fillText(um(n.voxel_mm), X(i) - 20, H - mg.b + 30);
    });
    for (const s of series) {
      g.strokeStyle = s.color; g.fillStyle = s.color; g.lineWidth = 2;
      g.setLineDash(s.discontinua ? [6, 4] : []);
      g.beginPath();
      let dentro = false;
      s.puntos.forEach((d, i) => {
        if (d === null) { dentro = false; return; }
        const y = Y((Math.exp(d) - 1) * 100);
        if (dentro) g.lineTo(X(i), y); else g.moveTo(X(i), y);
        dentro = true;
      });
      g.stroke(); g.setLineDash([]);
      s.puntos.forEach((d, i) => { if (d !== null) { g.beginPath(); g.arc(X(i), Y((Math.exp(d) - 1) * 100), 4, 0, 2 * Math.PI); g.fill(); } });
    }
  }
  const leyenda = el("ul", { class: "mg-leyenda" }, ...series.map((s) => {
    const sw = el("span", { class: `mg-sw ms-sw${s.discontinua ? " ms-sw-d" : ""}` });
    sw.style.borderTopColor = s.color;
    return el("li", {}, sw, s.nombre);
  }));
  return el("figure", { class: "mg-fig" }, el("figcaption", {}, titulo), c, leyenda);
}

function pintar(doc: Documento, e: Especimen, cont: HTMLElement): void {
  const partes: (Node | null)[] = [];
  partes.push(el("p", { class: "bv-nota" }, `Imagen: ${e.imagen.archivo}, ${e.imagen.forma.join(" × ")} vóxeles de ${um(e.imagen.voxel_mm)}. ` +
    `${e.imagen.nota ?? ""} Escalas: ${e.imagen_escalas.map((n) => `×${n.k} = ${um(n.voxel_mm)} (${n.forma.join(" × ")})`).join("; ")}. ` +
    `Operación: ${doc.fuente.operacion}.`));
  partes.push(grafico(e));

  partes.push(el("h3", {}, "Máscaras: error geométrico y estabilidad topológica"));
  for (const m of e.mascaras) {
    partes.push(tabla(`${m.nombre} (${m.origen === "manual" ? "máscara manual" : "etiquetas propagadas"})`,
      ["Escala", "Vóxel", "Volumen", "Cambio", "Superficie", "Cambio", "β₀, β₁, β₂", "¿β como al inicio?"],
      m.niveles.map((n) => [`×${n.k}`, um(n.voxel_mm), `${n3(n.volumen_mm3, 2)} mm³`, pct(n.cambio_volumen),
        `${n3(n.superficie_mm2, 1)} mm²`, pct(n.cambio_superficie), beta(n.beta), n.beta_igual_inicial ? "sí" : "no"])));
    if (m.topologia_nota) partes.push(el("p", { class: "bv-nota" }, m.topologia_nota));
  }
  for (const x of e.mascaras_excluidas) partes.push(el("p", { class: "bv-nota" }, `No se mide «${x.nombre}»: ${x.motivo}.`));

  partes.push(el("h3", {}, "Imagen resegmentada y certificado a cada escala"));
  const ref = e.referencia_imagen;
  partes.push(el("p", { class: "bv-nota" }, ref.nombre ? `La columna «Frente a la máscara» compara con ${ref.nombre} a la escala inicial ` +
    `(${n3(ref.volumen_mm3 ?? null, 1)} mm³): es acuerdo con una anotación, no error exacto.` : `Sin comparación con una máscara: ${ref.motivo}`));
  partes.push(tabla("Segmentación automática y luces del certificado",
    ["Segmentador", "Escala", "Volumen", "Cambio", "Frente a la máscara", "β₀, β₁, β₂", "Luz del volumen", "Luz de la topología", "Índices fuera del dominio"],
    e.imagen_escalas.flatMap((n) => n.filas.map((f) => [f.segmentador_nombre, `×${n.k} (${um(n.voxel_mm)})`, `${n3(f.volumen_mm3, 1)} mm³`,
      pct(f.cambio_volumen), pctRel(f.diferencia_referencia), beta(f.beta), luz(f.luz_volumen), luz(f.luz_topologia),
      [...new Set([...f.fuera_volumen, ...f.fuera_topologia])].join(", ") || "ninguno"]))));
  const r = e.certificado_resumen;
  const n = r.cambios.length;
  partes.push(el("p", { class: "cm-resumen" }, (n
    ? `Frente a la escala inicial hay ${n} cambio${n === 1 ? "" : "s"} de color o de dominio en las luces (×2 y ×4 se cuentan por separado).`
    : "Ninguna luz cambia de color ni de dominio al engrosar.") +
    ` Luces verdes, sumando las tres escalas: ${r.verdes}.`));
  cont.replaceChildren(...partes.filter((x): x is Node => x !== null));
}

function conjunto(doc: Documento): HTMLElement {
  const q = doc.conjunto_qiu;
  const f = (c: Cuartiles | null) => (c ? `${n3(c.mediana * 100, 1)} % (${n3(c.q1 * 100, 1)}–${n3(c.q3 * 100, 1)} %)` : "—");
  return el("section", { class: "bv-medir", "aria-labelledby": "ms-conj-t" },
    el("h2", { id: "ms-conj-t" }, `Todo Qiu 2021: deriva ×2 de ${q.perfiles} perfiles`),
    el("p", { class: "bv-nota" }, `Deriva = |ln(medida ×2 / medida inicial)| de cada máscara manual, ya guardada en los perfiles. ` +
      `Mediana (cuartiles). ${q.regla}. Unidad: ${q.unidad}. «β estable» cuenta las exploraciones cuya topología no cambia al engrosar ×2.`),
    tabla("Deriva al engrosar ×2, por estadio y estructura", ["Estadio", "Estructura", "Exploraciones", "Deriva del volumen", "Deriva de la superficie", "β estable ×2"],
      q.filas.map((r) => [r.estadio, ESTRUCTURA[r.estructura] ?? r.estructura, String(r.exploraciones), f(r.deriva_volumen_x2),
        f(r.deriva_superficie_x2), `${r.beta_estable_x2} de ${r.exploraciones}`])));
}

export function montar(raiz: HTMLElement): void {
  const url = raiz.dataset.datos ?? "";
  const estado = el("p", { class: "bv-estado", role: "status" }, "Cargando las cifras del laboratorio 6…");
  raiz.replaceChildren(estado);
  fetch(url).then((r) => {
    if (!r.ok) throw new Error(`el archivo de cifras respondió HTTP ${r.status}`);
    return r.json() as Promise<Documento>;
  }).then((doc) => {
    const sel = el("select", { id: "ms-esp" });
    for (const conj of [...new Set(doc.especimenes.map((e) => e.conjunto))]) {
      const grupo = el("optgroup", { label: FUENTE[conj] ?? conj });
      for (const e of doc.especimenes.filter((x) => x.conjunto === conj))
        grupo.append(el("option", { value: e.id }, `${e.id.replace(/^(qiu2021|musmorph)-/, "")} · ${e.estadio}`));
      sel.append(grupo);
    }
    const cont = el("div", { class: "bv-res", "aria-live": "polite" });
    const elegir = (id: string) => {
      const e = doc.especimenes.find((x) => x.id === id) ?? doc.especimenes[0];
      sel.value = e.id;
      if (location.hash.slice(1) !== e.id) history.replaceState(null, "", "#" + encodeURIComponent(e.id));
      pintar(doc, e, cont);
    };
    sel.addEventListener("change", () => elegir(sel.value));
    raiz.replaceChildren(
      el("p", { class: "bv-aviso" }, doc.aviso),
      el("section", { class: "bv-medir", "aria-labelledby": "ms-esp-t" },
        el("h2", { id: "ms-esp-t" }, "Un espécimen a tres escalas"),
        el("div", { class: "bv-barra" }, el("label", { for: "ms-esp" }, "Espécimen ", sel)), cont),
      conjunto(doc),
      el("details", { class: "bv-det" }, el("summary", {}, "Límites"), el("ul", { class: "fb-lista" }, ...doc.limites.map((l) => el("li", {}, l)))),
      el("details", { class: "bv-det" }, el("summary", {}, `${doc.sin_imagen.length} especímenes del visor sin imagen`),
        el("ul", { class: "fb-lista" }, ...doc.sin_imagen.map((s) => el("li", {}, el("code", {}, s.id), ` — ${s.motivo}`)))),
      el("p", { class: "bv-nota" }, `Generado por ${doc.generado_por}. Ficha del visor SHA-256 ${doc.fuente.ficha_visor_sha256.slice(0, 16)}…; ` +
        `perfiles SHA-256 ${doc.fuente.perfiles_sha256.slice(0, 16)}…`));
    elegir(decodeURIComponent(location.hash.slice(1)));
  }).catch((e: Error) => {
    estado.className = "bv-estado bv-error";
    estado.setAttribute("role", "alert");
    estado.textContent = `No se pudieron cargar las cifras del laboratorio 6: ${e.message}.`;
  });
}

const raiz = document.getElementById("multiescala-lab");
if (raiz) montar(raiz);
