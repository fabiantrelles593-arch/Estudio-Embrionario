/**
 * Asistente de GEOVIDA 2.0 (bloque VIII): planificador de análisis y resúmenes técnicos.
 *
 * Muestra `assets/planificador/planificador.json`, que escribe `scripts/build_planificador.py` con `geovida.planner`.
 * Esta página no decide nada: las reglas están en Python y aquí solo se busca la combinación elegida. Cuando un plan
 * no está disponible se muestra el componente que falta, igual de visible que un plan disponible.
 */
import { el } from "./dom.js";

interface Paso { pagina: string; pagina_nombre: string; operacion: string | null; modulos: string[]; entrada: string; salida: string }
interface Plan {
  clave: string; objetivo: string; datos: string; escala: string; estado: "disponible" | "no_disponible";
  pasos: Paso[]; comprobaciones: string[]; limites: string[]; bloqueo: string | null; alternativa: string | null;
  fuentes: string[]; alcance: string;
}
interface EstudioResumen {
  id: string; nombre: string; estado: string; estado_nombre: string; resumen: string; limite: string | null;
  especie: string; modalidad: string; doc: string;
}
interface Seccion { grupo: string; grupo_nombre: string; n: number; frase: string; estudios: EstudioResumen[] }
interface Resumen { campo: "motor" | "grupo"; valor: string; titulo: string; n: number; secciones: Seccion[]; nota: string; fuente: string }
interface Documento {
  generado_por: string; alcance: string;
  opciones: { objetivos: Record<string, string>; datos: Record<string, string>; escalas: Record<string, string>; escalas_por_datos: Record<string, string[]> };
  paginas: Record<string, string>; planes: Plan[]; resumenes: Resumen[];
}

const code = (t: string) => el("code", {}, t);
const lista = (xs: string[]) => el("ul", { class: "fb-lista" }, ...xs.map((x) => el("li", {}, x)));

function selector(id: string, texto: string, opciones: Record<string, string>, valores?: string[]): HTMLSelectElement {
  const s = el("select", { id, name: id });
  for (const k of valores ?? Object.keys(opciones)) s.append(el("option", { value: k }, opciones[k] ?? k));
  s.setAttribute("aria-label", texto);
  return s;
}

function pintarPlan(p: Plan, doc: Documento, cont: HTMLElement): void {
  const disponible = p.estado === "disponible";
  const cabecera = el("p", { class: "pl-estado" },
    el("span", { class: `fb-luz ${disponible ? "fb-verde" : "fb-amarillo"}` }, disponible ? "disponible" : "no disponible en el portal"),
    " ", doc.opciones.objetivos[p.objetivo], " · ", doc.opciones.datos[p.datos]);
  const partes: (Node | null)[] = [cabecera];
  if (!disponible) {
    partes.push(el("div", { class: "pl-bloqueo" }, el("p", {}, el("b", {}, "Qué falta. "), p.bloqueo ?? "")));
    if (p.alternativa) partes.push(el("p", {}, el("b", {}, "Qué sí se puede hacer. "), p.alternativa));
  } else {
    partes.push(el("ol", { class: "pl-pasos" }, ...p.pasos.map((s) => el("li", {},
      el("p", {}, el("a", { href: `../${s.pagina}/` }, s.pagina_nombre),
        s.operacion ? el("span", {}, " · operación ", code(s.operacion)) : null,
        s.modulos.length ? el("span", { class: "muted" }, " · módulos ", ...s.modulos.flatMap((m, i) => [i ? ", " : "", code(m)])) : null),
      el("dl", { class: "pl-dl" }, el("dt", {}, "Entrada"), el("dd", {}, s.entrada), el("dt", {}, "Devuelve"), el("dd", {}, s.salida))))));
    if (p.comprobaciones.length) partes.push(el("h3", {}, "Qué comprobar"), lista(p.comprobaciones));
    if (p.limites.length) partes.push(el("h3", {}, "Límites"), lista(p.limites));
  }
  partes.push(el("p", { class: "bv-nota" }, "Fuentes: ", ...p.fuentes.flatMap((f, i) => [i ? " · " : "", code(f)]),
    ". Clave del plan ", code(p.clave), "."));
  cont.replaceChildren(...partes.filter((x): x is Node => x !== null));
}

function pintarResumen(r: Resumen, cont: HTMLElement): void {
  cont.replaceChildren(
    el("p", {}, el("b", {}, `${r.titulo}: ${r.n} estudio${r.n === 1 ? "" : "s"}.`), " ", r.nota),
    ...r.secciones.map((s) => el("details", { class: "bv-det" },
      el("summary", {}, `${s.grupo_nombre} — ${s.frase}`),
      el("ul", { class: "fb-lista" }, ...s.estudios.map((e) => el("li", {},
        el("b", {}, `${e.id} · ${e.nombre}`), ` (${e.estado_nombre}). ${e.resumen}`,
        e.limite ? ` Límite declarado: ${e.limite}` : "", " ", el("span", { class: "muted" }, `${e.especie}; ${e.modalidad}. Fuente: `), code(e.doc)))))),
    el("p", { class: "bv-nota" }, "Fuente de todas las frases: ", code(r.fuente), "."));
}

export function montar(raiz: HTMLElement): void {
  const url = raiz.dataset.datos ?? "";
  const estado = el("p", { class: "bv-estado", role: "status" }, "Cargando los planes…");
  raiz.replaceChildren(estado);
  fetch(url).then((r) => {
    if (!r.ok) throw new Error(`el archivo de planes respondió HTTP ${r.status}`);
    return r.json() as Promise<Documento>;
  }).then((doc) => {
    const O = doc.opciones;
    const sObj = selector("pl-obj", "Qué quiere saber", O.objetivos);
    const sDat = selector("pl-dat", "Con qué datos", O.datos);
    const sEsc = el("select", { id: "pl-esc", name: "pl-esc", "aria-label": "Escala física" });
    const planes = new Map(doc.planes.map((p) => [p.clave, p]));
    const cont = el("div", { class: "pl-plan", "aria-live": "polite" });
    const escalas = () => {
      const val = sEsc.value, ops = O.escalas_por_datos[sDat.value] ?? [];
      sEsc.replaceChildren(...ops.map((k) => el("option", { value: k }, O.escalas[k] ?? k)));
      if (ops.includes(val)) sEsc.value = val;
      sEsc.disabled = ops.length < 2;
    };
    const elegir = () => {
      const p = planes.get(`${sObj.value}|${sDat.value}|${sEsc.value}`);
      if (p) pintarPlan(p, doc, cont);
      else cont.replaceChildren(el("p", { class: "bv-error", role: "alert" }, "Esta combinación no está en el archivo de planes."));
    };
    sObj.addEventListener("change", elegir);
    sDat.addEventListener("change", () => { escalas(); elegir(); });
    sEsc.addEventListener("change", elegir);

    const sRes = el("select", { id: "pl-res", name: "pl-res", "aria-label": "Resumen técnico" });
    for (const [campo, etiqueta] of [["motor", "Por motor"], ["grupo", "Por grupo de evidencia"]] as const) {
      const g = el("optgroup", { label: etiqueta });
      doc.resumenes.forEach((r, i) => { if (r.campo === campo) g.append(el("option", { value: String(i) }, `${r.titulo} (${r.n})`)); });
      sRes.append(g);
    }
    const contRes = el("div", { class: "pl-res", "aria-live": "polite" });
    sRes.addEventListener("change", () => pintarResumen(doc.resumenes[Number(sRes.value)], contRes));

    raiz.replaceChildren(
      el("p", { class: "bv-aviso" }, doc.alcance),
      el("section", { class: "bv-medir", "aria-labelledby": "pl-t" },
        el("h2", { id: "pl-t" }, "Configurar un análisis"),
        el("div", { class: "bv-barra" },
          el("label", { for: "pl-obj" }, "Qué quiere saber ", sObj),
          el("label", { for: "pl-dat" }, "Con qué datos ", sDat),
          el("label", { for: "pl-esc" }, "Escala ", sEsc)),
        cont),
      el("section", { class: "bv-medir", "aria-labelledby": "pl-r" },
        el("h2", { id: "pl-r" }, "Resumen técnico de los estudios"),
        el("div", { class: "bv-barra" }, el("label", { for: "pl-res" }, "Resumen ", sRes)),
        contRes),
      el("p", { class: "bv-nota" }, `Generado por ${doc.generado_por}. ${doc.planes.length} combinaciones; ` +
        `${doc.planes.filter((p) => p.estado === "disponible").length} disponibles en el portal.`));
    escalas(); elegir();
    pintarResumen(doc.resumenes[0], contRes);
  }).catch((e: Error) => {
    estado.className = "bv-estado bv-error";
    estado.setAttribute("role", "alert");
    estado.textContent = `No se pudieron cargar los planes: ${e.message}.`;
  });
}

const raiz = document.getElementById("planificador-lab");
if (raiz) montar(raiz);
