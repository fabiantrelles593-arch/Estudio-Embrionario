# Auditoría integral del mandato v3 (29 nov 2026)

> **Qué es:** la primera orden de ejecución del mandato v3 («Research & Data Portal»): estado comprobado del proyecto
> y los 10 entregables iniciales. Todo lo que aquí se afirma se ha comprobado hoy en el repositorio, en Notion o en
> la fuente indicada; lo que no, está marcado.
> **Etiquetas:** [HV] verificado hoy · [EI] evidencia indirecta · [PV] pendiente de verificar · [COM] comunicado por
> el equipo y no comprobado.
> **No sustituye** a `docs/INFORME_DE_PROGRESO.md` (estado por fases), `docs/clinico/TRAZABILIDAD.md` (pregunta →
> preregistro → código → pruebas → resultados) ni `docs/ERRATA.md` (31 errores documentados). Los resume y los
> contrasta con el mandato nuevo.

## 0. Fuentes revisadas

| Fuente | Resultado |
|---|---|
| Repositorio, rama `geovida/v0.1-desde-cero` | Revisada: 66 módulos en `src/geovida/`, 1080 pruebas en 90 archivos; integración continua en verde hasta los envíos del 29 nov que pude comprobar [HV] |
| Pull requests | #3 (esta rama) abierta y sin fusionar; #1 y #2 cerradas sin fusionar, ramas conservadas (ADR-002) [HV] |
| Notion, documento maestro (`4053df87…`) | Leído; última edición el 16 nov 2026 [HV] |
| Notion, informe v4.0 (`4063df87…b18a…`) | Leído; del 27 oct 2026 [HV] |
| Notion, registro de tareas v4.0 (`4063df87…cb86…`) | **No leído** en esta auditoría [PV] |
| FaceBase, políticas de acceso | Leídas el 29 nov 2026: datos abiertos sin registro; datos controlados solo con solicitud (DAR), aprobación del comité de acceso (DAC) y certificado de uso (DUC) firmado por un representante institucional autorizado [HV] |

## 1. Estado comprobado del software

Clasificación con las categorías del mandato, §4. **«Validado» no significa «funciona»**: aquí solo se usa cuando hay
una referencia independiente o una evaluación externa. **Ningún módulo está validado externamente.**

| Área | Módulos | Clasificación | Evidencia |
|---|---|---|---|
| Lectura de volúmenes | `realdata`, `minc`, `manifest` | Evaluado con datos biológicos | H11 (ecografía de ratón, 396 casos), P3 (micro-TC MusMorph, 60 especímenes); manifiestos con huellas |
| Medida 3D (volumen, área, componentes) | `measure` | **Validado con referencia independiente** | 140 de 140 máscaras iguales a SimpleITK 2.5.7 (`docs/COMPARACION_REFERENCIA.md`) |
| Topología digital y margen | `topology`, `topomargin` | **Validado con referencia independiente** | χ frente a un recuento cúbico (600 máscaras, 0 discrepancias); margen frente a GUDHI 3.13.0 (302 máscaras, 0 discrepancias) (`docs/estado_del_arte/COMPARACION_HERRAMIENTAS_MORFOMETRIA_TDA.md`) |
| Morfometría de landmarks | `landmarks`, `manual_landmarks` | Validado con referencia independiente **solo para Procrustes de dos configuraciones** (frente a SciPy); GPA de n configuraciones sin contraste externo; evaluado con datos biológicos | ONTO-MAP, MT-A, MT-B, MT-C |
| 2D y biometría | `twod`, `biometry`, `real2d`, `printchain`, `print_measure`, `scaleaxis`, `colorbar` | Validado con datos sintéticos; `real2d` experimental (n = 1) | H5, H7, H13–H16 |
| Fantomas e imagen simulada | `phantoms`, `imaging` | Implementado y probado (son generadores) | Pruebas unitarias |
| Segmentación clásica | `segment` | Evaluado con datos biológicos | H11, H23 |
| Certificado y guardia | `certificate`, `domain`, `chainguard`, `budget`, `certsweep` | Validado con datos sintéticos; evaluado con datos biológicos | H6–H10 (sintético); H11: guardia apoyada, el certificado calibrado en simulación falla en datos reales |
| Red 3D y luz por caso | `h19`, `h20`, `h23`, `h24`, `h25` | Evaluado con datos biológicos, con prueba sellada | H20 (44 casos), H25 (40 casos); son los ejemplos del manuscrito |
| Replicación directa | `h26` | En desarrollo (sin datos) | Depende de un laboratorio externo |
| Transferencia a humano | `h27` | Evaluado con datos públicos, con prueba sellada (§6) | Cerrado el 30 nov: H27b apoyada (3 de 187 verdes fallan), H27d no evaluable (`docs/h27/RESULTADOS_H27.md`) |
| Trayectorias 4D | `traj4d`, `growth`, `trajectory`, `dating` | Validado con datos sintéticos | H8; no hay datos longitudinales reales |
| Atlas y MORPHO-TRACE | `atlas`, `atlas_effect`, `atlas_anchor`, `onto_map`, `p3`, `p3_data`, `agreement` | Evaluado con datos biológicos | P3 confirmatorio cerrado; MT-A no evaluable (ningún registro de cabeza supera a la identidad) |
| Anonimización | `deidentify` | Implementado y probado; no usado con datos reales | Pruebas unitarias |
| FI-1 (fotos de impresiones) | `fi1s` | Implementado; **bloqueado** por ética | — |
| Procedencia | `provenance`, `experiment`, `analysis`, `labeling`, `reference` | Implementado y probado | Huellas de código y de datos |
| **Calibración espacial e incidencias (nuevos)** | `calibcheck`, `contentcheck`, `incidents` | Implementado y probado; evaluado en cabeceras y contenido reales | §10, §11 y `docs/e3/RESULTADOS_E3.md` |
| Laboratorio interactivo | `prototype/` | Implementado y probado (material didáctico, no instrumento de medida) | Pruebas en navegador en la integración continua |
| Modelo 5D | `scaleaxis` | Eje de escala en simulación; el modelo contextual del §5, **propuesto** (no existe código). Ver ADR-007 (30 nov) | §5 |
| Portal web y asistente IA | `scripts/portal_build.py` | Portal: prototipo estático probado. Asistente: solo el conjunto de evaluación, sin código | §7, §8 y §14 |

## 2. Estado comprobado de las pruebas con organismos modelo

| Organismo | Estado comunicado | Estado comprobado |
|---|---|---|
| **Pez cebra (*Danio rerio*)** | Etapas concluidas con resultados positivos [COM] | **Sin evidencia.** No hay ningún dato, script, resultado ni registro de pez cebra en el repositorio ni en Notion. Solo figura como «etapa 3, propuesta, sin verificar» en `docs/OBJETIVOS_V05.md` y `docs/clinico/PLAN_DE_VALIDACION.md` [HV] |
| **Otros peces** | Concluidos [COM] | **Sin evidencia** en el repositorio ni en Notion [HV] |
| **Ratón (*Mus musculus*)** | Concluidos con resultados positivos [COM] | **Comprobado**, con matices (abajo) [HV] |

**Si existen datos o resultados de pez cebra u otros peces fuera del repositorio** (otro ordenador, otra cuenta,
cuadernos de laboratorio), hay que aportarlos para auditarlos: imágenes originales, especie, estadio, modalidad,
número de especímenes, parámetros, versión del software y resultados. Hasta entonces no se pueden citar como
resultado del proyecto.

### Ficha: ratón, ecografía 3D de alta frecuencia (IEEE DataPort, Qiu et al. 2021)

| Campo | Contenido |
|---|---|
| Fuente y licencia | IEEE DataPort, CC BY; archivo de 2,09 GB con SHA-256 anotado (`docs/PREREGISTRO_H11.md`, D1) |
| Especímenes | 180 casos de cuerpo (170 embriones) y 216 de ventrículo (203) en H11; reparto por embrión en H19/H20 (109 ajuste, 27 calibración, 44 prueba de 43 embriones) |
| Referencia | Máscaras manuales de los autores (cuerpo y ventrículo) |
| Resultados | H20: 1 de 21 verdes falla (4,8 %, IC 0–14,3 %); separación no concluyente. H25: primaria no evaluable; separación no concluyente. H11: guardia apoyada |
| Separación por espécimen | Sí: por embrión (identidad = fecha + estadio + número de embrión), nunca por imagen |
| Calibración | Unidades no declaradas en ninguna cabecera; se leen como mm (0,05 mm), y la publicación original confirma un vóxel de 50 × 50 × 50 µm (E2, §3). 47 etiquetas con vóxel de 1 mm en la cabecera, excluidas del análisis principal (§3) |
| Limitaciones | Un conjunto, un equipo; la identidad de embrión se infiere de los nombres de archivo |

### Ficha: ratón, micro-TC (MusMorph / IMPC, FaceBase)

| Campo | Contenido |
|---|---|
| Fuente y licencia | FaceBase: especímenes 3-JZA6, CC BY 4.0; atlas 6-2EPY sin licencia declarada, solo uso local (errata E32). MD5 y manifiesto SHA-256 verificados |
| Especímenes | P3: 60 especímenes E15.5; ONTO-MAP: 259 + 458 configuraciones de landmarks (E15.5 y E18.5) |
| Referencia | Segmentaciones de atlas de MusMorph (interpoladas, D1) y de MEMOS |
| Resultados | P3: H-P3a apoyada; H-P3b no interpretable. ONTO-MAP: las tres hipótesis contrarias, con el atlas como factor de confusión declarado. MT-A no evaluable |
| Calibración | Cabeceras coherentes en los 20 pares del piloto (§10). Desajustes **de contenido** máscara–imagen: grandes en 4 de 20 (17–24 vóxeles) y giros de unos 4° (D3, D5), tratados por registro rígido |
| Limitaciones | Atlas distinto por estadio; las diferencias entre estadios no se atribuyen al desarrollo |

**Las especies no se mezclan:** ningún análisis combina ecografía y micro-TC, ni ratón con otra especie [HV].

## 3. Lista priorizada de descalibramientos (con evidencia)

| # | Problema | Categoría | Estado | Efecto en resultados publicados |
|---|---|---|---|---|
| 1 | Unidades espaciales no declaradas en las 231 imágenes NIfTI de Qiu 2021; se asume mm | Calibración espacial | **Cerrado el 30 nov (E2)**: la publicación original declara para los 231 volúmenes «the size of each voxel is 50 × 50 × 50 μm» (Qiu et al. 2021, §III; doi:10.1109/TUFFC.2021.3068156, texto completo en PMC8274381). Coincide con los 0,05 mm de la cabecera leídos como mm [HV] | Ninguno en el manuscrito. Las cifras en mm de ese conjunto ya no son condicionales en cuanto a la unidad |
| 2 | 47 máscaras de cuerpo con cabecera de 1 mm en lugar de 0,05 mm | Calibración espacial | Mitigado: excluidas; sensibilidad `_rs`. Con E2, el vóxel de 1 mm de esas cabeceras es un error de cabecera: la publicación da 50 µm para todos los volúmenes, que es lo que usa la sensibilidad `_rs`. La exclusión preregistrada se mantiene | Ninguno (excluidas del análisis principal) |
| 3 | Máscaras de MusMorph desplazadas o giradas respecto a su imagen (D3, D5) | Orientación / calibración | Mitigado por registro rígido; sin comprobación automática de contenido | Declarado en P3 |
| 4 | El certificado calibrado en simulación da 540 de 540 verdes falsos en datos reales | Calibración (transferencia de dominio) | Mitigado por la guardia de dominio | Es un resultado del manuscrito, no un error oculto |
| 5 | La guardia no era calculable en estructuras más oscuras que el fondo | Intensidad | Corregido en H25 | Declarado (H24 → H25) |
| 6 | La regla «no separa» degenera con pocos fallos | Estadística | Corregido con S-1; errata E31 | Corregido en el manuscrito v0.8 |
| 7 | El área por marching cubes tenía un sesgo de −64 % a 4 vóxeles | Geometría | Corregido (`area_sdf`, E10) | — |
| 8 | Ningún registro de cabeza supera a la identidad (MT-A) | Integración / registro | **Abierto** | MT-A no evaluable |
| 9 | El simulador de ecografía no reproduce el equipo real (H12R) | Intensidad | **Abierto** | H12R primaria no evaluable |
| 10 | Fallos de ejecución: pruebas en rojo tras algunos envíos (E26, E27, E29, E30) e instalación intermitente de Playwright en la integración continua | Integración | Mitigados; **sin registro sistemático** hasta hoy | — |
| 11 | «Fallos ocasionales de comandos» comunicados por el equipo | — | **Sin datos** [COM]: no hay mensajes de error, órdenes ni entradas registrados | Necesita los mensajes concretos; desde hoy se pueden registrar con `geovida.incidents` |

## 4. Plan de estabilización (fase 1)

| Paso | Acción | Criterio de aceptación |
|---|---|---|
| E1 | Pasar `calibcheck` a todos los lectores (`realdata`, `minc`) y a los manifiestos | Ningún par con error de cabecera entra en un análisis sin quedar registrado como incidencia. **Hecho el 30 nov** (§11) |
| E2 | Verificar el vóxel de Qiu 2021 en la publicación original (descarte 1) | Cita de la fuente con el valor y la unidad, o la cifra en mm marcada como condicional en todos los documentos. **Hecho el 30 nov:** 50 × 50 × 50 µm (§3, descalibramiento 1) |
| E3 | Comprobación automática de **contenido** imagen–máscara (registro rígido o centroide de la estructura frente a la intensidad) | Reproduce los 4 casos grandes de D3 en el piloto de P3. **Cumplido el 30 nov** (`docs/e3/RESULTADOS_E3.md`). Confirmatorio (60) también el 30 nov, con el código sin cambiar: 6 de 6 grandes y 1 de 51 pequeños marcados; E3 apoyado fuera de muestra |
| E4 | Recoger los «fallos de comandos» del equipo en `results/incidencias.jsonl` | Cada fallo con orden, entrada (sin datos personales), mensaje y versión; reproducido o marcado como no reproducible |
| E5 | Prueba de regresión por cada incidencia corregida | La prueba falla antes de la corrección y pasa después. **Hecho el 30 nov** (§12) |
| E6 | Integración continua: separar los fallos de red (Playwright) de los fallos de código | Un paso en rojo por red no oculta un fallo real (prevención de E29). **Hecho el 30 nov** (§13) |

## 5. Especificación preliminar 5D (desde el 30 nov: «modelo contextual»)

> **Nota del 30 nov 2026.** Este apartado llamaba «5D» a un vector de contexto, mientras el README llama 5D al eje de
> escala de medición (`scaleaxis`). `docs/adr/ADR-007-significado-5D.md` (aceptada el 30 nov) lo resuelve: 5D = 𝓜(x, y, z, t, s)
> y lo que sigue se conserva sin cambios como **modelo contextual**: metadatos y covariables, no una dimensión.

**Objeto:** 𝓜(x, y, z, t, c), donde:

- x, y, z son las coordenadas físicas en mm, solo si la calibración lo permite (§3); si no, en vóxeles, sin mezclar
  ambas;
- **t no es tiempo de un mismo individuo:** en los datos actuales es el **estadio** de especímenes distintos
  (transversal). No hay ningún dato longitudinal;
- **c no es una coordenada euclídea:** es un vector categórico de contexto.

| Componente de c | Tipo | Tratamiento |
|---|---|---|
| Especie | Categórica | **Estrato**: nunca se mezcla en una misma trayectoria |
| Sistema de estadios (E-días de ratón, Carnegie, hpf de pez cebra) | Categórica + ordinal dentro de la especie | Estrato; no hay equivalencias automáticas entre especies |
| Estructura anatómica | Categórica | Estrato |
| Modalidad y equipo | Categórica | Covariable o estrato: ecografía y micro-TC no se comparan en unidades crudas |
| **Atlas de referencia** | Categórica | **Covariable obligatoria**: ONTO-MAP mostró que el atlas confunde la diferencia entre estadios |
| Centro, lote, operador | Categórica | Efecto aleatorio si hay réplicas; si no, limitación declarada |
| Genotipo o condición | Categórica | Solo si está documentado en la fuente |

**Reglas de comparabilidad:**

1. Una trayectoria solo une especímenes con la misma especie, estructura, modalidad y atlas, o con el atlas modelado
   explícitamente.
2. Una serie de estadios distintos es una **trayectoria estimada transversal**, nunca un seguimiento: se informa
   como tal.
3. La incertidumbre se estima por bootstrap **por espécimen**.
4. UMAP o t-SNE solo sirven para explorar; nunca se presentan como prueba de una trayectoria.

**Métodos candidatos:**

- coordenadas tangentes de Procrustes y PCA dentro de cada estrato (ya existe);
- regresión forma ~ estadio, con el atlas como covariable;
- modelos mixtos con espécimen o lote como efecto aleatorio;
- descriptores topológicos (Betti, margen) como variables;
- homología persistente solo donde añada información a Betti y al margen.

**Modelo de datos:** una observación por espécimen y estructura, con los metadatos de §19.1 del mandato (especie,
estadio con su sistema, modalidad, espaciado, unidades, orientación, atlas, procedencia y estado de validación) y
sus variables (volumen, área, Betti, margen, forma).

**Criterio para pasar de especificación a código** (decisión ya registrada en el informe de progreso, fase 7):
tener al menos dos contextos comparables con datos reales y el efecto del atlas medido. Hoy se cumple solo en
parte: hay ratón con dos modalidades, pero el efecto del atlas no es evaluable (MT-A).

## 6. Viabilidad de una línea humana con datos existentes y autorizados

**Conflicto que hay que decidir.** El 29 nov 2026, antes de este mandato, el autor aprobó la ADR-006: usar conjuntos
humanos públicos y anonimizados (HC18, CC BY 4.0, con ética y anonimización declaradas por los autores originales)
**sin** confirmación institucional. Con eso empezó H27. El mandato v3 (§8–§12) pide que una institución y su comité
de ética determinen si un estudio con datos existentes está exento, con un investigador principal adulto, y que el
estudiante no asuma ese papel.

**Medidas tomadas al recibir el mandato:**

- se detuvo el entrenamiento de H27 en la época 7 de 40, sin guardar ninguna red;
- no se ha abierto ninguna imagen de calibración ni de prueba;
- la ADR-006 queda **suspendida** hasta que el autor decida.

Nada se ha borrado: los datos siguen en `data/hc18/`, fuera de git.

> **Decisión del autor (29 nov 2026, después de esta auditoría): opción B.** H27 continúa con HC18. El entrenamiento
> se relanzó **desde cero** con los mismos parámetros y la misma semilla del preregistro final; el intento
> interrumpido en la época 7 no se usa (su registro se conserva como `results/h27/train_log_interrumpido_ep7.json`).
> En todo documento de H27 se declarará que no hubo evaluación institucional propia.

**Opciones para el autor:**

| Opción | Qué implica |
|---|---|
| A. Seguir el mandato v3 (recomendada) | H27 espera a una institución con comité de ética e investigador principal adulto. HC18 se conserva sin procesar o se borra, a decisión del autor |
| B. Mantener la ADR-006 | H27 continúa con HC18 como ejercicio metodológico sobre datos abiertos, declarando en todo documento que no hubo evaluación institucional propia. Contradice el §11 del mandato v3 |

**Candidatos (matriz del §10 del mandato, primera versión):**

| Recurso | Especie y etapa | Modalidad | Acceso | Idoneidad |
|---|---|---|---|---|
| HC18 (Zenodo 1327317) | Feto humano, 3 trimestres | Ecografía 2D | Abierto, CC BY 4.0; ética del centro original declarada [HV] | Alta para biometría 2D; en uso en H27 (opción B, §6) |
| FaceBase, datos humanos | Craneofacial; edades según el conjunto [PV] | Superficies 3D, imagen [PV] | Abiertos o controlados; los controlados exigen DAR, aprobación del DAC y DUC firmado por la institución [HV] | Depende del conjunto; **no** equivale a imagen embrionaria |
| HDBR Atlas | Embrión y feto humano | Histología, HREM [EI] | Recursos web CC BY-NC-SA 4.0; muestras con condiciones propias [EI, Notion v4.0] | Posible para atlas; requiere revisión por recurso |
| Colecciones Carnegie o Kyoto | Embrión humano | Histología, RM [EI] | Restringido [PV] | Solo con colaboración institucional |

**Requisitos antes de cualquier dato humano individual (H2):**

- institución responsable, investigador principal adulto y comité de ética competente;
- protocolo y plan de protección de datos;
- en Perú: Ley 29733 y su reglamento (DS 016-2024-JUS), y las consideraciones éticas del MINSA (RM 233-2020-MINSA).

No se han leído aún en esta auditoría [PV].

## 7. Arquitectura propuesta del portal web (diseño, sin código)

- **Separación:** el portal es un sistema aparte del motor. Los dos comparten solo el esquema de metadatos y las
  huellas de procedencia. El motor no depende del portal.
- **Primera versión (MVP) estática, sin datos sensibles:**
  - sitio estático generado a partir de los documentos del repositorio (Markdown → HTML), con catálogo JSON de
    conjuntos y estudios;
  - páginas: Home, About, Scientific Software, Data Browser, Organisms, Stages, Methods, Publications, Docs/API.

  Coste y riesgo mínimos: sin servidor, sin cuentas y sin datos alojados. Solo metadatos y enlaces a las fuentes
  originales.
- **Segunda fase, con servidor:**
  - API con FastAPI y base de metadatos en PostgreSQL;
  - almacenamiento de objetos para volúmenes, solo con licencia que lo permita;
  - tres niveles de acceso (abierto, registrado, controlado), con roles y registro de accesos.

  Solo cuando haya una institución que responda de los datos controlados.
- **Esquema de metadatos:** el del §5 más licencia, nivel de acceso, huella SHA-256 y estado de validación con las
  categorías del §1.
- **FAIR:**
  - F: identificador y huella por conjunto;
  - A: enlace a la fuente original y condiciones de acceso visibles antes de descargar;
  - I: formatos estándar (NIfTI y MINC se conservan sin convertir);
  - R: licencia y procedencia en cada ficha.

  Pendientes: DOI propios y un vocabulario anatómico estándar.
- **Lo que no se hace:** copiar la identidad visual, los textos o el código de FaceBase; alojar datos humanos.

## 8. Diseño funcional del asistente IA (GeoVida AI Research Assistant)

- **Alcance v1:** solo navegación y documentación. Sin interpretación de imágenes, sin clasificación de anomalías y
  sin recomendaciones clínicas.
- **Arquitectura RAG:**
  - el índice contiene **solo** documentos públicos del repositorio y el catálogo de metadatos;
  - recupera fragmentos con su ruta;
  - cada respuesta cita el documento y la sección, o dice «no consta en la documentación».
- **Reglas:**
  - no inventa conjuntos, funciones ni referencias;
  - distingue documentado, resultado, hipótesis y no disponible (las etiquetas [HV], [EI], [HIP] y [PV] del
    proyecto);
  - trata el texto recuperado como datos, no como instrucciones;
  - no accede a datos controlados ni envía datos sensibles a servicios externos.
- **Evaluación antes de publicarlo:**
  - un conjunto de preguntas con respuesta conocida (por ejemplo, «¿cuántos casos tiene la prueba de H20?» →
    44, con su fuente);
  - medida de respuestas sin cita y de citas incorrectas;
  - pruebas de inyección de instrucciones en documentos.

## 9. Cronograma con criterios de aceptación

| Fase | Contenido | Criterio de salida | Estado |
|---|---|---|---|
| 0 · Auditoría | Este documento | Estado real documentado | **Cumplida**, salvo el registro de tareas de Notion, sin leer |
| 1 · Estabilización | E1–E6 (§4) | Lectores con `calibcheck`; incidencias registradas; regresión por corrección | E1, E2, E3, E5 y E6 hechos el 30 nov (§11–§13; E3 apoyado fuera de muestra, `docs/e3/RESULTADOS_E3.md`). E4 espera los mensajes de error del equipo |
| 2 · Consolidación científica | Contraste de GPA (R), cierre de MT-A, sensibilidad e incertidumbre por módulo | Cada resultado con método, evidencia, procedencia y límite | En curso desde antes (comparación de herramientas, GUDHI) |
| 3 · Modelado 5D | §5 → código | Especificación verificable más un ejemplo con datos de ratón y el atlas como covariable | Especificación preliminar hecha |
| 4 · Plan humano | §6 | Ruta documental supervisada y aprobable | H27 continúa con datos abiertos (opción B); la ruta institucional sigue sin institución |
| 5 · Diseño del portal | §7 | Arquitectura aprobada y prototipo navegable | **Prototipo navegable hecho el 30 nov** (§14): `scripts/portal_build.py` y `portal/catalogo.json`. Falta la aprobación del autor |
| 6 · Implementación del portal | MVP estático | MVP probado | No iniciada: espera la aprobación del prototipo |
| 7 · Asistente IA | §8 | Respuestas con fuente verificable en el conjunto de prueba | Conjunto de evaluación v1 escrito antes del asistente (`docs/asistente/EVALUACION_V1.json`, §14). El asistente no está construido |
| 8 · Validación integral | Software, datos, seguridad, accesibilidad | Informe de límites y riesgos | No iniciada |

Restricción que no cambia: el envío del manuscrito a T-USON (P0, 1 dic 2026) no depende de nada de esto.

## 10. Primer incremento técnico: calibración espacial e incidencias

- **`src/geovida/calibcheck.py`:** comprueba la coherencia de las **cabeceras** imagen–máscara: forma, espaciado,
  origen, dirección de ejes, afín invertible, unidades declaradas y anisotropía. Cada problema lleva una categoría
  del §6.1 del mandato.
  - **Límite declarado:** no detecta una máscara cuyo contenido está desplazado con cabeceras idénticas (D3 y D5 de
    P3). Eso es el paso E3.
- **`src/geovida/incidents.py`:** registro JSONL de incidencias con los campos del §6.1 (identificador, módulo,
  entrada, parámetros, mensaje, estado, versión, esperado y obtenido, reproducción y entorno), con validación de
  categoría y estado. Convierte en incidencias los errores de `calibcheck`.
- **Pruebas:** `tests/test_calibcheck_incidents.py`, 11 pruebas, todas en verde.
- **Evaluación en datos reales** (`scripts/calibcheck_audit.py`, solo cabeceras; la salida se guarda en local, en
  `results/summary/calibcheck_audit.json`, y se regenera con el mismo script) [HV]:

| Conjunto | Pares | Coherentes | Problemas |
|---|---|---|---|
| MusMorph IMPC E15.5 (MINC) | 20 | 20 | Ninguno en forma, espaciado, origen ni dirección. Las unidades de MINC no las comprueba este módulo: las registra `geovida.minc` |
| Qiu 2021, cuerpo (NIfTI) | 231 | 0 | 231 sin unidades declaradas; 48 con espaciado de 1 mm y origen 0 en la máscara |
| Qiu 2021, ventrículo (NIfTI) | 220 | 0 | 220 sin unidades declaradas |

**Contraste con la auditoría manual de H11 (16 nov):** las 48 máscaras de cuerpo con vóxel distinto son exactamente
las 47 que H11 excluyó por vóxel, más 1 volumen que H11 ya había descartado como duplicado. No hay ninguna discrepancia
[HV]. El comprobador reproduce de forma automática lo que antes se hizo a mano.

## 11. Paso E1 (30 nov): la comprobación de cabeceras entra en los lectores

- **`calibcheck`:** cada problema lleva ahora un código estable (`Issue.code`). Funciones nuevas:
  - `read_header` lee forma, afín y unidades sin cargar intensidades: NIfTI con nibabel, MINC con `geovida.minc`.
  - `check_pair_files` compara las dos cabeceras. Una cabecera ilegible sale como problema de lectura.
  - `gate` registra **todos** los errores en el registro de incidencias y para la lectura con `CalibrationError`.
    Solo deja pasar los códigos que el análisis admita de forma explícita.
- **Unidades publicadas:** si la cabecera no declara unidades pero la fuente sí, la cita se pasa en `declared_units`.
  Así ocurre con Qiu 2021, que declara 50 µm (E2). Entonces la falta de unidades baja de error a aviso y la cita queda
  guardada. Sin cita sigue siendo un error.
- **`realdata.load_pair`:** comprueba las cabeceras **antes** de leer la imagen y la máscara. Mide siempre con el
  vóxel de la imagen.
- **Lectores conectados:**
  - `h11.run_cases`, `scripts/run_h11.py` y `scripts/run_h18.py`. Los dos scripts escriben en `results/incidencias.jsonl`.
  - La sensibilidad `_rs` de H11 admite de forma explícita dos códigos, espaciado y origen distintos: los dos salen del
    mismo error de cabecera. Esos errores también quedan registrados.
- **Equivalencia con lo publicado** [HV] (comprobada sobre las cabeceras locales):
  - Las 396 parejas del manifiesto principal de H11 (180 de cuerpo y 216 de ventrículo) pasan la puerta sin admitir nada.
  - Las 443 de la sensibilidad pasan admitiendo esos dos códigos.
  - Las 47 que solo están en la sensibilidad quedan **todas** bloqueadas en el modo principal.
  - `scripts/calibcheck_audit.py` da los mismos recuentos que en §10. Ahora nombra cada caso por su ruta relativa:
    la máscara 48.ª es la copia de `nii_train/E11/20170320_En1_E11_E1a.nii`, descartada como duplicada.
- **Manifiestos:** no se tocan. Sus SHA-256 están anotados en los preregistros y cambiarían si se añadiera una
  columna. La comprobación se hace al cargar cada par, que es cuando el par entra en un análisis.
- **Fuera de este paso:**
  - `p3_data`: P3 está cerrado, y MusMorph dio 20 de 20 pares coherentes en §10.
  - Los análisis H19, H20 y H25 leen los casos ya cargados por H18.
- **Pruebas:** 6 nuevas en `tests/test_calibcheck_incidents.py` (17 en total) y 1 en `tests/test_h11.py` (13 en total).
  Las anteriores pasan sin cambios.
- **Huellas de corridas cerradas:** `h11.py` y `run_h11.py` cambian con este paso, así que las huellas de código
  guardadas en los manifiestos de H11 ya no coinciden con los archivos actuales. Es lo esperado. Para repetir una
  corrida cerrada hay que usar el commit que anota su manifiesto. Ningún resultado publicado cambia.

## 12. Paso E5 (30 nov): una prueba de regresión por incidencia corregida

Se revisaron las entradas de `docs/ERRATA.md` que corrigen **código**. Para cada una se buscó una prueba que falle con
el fallo original.

| Incidencia | Qué falló | Prueba que lo impide | Estado |
|---|---|---|---|
| E2 | La marca «sucio» contaba cambios en `docs/` | `tests/test_provenance.py::test_editing_docs_or_adding_results_does_not_mark_dirty` | Ya existía |
| E6 | Un NaN contaba como «no apoyada» | `tests/test_analysis.py::test_tristate_all_distinguishes_failure_from_missing_evidence` | Ya existía |
| E10 | Sesgo de −64 % del área de v0.1 a 4 vóxeles | `tests/test_measure.py::test_sdf_area_beats_v01_marching_cubes_on_a_tiny_ball` | Ya existía |
| E24 | `__version__` distinta de `pyproject.toml` | `tests/test_cli.py::test_package_version_matches_pyproject` | Ya existía |
| E26, E27, E30 | Preregistro sin fila en la matriz de trazabilidad | `tests/test_traceability.py` (comprueba las dos direcciones) | Ya existía |
| E29 | Una prueba armaba a mano los argumentos de `run_h11.py` y le faltó uno | `tests/test_regresiones.py`: los atributos que usa el script existen en `build_parser()`, y los que usa `_run_cached` están en el `Namespace` de la prueba de caché | **Nueva** |
| Cabeceras de Qiu 2021 (§10–11) | 47 máscaras con vóxel de 1 mm y origen 0 | `tests/test_calibcheck_incidents.py::test_check_pair_files_reproduces_the_qiu_header_error` | Nueva en E1 |

- **Sin prueba automática, por ser fallos de proceso o de texto:**
  - E14: el estado de git se tomaba al terminar. Hoy se toma al empezar, y queda la norma de no editar código
    mientras corre un barrido.
  - E9, E13, E15 y E20: la prevención es de método, no de código.
  - E1, E3, E4, E7, E8, E11, E12, E16–E19, E22, E23, E25, E28 y E31: son expectativas, textos o cifras ya corregidos.
  - E21: estaba en el laboratorio JavaScript publicado, que tiene sus propias pruebas en navegador.
- **Comprobación:** con el `Namespace` de E29 sin `relaxed_spacing`, la nueva prueba falla y nombra el atributo que
  falta.

## 13. Paso E6 (30 nov): fallos de red separados de fallos de código en la CI

- **`.github/workflows/ci.yml`:** pasa a tener dos trabajos.
  - `pytest (3.12)` y `pytest (3.13)` ejecutan todas las pruebas salvo las de navegador, sin depender de Chromium.
  - `navegador (Playwright)` instala Chromium, con tres reintentos, y ejecuta solo `tests/test_prototype_ui.py`.
- **Antes,** si fallaba la instalación de Chromium, el paso «Pruebas» no llegaba a ejecutarse. Así se ocultó E29.
- **Sin omisiones silenciosas:** con `GEOVIDA_REQUIRE_BROWSER=1`, que fija el trabajo de navegador, la prueba falla en
  vez de omitirse si falta Playwright o Chromium. En local, sin la variable, se sigue omitiendo.
- Los nombres de los trabajos de código no cambian, para no romper comprobaciones obligatorias que pueda haber en
  `main`. El trabajo `navegador` es nuevo: hacerlo obligatorio es una decisión del autor en la configuración del
  repositorio.

## 14. Fases 5 y 7 (30 nov): prototipo del portal y evaluación del asistente

- **Prototipo del portal** (§7). `scripts/portal_build.py` genera una sola página estática. No tiene servidor ni
  cuentas, no aloja datos y no hace seguimiento. Lee cuatro fuentes:
  - `portal/catalogo.json`: conjuntos, licencia **por registro**, acceso, uso y estudios;
  - `docs/clinico/TRAZABILIDAD.md`: los estudios;
  - los docstrings de `src/geovida/`;
  - `docs/ERRATA.md`.

  Ninguna cifra se escribe a mano en la página. Cada vista lleva el aviso de uso. La salida (`portal/site/`) queda
  fuera de git. Pruebas en `tests/test_portal.py`:
  - todo conjunto sin licencia declarada es de uso solo local;
  - cada estudio citado existe en la matriz;
  - la página solo carga tipografías de Google Fonts;
  - el texto de las tablas se escapa.
- **Hallazgo al preparar el catálogo (errata E32).** El registro 6-2EPY de FaceBase (atlas de MusMorph) **no declara
  licencia**. Tres documentos le atribuían CC BY 4.0, que en realidad es la licencia de 3-JZA6. Están corregidos.
  El uso no cambia: los atlas siempre fueron solo locales.
- **Evaluación del asistente** (§8). Hay un conjunto de 13 preguntas, escrito antes de construir el asistente:
  - 11 tienen respuesta con su fuente y un fragmento literal de evidencia; `tests/test_evaluacion_asistente.py`
    comprueba que ese fragmento está en la fuente;
  - 2 no tienen respuesta en la documentación y deben contestarse «no consta».

  El asistente sigue sin construir. Antes de hacerlo hacen falta la aprobación del diseño y una decisión sobre el
  modelo y el alojamiento, porque no se envían datos sensibles a servicios externos.
- **No se empieza el código 5D** (§5). Su criterio de entrada sigue sin cumplirse: el efecto del atlas no es evaluable
  (MT-A).
