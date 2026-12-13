/** Forma de `portal/bioimagen.json`, tal como la escribe `scripts/build_bioimagen.py`. */

export type EstadoVisor = "publicado" | "publicado_previo" | "restringido" | "pendiente" | "solo_metadatos";

export interface Conjunto {
  id: string;
  nombre: string;
  especie: string;
  licencia: string;
  url: string | null;
  estudios: string[];
  estado_visor: EstadoVisor;
  nota: string;
}

export interface Original {
  archivo: string;
  bytes: number;
  sha256: string;
}

export interface Derivado extends Original {
  eje: 0 | 1 | 2;
  /** «volumen_bits»: el volumen completo del eje 0, una máscara manual por bit (perfil 3D). */
  tipo: "imagen" | "etiquetas" | "volumen_bits";
  cortes: number;
  alto_corte: number;
  ancho_corte: number;
  indice_original: number[];
}

export interface Etiqueta {
  valor: number;
  nombre: string;
  /** «atlas»: etiqueta de un atlas promedio de población, no de un espécimen. */
  origen: "manual" | "propagada" | "atlas";
  nota: string;
  /** Comprobación de cabeceras imagen–máscara (calibcheck). Si no coincide, se dibuja con aviso y no se mide. */
  cabecera?: { coincide: boolean; motivo: string | null; comprobacion: string };
}

export interface Alineacion {
  criterio: string;
  fraccion: number;
  mediana_mm: number;
  cumple: boolean;
}

export interface Landmarks {
  n: number;
  origen: "propagados";
  nota: string;
  alineacion: Alineacion;
  superponer: boolean;
  vista_ijk: [number, number, number][] | null;
}

export interface Especimen {
  id: string;
  conjunto: string;
  especie: string;
  estadio: string;
  estadio_nota: string;
  genotipo?: string;
  modalidad: string;
  original: Original[];
  forma: number[];
  /** null cuando el archivo no declara la escala física: entonces no hay mm, ni regla, ni medida. */
  espaciado_mm: number[] | null;
  espaciado_origen: string;
  ejes: string;
  ejes_mundo?: string[];
  paso_vista: number;
  espaciado_vista_mm: number[] | null;
  /** null en los conjuntos que solo tienen etiquetas. */
  ventana: { percentiles: number[]; min: number; max: number; nota?: string } | null;
  /** Ausente: hay imagen. «no_descargada»: solo etiquetas; no se dibuja nada en lugar de la imagen. */
  imagen?: "no_descargada";
  /** Ausente o «especimen»: un embrión concreto. «atlas_poblacion»: un promedio, no un individuo. */
  muestra?: "especimen" | "atlas_poblacion";
  etiquetas: Etiqueta[];
  recuperacion_etiquetas?: { regla: string; fraccion_mezclados: number; referencia: string };
  landmarks: Landmarks | null;
  /** Solo donde hay una segmentación manual adecuada como referencia para el umbral automático (laboratorio 3). */
  comparacion_umbral?: { referencia: number[]; nombre: string; nota: string };
  /** Por qué no se ofrece la comparación aunque el conjunto la tenga (p. ej. cabecera rechazada). */
  comparacion_umbral_motivo?: string;
  /** Solo donde se publica el volumen completo de las máscaras manuales (laboratorios 1 y 2). */
  perfil_3d?: { estructuras: { id: string; bit: number; nombre: string }[]; nota: string;
    excluidas?: { id: string; nombre: string; motivo: string }[] };
  licencia: string;
  atribucion: string;
  doi: string;
  derivados: Derivado[];
}

export interface RegistroH36 {
  id: string;
  especie: string;
  unidad: string;
  doi: string;
  metadatos: { archivo: string; sha256: string };
  sucesos_con_inicio: string[] | null;
  imagen: string;
  nota: string;
}

export interface Catalogo {
  version: number;
  generado: string;
  generador: { script: string; blob: string; commit: string | null };
  aviso: string;
  estados: Record<string, string>;
  conjuntos: Conjunto[];
  especimenes: Especimen[];
  registros_h36: RegistroH36[];
  /** Lo añade la construcción del sitio: cuántos derivados declarados lleva esta copia publicada. */
  construccion?: { derivados_incluidos: number; derivados_declarados: number };
}
