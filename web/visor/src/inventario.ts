/**
 * Inventario de activos de bioimagen (GEOVIDA 2.0, bloque II §2.4).
 *
 * Muestra `assets/inventario/activos.json`, la versión publicada de `data/manifests/bioimage_assets.json`: los totales
 * por estado, una miniatura por espécimen del visor (con su huella comprobada) y la lista completa de archivos con
 * filtros. No calcula nada: los totales vienen del inventario y la tabla solo filtra filas.
 */
import { el } from "./dom.js";
import { hex } from "./geometria.js";

type Fila = [string, number, string | null, number, string | null, number, number | null, number[] | null, string,
  number, number, string | null, string | null];

interface Miniatura {
  especimen: string;
  conjunto: string;
  estadio: string | null;
  archivo: string;
  sha256: string;
  tipo: "imagen" | "etiquetas";
  corte: number;
  de: string;
}

interface Inventario {
  generado: string;
  fuente: string;
  aviso: string;
  estados: Record<string, string>;
  resumen: { registrados: number; por_estado: Record<string, number>; por_conjunto: Record<string, Record<string, number>>;
    en_disco: number; visibles_en_el_sitio: number };
  excluido: { carpeta: string; archivos: number; motivo: string }[];
  tablas: { conjunto: string[]; papel: string[]; formato: string[]; licencia: (string | null)[]; restricciones: string[] };
  activos: Fila[];
  miniaturas: Miniatura[];
  construccion: { miniaturas_incluidas: number; especimenes: number };
}

/** Nombre corto de cada estado, en el orden del prompt. */
const ESTADOS: [string, string][] = [
  ["AVAILABLE_PUBLIC", "Público"], ["AVAILABLE_RESTRICTED", "Restringido"], ["AVAILABLE_LOCAL_ONLY", "Solo en local"],
  ["EXTERNAL_ONLY", "Solo en la fuente"], ["METADATA_ONLY", "Solo metadatos"], ["NOT_DOWNLOADED", "No descargado"],
  ["MISSING", "Ausente"], ["FORMAT_UNSUPPORTED", "Formato sin lector"], ["PENDING_VERIFICATION", "Huella por verificar"],
];
const NOMBRE = new Map(ESTADOS);
const CLASE: Record<string, string> = {
  // «Restringido» es una decisión de licencia, no un fallo: sin color de error. Rojo solo para lo ausente.
  AVAILABLE_PUBLIC: "bv-publicado", MISSING: "bv-restringido",
  PENDING_VERIFICATION: "bv-pendiente", NOT_DOWNLOADED: "bv-pendiente", FORMAT_UNSUPPORTED: "bv-pendiente",
};
const PAGINA = 100;

function tamano(b: number | null): string {
  if (b === null) return "—";
  if (b < 1024) return `${b} B`;
  if (b < 1024 ** 2) return `${(b / 1024).toFixed(1)} KB`;
  if (b < 1024 ** 3) return `${(b / 1024 ** 2).toFixed(1)} MB`;
  return `${(b / 1024 ** 3).toFixed(2)} GB`;
}

async function montar(raiz: HTMLElement): Promise<void> {
  const estado = el("p", { class: "bv-estado", role: "status" }, "Cargando el inventario…");
  raiz.replaceChildren(estado);
  let inv: Inventario;
  try {
    const r = await fetch(raiz.dataset.activos ?? "", { cache: "no-cache" });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    inv = (await r.json()) as Inventario;
  } catch (e) {
    estado.className = "bv-estado bv-error";
    estado.textContent = `No se pudo leer el inventario (inventario_no_disponible): ${(e as Error).message}`;
    return;
  }
  const base = raiz.dataset.base ?? "";
  const visor = raiz.dataset.visor ?? "../visor/";
  const t = inv.tablas;
  const r = inv.resumen;

  // ---- totales (§2.4): todos vienen del inventario
  const tarjeta = (n: number, etiqueta: string, nota: string, clase = "") =>
    el("div", { class: `in-total ${clase}` }, el("span", { class: "in-n" }, n.toLocaleString("es")),
      el("span", { class: "in-t" }, etiqueta), el("span", { class: "in-d" }, nota));
  const totales = el("div", { class: "in-totales" },
    tarjeta(r.registrados, "Registrados", "archivos en el inventario"),
    tarjeta(r.en_disco, "En el almacenamiento", "archivos presentes en local"),
    // el color de aviso solo cuando hay algo que avisar
    ...ESTADOS.map(([k, n]) => tarjeta(r.por_estado[k] ?? 0, n, inv.estados[k] ?? "", r.por_estado[k] ? CLASE[k] ?? "" : "")));

  // ---- conjunto × estado
  const conjuntos = Object.keys(r.por_conjunto).sort();
  const usados = ESTADOS.filter(([k]) => conjuntos.some((c) => r.por_conjunto[c][k]));
  const tablaConj = el("table", { class: "bv-tabla" },
    el("caption", {}, "Archivos por conjunto y estado"),
    el("thead", {}, el("tr", {}, el("th", { scope: "col" }, "Conjunto"),
      ...usados.map(([, n]) => el("th", { scope: "col" }, n)), el("th", { scope: "col" }, "Total"))),
    el("tbody", {}, ...conjuntos.map((c) => el("tr", {}, el("th", { scope: "row" }, c),
      ...usados.map(([k]) => el("td", { class: "es-num" }, String(r.por_conjunto[c][k] ?? 0))),
      el("td", { class: "es-num" }, String(Object.values(r.por_conjunto[c]).reduce((a, b) => a + b, 0)))))));

  // ---- galería: una miniatura por espécimen, con su huella comprobada antes de mostrarla
  const galeria = el("ul", { class: "in-galeria" });
  const estGal = el("p", { class: "bv-estado", role: "status" });
  if (!inv.miniaturas.length) {
    estGal.className = "bv-estado bv-error";
    estGal.textContent = "Esta construcción del sitio no incluye las miniaturas (derivado_no_generado): se cortan de " +
      "las tiras del visor, que no se versionan. El inventario completo sí está.";
  }
  for (const m of inv.miniaturas) {
    const img = el("img", { alt: `Corte ${m.corte} del eje 0 de ${m.especimen}` +
      (m.tipo === "etiquetas" ? ": solo la máscara, sin imagen" : ""), width: "176", loading: "lazy" });
    const pie = el("span", { class: "bv-nota" }, m.tipo === "etiquetas" ? "Solo máscara: no hay imagen publicada" : "Imagen");
    galeria.append(el("li", { class: "in-mini" },
      el("a", { href: `${visor}#${m.especimen}` }, img,
        el("span", { class: "bv-esp-n" }, m.especimen), el("span", { class: "bv-esp-m" }, `${m.conjunto}${m.estadio ? " · " + m.estadio : ""}`)),
      pie));
    void (async () => {
      try {
        const resp = await fetch(base + m.archivo);
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const bytes = await resp.arrayBuffer();
        const h = hex(await crypto.subtle.digest("SHA-256", bytes));
        if (h !== m.sha256) throw new Error("huella distinta de la del inventario");
        img.src = URL.createObjectURL(new Blob([bytes], { type: "image/png" }));
      } catch (e) {
        pie.className = "bv-nota bv-error";
        pie.textContent = `No se muestra: ${(e as Error).message}`;
      }
    })();
  }

  // ---- lista completa con filtros
  const selEstado = el("select", { id: "in-estado", "aria-label": "Estado" },
    el("option", { value: "" }, "Todos los estados"),
    ...ESTADOS.filter(([k]) => r.por_estado[k]).map(([k, n]) => el("option", { value: k }, `${n} (${r.por_estado[k]})`)));
  const selConj = el("select", { id: "in-conjunto", "aria-label": "Conjunto" },
    el("option", { value: "" }, "Todos los conjuntos"),
    ...conjuntos.map((c) => el("option", { value: c }, c)));
  const buscar = el("input", { id: "in-buscar", type: "search", placeholder: "Buscar por archivo, espécimen o ruta",
    "aria-label": "Buscar" });
  const cuenta = el("p", { class: "bv-estado", role: "status", id: "in-cuenta" });
  const cuerpo = el("tbody", {});
  const mas = el("button", { type: "button", class: "bv-medir-b", id: "in-mas" }, `Mostrar ${PAGINA} más`);
  let filtradas: Fila[] = [];
  let mostradas = 0;

  const fila = (a: Fila) => {
    const [id, c, esp, papel, archivo, fmt, bytes, dims, st, lic, restr, pub, sha] = a;
    const chip = el("span", { class: `bv-chip ${CLASE[st] ?? ""}` }, NOMBRE.get(st) ?? st);
    const enlace = pub && pub.startsWith("site:") ? el("a", { href: pub.startsWith("site:motor-2d") ? "../motor-2d/" :
      `../${pub.slice(5).split("#")[0]}` }, "abrir") : null;
    return el("tr", {},
      el("td", { class: "in-id" }, el("span", { class: "bv-esp-n" }, archivo ?? id),
        el("span", { class: "bv-esp-m" }, esp ?? ""), sha ? el("span", { class: "in-sha" }, `sha256 ${sha}…`) : null),
      el("td", {}, t.conjunto[c]), el("td", {}, t.papel[papel]), el("td", {}, t.formato[fmt]),
      el("td", { class: "es-num" }, dims ? dims.join(" × ") : "—"), el("td", { class: "es-num" }, tamano(bytes)),
      el("td", {}, chip, enlace ? " " : null, enlace), el("td", {}, t.licencia[lic] ?? "—"),
      el("td", { class: "in-motivo" }, t.restricciones[restr]));
  };
  const pintar = () => {
    const nuevas = filtradas.slice(mostradas, mostradas + PAGINA);
    cuerpo.append(...nuevas.map(fila));
    mostradas += nuevas.length;
    cuenta.textContent = `${filtradas.length.toLocaleString("es")} de ${inv.activos.length.toLocaleString("es")} ` +
      `archivos; se muestran ${mostradas.toLocaleString("es")}.`;
    mas.hidden = mostradas >= filtradas.length;
  };
  const filtrar = () => {
    const st = selEstado.value;
    const ci = selConj.value ? t.conjunto.indexOf(selConj.value) : -1;
    const q = buscar.value.trim().toLowerCase();
    filtradas = inv.activos.filter((a) => (!st || a[8] === st) && (ci < 0 || a[1] === ci) &&
      (!q || a[0].toLowerCase().includes(q) || (a[2] ?? "").toLowerCase().includes(q)));
    mostradas = 0;
    cuerpo.replaceChildren();
    pintar();
  };
  selEstado.addEventListener("change", filtrar);
  selConj.addEventListener("change", filtrar);
  buscar.addEventListener("input", filtrar);
  mas.addEventListener("click", pintar);

  const tabla = el("table", { class: "bv-tabla in-tabla" },
    el("caption", {}, "Archivos del inventario"),
    el("thead", {}, el("tr", {}, ...["Archivo y espécimen", "Conjunto", "Papel", "Formato", "Dimensiones", "Tamaño",
      "Estado", "Licencia", "Motivo y restricciones"].map((h) => el("th", { scope: "col" }, h)))),
    cuerpo);

  const excluido = el("ul", { class: "bv-conj" }, ...inv.excluido.map((x) =>
    el("li", {}, `${x.carpeta}: ${x.archivos} archivos. ${x.motivo}.`)));

  raiz.replaceChildren(el("div", { class: "in" },
    el("p", { class: "bv-aviso" }, inv.aviso),
    el("p", { class: "bv-nota" }, `Generado el ${inv.generado} desde `, el("code", {}, inv.fuente),
      ". Los originales completos nunca son públicos: lo público son sus derivados, que tienen registro propio."),
    el("h2", {}, "Totales"), totales,
    el("div", { class: "es-scroll" }, tablaConj),
    el("h2", {}, "Especímenes con vista pública"),
    el("p", { class: "bv-nota" }, "Corte central del eje 0 de cada espécimen del visor, cortado de su tira publicada. " +
      "Cada miniatura se muestra solo si su SHA-256 coincide con el inventario. Pulse una para abrirla en el visor."),
    estGal, galeria,
    el("h2", {}, "Todos los archivos"),
    el("div", { class: "bv-barra" }, selEstado, selConj, buscar), cuenta,
    el("div", { class: "es-scroll" }, tabla), el("div", { class: "bv-barra" }, mas),
    el("h2", {}, "Fuera del inventario"), excluido));
  filtrar();
}

const raiz = document.getElementById("inventario-lab");
if (raiz) void montar(raiz);
