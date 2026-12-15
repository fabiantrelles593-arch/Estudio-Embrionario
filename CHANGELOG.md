# Registro de versiones

Cambios de Geometría de la Vida desde la versión 1.0.0, del más reciente al más antiguo. Cada entrada cita sus
commits; `tests/test_publicacion_fase8.py` comprueba que existen en el historial. Los resultados de los estudios no
cambian por una versión: las correcciones van a `docs/ERRATA.md`.

## [Sin versión] — rama `geovida/bioimagen`

Reingeniería «bioimagen» según el prompt maestro (fases 1 a 8). No tiene número de versión: lo decide el autor al
cerrar la rama.

### Acuerdo entre dos máscaras 3D subidas (15 dic 2026)
- Nueva operación `3d.acuerdo` del laboratorio 3D: compara dos volúmenes `.npy`, `.nrrd` o `.mha` del usuario con
  `agreement.compare_masks` (Dice, IoU, HD95 y ASSD en mm, volúmenes en mm³) con el vóxel anisótropo. Exige el vóxel
  en mm (declarado o de la cabecera) y la misma rejilla: si la forma o el vóxel difieren, se niega; no registra ni
  remuestrea. El origen de cada máscara es declarado, como en `2d.acuerdo`.
- «Segmentación» con volúmenes 3D propios y escala conocida pasa a estar disponible en el planificador (23 de 56
  planes); con escala desconocida sigue sin estarlo y da la alternativa sin mm fuera del portal.
- Caso nuevo en la prueba de paridad navegador ↔ CPython, apartado del informe de investigación y pruebas en
  `tests/test_weblab.py` y `tests/test_planner.py`.

### Acuerdo entre dos máscaras 2D subidas (14 dic 2026)
- Nueva operación `2d.acuerdo` del laboratorio 2D: compara dos máscaras PNG o JPEG del usuario con
  `agreement.compare_masks` (Dice, IoU, HD95, ASSD). Exige la escala en mm por píxel y el mismo tamaño en píxeles;
  no alinea ni remuestrea. El origen de cada máscara (manual, automática, desconocido) es declarado y queda en el
  registro; si la referencia no es manual, el registro dice que es acuerdo entre dos segmentaciones, no exactitud.
- Cierra el hueco que el planificador señalaba: «segmentación» con máscaras 2D propias y escala conocida pasa a estar
  disponible (22 de 56 planes). Con volúmenes 3D propios sigue sin operación en el portal.
- Caso nuevo en la prueba de paridad navegador ↔ CPython, apartado del informe de investigación (`geovida.report`) y
  pruebas en `tests/test_weblab.py` y `tests/test_planner.py`.

### Planificador de análisis y resúmenes técnicos (14 dic 2026, GEOVIDA 2.0 bloque VIII)
- Nuevo `src/geovida/planner.py`: reglas fijas, sin modelo de lenguaje. A partir de qué se quiere medir, con qué datos
  y si se conoce la escala, dice qué página y qué operación del motor usar, qué entrada piden, qué devuelven, qué
  comprobar y qué límites tienen. De las 56 combinaciones, 21 están disponibles en el portal; las otras 35 nombran el
  componente que falta (por ejemplo, ninguna operación recibe dos máscaras subidas) y lo que sí se puede hacer.
- Resúmenes técnicos extractivos de los 60 estudios por motor y por grupo, con el documento fuente de cada uno; los
  grupos de evidencia (simulación, metodológico, animal, humano) se cuentan por separado.
- `scripts/build_planificador.py` escribe `portal/planificador.json`; nueva página `/planificador/`
  (`web/visor/src/planificador.ts`), enlazada desde GeoVida AI.
- Pruebas: `tests/test_planner.py` y una prueba de navegador en `tests/test_portal_e2e.py`.

### Evaluación de OME-Zarr 0.6 (14 dic 2026, GEOVIDA 2.0 bloque II)
- Nuevo `src/geovida/omezarr.py`: escribe, lee y comprueba OME-Zarr 0.6 (Zarr v3, gzip) sin dependencias nuevas,
  con pirámide por submuestreo de paso 2 sin interpolar y grupo `labels` con `image-label`.
- `scripts/evaluar_omezarr.py` convierte tres originales del visor (Qiu E10 y E14, MusMorph 0040) y comprueba que
  cada nivel vuelve idéntico. Informe en `results/summary/omezarr_evaluacion.json`; almacenes fuera de git.
- Resultado: conversión exacta en los tres. NIfTI ocupa unas diez veces menos; el MINC crece ×1,8 porque su
  reescalado por corte obliga a guardar float32. La vista general en OME-Zarr pesa más que los mosaicos del visor 3D.
  Recomendación en `docs/portal/EVALUACION_OME_ZARR.md`: exportación opcional, sin convertir el catálogo ni cambiar
  el visor.
- Comprobación independiente (zarr-python 3.4.2, ome-zarr-models 1.9.1 y ome-zarr-py 0.21.0, instalados en local con
  permiso del autor; no son requisitos): zarr lee lo mismo y los tres almacenes pasan los modelos 0.6. La primera
  versión de MusMorph fallaba (etiqueta 98 con color y sin propiedad): corregido, y `omezarr.validate` comprueba ya esa
  regla. ome-zarr-py no entiende los ejes de 0.6.
- Pruebas: `tests/test_omezarr.py`.

### Visor volumétrico 3D (14 dic 2026, GEOVIDA 2.0 criterio 4)
- Nueva página `/volumen/`: el volumen entero de los 21 especímenes del visor, dibujado con WebGL2 en tres modos
  (máxima intensidad, composición, superficie de las etiquetas), con recorte por ejes, giro, zoom, vistas por eje,
  barra de escala en mm y lectura del vóxel bajo el puntero. No mide.
- `scripts/build_volumen3d.py` genera los volúmenes: paso entero sin interpolar (lado mayor ≤ 192 vóxeles), la misma
  ventana y las mismas etiquetas que las tiras del visor, y una comparación vóxel a vóxel con ellas antes de
  escribir. Ficha versionada en `portal/volumen3d.json`; los mosaicos PNG quedan fuera de git.
- `web/visor/src/volumen.ts` (página y sombreador), `volgeom.ts` (geometría pura) y `red.ts` (descarga con huella,
  ahora compartida con el visor de cortes).
- Pruebas: `tests/test_volumen3d.py`, `web/visor/test/volgeom.test.mjs` y tres pruebas nuevas en
  `tests/test_portal_e2e.py`.

### Informe de investigación de 13 apartados (14 dic 2026, GEOVIDA 2.0 bloque IX)
- Nuevo `src/geovida/report.py`: convierte un registro del laboratorio en un informe Markdown con los 13 apartados del
  bloque IX, sin recalcular. Una ficha de método por cada operación de `weblab.OPS`; referencias solo con DOI comprobado.
- El botón del laboratorio «Informe de investigación (13 apartados)» lo genera en Pyodide con ese mismo código; antes
  el informe se escribía en JavaScript y no tenía esos apartados. `scripts/informe.py` hace lo mismo en la terminal.
- Las abstenciones, las entradas rechazadas y los errores también producen informe, con su estado.
- Pruebas: `tests/test_report.py` y un paso más en la prueba de Pyodide de `tests/test_portal_e2e.py`.

### Laboratorio 6: validación multiescala (14 dic 2026, GEOVIDA 2.0 bloque IV)
- Nuevo `src/geovida/multiscale.py`: el eje de escala (`scaleaxis`, ×2 y ×4) sobre las máscaras y las imágenes reales
  del visor, con el certificado a cada escala, y la deriva ×2 de los 231 perfiles de Qiu por estadio.
- `scripts/build_multiescala.py` genera `portal/multiescala.json`. La escala ×1 coincide con la del laboratorio 7 (lo
  comprueba una prueba).
- Página `/multiescala/` y nota `docs/plataforma/LABORATORIO_6_MULTIESCALA.md`.
- Resultado: en Qiu, la segmentación automática cambia ≤ 2,6 % a ×2, pero queda de +113 a +848 % por encima de la
  máscara manual a todas las escalas (deriva pequeña no es fiabilidad). La topología de 9 de 11 máscaras manuales
  cambia a ×2. No aparece ninguna luz verde al engrosar.

### Laboratorio 7: fiabilidad y certificación en el visor (14 dic 2026, GEOVIDA 2.0 bloque IV)
- Nuevo `src/geovida/reliability.py`: junta certificate, domain, agreement y topomargin en una ficha por espécimen;
  chainguard se evalúa y se declara no aplicable (volúmenes 3D, no biometría 2D).
- `scripts/build_fiabilidad.py` genera `portal/fiabilidad.json` para los 21 especímenes del visor, comprobando la
  huella de cada original.
- Panel «Fiabilidad técnica (laboratorio 7)» en `/visor/`. La imagen se muestra siempre; la abstención es un
  resultado.
- Resultado: 18 abstenciones y 3 fichas evaluadas. Sin la guardia de dominio, las 39 luces de volumen habrían sido
  verdes; con ella, ninguna. Dos luces verdes de topología pasan la guardia y llevan el aviso de H11e. Nota:
  `docs/plataforma/LABORATORIO_7_FIABILIDAD.md`.

### Laboratorio 4: comparación estadística entre estadios (13 dic 2026, GEOVIDA 2.0 bloque IV)
- Nuevo `src/geovida/stagecomp.py`: los 231 perfiles de Qiu 2021 agrupados en 139 embriones de control, con la
  mediana por estadio y su IC 95 % por bootstrap, por embrión y por fecha de adquisición (posible camada).
- Cada exclusión queda con su motivo: genotipo, carpeta `nii_hard`, estadio de la carpeta distinto del nombre,
  exploraciones repetidas.
- `scripts/build_comparacion.py` genera `portal/comparacion_qiu.json` con la huella de los perfiles.
- Página `/comparacion/` y nota `docs/plataforma/LABORATORIO_4_COMPARACION.md`. El mínimo de fechas para el intervalo
  por conglomerados se subió de 3 a 5 a la vista de un resultado; está declarado en la nota.

### Laboratorio 5: modelos morfológicos sintéticos (13 dic 2026, GEOVIDA 2.0 bloque IV)
- Nuevo `src/geovida/morphogen.py` con tres modelos:
  - flujo por curvatura (level set);
  - reacción-difusión de Gray-Scott;
  - deformación por un campo de desplazamiento.
- Cada modelo se comprueba frente a una verdad analítica en `tests/test_morphogen.py`.
- Nuevas operaciones `sint.flujo`, `sint.rd` y `sint.deformacion` en `weblab`, con tres casos de paridad nuevos (18 en
  total).
- Página `/morfogenesis/` con un editor de parámetros, fotogramas con la etiqueta de modelo sintético grabada,
  curvas, comparación con la verdad y el registro de cada ejecución.
- `docs/h38/PREREGISTRO_H38_BORRADOR.md`: tres preguntas sobre qué rompe la discretización. Es un borrador sin
  aprobar y no se ha medido nada.

### Página «Inventario de imágenes» (13 dic 2026, GEOVIDA 2.0 bloque II §2.4)
- `/inventario/`: totales por estado calculados en el inventario, archivos por conjunto y estado, una miniatura con
  huella comprobada por espécimen del visor y la lista de los 4600 archivos con filtros y buscador.
- `verificar_despliegue --completo` exige las miniaturas y rechaza un inventario con activos ausentes o pendientes.

### Inventario central de activos y ejecuciones reales repuestas (13 dic 2026, GEOVIDA 2.0 bloque II)
- `data/manifests/bioimage_assets.json`: 4600 activos, uno por archivo, con huella, cabecera, licencia y uno de los
  nueve estados de disponibilidad; 122 visibles en el sitio, ninguno ausente ni pendiente
  (`docs/portal/INVENTARIO_ACTIVOS_BIOIMAGEN.md`).
- ERRATA E35: Motor 2D y Motor 3D vuelven a mostrar las 33 ejecuciones reales del motor (6 casos HC18, volúmenes de
  Qiu, series 4D y 5D). La comprobación previa al despliegue rechaza un sitio sin ellas, y las trazas de error se
  publican sin la ruta de la máquina.
- ERRATA E34: las máscaras rechazadas por la comprobación de cabeceras se dibujan con aviso y no se miden.

### Perfil 3D en el visor (13 dic 2026)
- «Perfil 3D del espécimen»: volumen, superficie y Betti de cuerpo y ventrículos de Qiu 2021 en el volumen completo,
  a escala nativa, ×2 y ×4, con la regla de fiabilidad del perfil (propuesta D). Reproduce los perfiles del 3 dic.
- Siete volúmenes de máscaras manuales publicados como derivados (unos 325 KB en total).

### Laboratorio de segmentación en el visor (13 dic 2026)
- «Comparar con un umbral automático»: un segmentador preregistrado del motor frente a la segmentación manual de
  Qiu 2021, con Dice, IoU, HD95, ASSD y la capa de diferencias. Solo donde la referencia es manual y hay imagen.
- `scripts/verificar_despliegue.py` comprueba también los bytes del motor tal como los recibe el navegador.

### Fase 8 — Publicación (13 dic 2026)
- Manuales de instalación, de usuario y técnico, y política de datos, en `docs/plataforma/`.
- `scripts/verificar_despliegue.py`: comprobación previa a cada despliegue.
- Este registro de versiones.
- Autor del paquete en `pyproject.toml`: «Benjamín F. Ugarte Trelles», como en `CITATION.cff` (decisión del autor).

### Fase 7 — Validación (13 dic 2026)
- Mapa de las pruebas mínimas de §14 y pruebas nuevas: TIFF, abstención con la imagen visible, tableta, y el visor
  con una tira de prueba (navegación, superposición, huella alterada, tira ausente). `4a071da`, `e7acb1b`
- **Corregido (ERRATA E33):** `geovida certify` leía las pilas TIFF de 3 o 4 cortes con los ejes cambiados. `4a071da`
- Reproducción de H36 desde sus archivos originales: 0 diferencias. `6327c5e`
- Informe en `docs/portal/FASE7_INFORME_VALIDACION.md`. `5a3a43b`

### Visor (13 dic 2026)
- Lista de especímenes agrupada por conjunto. `1e6c31b`

### Fase 6 — Estudios y evidencias (12 dic 2026)
- Matula 2021 y el atlas LAMA E14.5 en el visor, solo etiquetas, sin imagen en su lugar ni escala inventada.
  `655ca2d`
- El worker del motor se niega a ejecutar si Pyodide no cargó todos sus paquetes. `655ca2d`
- Comparación entre estadios E12.5–E18.5 con las máscaras de Matula et al. 2021. `392caf5`

### Fase 5 — Laboratorios (12 dic 2026)
- El visor mide cortes reales con el motor de Python en el navegador (`2d.corte`). `a2f64bd`
- La paridad de `2d.corte` compara píxeles, con orientación definida. `50a3180`, `5b8f2a4`, `91d8714`

### Fases 3 y 4 — Datos, imágenes y visor (11–12 dic 2026)
- Catálogo de derivados reproducibles de Qiu 2021 y MusMorph IMPC con procedencia y licencia. `af16e34`
- Visor de bioimágenes como módulo TypeScript propio (`web/visor`). `8a78d53`

### Fase 1 — Auditoría (11 dic 2026)
- Matriz de estados del motor, los datos, las licencias y el sitio; decisiones del autor. `f69ea45`, `f917930`

### Plataforma V8 a V11 (9–11 dic 2026)
- Portal publicado en https://geovida.netlify.app. `ae685d7`
- Exportación multipágina con SEO; fichas por estudio; evaluación de GeoVida AI. `f49dbc3`, `790170e`, `b49f69b`
- El motor real en el navegador con Pyodide y el registro de algoritmos. `86f7d0a`, `febe88f`
- API v1 de trabajos asíncronos (local). `a7d2dde`
- Registro de activos; cabeceras de seguridad y CSP por página. `94a95bd`, `4772862`
- Pruebas de extremo a extremo en Chromium, Firefox y WebKit. `787d160`, `1bd1a24`
- Accesibilidad: `lang="es"`, contraste AA, enlace de salto y títulos en orden. `6cfb313`

### Despliegues del sitio

| Deploy de Netlify | Fecha | Desde |
|---|---|---|
| `6b1f4f37` | 13 dic 2026 | `b55f90a` (página «Inventario de imágenes», bloque II §2.4) |
| `6b1f448b` | 13 dic 2026 | `c807965` (ejecuciones reales repuestas, ERRATA E35; inventario de activos) |
| `6b1f2261` | 13 dic 2026 | `4b4aa1b` (cabeceras rechazadas no se miden, ERRATA E34) |
| `6b1f15a8` | 13 dic 2026 | `bb5c467` (perfil 3D) |
| `6b1efbd9` | 13 dic 2026 | `286096a` (laboratorio de segmentación) |
| `6b1e9db5` | 13 dic 2026 | `1e6c31b` (lista agrupada) |
| `6b1e9876` | 13 dic 2026 | `655ca2d` (fase 6b) |
| `6b1e1503` | 13 dic 2026 | `392caf5` (fase 6) |
| `6b1df8c2` | 13 dic 2026 | `91d8714` (fase 5) |

Los despliegues anteriores no están anotados aquí.

## [1.0.0] — 9 dic 2026

Manuscrito v1.1 aprobado, correo del proyecto y notas de la versión (`docs/NOTAS_VERSION_1_0.md`). Etiqueta `v1.0.0`,
commit `3b19ebd`.
