/**
 * Laboratorio 7 dentro del visor: la ficha de fiabilidad técnica del espécimen elegido.
 *
 * No calcula nada: muestra `portal/fiabilidad.json`, que escribe `scripts/build_fiabilidad.py` con el motor Python
 * (`geovida.reliability`, que junta certificate, domain, agreement, topomargin y chainguard). Este panel nunca decide si
 * la imagen se ve: la imagen se dibuja antes y con independencia de él, y una abstención se muestra como un resultado.
 */
import { el } from "./dom.js";

type Luz = "verde" | "amarillo" | "rojo";
interface Indice { indice: string; valor: number | null; min: number; max: number; dentro: boolean; motivo?: string }
interface Dominio { indices: Indice[]; fuera: string[] }
interface Sitio { desfase_voxeles: number; beta_antes: number[]; beta_despues: number[]; tipo: string; centroide_voxel: number[] | null }
interface Sitios { erosion: Sitio | null; dilatacion: Sitio | null }
interface FilaCert {
  segmentador: string;
  segmentador_nombre: string;
  volumen: { valor_mm3: number | null; p: number | null; luz: Luz; luz_sin_guardia: Luz; dentro_dominio: boolean; motivo: string | null };
  topologia: { beta: number[]; p: number | null; luz: Luz; luz_sin_guardia: Luz; dentro_dominio: boolean; motivo: string | null; sitios_criticos: Sitios | null };
  dominio_volumen: Dominio;
  dominio_topologia: Dominio;
}
interface FilaAcuerdo { segmentador: string; segmentador_nombre: string; dice: number | null; size_diff_rel: number | null; hd95_pooled: number | null; assd: number | null;
  volumen_medido_mm3: number | null; volumen_referencia_mm3: number | null }
interface Ficha {
  id: string;
  imagen_analizada: { archivo: string; forma: number[]; espaciado_mm: number[]; paso: number; nota?: string } | null;
  certificado: FilaCert[] | null;
  certificado_motivo?: string;
  acuerdo: { referencia?: string; nota?: string; filas?: FilaAcuerdo[]; motivo?: string };
  margen_referencia: { referencia?: string; beta_26?: number[]; sitios_criticos?: Sitios; motivo?: string };
  cadena: { estado: string; motivo: string };
  aviso_topologia?: { segmentadores_con_verde: string[]; texto: string };
  veredicto: { estado: "abstencion" | "evaluado"; motivo: string; verdes_con_guardia: number; verdes_sin_guardia: number };
}
interface Documento {
  aviso: string;
  fuente: { perfil_declarado: string; segmentadores: string[]; ficha_visor_sha256: string };
  umbrales: { verde: number; rojo: number };
  modulos: { modulo: string; papel: string }[];
  limites: string[];
  especimenes: Ficha[];
}

const f3 = (v: number | null, d = 3) => (v === null ? "—" : v.toLocaleString("es", { maximumFractionDigits: d }));
const pct = (v: number | null) => (v === null ? "—" : `${v > 0 ? "+" : ""}${(v * 100).toLocaleString("es", { maximumFractionDigits: 0 })} %`);
const frase = (x: string) => `${x.charAt(0).toUpperCase()}${x.slice(1).replace(/\.$/, "")}.`;
const beta = (b: number[] | undefined) => (b ? `(${b.join(", ")})` : "—");

function luz(l: Luz): HTMLElement {
  return el("span", { class: `fb-luz fb-${l}` }, l);
}

function tabla(cab: string[], filas: (string | Node)[][]): HTMLElement {
  return el("div", { class: "es-scroll" }, el("table", { class: "bv-tabla" },
    el("thead", {}, el("tr", {}, ...cab.map((c) => el("th", { scope: "col" }, c)))),
    el("tbody", {}, ...filas.map((f) => el("tr", {}, ...f.map((c, i) => i === 0 ? el("th", { scope: "row" }, c) : el("td", {}, c)))))));
}

function dominio(d: Dominio): string {
  if (!d.indices.length) return "sin envolvente de calibración";
  return d.indices.map((i) => `${i.indice} ${i.valor === null ? "no medible" : f3(i.valor, 2)} ` +
    `(calibrado ${f3(i.min, 2)}–${f3(i.max, 2)})${i.dentro ? "" : " · fuera"}`).join("; ");
}

function sitio(nombre: string, s: Sitio | null): string {
  if (!s) return `${nombre}: ningún cambio hasta el tope explorado.`;
  const c = s.centroide_voxel ? ` en el vóxel (${s.centroide_voxel.map((x) => Math.round(x)).join(", ")})` : " (no localizable en un punto)";
  return `${nombre}: ${s.tipo} a ${s.desfase_voxeles} vóxel${s.desfase_voxeles === 1 ? "" : "es"}, β ${beta(s.beta_antes)} → ${beta(s.beta_despues)}${c}.`;
}

function pintar(doc: Documento, f: Ficha | undefined, cont: HTMLElement): void {
  if (!f) {
    cont.replaceChildren(el("p", { class: "bv-estado" }, "Este espécimen no tiene ficha de fiabilidad publicada."));
    return;
  }
  const v = f.veredicto;
  const partes: (Node | null)[] = [
    el("p", { class: "fb-veredicto" }, el("span", { class: `fb-estado fb-${v.estado}` }, v.estado === "abstencion" ? "Abstención" : "Evaluado"),
      ` ${frase(v.motivo)}`),
  ];
  if (f.certificado) {
    const ia = f.imagen_analizada!;
    partes.push(el("p", { class: "bv-nota" }, `Imagen analizada: ${ia.archivo}, ${ia.forma.join(" × ")} vóxeles de ` +
      `${ia.espaciado_mm.map((x) => f3(x, 3)).join(" × ")} mm. ${ia.nota ?? ""} Perfil declarado: «${doc.fuente.perfil_declarado}». ` +
      `Luz verde si p ≥ ${doc.umbrales.verde}; roja si p < ${doc.umbrales.rojo}.`));
    if (v.verdes_sin_guardia > v.verdes_con_guardia) {
      const n = v.verdes_sin_guardia, k = n - v.verdes_con_guardia;
      const verdes = (x: number) => (x === 1 ? "1 luz verde" : `${x} luces verdes`);
      partes.push(el("p", { class: "fb-guardia" }, `Sin la guardia de dominio, el semáforo habría encendido ${verdes(n)} ` +
        `con modelos calibrados en imágenes sintéticas. La guardia rebaja ${k === n ? (n === 1 ? "esa" : `las ${n}`) : `${k} de ellas`}, ` +
        "porque en esos casos la imagen no se parece a las de la calibración."));
    }
    partes.push(el("h3", {}, "Certificado (certificate + domain)"),
      tabla(["Segmentador", "Volumen", "Luz del volumen", "Sin guardia", "β de la segmentación", "Luz de la topología", "Sin guardia"],
        f.certificado.map((r) => [r.segmentador_nombre, `${f3(r.volumen.valor_mm3, 1)} mm³`,
          luz(r.volumen.luz), luz(r.volumen.luz_sin_guardia), beta(r.topologia.beta), luz(r.topologia.luz), luz(r.topologia.luz_sin_guardia)])),
      f.aviso_topologia ? el("p", { class: "fb-guardia fb-aviso" }, f.aviso_topologia.texto) : null,
      el("p", { class: "bv-nota" }, "«Sin guardia» es lo que diría el " +
        "semáforo si no comprobara el dominio; se muestra para ver qué evita la guardia, no para usarlo."),
      el("h3", {}, "Dominio de calibración"),
      tabla(["Segmentador", "Índices para el volumen", "Índices para la topología"],
        f.certificado.map((r) => [r.segmentador_nombre, dominio(r.dominio_volumen), dominio(r.dominio_topologia)])));
  }
  partes.push(el("h3", {}, "Acuerdo con la máscara manual (agreement)"));
  if (f.acuerdo.filas) {
    partes.push(el("p", { class: "bv-nota" }, `Referencia: ${f.acuerdo.referencia}. ${f.acuerdo.nota ?? ""} ` +
      "Una máscara manual es una anotación, no la verdad: esto es acuerdo, no error exacto."),
      tabla(["Segmentador", "Dice", "Volumen frente a la referencia", "HD95", "ASSD"],
        f.acuerdo.filas.map((r) => [r.segmentador_nombre, f3(r.dice, 3),
          `${pct(r.size_diff_rel)} (${f3(r.volumen_medido_mm3, 1)} frente a ${f3(r.volumen_referencia_mm3, 1)} mm³)`,
          `${f3(r.hd95_pooled, 2)} mm`, `${f3(r.assd, 2)} mm`])));
  } else partes.push(el("p", { class: "bv-nota" }, f.acuerdo.motivo ?? "Sin acuerdo calculado."));
  partes.push(el("h3", {}, "Margen topológico de la referencia (topomargin)"));
  const m = f.margen_referencia;
  if (m.sitios_criticos) {
    partes.push(el("p", { class: "bv-nota" }, `Referencia: ${m.referencia}; β₀, β₁, β₂ = ${beta(m.beta_26)} con adyacencia 26. ` +
      "Primer cambio de la topología al encoger o engrosar la máscara un número entero de vóxeles; las coordenadas son " +
      "índices del volumen original (eje 0, 1, 2)."),
      el("ul", { class: "fb-lista" }, el("li", {}, sitio("Al erosionar", m.sitios_criticos.erosion)),
        el("li", {}, sitio("Al dilatar", m.sitios_criticos.dilatacion))));
  } else partes.push(el("p", { class: "bv-nota" }, m.motivo ?? "Sin margen calculado."));
  partes.push(el("h3", {}, "Guardia de cadena de captura (chainguard)"),
    el("p", { class: "bv-nota" }, `${frase(f.cadena.estado)} ${frase(f.cadena.motivo.replace(/^No aplica: /, ""))}`));
  cont.replaceChildren(...partes.filter((x): x is Node => x !== null));
}

/** Crea la sección y devuelve la función que la rellena al elegir un espécimen. Si la ficha no carga, lo dice. */
export function panelFiabilidad(url: string): { seccion: HTMLElement; mostrar: (id: string) => void } {
  const cont = el("div", { class: "bv-res", "aria-live": "polite" });
  const estado = el("p", { class: "bv-estado", role: "status" }, url ? "Cargando la ficha de fiabilidad…" : "");
  const extra = el("div", { class: "fb-extra" });
  const seccion = el("section", { class: "bv-medir fb", "aria-labelledby": "fb-t" },
    el("h2", { id: "fb-t" }, "Fiabilidad técnica (laboratorio 7)"),
    el("p", { class: "bv-nota" }, "¿Se puede confiar en una medida automática de esta imagen? El certificado del motor " +
      "responde solo dentro del dominio en que se calibró; fuera de él se abstiene, y la abstención es un resultado. " +
      "La imagen de arriba se muestra igual en todos los casos. Solo investigación: no evalúa el embrión ni tiene uso clínico."),
    estado, cont, extra);
  let doc: Documento | null = null;
  let pendiente = "";
  const carga = url
    ? fetch(url).then((r) => {
      if (!r.ok) throw new Error(`la ficha de fiabilidad respondió HTTP ${r.status}`);
      return r.json() as Promise<Documento>;
    })
    : Promise.reject(new Error("esta página no declara la ficha de fiabilidad"));
  carga.then((d) => {
    doc = d;
    estado.textContent = "";
    extra.replaceChildren(
      el("details", { class: "bv-det" }, el("summary", {}, "Módulos del motor que integra"),
        el("ul", { class: "fb-lista" }, ...d.modulos.map((m) => el("li", {}, el("code", {}, m.modulo), ` — ${m.papel}`)))),
      el("details", { class: "bv-det" }, el("summary", {}, "Límites"),
        el("ul", { class: "fb-lista" }, ...d.limites.map((l) => el("li", {}, l)))),
      el("p", { class: "bv-nota" }, `${d.aviso} Ficha del visor usada: SHA-256 ${d.fuente.ficha_visor_sha256.slice(0, 16)}…`));
    if (pendiente) pintar(d, d.especimenes.find((x) => x.id === pendiente), cont);
  }).catch((e: Error) => {
    estado.className = "bv-estado bv-error";
    estado.setAttribute("role", "alert");
    estado.textContent = `No se pudo cargar la ficha de fiabilidad: ${e.message}. La imagen y las demás herramientas del visor no dependen de ella.`;
  });
  return {
    seccion,
    mostrar(id: string) {
      pendiente = id;
      if (doc) pintar(doc, doc.especimenes.find((x) => x.id === id), cont);
    },
  };
}
