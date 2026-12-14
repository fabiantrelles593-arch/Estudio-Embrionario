/** Descarga con huella: compartida por el visor de cortes y el visor volumétrico. */
import { hex } from "./geometria.js";

export class ErrorVisor extends Error {
  constructor(public codigo: string, mensaje: string) {
    super(mensaje);
  }
}

/** Pide `url` y comprueba que su SHA-256 es `sha` antes de devolver los bytes. */
export async function bajar(url: string, sha: string): Promise<ArrayBuffer> {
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
