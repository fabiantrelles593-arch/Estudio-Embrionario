/**
 * Visor de bioimágenes de GEOVIDA (fase 4).
 *
 * Muestra los derivados de `portal/bioimagen.json`: cortes reales, sus etiquetas y, solo donde la ficha lo permite,
 * los landmarks. Comprueba la huella SHA-256 de cada tira antes de dibujarla. No calcula medidas biológicas: la regla
 * da distancias en mm a partir del espaciado declarado en la ficha, y nada más.
 *
 * Se monta en `<div id="bioviewer" data-catalogo="…" data-base="…">`.
 */
import type { Catalogo, Derivado, Especimen } from "./tipos.js";
import { el } from "./dom.js";
import { panelFiabilidad } from "./fiabilidad.js";
import { Motor, type Registro } from "./motor.js";
import {
  colorEtiqueta, distanciaMm, ejesDelPlano, hex, landmarksEnCorte, mm, voxelOriginal, type Eje,
} from "./geometria.js";

const FUENTE: Record<string, string> = {
  qiu2021: "Qiu 2021 · ecografía",
  musmorph_impc: "MusMorph · micro-TC",
  matula2021: "Matula 2021 · solo máscara",
  lama_e145: "LAMA · atlas de población",
};

const ORIGEN_TEXTO: Record<string, string> = {
  manual: "segmentación manual",
  propagada: "propagada por registro",
  atlas: "atlas de población",
};

const ESTADO_TEXTO: Record<string, string> = {
  publicado: "Publicado aquí",
  publicado_previo: "Publicado en otra página",
  restringido: "Restringido",
  pendiente: "Pendiente",
  solo_metadatos: "Solo metadatos",
};

/** Derivados incluidos en esta construcción (null si la ficha no lo dice: entonces se piden y se comprueban). */
let incluidos: number | null = null;

interface Tira {
  /** null en los conjuntos que solo tienen etiquetas. */
  imagen: ImageBitmap | null;
  etiquetas: Uint8Array;
  /** Bytes de la tira de etiquetas tal como se descargó y verificó: es lo que recibe el motor. */
  bytesEtiquetas: ArrayBuffer;
  derEtiquetas: Derivado;
  /** Bytes verificados de la tira de imagen (null si no hay imagen): el laboratorio 3 los pasa al motor. */
  bytesImagen: ArrayBuffer | null;
  derImagen: Derivado | null;
  ancho: number;
  alto: number;
  der: Derivado;
}

interface Estado {
  cat: Catalogo;
  base: string;
  esp: Especimen | null;
  eje: Eje;
  corte: number;
  opacidad: number;
  zoom: number;
  pan: [number, number];
  verLm: boolean;
  regla: boolean;
  puntos: [number, number][];
  tira: Tira | null;
  cache: Map<string, Promise<Tira>>;
  /** Máscara automática del último cálculo del laboratorio 3, ligada a su corte. */
  dif: { clave: string; auto: Uint8Array; referencia: number[] } | null;
}

// Colores de la capa de diferencias del laboratorio 3; los mismos en visor.css (.bv-sw-c, -a, -r) para la leyenda.
const DIF = { coinciden: [70, 190, 110], auto: [245, 160, 40], ref: [80, 150, 255] } as const;

class ErrorVisor extends Error {
  constructor(public codigo: string, mensaje: string) {
    super(mensaje);
  }
}

async function bajar(url: string, sha: string): Promise<ArrayBuffer> {
  let r: Response;
  try {
    r = await fetch(url, { cache: "force-cache" });
  } catch (e) {
    throw new ErrorVisor("red", `No se pudo pedir ${url}: ${(e as Error).message}`);
  }
  if (!r.ok) throw new ErrorVisor("derivado_no_disponible", `${url} respondió HTTP ${r.status}`);
  const buf = await r.arrayBuffer();
  if (crypto?.subtle) {
    const h = hex(await crypto.subtle.digest("SHA-256", buf));
    if (h !== sha) throw new ErrorVisor("huella_no_coincide", `${url}: SHA-256 ${h.slice(0, 12)}…, la ficha dice ${sha.slice(0, 12)}…`);
  }
  return buf;
}

async function cargarTira(base: string, esp: Especimen, eje: Eje): Promise<Tira> {
  if (incluidos === 0) {
    throw new ErrorVisor("derivado_no_generado", "Esta construcción del sitio no incluye las imágenes derivadas (se " +
      "generan en local con scripts/build_bioimagen.py a partir de los originales, que no se versionan)");
  }
  const der = (t: string): Derivado => {
    const d = esp.derivados.find((x) => x.eje === eje && x.tipo === t);
    if (!d) throw new ErrorVisor("derivado_ausente", `La ficha no tiene la tira «${t}» del eje ${eje}`);
    return d;
  };
  const di = esp.imagen ? null : der("imagen");
  const dl = der("etiquetas");
  const [bi, bl] = await Promise.all([di ? bajar(base + di.archivo, di.sha256) : null, bajar(base + dl.archivo, dl.sha256)]);
  const opts: ImageBitmapOptions = { colorSpaceConversion: "none", premultiplyAlpha: "none" };
  const [imagen, lab] = await Promise.all([
    bi ? createImageBitmap(new Blob([bi], { type: "image/png" }), opts) : null,
    createImageBitmap(new Blob([bl], { type: "image/png" }), opts),
  ]);
  const c = document.createElement("canvas");
  c.width = lab.width;
  c.height = lab.height;
  const cx = c.getContext("2d", { willReadFrequently: true });
  if (!cx) throw new ErrorVisor("lienzo", "El navegador no ofrece un lienzo 2D");
  cx.drawImage(lab, 0, 0);
  const rgba = cx.getImageData(0, 0, lab.width, lab.height).data;
  const etiquetas = new Uint8Array(lab.width * lab.height);
  for (let i = 0; i < etiquetas.length; i++) etiquetas[i] = rgba[i * 4];
  const d = di ?? dl;
  return { imagen, etiquetas, bytesEtiquetas: bl, derEtiquetas: dl, bytesImagen: bi, derImagen: di, ancho: d.ancho_corte,
    alto: d.alto_corte, der: d };
}

export function montar(raiz: HTMLElement): void {
  const urlCat = raiz.dataset.catalogo ?? "";
  const base = raiz.dataset.base ?? "";
  const aviso = el("p", { class: "bv-estado", role: "status" }, "Cargando el catálogo de bioimágenes…");
  raiz.replaceChildren(aviso);
  fetch(urlCat)
    .then((r) => {
      if (!r.ok) throw new ErrorVisor("catalogo_no_disponible", `El catálogo respondió HTTP ${r.status}`);
      return r.json() as Promise<Catalogo>;
    })
    .then((cat) => construir(raiz, cat, base))
    .catch((e: Error) => {
      aviso.className = "bv-estado bv-error";
      aviso.textContent = `No se pudo cargar el catálogo de bioimágenes (${(e as ErrorVisor).codigo ?? "error"}): ${e.message}`;
    });
}

function construir(raiz: HTMLElement, cat: Catalogo, base: string): void {
  // Laboratorio 7: la ficha de fiabilidad se carga aparte; si falla, la imagen y lo demás siguen igual.
  const fiab = panelFiabilidad(raiz.dataset.fiabilidad ?? "");
  incluidos = cat.construccion?.derivados_incluidos ?? null;
  const st: Estado = {
    cat, base, esp: null, eje: 0, corte: 0, opacidad: 0.45, zoom: 1, pan: [0, 0], verLm: true, regla: false, dif: null,
    puntos: [], tira: null, cache: new Map(),
  };

  // ── panel lateral: conjuntos, especímenes y registros sin imagen ──
  // Agrupados por conjunto, en el orden del catálogo: cada grupo dice de qué fuente y de qué tipo de dato es.
  const listaEsp = el("div", { class: "bv-grupos" });
  const grupos = new Map<string, HTMLUListElement>();
  for (const e of cat.especimenes) {
    let ul = grupos.get(e.conjunto);
    if (!ul) {
      ul = el("ul", { class: "bv-lista" });
      grupos.set(e.conjunto, ul);
      const n = cat.especimenes.filter((x) => x.conjunto === e.conjunto).length;
      const nombre = cat.conjuntos.find((c) => c.id === e.conjunto)?.nombre ?? e.conjunto;
      listaEsp.append(el("details", { class: "bv-grupo", open: "", "data-conjunto": e.conjunto },
        el("summary", {}, el("strong", {}, FUENTE[e.conjunto] ?? e.conjunto),
          el("span", { class: "bv-nota" }, ` · ${n} ${n === 1 ? "volumen" : "volúmenes"}`)),
        el("p", { class: "bv-nota bv-grupo-n" }, nombre), ul));
    }
    const b = el("button", { type: "button", class: "bv-esp", "data-id": e.id, "aria-pressed": "false" },
      el("span", { class: "bv-esp-n" }, e.id.replace(/^(qiu2021|musmorph|matula2021|lama)-/, "")),
      el("span", { class: "bv-esp-m" }, e.estadio));
    b.addEventListener("click", () => elegir(e.id));
    ul.append(el("li", {}, b));
  }
  const tablaConj = el("ul", { class: "bv-conj" });
  for (const c of cat.conjuntos) {
    tablaConj.append(el("li", {},
      el("span", { class: `bv-chip bv-${c.estado_visor}` }, ESTADO_TEXTO[c.estado_visor] ?? c.estado_visor),
      el("strong", {}, c.nombre), el("span", { class: "bv-nota" }, `${c.licencia}. ${c.nota}`)));
  }
  const h36 = el("ul", { class: "bv-h36" });
  for (const r of cat.registros_h36) {
    h36.append(el("li", {}, el("code", {}, r.id.replace("slice2-", "")),
      ` · sucesos con inicio: ${r.sucesos_con_inicio?.join(", ") || "ninguno"} · imagen: no descargada · `,
      el("a", { href: `https://doi.org/${r.doi}`, rel: "noopener", target: "_blank" }, r.doi)));
  }
  const lado = el("aside", { class: "bv-lado" },
    el("h2", {}, "Especímenes"), listaEsp,
    el("details", { class: "bv-det" }, el("summary", {}, `Estado de los ${cat.conjuntos.length} conjuntos`), tablaConj),
    el("details", { class: "bv-det" }, el("summary", {}, `H36: ${cat.registros_h36.length} embriones sin imágenes`),
      el("p", { class: "bv-nota" }, "SLICE-2 (Tribolium castaneum). H36 usó solo los tiempos de inicio de sucesos de " +
        "cada hoja de metadatos. Las imágenes están en Zenodo, no se descargaron ni se analizaron, y aquí no se " +
        "muestra ninguna miniatura."), h36));

  // ── controles ──
  const ejes = el("div", { class: "bv-seg", role: "group", "aria-label": "Eje del corte" });
  const botonesEje = ([0, 1, 2] as Eje[]).map((a) => {
    const b = el("button", { type: "button", "aria-pressed": "false" }, `Eje ${a}`);
    b.addEventListener("click", () => { st.eje = a; st.corte = 8; st.puntos = []; cargar(); });
    ejes.append(b);
    return b;
  });
  const rCorte = el("input", { type: "range", min: "0", max: "15", value: "8", id: "bv-corte" });
  const tCorte = el("output", { for: "bv-corte" });
  const rOpac = el("input", { type: "range", min: "0", max: "100", value: "45", id: "bv-opac" });
  const cLm = el("input", { type: "checkbox", id: "bv-lm", checked: "" });
  const tLm = el("span", { class: "bv-nota", id: "bv-lm-nota" });
  const bRegla = el("button", { type: "button", "aria-pressed": "false" }, "Regla");
  const bMas = el("button", { type: "button", "aria-label": "Acercar" }, "+");
  const bMenos = el("button", { type: "button", "aria-label": "Alejar" }, "−");
  const bAjustar = el("button", { type: "button" }, "Ajustar");
  const barra = el("div", { class: "bv-barra" },
    ejes,
    el("label", { for: "bv-corte" }, "Corte ", rCorte, " ", tCorte),
    el("label", { for: "bv-opac" }, "Etiquetas ", rOpac),
    el("span", { class: "bv-lmw" }, cLm, el("label", { for: "bv-lm" }, " Landmarks"), " ", tLm),
    el("div", { class: "bv-seg", role: "group", "aria-label": "Zoom y regla" }, bMenos, bMas, bAjustar, bRegla));

  const lienzo = el("canvas", { class: "bv-lienzo", tabindex: "0", role: "img", "aria-label": "Corte seleccionado" });
  const escena = el("div", { class: "bv-escena" }, lienzo);
  const lectura = el("p", { class: "bv-lectura", "aria-live": "polite" }, "Pase el puntero sobre la imagen.");
  const estado = el("p", { class: "bv-estado", role: "status" });
  const ficha = el("dl", { class: "bv-ficha" });
  // ── medir con el motor real (Python en Pyodide) ──
  const selEtq = el("select", { id: "bv-etq" });
  const bMedir = el("button", { type: "button", class: "bv-medir-b" }, "Medir con el motor");
  const estMotor = el("p", { class: "bv-estado", role: "status", id: "bv-motor-estado" });
  const res = el("div", { class: "bv-res", "aria-live": "polite" });
  const medir = el("section", { class: "bv-medir", "aria-labelledby": "bv-medir-t" },
    el("h2", { id: "bv-medir-t" }, "Medir con el motor"),
    el("p", { class: "bv-nota" }, "Las medidas las calcula el código Python de geovida (twod.measure_mask_2d y " +
      "demo_runs.morphometry_2d) en este navegador, con Pyodide, sobre la tira de etiquetas verificada. La primera vez " +
      "descarga unos 47 MiB. Es la medida de una etiqueta en un corte 2D: no es un volumen ni una medida anatómica validada."),
    el("div", { class: "bv-barra" }, el("label", { for: "bv-etq" }, "Etiqueta ", selEtq), bMedir), estMotor, res);
  // ── laboratorio 3: umbral automático frente a la segmentación manual ──
  const selSeg = el("select", { id: "bv-seg" },
    el("option", { value: "otsu" }, "Otsu"), el("option", { value: "smoothed_otsu" }, "Otsu tras suavizado gaussiano"));
  const bComparar = el("button", { type: "button", class: "bv-medir-b" }, "Comparar");
  const cDif = el("input", { type: "checkbox", id: "bv-dif", checked: "" }) as HTMLInputElement;
  const estComp = el("p", { class: "bv-estado", role: "status", id: "bv-comp-estado" });
  const resComp = el("div", { class: "bv-res", "aria-live": "polite" });
  const leyenda = el("p", { class: "bv-nota bv-leyenda" },
    el("span", { class: "bv-sw bv-sw-c" }), " coinciden · ",
    el("span", { class: "bv-sw bv-sw-a" }), " solo el umbral · ",
    el("span", { class: "bv-sw bv-sw-r" }), " solo la referencia manual");
  const comparar = el("section", { class: "bv-medir", "aria-labelledby": "bv-comp-t" },
    el("h2", { id: "bv-comp-t" }, "Comparar con un umbral automático"),
    el("p", { class: "bv-nota" }, "Laboratorio de segmentación. El motor aplica un segmentador preregistrado " +
      "(segment.segment) al corte de 8 bits publicado y lo compara con la segmentación manual del conjunto " +
      "(agreement.compare_masks): Dice, IoU, HD95 y ASSD. Solo se ofrece donde hay una referencia manual adecuada. " +
      "El umbral no es un modelo entrenado ni una anotación experta."),
    el("div", { class: "bv-barra" }, el("label", { for: "bv-seg" }, "Segmentador ", selSeg), bComparar,
      el("span", {}, cDif, el("label", { for: "bv-dif" }, " Ver diferencias"))),
    estComp, resComp);
  // ── laboratorios 1 y 2: perfil morfo-topológico 3D del espécimen con el eje de escala ──
  const bPerfil = el("button", { type: "button", class: "bv-medir-b", disabled: "" }, "Calcular el perfil 3D");
  const estPerfil = el("p", { class: "bv-estado", role: "status", id: "bv-perfil-estado" });
  const resPerfil = el("div", { class: "bv-res", "aria-live": "polite" });
  const perfil3d = el("section", { class: "bv-medir", "aria-labelledby": "bv-perfil-t" },
    el("h2", { id: "bv-perfil-t" }, "Perfil 3D del espécimen"),
    el("p", { class: "bv-nota" }, "Morfometría y topología de cada estructura en el volumen completo, medidas por el " +
      "motor (maskqc, scaleaxis y profile) en este navegador: volumen, superficie y β₀, β₁ y β₂ (componentes, túneles y cavidades) a la resolución " +
      "nativa y engrosada ×2 y ×4. Cada medida dice si es fiable según la regla fijada de antemano (τ = 10 %); una " +
      "medida no fiable se muestra igual, con su motivo."),
    el("div", { class: "bv-barra" }, bPerfil), estPerfil, resPerfil);
  const principal = el("div", { class: "bv-main" },
    el("p", { class: "bv-aviso" }, cat.aviso), barra, escena, lectura, estado, medir, comparar, perfil3d, fiab.seccion,
    el("h2", {}, "Ficha del espécimen"), ficha);
  const motor = new Motor(new URL("./motor.worker.js", import.meta.url).href, new URL("/engine/", location.href).href,
    (msg) => { estActivo.className = "bv-estado"; estActivo.textContent = msg; });
  // Las etapas de carga del motor se escriben en el panel que lo pidió (medir o comparar).
  let estActivo = estMotor;
  let claveEtq = "";
  function actualizarEtiquetas(): void {
    const t = st.tira;
    const e = st.esp;
    const clave = t && e ? `${e.id}:${st.eje}:${st.corte}` : "";
    if (clave === claveEtq) return;
    claveEtq = clave;
    selEtq.replaceChildren();
    bMedir.disabled = !t || !e;
    if (!t || !e) return;
    const vistos = new Set<number>();
    const off = st.corte * t.alto * t.ancho;
    for (let i = 0; i < t.alto * t.ancho; i++) { const v = t.etiquetas[off + i]; if (v) vistos.add(v); }
    for (const v of [...vistos].sort((a, b) => a - b)) {
      const et = e.etiquetas.find((x) => x.valor === v);
      const rechazada = et?.cabecera?.coincide === false;
      selEtq.append(el("option", { value: String(v) }, (et ? et.nombre : `Etiqueta ${v}`) + (rechazada ? " (cabecera rechazada)" : "")));
    }
    estadoMedir();
    if (!vistos.size) selEtq.append(el("option", { value: "" }, "Ninguna etiqueta en este corte"));
    if (!e.espaciado_vista_mm) {
      estMotor.className = "bv-estado";
      estMotor.textContent = "Sin escala física declarada en el archivo: el motor no mide este conjunto.";
    } else if (estMotor.textContent?.startsWith("Sin escala")) estMotor.textContent = "";
    actualizarComparar();
    actualizarPerfil();
  }
  /** Una máscara cuya cabecera no coincide con la de la imagen se dibuja, pero no se mide (ERRATA E34). */
  function estadoMedir(): void {
    const e = st.esp;
    const et = e?.etiquetas.find((x) => x.valor === Number(selEtq.value));
    const rechazada = et?.cabecera?.coincide === false;
    bMedir.disabled = !st.tira || !e || !selEtq.value || !e.espaciado_vista_mm || rechazada;
    if (rechazada) {
      estMotor.className = "bv-estado";
      estMotor.textContent = `No se mide «${et.nombre}»: la cabecera de la máscara no coincide con la de la imagen ` +
        `(${et.cabecera?.motivo ?? ""}). Se dibuja como se publicó, sin corregir.`;
    } else if (estMotor.textContent?.startsWith("No se mide")) estMotor.textContent = "";
  }
  selEtq.addEventListener("change", estadoMedir);
  function actualizarComparar(): void {
    const t = st.tira;
    const e = st.esp;
    const c = e?.comparacion_umbral;
    const motivo = !e || !t ? ""
      : !t.bytesImagen ? "Solo etiquetas: no hay imagen publicada que umbralizar, así que no hay nada que comparar."
      : !c && e.comparacion_umbral_motivo ? `No se compara. ${e.comparacion_umbral_motivo}`
      : !c && e.etiquetas.some((x) => x.origen === "propagada") ? "Las etiquetas de este conjunto se propagaron desde " +
        "un atlas por registro: no son una anotación experta de este espécimen ni una referencia adecuada para un umbral."
      : !c ? "Este conjunto no tiene una segmentación manual adecuada como referencia para un umbral automático."
      : !e.espaciado_vista_mm ? "Sin escala física declarada: las distancias de superficie no tendrían unidad." : "";
    bComparar.disabled = !!motivo || !e || !t;
    selSeg.disabled = bComparar.disabled;
    if (motivo) { estComp.className = "bv-estado"; estComp.textContent = motivo; }
    else if (c && !estComp.textContent?.startsWith("Calcul") && !resComp.childElementCount)
      estComp.textContent = `Referencia: ${c.nombre}. ${c.nota}`;
  }
  let perfilDe = "";
  function actualizarPerfil(): void {
    const e = st.esp;
    if (!e || perfilDe === e.id) return;
    perfilDe = e.id;
    resPerfil.replaceChildren();
    const vol = e.derivados.find((d) => d.tipo === "volumen_bits");
    const motivo = e.perfil_3d && vol && !e.perfil_3d.estructuras.length ? "Ninguna estructura pasó la comprobación de " +
      "cabeceras: no hay nada que medir." : !e.perfil_3d || !vol ? "Para este conjunto no se publica el volumen completo de sus máscaras " +
      "manuales; el perfil 3D está solo en Qiu 2021." : !e.espaciado_mm ? "Sin vóxel declarado: no hay volumen en mm³." : "";
    bPerfil.disabled = !!motivo || incluidos === 0;
    estPerfil.className = "bv-estado";
    estPerfil.textContent = motivo || (incluidos === 0 ? "Esta construcción no incluye los derivados (derivado_no_generado)."
      : `${e.perfil_3d?.nota ?? ""} Volumen ${vol?.cortes} × ${vol?.alto_corte} × ${vol?.ancho_corte} vóxeles.` +
        (e.perfil_3d?.excluidas ?? []).map((x) => ` No se mide «${x.nombre}»: ${x.motivo}.`).join(""));
  }
  bPerfil.addEventListener("click", () => {
    const e = st.esp;
    const vol = e?.derivados.find((d) => d.tipo === "volumen_bits");
    if (!e || !e.perfil_3d || !vol || !e.espaciado_mm) return;
    const id = e.id;
    bPerfil.disabled = true;
    estPerfil.className = "bv-estado";
    estPerfil.textContent = "Descargando el volumen y comprobando su huella…";
    estActivo = estPerfil;
    const origen = e.etiquetas.some((x) => x.origen === "propagada") ? "propagada" : "manual";
    bajar(st.base + vol.archivo, vol.sha256)
      .then((buf) => motor.ejecutar("3d.perfil", {
        especimen: e.id, especie: e.especie, estadio: e.estadio, modalidad_perfil: e.modalidad, origen_etiqueta: origen,
        forma: [vol.cortes, vol.alto_corte, vol.ancho_corte], voxel_mm: e.espaciado_mm, sha256_tira: vol.sha256,
        estructuras: e.perfil_3d!.estructuras.map((s) => ({ id: s.id, bit: s.bit })),
      }, buf))
      .then((r) => {
        if (st.esp?.id !== id) return;
        estPerfil.textContent = `Calculado en ${Math.round(r.ms / 100) / 10} s.`;
        mostrarPerfil(r, e);
      })
      .catch((err: Error) => {
        estPerfil.className = "bv-estado bv-error";
        estPerfil.textContent = `No se pudo calcular el perfil (${(err as ErrorVisor).codigo ?? "motor_no_disponible"}): ${err.message}`;
      })
      .finally(() => { bPerfil.disabled = false; });
  });
  function mostrarPerfil(r: Registro & { ms: number }, e: Especimen): void {
    const rec = r.record;
    if (rec.status !== "ok") {
      resPerfil.replaceChildren(el("p", { class: "bv-estado bv-error" },
        `Entrada rechazada por el motor (${rec.status}): ${(rec.errors ?? []).join("; ")}`));
      return;
    }
    type Medida = { valor: number | number[] | null; fiable: boolean; motivo: string | null; deriva_x2?: number | null };
    type Nivel = { k: number; volumen_mm3: number; superficie_mm2: number; betti_26_6: number[] };
    const out = rec.result as { perfil: { estructuras: Record<string, Record<string, Medida>>;
      derivados: Record<string, Medida>; fraccion_fiable: number };
      escala: Record<string, Nivel[]>;
      adyacencia: Record<string, { betti_6_26: number[]; estable_en_adyacencia: boolean }> };
    const f = (x: number | null | undefined, d = 3): string => (typeof x === "number" && Number.isFinite(x) ? x.toFixed(d) : "—");
    const veredicto = (m: Medida): string => (m.fiable ? "fiable" : `no fiable: ${m.motivo ?? ""}`);
    const tablas = e.perfil_3d!.estructuras.map((s) => {
      const m = out.perfil.estructuras[s.id];
      const niv = out.escala[s.id];
      const ady = out.adyacencia[s.id];
      const filas: [string, string][] = [
        ["Volumen", `${f(m.volumen_mm3.valor as number)} mm³ · ${veredicto(m.volumen_mm3)}`],
        ["Superficie", `${f(m.superficie_mm2.valor as number)} mm² · ${veredicto(m.superficie_mm2)}`],
        ["β₀ · β₁ · β₂ (26/6)", `${(m.betti_26_6.valor as number[]).join(" · ")} · ${veredicto(m.betti_26_6)}`],
        ["β₀ · β₁ · β₂ (6/26)", `${ady.betti_6_26.join(" · ")} · ${ady.estable_en_adyacencia ? "igual" : "distinta"} con la otra adyacencia`],
        ...niv.map((n): [string, string] => [n.k === 1 ? "Resolución nativa" : `Engrosada ×${n.k}`,
          `${f(n.volumen_mm3)} mm³ · ${f(n.superficie_mm2)} mm² · β ${n.betti_26_6.join(" · ")}`]),
      ];
      return el("table", { class: "bv-tabla" },
        el("caption", {}, `${s.nombre}: resultado del motor geovida sobre la segmentación manual del conjunto.`),
        el("tbody", {}, ...filas.map(([k, v]) => el("tr", {}, el("th", { scope: "row" }, k), el("td", {}, v)))));
    });
    const der = Object.entries(out.perfil.derivados).map(([k, m]) =>
      el("p", { class: "bv-nota" }, `${k.replace(/_/g, " ")}: ${m.fiable ? f(m.valor as number, 4) : "no se calcula"} (${veredicto(m)}).`));
    const cod = Object.entries(rec.version ?? {}).map(([k, v]) => `${k} ${String(v).slice(0, 10)}`).join(" · ");
    resPerfil.replaceChildren(...tablas, ...der,
      el("p", { class: "bv-nota" }, `Medidas fiables: ${Math.round(100 * out.perfil.fraccion_fiable)} %. La deriva es ` +
        "|ln(M×2 / M nativa)|; la topología solo es fiable si no cambia con la adyacencia ni al engrosar ×2."),
      el("p", { class: "bv-nota" }, rec.alcance ?? ""),
      el("details", { class: "bv-det" }, el("summary", {}, `Registro ${rec.id ?? ""}`),
        el("p", { class: "bv-nota" }, `Huella del volumen ${String(rec.input?.sha256 ?? "").slice(0, 16)}… · código: ${cod}`),
        el("pre", { class: "bv-json" }, JSON.stringify(rec, null, 1))));
  }
  const claveCorte = (): string => (st.esp && st.tira ? `${st.esp.id}:${st.eje}:${st.corte}` : "");
  cDif.addEventListener("change", () => dibujar());
  bComparar.addEventListener("click", () => {
    const t = st.tira;
    const e = st.esp;
    const c = e?.comparacion_umbral;
    if (!t || !e || !c || !t.bytesImagen || !t.derImagen || !e.espaciado_vista_mm) return;
    const [ef, ec] = ejesDelPlano(st.eje);
    const bi = new Uint8Array(t.bytesImagen);
    const bl = new Uint8Array(t.bytesEtiquetas);
    const datos = new Uint8Array(bi.length + bl.length);
    datos.set(bi, 0);
    datos.set(bl, bi.length);
    const params = {
      especimen: e.id, eje: st.eje, indice_original: t.der.indice_original[st.corte], origen_etiqueta: "manual",
      referencia: c.referencia, segmentador: selSeg.value, alto: t.alto, ancho: t.ancho, fila0: st.corte * t.alto,
      pixel_mm_filas: e.espaciado_vista_mm[ef], pixel_mm_columnas: e.espaciado_vista_mm[ec],
      bytes_imagen: bi.length, sha256_imagen: t.derImagen.sha256, sha256_tira: t.derEtiquetas.sha256,
    };
    const clave = claveCorte();
    const contexto = `${e.id} · eje ${st.eje} · índice ${params.indice_original} del original · ${selSeg.selectedOptions[0]?.textContent ?? ""}`;
    bComparar.disabled = true;
    estComp.className = "bv-estado";
    estComp.textContent = "Calculando con el motor…";
    estActivo = estComp;
    motor.ejecutar("2d.comparar", params, datos.buffer)
      .then((r) => {
        estComp.textContent = `Calculado en ${Math.round(r.ms)} ms. Referencia: ${c.nombre}.`;
        const v = r.view as { automatica?: { b64: string; h: number; w: number } };
        if (r.record.status === "ok" && v.automatica) {
          const bin = atob(v.automatica.b64);
          const auto = new Uint8Array(bin.length);
          for (let i = 0; i < bin.length; i++) auto[i] = bin.charCodeAt(i) ? 1 : 0;
          st.dif = { clave, auto, referencia: c.referencia };
        }
        mostrarComparacion(r, contexto);
        dibujar();
      })
      .catch((err: Error) => { estComp.className = "bv-estado bv-error"; estComp.textContent = `El motor no pudo comparar (motor_no_disponible): ${err.message}`; })
      .finally(() => { bComparar.disabled = false; });
  });
  function mostrarComparacion(r: Registro & { ms: number }, contexto: string): void {
    const rec = r.record;
    if (rec.status !== "ok") {
      resComp.replaceChildren(el("p", { class: "bv-estado bv-error" },
        `Entrada rechazada por el motor (${rec.status}): ${(rec.errors ?? []).join("; ")}`));
      return;
    }
    const out = rec.result as { metricas: Record<string, number | null>;
      pixeles: { coinciden: number; solo_automatica: number; solo_referencia: number } };
    const m = out.metricas;
    const f = (x: number | null | undefined, d = 3): string => (typeof x === "number" && Number.isFinite(x) ? x.toFixed(d) : "— (máscara vacía)");
    const filas: [string, string][] = [
      ["Dice", f(m.dice)],
      ["IoU (Jaccard)", f(m.iou)],
      ["HD95, superficies juntas", `${f(m.hd95_pooled)} mm`],
      ["HD95, el mayor de los dos sentidos", `${f(m.hd95_max)} mm`],
      ["ASSD", `${f(m.assd)} mm`],
      ["Área del umbral · de la referencia", `${f(m.size_a, 4)} · ${f(m.size_b, 4)} mm²`],
      ["Diferencia relativa de área", typeof m.size_diff_rel === "number" ? `${(100 * m.size_diff_rel).toFixed(1)} %` : "—"],
      ["Píxeles: coinciden · solo umbral · solo referencia",
        `${out.pixeles.coinciden} · ${out.pixeles.solo_automatica} · ${out.pixeles.solo_referencia}`],
    ];
    const cod = Object.entries(rec.version ?? {}).map(([k, v]) => `${k} ${String(v).slice(0, 10)}`).join(" · ");
    resComp.replaceChildren(
      el("table", { class: "bv-tabla" },
        el("caption", {}, `Acuerdo del umbral automático con la segmentación manual del conjunto (referencia). ${contexto}.`),
        el("tbody", {}, ...filas.map(([k, v]) => el("tr", {}, el("th", { scope: "row" }, k), el("td", {}, v))))),
      leyenda,
      el("p", { class: "bv-nota" }, "Un corte no describe el volumen, y el umbral se aplica a la imagen con ventana de 8 " +
        "bits, no a las intensidades originales. Convenciones de las métricas: docstring de geovida.agreement."),
      el("p", { class: "bv-nota" }, rec.alcance ?? ""),
      el("details", { class: "bv-det" }, el("summary", {}, `Registro ${rec.id ?? ""}`),
        el("p", { class: "bv-nota" }, `Huellas de la entrada ${String(rec.input?.sha256_imagen ?? "").slice(0, 12)}… y ${String(rec.input?.sha256 ?? "").slice(0, 12)}… · código: ${cod}`),
        el("pre", { class: "bv-json" }, JSON.stringify(rec, null, 1))));
  }
  bMedir.addEventListener("click", () => {
    const t = st.tira;
    const e = st.esp;
    if (!t || !e || !selEtq.value || !e.espaciado_vista_mm) return;
    const valor = Number(selEtq.value);
    const et = e.etiquetas.find((x) => x.valor === valor);
    if (et?.cabecera?.coincide === false) return;
    const [ef, ec] = ejesDelPlano(st.eje);
    const params = {
      especimen: e.id, eje: st.eje, indice_original: t.der.indice_original[st.corte], etiqueta: valor,
      origen_etiqueta: et?.origen ?? "", alto: t.alto, ancho: t.ancho, fila0: st.corte * t.alto,
      pixel_mm_filas: e.espaciado_vista_mm[ef], pixel_mm_columnas: e.espaciado_vista_mm[ec],
      sha256_tira: t.derEtiquetas.sha256,
    };
    const contexto = `${e.id} · eje ${st.eje} · índice ${params.indice_original} del original · ${et?.nombre ?? "etiqueta " + valor}`;
    bMedir.disabled = true;
    estMotor.className = "bv-estado";
    estMotor.textContent = "Cargando el motor…";
    estActivo = estMotor;
    motor.ejecutar("2d.corte", params, t.bytesEtiquetas.slice(0))
      .then((r) => { estMotor.textContent = `Calculado en ${Math.round(r.ms)} ms.`; mostrarResultado(r, contexto, et?.origen ?? ""); })
      .catch((err: Error) => { estMotor.className = "bv-estado bv-error"; estMotor.textContent = `El motor no pudo medir (motor_no_disponible): ${err.message}`; })
      .finally(() => { bMedir.disabled = false; });
  });
  function mostrarResultado(r: Registro & { ms: number }, contexto: string, origen: string): void {
    const rec = r.record;
    if (rec.status !== "ok") {
      res.replaceChildren(el("p", { class: "bv-estado bv-error" },
        `Entrada rechazada por el motor (${rec.status}): ${(rec.errors ?? []).join("; ")}`));
      return;
    }
    const out = rec.result as { n_pixeles: number; topologia_depende_de_la_conectividad: boolean;
      mascara_completa: Record<string, number>; componente_mayor: Record<string, number> };
    const m = out.mascara_completa;
    const c = out.componente_mayor;
    const f = (x: number, d = 3): string => (Number.isFinite(x) ? x.toFixed(d) : "—");
    const filas: [string, string][] = [
      ["Píxeles", String(out.n_pixeles)],
      ["Área (máscara completa)", `${f(m.area, 4)} mm²`],
      ["Perímetro de Crofton (máscara completa)", `${f(m.perim_crofton)} mm`],
      ["β₀ · β₁ · χ (conectividad 8)", `${m.b0} · ${m.b1} · ${m.chi_8}`],
      ["β₀ · β₁ · χ (conectividad 4)", `${m.b0_4} · ${m.b1_4} · ${m.chi_4}`],
      ["Componente mayor: área", `${f(c.area_mm2, 4)} mm²`],
      ["Componente mayor: circularidad · solidez", `${f(c.circularidad)} · ${f(c.solidez)}`],
      ["Componente mayor: ejes de la elipse", `${f(c.eje_mayor_mm)} × ${f(c.eje_menor_mm)} mm`],
    ];
    const tabla = el("table", { class: "bv-tabla" },
      el("caption", {}, `Resultado del motor geovida sobre una ${origen === "manual" ? "segmentación manual del conjunto" :
        "etiqueta propagada por registro, no una anotación experta"}. ${contexto}.`),
      el("tbody", {}, ...filas.map(([k, v]) => el("tr", {}, el("th", { scope: "row" }, k), el("td", {}, v)))));
    const avisos: string[] = [];
    if (out.topologia_depende_de_la_conectividad) avisos.push("β₀ y β₁ cambian con la conectividad: la topología de este corte depende de la convención elegida.");
    avisos.push(rec.alcance ?? "");
    const cod = Object.entries(rec.version ?? {}).map(([k, v]) => `${k} ${String(v).slice(0, 10)}`).join(" · ");
    res.replaceChildren(tabla, ...avisos.filter(Boolean).map((a) => el("p", { class: "bv-nota" }, a)),
      el("details", { class: "bv-det" }, el("summary", {}, `Registro ${rec.id ?? ""}`),
        el("p", { class: "bv-nota" }, `Huella de la entrada ${String(rec.input?.sha256 ?? "").slice(0, 16)}… · código: ${cod}`),
        el("pre", { class: "bv-json" }, JSON.stringify(rec, null, 1))));
  }
  raiz.replaceChildren(el("div", { class: "bv" }, lado, principal));

  // ── interacción ──
  rCorte.addEventListener("input", () => { st.corte = Number(rCorte.value); st.puntos = []; dibujar(); });
  rOpac.addEventListener("input", () => { st.opacidad = Number(rOpac.value) / 100; dibujar(); });
  cLm.addEventListener("change", () => { st.verLm = cLm.checked; dibujar(); });
  bRegla.addEventListener("click", () => {
    st.regla = !st.regla; st.puntos = [];
    bRegla.setAttribute("aria-pressed", String(st.regla));
    escena.classList.toggle("bv-modo-regla", st.regla);
    dibujar();
  });
  const zoomA = (z: number): void => { st.zoom = Math.min(16, Math.max(1, z)); if (st.zoom === 1) st.pan = [0, 0]; dibujar(); };
  bMas.addEventListener("click", () => zoomA(st.zoom * 1.5));
  bMenos.addEventListener("click", () => zoomA(st.zoom / 1.5));
  bAjustar.addEventListener("click", () => { st.pan = [0, 0]; zoomA(1); });
  lienzo.addEventListener("wheel", (ev) => { ev.preventDefault(); zoomA(st.zoom * (ev.deltaY < 0 ? 1.2 : 1 / 1.2)); }, { passive: false });
  lienzo.addEventListener("keydown", (ev) => {
    const max = (st.tira?.der.cortes ?? 1) - 1;
    if (ev.key === "ArrowUp" || ev.key === "PageUp") st.corte = Math.min(max, st.corte + 1);
    else if (ev.key === "ArrowDown" || ev.key === "PageDown") st.corte = Math.max(0, st.corte - 1);
    else if (ev.key === "+" || ev.key === "=") return zoomA(st.zoom * 1.5);
    else if (ev.key === "-") return zoomA(st.zoom / 1.5);
    else return;
    ev.preventDefault();
    rCorte.value = String(st.corte);
    st.puntos = [];
    dibujar();
  });
  let arrastre: [number, number] | null = null;
  lienzo.addEventListener("pointerdown", (ev) => {
    if (st.regla) {
      const p = aPixel(ev);
      if (p) { st.puntos = st.puntos.length >= 2 ? [p] : [...st.puntos, p]; dibujar(); }
    } else if (st.zoom > 1) {
      arrastre = [ev.clientX, ev.clientY];
      lienzo.setPointerCapture(ev.pointerId);
    }
  });
  lienzo.addEventListener("pointerup", () => { arrastre = null; });
  lienzo.addEventListener("pointermove", (ev) => {
    if (arrastre) {
      st.pan = [st.pan[0] + ev.clientX - arrastre[0], st.pan[1] + ev.clientY - arrastre[1]];
      arrastre = [ev.clientX, ev.clientY];
      dibujar();
    }
    leer(ev);
  });
  new ResizeObserver(() => dibujar()).observe(escena);
  addEventListener("hashchange", () => {
    const id = decodeURIComponent(location.hash.slice(1));
    if (id && id !== st.esp?.id && cat.especimenes.some((e) => e.id === id)) elegir(id);
  });

  // ── geometría de la vista ──
  function transformacion(): { s: number; sx: number; sy: number; ox: number; oy: number } | null {
    const t = st.tira;
    if (!t || !st.esp) return null;
    const [ef, ec] = ejesDelPlano(st.eje);
    const ev = st.esp.espaciado_vista_mm ?? [1, 1, 1];   // sin escala: rejilla de vóxeles, aspecto 1
    const m = Math.min(ev[ef], ev[ec]);
    const ax = ev[ec] / m;
    const ay = ev[ef] / m;
    const W = lienzo.width;
    const H = lienzo.height;
    const s = Math.min(W / (t.ancho * ax), H / (t.alto * ay)) * st.zoom;
    const dpr = devicePixelRatio || 1;
    return { s, sx: s * ax, sy: s * ay, ox: (W - t.ancho * s * ax) / 2 + st.pan[0] * dpr, oy: (H - t.alto * s * ay) / 2 + st.pan[1] * dpr };
  }

  function aPixel(ev: PointerEvent): [number, number] | null {
    const tr = transformacion();
    const t = st.tira;
    if (!tr || !t) return null;
    const r = lienzo.getBoundingClientRect();
    const dpr = devicePixelRatio || 1;
    const col = ((ev.clientX - r.left) * dpr - tr.ox) / tr.sx;
    const fila = ((ev.clientY - r.top) * dpr - tr.oy) / tr.sy;
    if (col < 0 || fila < 0 || col >= t.ancho || fila >= t.alto) return null;
    return [fila, col];
  }

  function leer(ev: PointerEvent): void {
    const p = aPixel(ev);
    const t = st.tira;
    const e = st.esp;
    if (!p || !t || !e) return;
    const [fila, col] = [Math.floor(p[0]), Math.floor(p[1])];
    const pOrig = t.der.indice_original[st.corte];
    const vox = voxelOriginal(st.eje, pOrig, fila, col, e.paso_vista);
    const pos = e.espaciado_mm ? mm(vox, e.espaciado_mm) : null;
    const v = t.etiquetas[(st.corte * t.alto + fila) * t.ancho + col];
    const et = e.etiquetas.find((x) => x.valor === v);
    lectura.textContent = `Vóxel (${vox.join(", ")}) · ` +
      (pos ? `${pos.map((x) => x.toFixed(3)).join(", ")} mm desde el vóxel (0, 0, 0)` : "sin escala física declarada") +
      ` · ${et ? `${et.nombre} (${ORIGEN_TEXTO[et.origen] ?? et.origen})` : "sin etiqueta"}`;
  }

  // ── dibujo ──
  const capa = document.createElement("canvas");
  function dibujar(): void {
    const dpr = devicePixelRatio || 1;
    const W = Math.max(1, Math.round(escena.clientWidth * dpr));
    const H = Math.max(1, Math.round(escena.clientHeight * dpr));
    if (lienzo.width !== W || lienzo.height !== H) { lienzo.width = W; lienzo.height = H; }
    const cx = lienzo.getContext("2d");
    const t = st.tira;
    const e = st.esp;
    const tr = transformacion();
    if (!cx) return;
    cx.clearRect(0, 0, W, H);
    if (!t || !e || !tr) return;
    const nCortes = t.der.cortes;
    st.corte = Math.min(st.corte, nCortes - 1);
    rCorte.max = String(nCortes - 1);
    const pOrig = t.der.indice_original[st.corte];
    tCorte.textContent = `${st.corte + 1} de ${nCortes} (índice ${pOrig} del original)`;
    cx.imageSmoothingEnabled = false;
    const dw = t.ancho * tr.sx;
    const dh = t.alto * tr.sy;
    if (t.imagen) cx.drawImage(t.imagen, 0, st.corte * t.alto, t.ancho, t.alto, tr.ox, tr.oy, dw, dh);
    else { cx.fillStyle = "#111"; cx.fillRect(tr.ox, tr.oy, dw, dh); }   // fondo neutro: no hay imagen que mostrar
    const opacidad = t.imagen ? st.opacidad : 1;
    rOpac.disabled = !t.imagen;
    if (opacidad > 0) {
      capa.width = t.ancho;
      capa.height = t.alto;
      const c2 = capa.getContext("2d");
      if (c2) {
        const img = c2.createImageData(t.ancho, t.alto);
        const off = st.corte * t.alto * t.ancho;
        const a = Math.round(opacidad * 255);
        const dif = st.dif && cDif.checked && st.dif.clave === claveCorte() ? st.dif : null;
        for (let i = 0; i < t.ancho * t.alto; i++) {
          const v = t.etiquetas[off + i];
          if (dif) {
            const enRef = dif.referencia.includes(v);
            const enAuto = dif.auto[i] === 1;
            if (!enRef && !enAuto) continue;
            const [r, g, b] = enRef && enAuto ? DIF.coinciden : enAuto ? DIF.auto : DIF.ref;
            img.data.set([r, g, b, a], i * 4);
            continue;
          }
          if (!v) continue;
          const [r, g, b] = colorEtiqueta(v);
          img.data.set([r, g, b, a], i * 4);
        }
        c2.putImageData(img, 0, 0);
        cx.drawImage(capa, tr.ox, tr.oy, dw, dh);
      }
    }
    const lm = e.landmarks;
    let nLm = 0;
    if (lm && lm.superponer && lm.vista_ijk && st.verLm) {
      const pts = landmarksEnCorte(lm.vista_ijk, st.eje, pOrig / e.paso_vista);
      nLm = pts.length;
      cx.lineWidth = Math.max(1, dpr);
      for (const q of pts) {
        const x = tr.ox + (q.col + 0.5) * tr.sx;
        const y = tr.oy + (q.fila + 0.5) * tr.sy;
        cx.strokeStyle = "rgba(255,255,255,.95)";
        cx.fillStyle = "rgba(230,60,90,.9)";
        cx.beginPath();
        cx.arc(x, y, 3.2 * dpr, 0, Math.PI * 2);
        cx.fill();
        cx.stroke();
      }
    }
    if (st.regla && st.puntos.length) {
      cx.strokeStyle = "#ffd24a";
      cx.fillStyle = "#ffd24a";
      cx.lineWidth = 2 * dpr;
      const xy = st.puntos.map((q) => [tr.ox + q[1] * tr.sx, tr.oy + q[0] * tr.sy] as const);
      cx.beginPath();
      xy.forEach(([x, y], i) => (i ? cx.lineTo(x, y) : cx.moveTo(x, y)));
      cx.stroke();
      for (const [x, y] of xy) { cx.beginPath(); cx.arc(x, y, 3 * dpr, 0, Math.PI * 2); cx.fill(); }
    }
    // texto accesible y estado de la regla y de los landmarks
    bRegla.disabled = !e.espaciado_vista_mm;
    if (!e.espaciado_vista_mm && st.regla) { st.regla = false; st.puntos = []; bRegla.setAttribute("aria-pressed", "false"); escena.classList.remove("bv-modo-regla"); }
    const regla = st.regla && e.espaciado_vista_mm
      ? st.puntos.length === 2
        ? `Distancia en el plano: ${distanciaMm(st.eje, st.puntos[0], st.puntos[1], e.espaciado_vista_mm).toFixed(3)} mm (espaciado de la ficha; no es una medida anatómica validada).`
        : "Regla activa: pulse dos puntos de la imagen."
      : "";
    const malas = e.etiquetas.filter((x) => x.cabecera?.coincide === false);
    const avisoCab = malas.length ? `Aviso: ${malas.map((x) => `«${x.nombre}»`).join(" y ")} no coincide con la cabecera ` +
      `de la imagen (${malas[0].cabecera?.motivo ?? ""}). Se dibuja tal como se publicó, sin corregir, y no se mide.` : "";
    estado.textContent = regla || [t.imagen ? "" : "Solo etiquetas: la imagen original no se descargó y no se " +
      "dibuja nada en su lugar." + (e.muestra === "atlas_poblacion" ? " Atlas promedio de población: no es un embrión concreto." : ""),
    avisoCab].filter(Boolean).join(" ");
    actualizarEtiquetas();
    estado.className = "bv-estado";
    tLm.textContent = !lm ? "Este conjunto no tiene landmarks."
      : !lm.superponer ? `No se superponen: ${(lm.alineacion.fraccion * 100).toFixed(1)} % a ≤ 0,23 mm del tejido; el criterio pide ≥ 95 %.`
      : `${nLm} de ${lm.n} en este corte (±1 vóxel), propagados por registro.`;
    cLm.disabled = !lm || !lm.superponer;
    lienzo.setAttribute("aria-label",
      `${e.modalidad}, ${e.id}, eje ${st.eje}, corte ${st.corte + 1} de ${nCortes}, ` +
      (t.imagen ? `con etiquetas al ${Math.round(st.opacidad * 100)} %` : "solo etiquetas, sin imagen"));
  }

  function cargar(): void {
    const e = st.esp;
    if (!e) return;
    botonesEje.forEach((b, i) => b.setAttribute("aria-pressed", String(i === st.eje)));
    rCorte.value = String(st.corte);
    const clave = `${e.id}:${st.eje}`;
    let p = st.cache.get(clave);
    if (!p) { p = cargarTira(st.base, e, st.eje); st.cache.set(clave, p); }
    estado.className = "bv-estado";
    estado.textContent = "Cargando y verificando las huellas SHA-256…";
    st.tira = null;
    dibujar();
    p.then((t) => {
      if (st.esp !== e || t.der.eje !== st.eje) return;
      st.tira = t;
      dibujar();
    }).catch((err: ErrorVisor) => {
      st.cache.delete(clave);
      estado.className = "bv-estado bv-error";
      estado.textContent = `Imagen no disponible (${err.codigo ?? "error"}): ${err.message}. La ficha sigue visible.`;
    });
  }

  function rellenarFicha(e: Especimen): void {
    const conj = cat.conjuntos.find((c) => c.id === e.conjunto);
    const filas: [string, Node | string][] = [
      ["Conjunto", conj ? conj.nombre : e.conjunto],
      ["Especie · estadio", `${e.especie} · ${e.estadio} (${e.estadio_nota})`],
      ...(e.genotipo ? [["Genotipo", e.genotipo] as [string, string]] : []),
      ["Modalidad", e.modalidad],
      ["Licencia", el("span", {}, `${e.licencia} · ${e.atribucion} · `,
        el("a", { href: `https://doi.org/${e.doi}`, rel: "noopener", target: "_blank" }, e.doi))],
      ["Forma del volumen", e.forma.join(" × ") + " vóxeles"],
      ...(e.muestra === "atlas_poblacion" ? [["Tipo", "Atlas promedio de población: no es un espécimen ni un embrión concreto"] as [string, string]] : []),
      ["Imagen", e.imagen ? "No descargada: este conjunto se usa solo por sus etiquetas, y no se muestra ninguna imagen en su lugar" : "Incluida"],
      ["Espaciado", e.espaciado_mm ? `${e.espaciado_mm.map((x) => x.toFixed(4)).join(" × ")} mm. ${e.espaciado_origen}` : `No declarado. ${e.espaciado_origen}`],
      ["Vista", `Paso ${e.paso_vista} sin interpolación` +
        (e.espaciado_vista_mm ? ` (${e.espaciado_vista_mm.map((x) => x.toFixed(3)).join(" × ")} mm). ` : " (sin escala física). ") +
        (e.ventana ? `Ventana de intensidad: percentiles ${e.ventana.percentiles.join("–")}. ` : "") + e.ejes],
      ["Segmentación", e.etiquetas.length === 0 ? "Ninguna" :
        `${e.etiquetas.length} etiquetas. ${e.etiquetas[0].nota}` +
        (e.recuperacion_etiquetas ? ` Recuperación de etiquetas: regla «${e.recuperacion_etiquetas.regla}», ` +
          `${(e.recuperacion_etiquetas.fraccion_mezclados * 100).toFixed(2)} % de vóxeles mezclados (${e.recuperacion_etiquetas.referencia}).` : "")],
      ["Landmarks", !e.landmarks ? "No tiene" :
        `${e.landmarks.n}. ${e.landmarks.nota}. Alineación: ${(e.landmarks.alineacion.fraccion * 100).toFixed(1)} %, ` +
        `${e.landmarks.alineacion.criterio}: ${e.landmarks.alineacion.cumple ? "cumple" : "no cumple, no se superponen"}.`],
      ["Originales", el("ul", { class: "bv-hash" }, ...e.original.map((o) =>
        el("li", {}, el("code", {}, o.archivo), ` · ${(o.bytes / 1e6).toFixed(1)} MB · SHA-256 `, el("code", { title: o.sha256 }, o.sha256.slice(0, 16) + "…"))))],
      ["Generado", `${cat.generado} con ${cat.generador.script} (blob ${cat.generador.blob.slice(0, 10)}…)`],
    ];
    ficha.replaceChildren(...filas.flatMap(([k, v]) => [el("dt", {}, k), el("dd", {}, v)]));
  }

  function elegir(id: string): void {
    const e = cat.especimenes.find((x) => x.id === id);
    if (!e) return;
    st.esp = e;
    st.corte = 8;
    st.zoom = 1;
    st.pan = [0, 0];
    st.puntos = [];
    listaEsp.querySelectorAll<HTMLButtonElement>(".bv-esp").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.id === id)));
    // Si el grupo del espécimen elegido estaba plegado (p. ej. al llegar por el enlace #id), se abre.
    const g = listaEsp.querySelector<HTMLDetailsElement>(`.bv-grupo[data-conjunto="${CSS.escape(e.conjunto)}"]`);
    if (g) g.open = true;
    if (location.hash.slice(1) !== id) history.replaceState(null, "", "#" + encodeURIComponent(id));
    rellenarFicha(e);
    fiab.mostrar(e.id);
    cargar();
  }

  const inicial = decodeURIComponent(location.hash.slice(1));
  elegir(cat.especimenes.some((e) => e.id === inicial) ? inicial : cat.especimenes[0].id);
}

const raiz = document.getElementById("bioviewer");
if (raiz) montar(raiz);
