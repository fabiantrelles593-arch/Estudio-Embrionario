# Estado de GEOVIDA 2.0 frente a sus criterios de aceptación

> Revisión del 13 dic 2026, rama `geovida/bioimagen`. Cada fila dice qué existe y dónde comprobarlo. «Cumplido» solo
> se usa cuando la función está construida, probada y publicada. Que algo aparezca en la página no basta.
>
> Decisión del autor del 13 dic 2026: **sin servidor**. Todo lo que necesita una API, una base de datos o cuentas de
> usuario queda bloqueado por esa decisión, no por falta de trabajo.

## Bloque XII: los 22 criterios

| # | Criterio | Estado | Dónde se comprueba |
|---|---|---|---|
| 1 | No es solo un portal de metadatos | Cumplido | Visor `/visor/`, laboratorios, motor de Python en el navegador |
| 2 | Activos inventariados | Cumplido | `data/manifests/bioimage_assets.json` (4600 registros), `/inventario/`, `tests/test_inventario_activos.py` |
| 3 | Imágenes autorizadas recuperadas y visibles | Cumplido | 21 especímenes, 109 derivados con huella; `verificar_despliegue --completo` |
| 4 | Visor 2D y 3D funcional | Cumplido (14 dic) | Cortes en los tres ejes (`/visor/`) y visor volumétrico 3D (`/volumen/`) de los 21 especímenes: WebGL2, máxima intensidad, composición y superficie de las etiquetas, recorte, giro y lectura del vóxel en mm. Volúmenes submuestreados por paso entero y comprobados contra las tiras (`scripts/build_volumen3d.py`, `tests/test_volumen3d.py`, `web/visor/test/volgeom.test.mjs`) |
| 5 | Disponibilidad independiente del certificado | Cumplido | Las máscaras con cabecera rechazada se ven y no se miden (ERRATA E34; `tests/test_perfil_3d.py`) |
| 6 | Todos los estudios representados | Cumplido | `/evidencia/` con los 60 estudios y su estado |
| 7 | Datos con imagen frente a estudios documentales | Cumplido | Estados `METADATA_ONLY` (H36) y `EXTERNAL_ONLY` (H32) en el inventario |
| 8 | Laboratorios utilizables | Cumplido | Los siete laboratorios completos (abajo) |
| 9 | Laboratorios conectados con el motor Python | Cumplido | Pyodide; 18 casos de paridad con CPython en `engine/paridad.json` |
| 10 | Morfometría con entradas biológicas verificables | Cumplido | `2d.corte` y `3d.perfil` sobre derivados con SHA-256 |
| 11 | Topología con máscaras y segmentaciones | Cumplido | Betti por estructura en `3d.perfil`; `twod.betti_2d` |
| 12 | Módulo de modelos morfológicos sintéticos propios | Cumplido (13 dic) | `src/geovida/morphogen.py`, `/morfogenesis/`, `tests/test_morphogen.py` |
| 13 | Modelos sintéticos diferenciados de las observaciones | Cumplido | Etiqueta en la página, en cada registro y grabada en los píxeles de cada fotograma |
| 14 | Espacio privado de investigación | **Bloqueado** | Necesita cuentas y almacenamiento en un servidor (decisión «sin servidor») |
| 15 | Permisos de los datos respetados | Cumplido | Restringidos sin publicar (`test_inventario_activos.py`); sin fetales NC-SA |
| 16 | Resultados vinculados a sus fuentes | Cumplido | Cada registro lleva la huella de su entrada, la huella git de cada módulo y la solicitud original |
| 17 | Informes reproducibles | Cumplido (14 dic) | Registros JSON verificables (`weblab.verify`) e informe descargable de 13 apartados (`geovida.report`, botón del laboratorio y `scripts/informe.py`; `tests/test_report.py`) |
| 18 | Pruebas científicas existentes conservadas | Cumplido | Suite completa en verde (ver «Comprobación») |
| 19 | Pruebas automáticas de imágenes e interfaz | Cumplido | Playwright en CI con Chromium, Firefox y WebKit; `verificar_despliegue --completo` |
| 20 | Funciona en ordenador y móvil | Cumplido | Comprobado a 375 px sin desplazamiento horizontal en `/inventario/` y `/morfogenesis/` (13 dic); las pruebas de navegador de la CI cubren el resto |
| 21 | Documentación técnica completa | Cumplido | `docs/plataforma/MANUAL_TECNICO.md`, `MANUAL_USUARIO.md`, notas por laboratorio |
| 22 | Ningún resultado experimental o clínico inexistente | Cumplido | `docs/ERRATA.md` (E1–E35); sin afirmaciones clínicas |

## Laboratorios (bloque IV)

| Laboratorio | Estado | Qué falta |
|---|---|---|
| 1. Morfometría | Completo | — |
| 2. Topología | Completo | — |
| 3. Segmentación (Dice, IoU, HD95, ASSD) | Completo | — |
| 4. Comparación morfológica | Completo (13 dic) | `/comparacion/`: 139 embriones de control de Qiu 2021, embrión como unidad, IC por embrión y por fecha. Mutantes frente a controles queda en TRACE-D (preregistrado) |
| 5. Modelos sintéticos de morfogénesis | Completo (13 dic) | H38 (borrador, sin aprobar) para las preguntas abiertas |
| 6. Validación multiescala | Completo (14 dic) | `/multiescala/`: los 13 especímenes del visor con imagen a ×1, ×2 y ×4 (máscaras y certificado) y la deriva ×2 de los 231 perfiles de Qiu. Nota: `LABORATORIO_6_MULTIESCALA.md` |
| 7. Fiabilidad y certificación | Completo (14 dic) | Ficha de fiabilidad de cada uno de los 21 especímenes del visor (`geovida.reliability`: certificate, domain, agreement, topomargin; chainguard declarado no aplicable). Abstención como resultado; la imagen se muestra siempre. Nota: `LABORATORIO_7_FIABILIDAD.md` |

## Otros bloques

| Bloque | Estado |
|---|---|
| I. Auditoría | Hecha (auditorías V3–V6 y la de bioimagen) |
| II. Imágenes | Hecho. OME-Zarr 0.6 evaluado el 14 dic (`docs/portal/EVALUACION_OME_ZARR.md`): exportación opcional y verificada con zarr-python y ome-zarr-models; no sustituye a los originales |
| III. API y arquitectura de servidor | **Bloqueado** (sin servidor) |
| V. Conjuntos de datos | Hecho en el inventario; los fetales NC-SA siguen sin publicar por decisión del autor |
| VI. Espacio de trabajo y carga | **Bloqueado** en lo que necesita servidor. La carga local en el navegador sí existe: el archivo no sale del equipo |
| VII. Experiencia visual | Hecha |
| VIII. Asistente | Hecho sin modelo de lenguaje (14 dic). GeoVida AI busca en la documentación y cita la fuente, y se abstiene cuando ningún pasaje cubre la pregunta. El planificador (`/planificador/`, `geovida.planner`) ayuda a configurar un análisis con 56 combinaciones de preguntas cerradas y dice qué falta cuando el portal no lo hace. Los resúmenes técnicos por motor y por grupo copian campos de `portal/estudios.json`, con su fuente (`tests/test_planner.py`). Lo que no hace: redactar texto libre ni responder preguntas abiertas más allá de devolver pasajes |
| IX. Trazabilidad e informes | Hecho: registros completos e informe de 13 apartados, también para abstenciones, rechazos y errores. El commit no se registra en la ejecución; se recupera de la huella de blob de cada módulo |
| X. Calidad y seguridad | Hecho en lo que no necesita servidor (CSP por página, sin secretos en el código, validación de archivos). Lo de backend está bloqueado |

## Comprobación de esta revisión

- Los comandos y sus resultados están en el `CHANGELOG.md` de cada entrega.
- La CI de la rama ejecuta la suite completa y las pruebas de navegador en tres motores.
