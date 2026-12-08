# Auditoría de fase 0 (mandato «Scientific Software Development», 30 nov 2026)

> **Qué es:** la primera entrega que pide el §22 del mandato: estado real, reconciliación de cifras, discrepancias
> corregidas, inventarios, matriz de integración, conflicto 4D/5D, candidatos de innovación, recomendación y hoja de
> ruta. **No sustituye** a `docs/AUDITORIA_V3_2026-11-29.md`: la actualiza donde ha cambiado y remite a ella en lo
> demás.
> **Base comprobada:** rama `geovida/v0.1-desde-cero`, commit `d65984810fadd8589b9e6c689117e7cd97d7f6df`
> (30 nov 2026, 16:33 UTC). PR #3 abierta, sin fusionar, hacia `main` (API de GitHub, 30 nov). `main` no se ha tocado.
> **Solo investigación metodológica.** Nada de lo que aquí se describe es un dispositivo médico ni una herramienta
> de cribado, diagnóstico, pronóstico o prevención.

Etiquetas: **[HV]** comprobado hoy; **[EI]** inferido de documentos del repositorio sin volver a ejecutar;
**[PV]** pendiente de verificar; **[PROP]** propuesta.

## 0. Fuentes y límites de esta auditoría

| Fuente | Estado |
|---|---|
| Repositorio en la rama de trabajo (código, pruebas, documentos, ADR, resultados locales) | Leído y ejecutado hoy [HV] |
| GitHub: rama, PR #3, ejecuciones de CI del commit auditado | Consultado hoy por la API y las páginas de Actions [HV] |
| Notion (documento maestro, informe v4.0) | **No se volvió a leer hoy.** La auditoría v3 §1 registra su lectura el 29 nov [EI] |
| Conversaciones de ChatGPT y Claude citadas en mandatos anteriores | **No se volvieron a leer hoy** [PV] |
| Bases bibliográficas | No se hicieron búsquedas nuevas hoy. Se usan las revisiones ya registradas (§5) y se fijan las que faltan (§5.3) |

## 1. Estado real por línea

| Línea del mandato | Código | Evidencia más fuerte | Estado |
|---|---|---|---|
| 2D (§7) | `twod`, `biometry`, `real2d`, `colorbar`, `printchain`, `print_measure` | Fantomas con verdad exacta (H5, H7, H13–H16); `real2d` con n = 1 | Validado en simulación; **`real2d` sigue experimental** |
| 3D (§8) | `measure`, `reference`, `phantoms`, `agreement`, `segment`, `minc`, `realdata` | Contraste con estimadores independientes (`reference`); Dice, IoU, HD95 y ASSD en `agreement` | Contraste **entre implementaciones**, no validación anatómica |
| Topología (§11) | `topology`, `topomargin` | χ contrastado con un recuento independiente; margen contrastado con la persistencia cúbica de GUDHI (`COMPARACION_HERRAMIENTAS_MORFOMETRIA_TDA.md` §4) | Hecho; la homología persistente solo como verificación |
| 4D (§9) | `traj4d`, `growth`, `trajectory` | H8 en simulación | **Solo pseudo-tiempo transversal y sintético.** No hay ningún dato longitudinal |
| 5D (§10) | `scaleaxis` | H10d apoyada en 6 de 6 condiciones, solo en simulación (`RESULTADOS_V04.md`) | Definición en conflicto entre documentos: resuelta por **ADR-007** (aceptada el 30 nov), §7 |
| MORPHO-TRACE (§12) | `p3`, `atlas_effect`, `atlas_anchor`, `manual_landmarks`, `landmarks` | P3 confirmatorio con datos reales: H-P3a apoyada, H-P3b no interpretable; MT-A no evaluable; MT-B y MT-C cerrados | Parcial. **MT-D espera a una persona con formación que anote** |
| Certificado y semáforo (§13) | `certificate`, `certsweep`, `domain`, `chainguard`, `budget` | **H11** (ecografía 3D real de ratón): la guardia negó el verde a las 1188 medidas; sin ella, 540 de 540 verdes habrían sido falsos. **H12R**: 0 verdes; 180 de 180 verdes sin guardia, falsos. **H27** (HC18, 2D humana): 3 de 187 verdes fallan (1,6 %, IC 95 % 0–3,7 %); H27d no evaluable | La guardia **evita verdes falsos**, pero en ratón 3D real **no produce ningún verde útil**. Es el problema abierto más concreto del proyecto (§8) |
| Comprobación de entrada | `calibcheck`, `contentcheck`, `incidents` | E1 y E2 cerrados; **E3 apoyado fuera de muestra** (6 de 6 grandes, 1 de 51 pequeños; `docs/e3/RESULTADOS_E3.md`) | Hecho |
| ONTO-MAP (§14) | `onto_map` | P4: **resultado negativo**; el método **no es original** (`REVISION_ORIGINALIDAD.md`) | Cerrado como réplica con resultado negativo. No se reformula sin una hipótesis nueva |
| Humano retrospectivo (§17) | `h27` | H27 sobre HC18 (CC BY 4.0), sin evaluación institucional propia (ADR-006) | Un conjunto, una institución, una referencia, 2D, cabeza fetal |
| Pez cebra y otros peces (§6.2) | — | Ninguna | **Sin datos ni código** (igual que en la auditoría v3 §3) |
| Portal y asistente | `scripts/portal_build.py`; `docs/asistente/EVALUACION_V1.json` | Prototipo estático publicado; juego de evaluación de 13 preguntas | Prototipos; esperan decisiones del autor |

## 2. Reconciliación de recuentos de pruebas (commit `d659848`)

| Qué se cuenta | Cifra | Cómo [HV] |
|---|---|---|
| Archivos `tests/test_*.py` | **96** | Listado del directorio |
| Archivos de los que pytest recoge casos sin navegador | **95** | `pytest --collect-only`; `test_prototype_ui.py` recoge 0 sin Playwright |
| Funciones `test_` definidas (sin expandir parámetros) | **994** | Recuento con `ast` sobre los 96 archivos |
| Casos recogidos por pytest sin navegador (con parámetros expandidos) | **1120** | `pytest --collect-only` local (Python 3.13.17) |
| Casos del trabajo de navegador | **6** | Funciones de `test_prototype_ui.py`; CI: «6 passed» |
| **CI, Python 3.12** (trabajo `pytest (3.12)`, push) | **1117 pasadas, 3 omitidas, 0 fallidas** | Registro del paso «Pruebas de código (sin navegador)», ejecución 46463370912 |
| **CI, Python 3.13** | **1117 pasadas, 3 omitidas, 0 fallidas** | Misma ejecución |
| **CI, navegador (Playwright, Chromium)** | **6 pasadas** | Misma ejecución, paso «Pruebas en navegador» |
| Local, Windows, Python 3.13.17 (entorno del proyecto, no limpio) | **1089 pasadas, 32 omitidas, 0 fallidas** (457 s) | `pytest -rs --junitxml` el 30 nov. Omisiones: 27 de `test_prototype_core` (falta Node), 4 por falta de git (`test_provenance` y `test_code_fingerprint`) y el módulo `test_prototype_ui` (falta Playwright). En CI esas dependencias existen, por eso allí solo se omiten 3 |

**Cómo leer las cifras antiguas:** 1062 (26 nov, 88 archivos), 1080 (29 nov, 90 archivos), 1098 y 1120 (30 nov) son
recuentos de casos recogidos sin navegador en fechas distintas; todos son correctos para su fecha. La cifra vigente
es **1120 casos sin navegador + 6 de navegador = 1126**, de los que **3 se omiten** en CI. El entorno limpio de
referencia es CI (instalación nueva en cada ejecución); el local no lo es. La fila de software de
`INFORME_DE_PROGRESO.md` seguía diciendo 1062: corregida hoy (§3).

**Módulos:** 66 en `src/geovida/` sin contar `__init__.py` (67 archivos), más `frozen/h9_frozen.json`. Coincide con la
auditoría v3.

## 3. Discrepancias documentales corregidas hoy

| # | Discrepancia | Corrección |
|---|---|---|
| D-1 | «5D» es un eje de escala en el README, un vector de contexto en la auditoría v3 §5 y «no iniciado» en el informe | **ADR-007** (aceptada el 30 nov): 5D = 𝓜(x, y, z, t, s), con s la escala de medición; el contexto pasa a «modelo contextual» (metadatos y covariables). Nota fechada en la auditoría v3 §5 y fila 7 del informe actualizada |
| D-2 | `INFORME_DE_PROGRESO.md` daba 1062 pruebas en 88 archivos | Sustituido por las cifras del §2 con su commit |
| D-3 | `docs/ATLAS_ESTADIOS.md` agrupaba los estadios de Carnegie 1–5 como «Blástula / blastocisto», incluido el cigoto | Fases separadas: cigoto (1), segmentación y mórula (2), blastocisto (3–4), implantación (5); nota sobre el término. La columna es una agrupación de trabajo; `tests/test_atlas_doc.py` sigue en verde |

## 4. Inventario de módulos por capa (§18 del mandato)

| Capa | Módulos | Nota |
|---|---|---|
| 1 · Ingesta | `minc`, `realdata`, `p3_data`, `manifest` | NIfTI y MINC; NRRD, DICOM, OME-TIFF, Zarr y HDF5 **no** tienen lector propio |
| 2 · Metadatos y procedencia | `provenance`, `manifest`, `labeling`, `deidentify` | |
| 3 · Validación de imagen | `calibcheck`, `contentcheck` | Cabeceras (E1) y contenido (E3) |
| 4 · Calibración | `calibcheck`, `colorbar`, `printchain`, `print_measure` | |
| 5 · Preprocesado y simulación de adquisición | `imaging` | Volumen parcial, anisotropía, PSF, ruido |
| 6 · Segmentación | `segment` | Tres segmentadores preregistrados; la red de H18–H20 vive en su módulo de estudio |
| 7 · Morfometría 2D | `twod`, `biometry`, `real2d` | |
| 8 · Morfometría 3D | `measure`, `reference`, `phantoms`, `agreement` | |
| 9 · Topología | `topology`, `topomargin` | |
| 10 · Escala | `scaleaxis` | 5D según ADR-007 |
| 11 · Tiempo | `traj4d`, `growth`, `trajectory` | Pseudo-tiempo y sintético |
| 12 · Contexto | `atlas`, `dating`, `landmarks`, `manual_landmarks`, `atlas_effect`, `atlas_anchor`, `onto_map` | |
| 13 · Certificación | `certificate`, `certsweep`, `domain`, `chainguard`, `budget` | |
| 14 · Incertidumbre | Repartida en `budget`, `chainguard`, `dating`, `trajectory` | No hay una capa común [PROP: interfaz compartida en fase 2] |
| 15 · Estadística | `analysis`, `experiment`, `p3` | |
| 16 · Visualización | Fuera de `src/` (prototipo HTML, portal) | |
| 17 · Informes | `cli` | |
| 18 · Seguimiento de experimentos | `provenance`, `incidents` | |
| Estudios | `h3`…`h27` (21 módulos), `fi1s` | **Hallazgo:** 22 de los 66 módulos (33 %) son de un solo estudio y conviven con la biblioteca. Propuesta para la fase 2: moverlos a un subpaquete `geovida.studies` con alias de compatibilidad, sin cambiar resultados (comprobable con las pruebas existentes) [PROP] |

## 5. Inventario de investigación directa e indirecta

### 5.1 Lo que ya está registrado

| Documento | Contenido | Fecha |
|---|---|---|
| `docs/estado_del_arte/FICHAS_REFERENTES.md` | 14 referentes con ficha (atlas humanos, HDBR, LAMA, MusMorph, MEMOS, Matula 2021 y 2022, UniCoN, IMPC, Metrics Reloaded, Dalmasso/FeARLesS, HC18, Christiansen 2016) y 18 herramientas de infraestructura con su licencia | 14–20 nov |
| `docs/estado_del_arte/COMPARACION_HERRAMIENTAS_MORFOMETRIA_TDA.md` | 21 herramientas de morfometría y TDA con versión, licencia y decisión; contraste numérico con SciPy y GUDHI | 29 nov |
| `docs/estado_del_arte/REVISION_SISTEMATICA_MORPHOTRACE.md` | Revisión registrada (estilo PRISMA) sobre variación técnica frente a biológica (PA) y detección de fallos y datos fuera de distribución (PB), con consultas literales | 17 nov |
| `docs/estado_del_arte/LICENCIAS_DATOS_EXTERNOS.md` | Licencias de S-BIAD441, portal IMPC y UniCoN | 20 nov |
| `docs/ANTECEDENTES_V04.md` | Antecedentes del eje de escala, del margen topológico y de la guardia | — |
| `portal/catalogo.json` | 5 conjuntos con estado de licencia (dos sin licencia declarada, solo uso local) | 30 nov |

### 5.2 Huecos frente al §4 y §6 del mandato

Pez cebra y otros peces; microscopía confocal y de hoja de luz; resonancia magnética embrionaria; ecografía fetal 3D
humana pública; datos longitudinales reales; atlas de Theiler en ratón más allá de E15.5. **Ninguno tiene hoy una
búsqueda registrada en el repositorio.**

### 5.3 Búsquedas que se fijan ahora, antes de ejecutarlas [PROP]

Bases: PubMed y Europe PMC (acceso abierto al texto), Crossref y OpenAlex para metadatos y DOI, y los registros de
datos (Zenodo, BioImage Archive, IDR, FaceBase, IEEE DataPort). Scopus, Web of Science e IEEE Xplore **no** están
disponibles con acceso desde este equipo: se declara como límite de cobertura.

| Id | Pregunta | Cadena (PubMed) | Inclusión |
|---|---|---|---|
| R1 | ¿Qué conjuntos públicos de ecografía fetal humana tienen segmentación experta y licencia de reutilización? | `(fetal OR fetus) AND (ultrasound OR ultrasonography) AND (dataset OR "open data" OR benchmark) AND (segmentation OR annotation)` | Conjunto descargable, licencia declarada, referencia experta, ética declarada |
| R2 | ¿Qué conjuntos de embriones con segmentación manual permiten probar el eje de escala con una referencia experta? | `embryo AND ("micro-CT" OR microCT OR "light-sheet" OR MRI) AND (segmentation) AND (dataset OR atlas) AND (manual OR expert)` | Segmentación manual, vóxel declarado, licencia verificable |
| R3 | ¿Qué recursos de pez cebra ofrecen volúmenes con estadio y segmentación reutilizables? | `zebrafish AND (embryo OR larva) AND (atlas OR dataset) AND (3D OR volumetric) AND (segmentation OR annotation)` | Estadio según Kimmel et al. 1995 u otra escala declarada; licencia verificable |
| R4 | ¿Se ha publicado la combinación «abstención por medida, calibrada contra verdad conocida, con guardia de dominio» en morfometría? | `(segmentation OR morphometr*) AND (abstention OR "selective prediction" OR "failure detection" OR "quality control") AND (calibration OR uncertainty)` | Método por medida, evaluación contra referencia; amplía PB de la revisión del 17 nov |

Se anotarán fecha, recuentos, duplicados eliminados y motivos de exclusión, como en la revisión del 17 nov. Ninguna
descarga se hará sin autorización.

## 6. Matriz integrar / reimplementar / comparar / ampliar / descartar

Las decisiones vienen de los documentos del §5.1. Equivalencias con las reglas del 29 nov: «herramienta externa» =
**COMPARAR**; «dependencia» = **INTEGRAR**.

| Referente | Licencia [HV salvo indicación] | Clasificación | Para qué en geovida |
|---|---|---|---|
| scikit-image, SciPy, NumPy, nibabel | BSD-3 / BSD-3 / BSD-3 / MIT [EI] | **INTEGRAR** (en uso) | Imagen, marching cubes, χ, Procrustes de contraste |
| MEMOS | BSD-2-Clause | **INTEGRAR** (usado en P3) / **COMPARAR** | Referencia de colocación en P3 y E3 |
| GUDHI (solo complejo cúbico) | MIT; módulos con CGAL en la práctica GPL/LGPL | **COMPARAR** (dependencia opcional de verificación) | Verifica `topomargin` |
| SimpleITK | Apache-2.0 | **INTEGRAR** cuando haga falta remuestrear o registrar | Opcional |
| MetricsReloaded | Apache-2.0 | **COMPARAR** | Selección de métricas de segmentación |
| Procrustes generalizado (Dryden y Mardia 2016) | Publicación | **REIMPLEMENTAR** (hecho, `landmarks`) | Núcleo de MT-A, MT-B y ONTO-MAP |
| Betti con adyacencia explícita, margen de persistencia | Publicación | **REIMPLEMENTAR** (hecho) | `topology`, `topomargin` |
| GCI, multimalla, SIMEX (Roache; Coeurjolly et al.; Cook y Stefanski) | Publicación | **REIMPLEMENTAR** y **AMPLIAR** (hecho, `scaleaxis`) | Eje s; solo se puede engrosar |
| MusMorph (scripts) | GPL-3.0 | **COMPARAR**; no copiar (ADR-005) | Datos IMPC CC BY 4.0; atlas 6-2EPY sin licencia, solo local (E32) |
| LAMA | Contradictoria (Apache2/MIT) | **COMPARAR** solo lectura hasta aclararla | Fenotipado por registro |
| elastix, ANTs | Apache-2.0 | **COMPARAR** | Registro externo |
| nnU-Net | Apache-2.0 | **COMPARAR** | Referencia de segmentación aprendida |
| 3D Slicer, SlicerMorph | BSD | **COMPARAR** | Colocación humana de landmarks (MT-D) |
| geomorph, shapes, MorphoJ | GPL / GPL / Apache-2.0 | **COMPARAR** | Contraste de GPA si un revisor lo pide |
| FeARLesS (Dalmasso et al. 2022) | Código MIT; datos S-BIAD441 sin licencia | **AMPLIAR** (referencia del 4D); datos **no usables** | Pseudo-tiempo con armónicos esféricos |
| Matula 2021 (atlas μCT craneal) | Datos CC0 1.0 | **INTEGRAR datos** (pendiente de autorización de descarga) | Banco con segmentación manual para el eje de escala (§8, línea A) |
| Matula 2022 (CNN de cartílago) | Sin licencia | **COMPARAR** solo como cifra publicada | No copiar código ni modelos |
| HC18 | CC BY 4.0 | **INTEGRAR datos** (hecho, H27) | 2D humano retrospectivo |
| Qiu 2021 (ecografía 3D de ratón) | CC BY | **INTEGRAR datos** (hecho, H11–H25) | |
| UniCoN, HDBR, atlas humanos de Yamada y de Bakker | Licencia de datos [PV] o restringida | **DESCARTAR por ahora** hasta verificar la licencia | |
| giotto-tda | AGPLv3 | **DESCARTAR** | Incompatible con distribuir bajo MIT |
| ripser.py, persim, Dionysus, TTK, RRPP, Morpho, Momocs, ShapeWorks, trimesh/PyVista | Varias | **DESCARTAR por ahora** | Redundantes o sin pregunta actual (ShapeWorks queda como candidata) |

## 7. Conflictos de definición 4D y 5D

- **4D.** No hay conflicto de definición: README, auditoría v3 y código dicen lo mismo. Todo lo que existe es
  **pseudo-tiempo transversal** (especímenes distintos por estadio) o **sintético** (`traj4d`). Regla que se mantiene:
  ninguna figura o texto presenta una serie de estadios como seguimiento de un individuo. El tiempo longitudinal real
  queda definido (mismo espécimen, adquisiciones comparables) y **sin datos**.
- **5D.** Conflicto real entre tres documentos, descrito y resuelto en `docs/adr/ADR-007-significado-5D.md`
  (aceptada por el autor el 30 nov):
  - 5D = 𝓜(x, y, z, t, s), con s = factor de engrosamiento k ∈ {1, 2, 4} del vóxel nativo;
  - el contexto biológico es metadato o covariable, no una dimensión;
  - el prototipo ya existe (`scaleaxis`); falta evidencia fuera de la simulación.

## 8. Candidatos de innovación

### 8.1 Evaluación de las seis líneas del mandato (§15.2)

| Línea | Qué hay ya | Vacío concreto | Datos disponibles | Viabilidad | Riesgo principal |
|---|---|---|---|---|---|
| **A** · fiabilidad multiescala | `scaleaxis`; H10d en simulación | Nunca se ha comprobado que la deriva entre escalas prediga el error frente a una **segmentación experta real** | Matula 2021 (CC0, segmentación manual), pendiente de descarga | Alta | El promedio de bloques no imita una adquisición real; puede no predecir nada |
| **B** · certificación consciente de la topología | `topomargin` dentro del certificado (H9) | Como línea propia, solo añadiría un índice compuesto | — | Baja como línea separada | Índice compuesto sin pregunta propia (el mandato lo prohíbe) |
| **C** · descomposición técnica frente a biológica | P3 (técnica frente a espécimen), MT-A a MT-C | Falta la componente del observador humano | MT-D preparado; **falta un anotador con formación** | Media, bloqueada | Depende de una persona externa |
| **D** · abstención morfométrica consciente del dominio | Certificado, guardia, H11, H12R, H27, E3; es el objeto del manuscrito | En ratón 3D real la guardia evita todos los verdes falsos **pero no da ningún verde útil**; en HC18 da 89,9 % de cobertura con 1,6 % de fallos. Falta una **réplica independiente** (otra institución u otra modalidad) con el certificado congelado | HC18 usado; hace falta un segundo conjunto con licencia (búsqueda R1) | Alta | La búsqueda R1 puede no encontrar un conjunto usable |
| **E** · correspondencia entre estadios | ONTO-MAP, MT-A | ONTO-MAP negativo y no original; ningún registro supera a la identidad en MT-A | Insuficientes | Baja | Repetir un resultado negativo con otra etiqueta |
| **F** · acoplamiento escala–tiempo–forma | — | Requiere tiempo longitudinal real | **Ninguno** | Muy baja | Sin datos |

### 8.2 Los tres candidatos

1. **D, abstención morfométrica consciente del dominio.** *Pregunta:* ¿mantiene el certificado congelado una tasa
   de fallo baja entre las medidas en verde, con una cobertura no trivial, en un conjunto independiente que no se
   usó para diseñarlo? *Falsación (a fijar en el preregistro, no ahora):* el límite superior del IC de la tasa de
   fallo entre verdes supera la tolerancia fijada, o la cobertura es prácticamente nula. *Comparador:* el mismo
   segmentador sin guardia y un umbral de calidad simple. *Contribución posible:* evidencia de transferencia entre
   conjuntos de un método por medida, incluidos los resultados negativos de H11 y H12R.
2. **A, fiabilidad multiescala sobre segmentación experta.** *Pregunta:* ¿predice la deriva entre s = 1, 2 y 4 el
   error de volumen y de topología frente a la segmentación manual? *Falsación:* la deriva no separa medidas con
   error alto y bajo mejor que el azar (AUC con IC que incluye 0,5) en un conjunto sellado. *Comparador:* el tamaño
   relativo del objeto respecto al vóxel (t/h de H1). *Contribución posible:* sacar H10d de la simulación; alimenta
   directamente a D como señal.
3. **C, descomposición técnica frente a biológica con observador.** *Pregunta:* ¿qué fracción de la varianza de los
   landmarks 17–22 se debe al observador frente al espécimen? *Ya preregistrada* (MT-D). Depende de un anotador.

### 8.3 Recomendación

- **Línea principal: D.** Es donde geovida tiene evidencia propia con datos reales, positiva (H27, E3) y negativa
  (H11, H12R); su pregunta siguiente es falsable y no necesita inventar un índice. La originalidad **no** se afirma: la
  revisión del 17 nov y el README dicen que no se encontró la combinación, lo que es una ausencia en la búsqueda, no
  una prueba. R4 amplía esa búsqueda antes de cualquier afirmación.
  > **Nota del 30 nov, tras ejecutar R4 y R1** (`docs/estado_del_arte/BUSQUEDAS_R1_R4_2026-11-30.md`): la evaluación
  > riesgo-cobertura de la detección de fallos bajo desplazamiento de dominio ya está publicada (Zenk et al. 2025).
  > D la adopta como forma de informe y añade un comparador de confianza estándar. La afirmación posible se acota a las
  > señales tomadas de la física de la medida, calibradas contra verdad analítica, con una guardia que se niega. Para
  > la réplica, el mejor candidato es Multicentre Fetal Biometry (subconjuntos FP y UCL; CC BY-NC-SA 4.0; 1,59 GB),
  > cuya descarga no está autorizada.
- **Secundaria 1: A**, porque pone a prueba con datos reales una señal que D ya usa.
- **Secundaria 2: C**, en cuanto haya anotador; no consume trabajo mientras tanto.
- **Se descartan como líneas propias:** B (se queda dentro del certificado), E (sin hipótesis nueva tras ONTO-MAP y
  MT-A) y F (sin datos longitudinales).

## 9. Hoja de ruta por puertas

| Fase | Entregable | Criterio de salida comprobable | Estado |
|---|---|---|---|
| 0 · Auditoría | Este documento y ADR-007 | Aprobación del autor | **Cerrada el 30 nov**: el autor aprobó el diagnóstico, ADR-007 y la línea principal D con las secundarias A y C |
| 1 · Estabilización | E1–E6 de la auditoría v3 | E1, E2, E3, E5 y E6 hechos. **E4** (fallos de comandos) necesita los mensajes de error del equipo | Abierta solo por E4 |
| 2 · Consolidación 2D/3D | Diccionario de variables (definición, unidades, supuestos, límites, prueba) generado desde el código; lectores NRRD y OME-TIFF solo si un conjunto aprobado los necesita; subpaquete `geovida.studies` | Una prueba impide que diccionario y código se separen; la suite completa sigue en verde sin cambiar ningún resultado | Por empezar tras la fase 0 |
| 3 · MORPHO-TRACE | MT-D ejecutado | Preregistro existente; anotación humana hecha | Bloqueada por anotador |
| 4 · 4D | Interfaz que distinga `longitudinal` y `pseudo_temporal` como tipos y se niegue a mezclarlos | Prueba que falla si una trayectoria transversal se etiqueta como longitudinal | Por empezar |
| 5 · 5D | ADR-007 aprobado; línea A preregistrada y ejecutada | Resultado de A publicado, sea cual sea | ADR aceptado; la línea A espera la autorización de descarga |
| 6 · Contribución original | Búsquedas R1 y R4; preregistro de D sobre un segundo conjunto | Resultado de la prueba única publicado, aunque sea negativo | R1 y R4 hechas el 30 nov. **H28 (réplica de D) cerrado el 1 dic**: H28b apoyada en otro centro (`docs/h28/RESULTADOS_H28.md`). **H29 (estrés) cerrado el 1 dic**: ante otra estructura y otra adquisición el certificado se abstiene (10,5 % de verdes), pero lo hacen las señales de estabilidad, no la guardia (`docs/h29/RESULTADOS_H29.md`). **H30 cerrado el 1 dic**: índice de estructura apoyado formalmente; en abdomen retira el 41 % de las verdes fuera de propósito (`docs/h30/RESULTADOS_H30.md`). Falta un umbral de estructura elegido con datos de desarrollo y probado en un conjunto nuevo |
| 7 · Humano retrospectivo | Segundo conjunto público con licencia (ADR-006) | Condiciones de ADR-006 anotadas antes de descargar | Depende de R1 |
| 8 · Validación externa | Protocolo y requisitos de colaboración institucional | Documento revisado por el autor; **nada de reclutamiento ni de pruebas en pacientes** | No empieza sin las anteriores |

> **Nota del 7 dic: estado de la tabla, sin cambiar sus criterios.**
> - **Fase 2:** cumplida el 7 dic (`docs/DICCIONARIO_VARIABLES.md`, `tests/test_variables.py`).
>   - Los lectores NRRD y OME-TIFF siguen sin hacer, porque ningún conjunto aprobado los necesita.
>     **Corrección del 8 dic:** esto era falso para NRRD. `geovida.formats` lee NRRD y MetaImage desde el Mandato
>     V6.0 §18, contrastado con SimpleITK (`tests/test_formats.py`), y H35 lo usó. Solo falta OME-TIFF.
>   - `geovida.studies` no se hará. Mover los módulos de estudio cambiaría las rutas de archivos cuyas huellas SHA-256
>     están anotadas en preregistros cerrados (H33, H34 y otros), y esas huellas dejarían de poder comprobarse.
> - **Fase 4:** ya estaba cumplida desde el 1 dic, aunque esta tabla decía «por empezar». `geovida.series` distingue
>   los tipos `longitudinal`, `transversal`, `pseudotiempo` y `simulacion`, y rechaza una serie declarada
>   longitudinal sin especímenes repetidos (`tests/test_series.py`; `docs/AUDITORIA_V5_2026-12-01.md`).
> - **Fase 5:** la línea A está preregistrada y ejecutada. H33 no fue evaluable y H34 se cerró el 7 dic.
> - **§5.3:** R2 y R3 se ejecutaron el 7 dic (`docs/estado_del_arte/BUSQUEDAS_R2_R3_2026-12-07.md`). Ningún conjunto
>   cumple los criterios de R2 siendo independiente de Matula 2021, y ningún recurso de pez cebra sirve hoy.

**Ramas:** el trabajo de las fases 2 en adelante se hará en ramas nuevas creadas desde `geovida/v0.1-desde-cero`
(por ejemplo `geovida/fase2-diccionario`), revisables por separado. No se fusiona, cierra ni cambia ninguna PR sin
autorización expresa.

## 10. Decisiones que esperan al autor

1. Aprobar, corregir o rechazar este diagnóstico y **ADR-007**.
2. Confirmar la línea principal D y las secundarias A y C.
3. Autorizar (o no) la descarga del conjunto de Matula et al. 2021 (CC0) para la línea A; antes se comprobarán
   archivo, tamaño y suma de comprobación.
4. Enviar los mensajes de error de E4.
5. Las decisiones ya pendientes del portal (fase 6 del mandato v3) y del asistente (modelo y alojamiento).
