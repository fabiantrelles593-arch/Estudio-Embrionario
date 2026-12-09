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

## 2. Resultados (ejecutada el 8 dic, después de subir el §1 en `52e73a3`)

| Paso | R5a | R5b | Unión |
|---|---|---|---|
| Encontrados | 60 | 25 | **74** (11 en las dos) |
| Cribados | 60 | 25 | 74: ninguna cadena pasó de 200, no quedó nada sin mirar |
| Fuera de tema por título y resumen | | | 55 |
| Con imagen repetida del mismo individuo | | | 19 |

**Fuera de tema (55):** cromatina, cardiotocografía, selección de embriones de FIV por vídeo 2D, rangos de
referencia con medidas sueltas (sin imagen), Doppler, atlas poblacionales de cerebro fetal sin individuos repetidos,
cerebro en la infancia o la edad adulta, y métodos sin conjunto propio.

### 2.1 Los 19 con imagen repetida del mismo individuo

| Grupo | Registros | Criterio que falla |
|---|---|---|
| Resonancia fetal humana repetida (cohortes clínicas: ventriculomegalia, diabetes tipo 1, placenta) | 39832168, 43018733, 37021577, 40030183 | 3: ninguno ofrece descarga pública. Además son datos humanos (ADR-006) |
| Resonancia o ecografía repetida de huevos de pollo y de tití | 26208519, 37429051, 29796725, 42188254, 38446290 | 3: no consta descarga pública [PV] |
| Microscopía de embriones a escala celular (C. elegans, Ciona, abeja, ratón preimplantación) | 33288755, 26051157, 16267822, 41001830, 39373366, 26063786 | Cumplen 1 y 2, pero la pregunta es de linaje y núcleos, no de forma de órganos. Licencia de los datos [PV] |
| Embrión de ratón postimplantación en hoja de luz (McDole et al. 2018, *Cell*, [10.1016/j.cell.2018.09.031](https://doi.org/10.1016/j.cell.2018.09.031)) | 30318151 | 3: disponibilidad y licencia de los volúmenes [PV] |
| **Colecciones de hoja de luz de embriones de insecto en *Scientific Data*** | 35705572, 41398413, 42728270 | Ver §2.2 |

### 2.2 Las tres colecciones de insecto (licencia comprobada el 8 dic)

| Colección | Contenido | Licencia | Tamaño | ¿Cumple? |
|---|---|---|---|---|
| Mosca de la fruta mediterránea (Strobl et al. 2022, [10.1038/s41597-022-01443-x](https://doi.org/10.1038/s41597-022-01443-x)) | 9 embriones, hasta 126 tiempos cada uno, pilas z en bruto desde 4 direcciones | **CC BY 4.0** (API de Zenodo, registro 6448019) | ~33 GB por embrión, en un solo ZIP | Cumple 1–4, pero cada embrión es un ZIP de 33 GB sin fusionar: inviable con 3,9 GB de RAM |
| *Tribolium*, SLICE-1 (Strobl et al. 2025, [10.1038/s41597-025-06406-6](https://doi.org/10.1038/s41597-025-06406-6)) | 50 embriones, embriogénesis completa, multivista en bruto | No comprobada registro a registro [PV] | 2,7 TB | Mismo problema de tamaño y sin fusionar |
| ***Tribolium*, SLICE-2** (Krämer et al. 2026, [10.1038/s41597-026-08047-9](https://doi.org/10.1038/s41597-026-08047-9)) | 16 embriones durante la gastrulación. Volúmenes 3D fusionados, casi isótropos, alineados con los ejes del embrión y recortados a 600 × 1000 × 600 vóxeles. Núcleos segmentados en 14 embriones | **CC BY 4.0** (API de Zenodo, registro de segmentación 18015798, hoy versión 20391579) | Colección completa ~1,65 TB; **el registro de segmentación pesa 2,1 GB**, con un ZIP por embrión de entre 19 y 706 MB que incluye los volúmenes fusionados usados para segmentar | **Sí, es el único candidato.** Criterio 4: el tiempo está en la tabla 1 del artículo; el vóxel se declara en el artículo, pero la cabecera de los TIFF **no se ha visto** (regla D-1) |

## 3. Conclusión

- **Un candidato: SLICE-2.** Tiene el mismo embrión en muchos tiempos, volúmenes 3D ya fusionados, licencia CC BY
  4.0 verificada y una descarga por embrión asumible (desde 19 MB).
- **Sus límites, antes de proponer nada:**
  - Es un **insecto** en gastrulación. Sirve para poner a prueba la maquinaria 4D de geovida con datos reales, no
    para decir nada del desarrollo de mamíferos ni del humano.
  - Las etiquetas son **núcleos**, no órganos. La geometría disponible es la nube de núcleos y la forma del embrión
    entero.
  - El vóxel de la cabecera no se ha comprobado. Si se sigue, lo primero es bajar el ZIP más pequeño (19 MB) y
    pasar `geovida header` (D-1).
- **Pregunta que podría responder (propuesta, sin preregistrar):** ¿el pseudotiempo que geovida construye con
  instantáneas de embriones distintos ordena los estados igual que el tiempo real de un mismo embrión? Hoy la fase 6
  solo tiene pseudotiempo, y esta sería la primera vez que se contrasta con un tiempo real.
- **Nada de mamífero ni de humano cumple los cuatro criterios** con lo que indexa PubMed.

## 4. Lo que esta búsqueda no permite afirmar

- Que no existan otros conjuntos longitudinales: es una sola base, y repositorios como IDR o el BioImage Archive no
  se miraron.
- Nada sobre la calidad de la segmentación de SLICE-2: solo se leyeron el artículo y la ficha de Zenodo.
