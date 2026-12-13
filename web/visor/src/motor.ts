/** Cliente del worker del motor (motor.worker.js): carga a petición y ejecuta operaciones de `geovida.weblab`. */

export const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";

export interface Listo {
  version: string;
  archivos: number;
  pyodide: string;
  entorno: Record<string, string>;
}

export interface Registro {
  record: {
    id?: string;
    module?: string;
    status: string;
    errors?: string[];
    input?: Record<string, unknown>;
    params?: Record<string, unknown>;
    result?: Record<string, unknown>;
    version?: Record<string, string>;
    alcance?: string;
  };
  view: Record<string, unknown>;
}

export class Motor {
  private worker: Worker | null = null;
  private listo: Promise<Listo> | null = null;
  private siguiente = 1;
  private pendientes = new Map<number, { ok: (r: Registro & { ms: number }) => void; ko: (e: Error) => void }>();

  constructor(private urlWorker: string, private urlMotor: string, private alEtapa: (msg: string) => void) {}

  cargar(): Promise<Listo> {
    if (this.listo) return this.listo;
    this.listo = new Promise<Listo>((ok, ko) => {
      // Como el laboratorio: un worker blob: que hereda la CSP de la página (script-src 'self' y cdn.jsdelivr.net) e
      // importa el archivo publicado. Un worker creado directamente desde el archivo no pudo importar Pyodide en la
      // prueba del 12 dic; el blob: sí, y es el camino que la CI ya comprueba en tres motores de navegador.
      const src = `importScripts(${JSON.stringify(this.urlWorker)});`;
      const w = new Worker(URL.createObjectURL(new Blob([src], { type: "text/javascript" })));
      this.worker = w;
      w.onmessage = (ev: MessageEvent) => {
        const m = ev.data as { type: string; msg?: string; id?: number; json?: string; ms?: number } & Listo;
        if (m.type === "etapa") this.alEtapa(m.msg ?? "");
        else if (m.type === "listo") ok(m);
        else if (m.type === "error_init") { this.listo = null; w.terminate(); ko(new Error(m.msg)); }
        else if (m.type === "resultado" || m.type === "error") {
          const p = this.pendientes.get(m.id ?? -1);
          if (!p) return;
          this.pendientes.delete(m.id ?? -1);
          if (m.type === "error") p.ko(new Error(m.msg));
          else p.ok({ ...(JSON.parse(m.json ?? "{}") as Registro), ms: m.ms ?? 0 });
        }
      };
      w.onerror = (ev) => { this.listo = null; ko(new Error(ev.message || "el worker del motor falló al cargar")); };
      w.postMessage({ type: "init", base: this.urlMotor, pyodide: PYODIDE });
    });
    return this.listo;
  }

  async ejecutar(op: string, params: unknown, data: ArrayBuffer, filename?: string): Promise<Registro & { ms: number }> {
    await this.cargar();
    const id = this.siguiente++;
    return new Promise((ok, ko) => {
      this.pendientes.set(id, { ok, ko });
      this.worker?.postMessage({ type: "run", id, op, params, data, filename }, []);
    });
  }
}
