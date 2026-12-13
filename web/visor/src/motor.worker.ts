/**
 * Worker del visor: carga Pyodide y el código publicado de `geovida` (`/engine/`), y ejecuta `weblab.execute`.
 *
 * Es un script clásico (usa `importScripts`), sin import ni export. Hace lo mismo que el worker del laboratorio, con
 * una diferencia: si un solo archivo del motor no coincide con la huella de git del manifiesto, se niega a ejecutar.
 * Aquí no se calcula nada: toda medida la hace Python.
 */

declare function importScripts(...urls: string[]): void;
declare function loadPyodide(opts: { indexURL: string }): Promise<Pyodide>;

interface Pyodide {
  version: string;
  FS: { mkdirTree(p: string): void; writeFile(p: string, d: Uint8Array): void };
  globals: { set(k: string, v: unknown): void };
  loadPackage(pkgs: string[]): Promise<void>;
  loadedPackages: Record<string, string>;
  runPython(code: string): string;
}

interface Manifiesto {
  version: string;
  pyodide: string;
  paquetes_pyodide: string[];
  operaciones: string[];
  archivos: Record<string, { git_blob_sha: string; bytes: number }>;
}

type Mensaje =
  | { type: "init"; base: string; pyodide: string }
  | { type: "run"; id: number; op: string; params: unknown; data: ArrayBuffer; filename?: string };

const enviar = (m: unknown): void => (self as unknown as { postMessage(x: unknown): void }).postMessage(m);
let py: Pyodide | null = null;

async function sha1Blob(buf: Uint8Array): Promise<string> {
  const cab = new TextEncoder().encode(`blob ${buf.length}\0`);
  const todo = new Uint8Array(cab.length + buf.length);
  todo.set(cab);
  todo.set(buf, cab.length);
  const h = await crypto.subtle.digest("SHA-1", todo);
  return Array.from(new Uint8Array(h), (b) => b.toString(16).padStart(2, "0")).join("");
}

async function iniciar(base: string, urlPyodide: string): Promise<void> {
  const man = (await (await fetch(base + "manifest.json", { cache: "no-cache" })).json()) as Manifiesto;
  if (!man.operaciones.includes("2d.corte")) throw new Error("el motor publicado no ofrece la operación 2d.corte");
  enviar({ type: "etapa", msg: "Descargando Pyodide…" });
  importScripts(urlPyodide + "pyodide.js");
  const p = await loadPyodide({ indexURL: urlPyodide });
  enviar({ type: "etapa", msg: `Descargando ${man.paquetes_pyodide.join(", ")}…` });
  await p.loadPackage(man.paquetes_pyodide);
  // loadPackage no falla si la red corta una descarga: lo comprobamos para no ejecutar con un entorno incompleto
  const cargados = new Set(Object.keys(p.loadedPackages).map((n) => n.toLowerCase()));   // «Pillow» frente a «pillow»
  const faltan = man.paquetes_pyodide.filter((n) => !cargados.has(n.toLowerCase()));
  if (faltan.length) throw new Error(`paquete_no_cargado: no se pudo descargar ${faltan.join(", ")}. Vuelva a cargar la página.`);
  enviar({ type: "etapa", msg: "Comprobando las huellas de git del código de GEOVIDA…" });
  const malos: string[] = [];
  for (const [rel, info] of Object.entries(man.archivos)) {
    const buf = new Uint8Array(await (await fetch(base + "geovida/" + rel, { cache: "no-cache" })).arrayBuffer());
    if ((await sha1Blob(buf)) !== info.git_blob_sha) malos.push(rel);
    const ruta = "/repo/src/geovida/" + rel;
    p.FS.mkdirTree(ruta.slice(0, ruta.lastIndexOf("/")));
    p.FS.writeFile(ruta, buf);
  }
  if (malos.length) throw new Error(`huella de git distinta en ${malos.join(", ")}: no se ejecuta`);
  const ent = p.runPython("import sys, json\nsys.path.insert(0, '/repo/src')\nfrom geovida import weblab\njson.dumps(weblab.environment())");
  py = p;
  enviar({ type: "listo", version: man.version, archivos: Object.keys(man.archivos).length, pyodide: p.version, entorno: JSON.parse(ent) });
}

function ejecutar(m: Extract<Mensaje, { type: "run" }>): void {
  if (!py) throw new Error("el motor no está cargado");
  const t0 = performance.now();
  py.globals.set("_op", m.op);
  py.globals.set("_params", JSON.stringify(m.params));
  py.globals.set("_data", new Uint8Array(m.data));
  py.globals.set("_fn", m.filename ?? "");   // el motor elige el lector por la extensión (.nrrd, .mha, .npy)
  const out = py.runPython("import json\nfrom geovida import weblab\n" +
    "json.dumps(weblab.execute(_op, _params, bytes(_data.to_py()), _fn or None), ensure_ascii=False, allow_nan=False)");
  enviar({ type: "resultado", id: m.id, json: out, ms: performance.now() - t0 });
}

self.onmessage = async (ev: MessageEvent<Mensaje>): Promise<void> => {
  const m = ev.data;
  try {
    if (m.type === "init") await iniciar(m.base, m.pyodide);
    else ejecutar(m);
  } catch (e) {
    enviar({ type: m.type === "init" ? "error_init" : "error", id: m.type === "run" ? m.id : undefined, msg: String((e as Error)?.message ?? e) });
  }
};
