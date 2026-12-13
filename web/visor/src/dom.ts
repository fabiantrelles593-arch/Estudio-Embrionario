/** Creación de elementos del DOM, compartida por las páginas del módulo (visor y comparación entre estadios). */

export function el<K extends keyof HTMLElementTagNameMap>(
  tag: K, attrs: Record<string, string> = {}, ...hijos: (Node | string | null)[]
): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") e.className = v;
    else e.setAttribute(k, v);
  }
  for (const h of hijos) if (h !== null) e.append(h);
  return e;
}
