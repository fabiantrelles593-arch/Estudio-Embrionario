# Búsqueda R5: datos longitudinales reales de embriones (8 dic 2026)

> **Para qué:** la fase 6 (modelado 4D) solo tiene pseudotiempo y simulación (`docs/QUE_FALTA_PARA_CULMINAR.md` §2).
> Le faltan datos reales del **mismo espécimen** observado en varios momentos. Esta búsqueda los busca.
> **No se descarga nada ni se crea ninguna cuenta.** Si aparece un candidato, lo siguiente sería un borrador de
> preregistro, que aprueba el autor.

## 1. Protocolo (fijado y subido a GitHub antes de ejecutar la búsqueda)

**Base:** PubMed, con el servidor de consulta de PubMed. Se leen títulos y resúmenes.

**Cadenas (literales):**

| Id | Cadena | Qué cubre |
|---|---|---|
| R5a | `(embryo OR embryonic) AND (longitudinal OR "time-lapse" OR "live imaging") AND (3D OR volumetric OR "light-sheet" OR MRI OR ultrasound) AND (dataset OR atlas OR "publicly available")` | Embriones animales |
| R5b | `(fetal OR fetus) AND MRI AND longitudinal AND (dataset OR atlas OR "publicly available")` | Resonancia fetal humana repetida |

**Regla de cribado:** si una cadena da más de 200 registros, se criban los 200 primeros en el orden de relevancia de
PubMed y se declara cuántos quedaron sin mirar.

**Criterios de inclusión (todos):**

1. **El mismo individuo** se observa en al menos 3 momentos. Un corte transversal con individuos distintos en cada
   edad no cuenta: es lo que ya hay.
2. **Imagen 3D**, o 2D más tiempo de un organismo entero.
3. **Descarga pública** sin cuenta ni acuerdo firmado, y **licencia verificable**.
4. **Tiempo o estadio declarado** en cada observación, y escala espacial declarada (su cabecera se comprobaría con
   `geovida header`, regla D-1, antes de cualquier preregistro).

**Marcas, sin excluir:** datos humanos (se aplica ADR-006), acceso con cuenta o acuerdo (decisión del autor) y
tamaño de la descarga.

**Límites conocidos de antemano:** una sola base, un solo cribador (este asistente) y sin Scopus ni Web of Science.
Los repositorios de datos que no están ligados a un artículo indexado (Zenodo, IDR, BioImage Archive) no entran en
PubMed. Si se mira alguno fuera de las cadenas, se declara aparte, como se hizo en R2 §2.2.

## 2. Resultados

*(Se rellena después de ejecutar las cadenas.)*
