# Manual técnico de la plataforma GEOVIDA

Fase 8 del prompt maestro de reingeniería (13 dic 2026). Describe la versión desplegable de la rama
`geovida/bioimagen`: qué piezas tiene, cómo pasan los datos entre ellas y cómo se mantiene. Sustituye, para la
plataforma web, a `docs/ARQUITECTURA.md` (12 nov 2026), que sigue valiendo para el motor.

## 1. Piezas

El prompt pide frontend, backend, API, base de datos, almacenamiento y configuración segura. Por decisión del autor
del 11 dic 2026 (sitio estático primero, sin servidor), varias de esas piezas no existen como servicio. La tabla dice
qué hay en su lugar.

| Pieza | Qué hay | Dónde |
|---|---|---|
| Frontend | Sitio estático de 26 páginas generado desde una plantilla, más el módulo propio del visor en TypeScript | `portal/v2/template.html`, `scripts/portal_multipage.py`, `web/visor/src/` |
| Cálculo («backend») | No hay servidor. El motor `geovida` (Python) se ejecuta en dos sitios: en CPython al construir (catálogos, derivados, casos de paridad) y en el navegador con Pyodide 314.0.8, dentro de un worker | `src/geovida/`, `src/geovida/weblab.py`, `web/visor/src/motor.worker.ts` |
| API | `geovida_api`: API local de la biblioteca estándar (WSGI), con trabajos asíncronos en `/api/v1`. Escucha solo en 127.0.0.1 y **no se publica** | `src/geovida_api/app.py`, `src/geovida_api/v1.py` |
| Base de datos | No hay. Los datos del sitio son catálogos JSON versionados y generados por scripts, cada uno con sus pruebas | `portal/estudios.json`, `portal/bioimagen.json`, `portal/estadios.json`, `portal/catalogo.json`, `docs/software/REGISTRO_*.json` |
| Almacenamiento | Originales fuera de git (`data/`); derivados regenerables fuera de git (`results/bioimagen/`, `results/estadios/`); el sitio construido, fuera de git (`portal/site_multi/`); resultados de los estudios, en git (`results/<estudio>/`) | `.gitignore` |
| Configuración segura | CSP por página con huellas de los scripts en línea, cabeceras globales, sin claves, sin cookies, sin formularios que envíen datos | `_headers` generado; `docs/portal/SEGURIDAD_Y_DESPLIEGUE.md` |

## 2. Flujo de una imagen del visor

1. **Original.** El archivo publicado por su autor (p. ej. Qiu et al. 2021, CC BY) se guarda en `data/external/`
   con su huella. No se versiona.
2. **Derivado.** `scripts/build_bioimagen.py` comprueba la huella y la licencia, toma cortes sin interpolar y
   escribe tiras PNG en `results/bioimagen/files/<espécimen>/`. Anota en `portal/bioimagen.json` la huella SHA-256,
   la forma, el índice de cada corte en el original y la procedencia del espaciado. Un conjunto sin licencia de
   redistribución demostrada no tiene derivados (`VIEWER_STATE` en el mismo script).
3. **Construcción.** `scripts/portal_multipage.py` copia cada derivado al sitio solo si su huella coincide con la
   ficha, y anota cuántos incluyó (`construccion.derivados_incluidos`).
4. **Navegador.** `web/visor/src/visor.ts` vuelve a calcular la huella de cada tira antes de dibujarla. Si no
   coincide, o el archivo falta, muestra el código del error y deja la ficha visible.
5. **Medida.** «Medir con el motor» envía la tira de etiquetas al worker (`motor.worker.ts`). El worker descarga
   Pyodide de `cdn.jsdelivr.net`, copia los archivos del motor de `/engine/` y compara su huella de git con la de
   `engine/manifest.json`; si alguna difiere, no ejecuta nada. Después llama a `weblab.execute("2d.corte", …)`,
   que devuelve un registro con la entrada, los parámetros, la huella del código y el resultado.
6. **Comparación (laboratorio 3).** «Comparar con un umbral automático» envía las dos tiras verificadas, una tras
   otra, a `weblab.execute("2d.comparar", …)`. El motor vuelve a comprobar las dos huellas, rechaza cualquier
   referencia que no sea manual, aplica `segment.segment` y mide el acuerdo con `agreement.compare_masks`. Solo se
   ofrece donde la ficha trae `comparacion_umbral` (Qiu 2021), que escribe `scripts/build_bioimagen.py`.
   Para máscaras propias, el laboratorio 2D tiene `weblab.execute("2d.acuerdo", …)` (14 dic): los dos archivos van
   seguidos y `bytes_a` dice dónde se cortan, como aquí. Binariza los dos con el umbral de `2d.mascara`, exige la
   escala declarada y el mismo tamaño en píxeles (no alinea ni remuestrea) y llama a `agreement.compare_masks` con B
   como referencia. El origen de cada máscara es declarado y queda en el registro; `weblab.verify` solo repite la
   ejecución con los dos archivos en el mismo orden.
   `weblab.execute("3d.acuerdo", …)` (15 dic) es lo mismo en 3D: los dos volúmenes van seguidos con `bytes_a`, y
   `formato_a` / `formato_b` dan la extensión de cada uno. Cada uno se lee con `_load_volume`, como `3d.mascara`
   (vóxel declarado o de la cabecera, 64 MiB y 160³ vóxeles como máximo). Exige la misma forma y el mismo vóxel
   (tolerancia relativa 10⁻⁶) y llama a `agreement.compare_masks` con el vóxel anisótropo; la vista solo lleva los
   tres cortes por el centro de A ∪ B.
7. **Perfil 3D (laboratorios 1 y 2).** `scripts/build_bioimagen.py` publica para Qiu el volumen completo como una
   tira PNG de todos los cortes del eje 0 (`eje0_volumen_bits.png`): cada máscara manual es un bit, así que BODY y
   BV se recuperan exactas aunque se solapen. `weblab.execute("3d.perfil", …)` comprueba la huella y la forma y
   repite la tubería de `scripts/build_qiu_profiles.py` (`maskqc.topology_qc`, `scaleaxis.mask_scale_profile`,
   `profile.build_profile`). `tests/test_perfil_3d.py` comprueba que reproduce los perfiles históricos cuando están
   en la máquina.

El worker compara los bytes servidos tal cual con la huella del manifiesto. Un archivo del motor guardado con finales
de línea CRLF tiene otra huella y el navegador no lo ejecuta; `scripts/verificar_despliegue.py` lo detecta antes de
desplegar.

El visor no calcula biología en JavaScript (`tests/test_visor.py`): solo dibuja y, con la regla, convierte píxeles en
mm con el espaciado declarado.

### 2a. Visor volumétrico 3D (criterio 4)

1. **Volumen.** `scripts/build_volumen3d.py` lee los mismos originales que `build_bioimagen.py`, comprueba su huella
   contra `portal/bioimagen.json` y toma el volumen entero con paso `paso_vista × m`, donde `m` es el menor entero que
   deja el lado mayor en ≤ 192 vóxeles. Usa la ventana de gris de la ficha y las mismas etiquetas. Antes de escribir,
   compara vóxel a vóxel cada corte de las tiras del visor que cae en la rejilla del volumen; si uno difiere, se
   detiene. Escribe un mosaico PNG de los cortes del eje 0 para la imagen y otro para las etiquetas
   (`results/bioimagen/files/<espécimen>/vol3d_*.png`, fuera de git) y la ficha `portal/volumen3d.json` (en git).
2. **Construcción.** `export_volumes` de `scripts/portal_multipage.py` copia cada mosaico a `assets/volumen3d/` solo
   si su huella coincide, y anota `construccion.incluidos`. `verificar_despliegue.py --completo` exige todos.
3. **Navegador.** `web/visor/src/volumen.ts` comprueba la huella (`red.ts`, la misma función que el visor de
   cortes), deshace el mosaico y sube dos texturas 3D a WebGL2: el gris (`R8`) y las etiquetas (`R8UI`), las dos con
   filtro `NEAREST`. El sombreador recorre el rayo de cada píxel en coordenadas de textura con un paso de medio vóxel
   del eje más fino.
4. **Lectura.** Al pulsar, `volgeom.leer` repite en la CPU el mismo recorrido para decir qué vóxel decide el color
   del píxel. `web/visor/test/volgeom.test.mjs` prueba la orientación, las vistas por eje, el recorte y las reglas
   de cada modo; `tests/test_volumen3d.py`, la ficha y la regla de paso; `tests/test_portal_e2e.py`, el dibujo y la
   lectura en un navegador.

### 2b. Exportación OME-Zarr 0.6 (bloque II)

`geovida.omezarr` escribe y lee OME-Zarr 0.6 sobre Zarr v3 sin dependencias nuevas.

* **Arreglos:** fragmentos de 64³ con gzip.
* **Pirámide:** submuestreo de paso 2 sin interpolar.
* **Ejes:** `i0`, `i1` e `i2`, sin reorientar.
* **Etiquetas:** grupo `labels` con `image-label`.

`scripts/evaluar_omezarr.py` comprueba la huella de los originales, convierte, vuelve a leer cada nivel y exige que
sea idéntico. Los almacenes van a `results/omezarr/`, fuera de git. El informe va a
`results/summary/omezarr_evaluacion.json`. `omezarr.validate` es una comprobación estructural propia, no el validador
oficial. Si zarr-python y ome-zarr-models están instalados (no son requisitos), el script también lee cada arreglo con
zarr y valida los metadatos con los modelos 0.6. Ningún flujo de análisis ni el sitio usan este formato. Los resultados y la recomendación están en
`docs/portal/EVALUACION_OME_ZARR.md`.

## 3. Paridad entre CPython y el navegador

Al construir, `weblab.parity_run()` ejecuta en CPython casos fijos de cada operación y los guarda en
`engine/paridad.json`. En el sitio, el botón de paridad del laboratorio los repite con Pyodide y compara cada número
(tolerancia relativa 10⁻⁶). En la CI, `tests/test_portal_e2e.py` lo hace en Chromium, Firefox y WebKit.

## 3b. Informe de investigación (bloque IX)

`geovida.report.markdown(registro)` ordena un registro de `weblab` en los 13 apartados del bloque IX. Solo usa la
biblioteca estándar y corre igual en CPython (`scripts/informe.py`) y en el worker de Pyodide (mensaje `report` del
laboratorio). No recalcula: para comprobar un resultado está `weblab.verify`. Cada operación de `weblab.OPS` tiene una
ficha en `report.METHODS` (pregunta, procedimiento, fórmulas, limitaciones, incertidumbre, referencias). Una prueba
exige que todas la tengan, y otra que cada referencia esté en `report.REF` (solo publicaciones con DOI comprobado). El
registro no guarda el commit: guarda la huella de blob de git de cada módulo, y `git log --all --find-object=<huella>`
da los commits que contienen ese archivo.

## 3c. Planificador de análisis y resúmenes técnicos (bloque VIII)

`geovida.planner` cubre dos funciones del asistente sin modelo de lenguaje. `plan(objetivo, datos, escala)` responde a
tres preguntas cerradas (8 objetivos, 5 tipos de datos y, solo para datos propios, si se conoce la escala): 56
combinaciones, cada una «disponible» (página, operación de `weblab.OPS`, módulos, entrada, salida, qué comprobar,
límites y fuentes) o «no disponible» (el componente que falta y lo que sí se puede hacer). Nunca propone escribir una
escala supuesta, seguir longitudinalmente un embrión del catálogo ni comparar grupos sintéticos como si fueran un
experimento. `technical_summary(registro, campo, valor)` resume los estudios de `portal/estudios.json` por motor o por
grupo copiando sus campos, con el documento fuente de cada uno, y cuenta cada grupo de evidencia aparte.

`scripts/build_planificador.py` escribe `portal/planificador.json`; la página `/planificador/` (`planificador.ts`) solo
busca la combinación elegida. `tests/test_planner.py` exige que el archivo versionado coincida con el código, que cada
operación, página, módulo y documento citado exista, y que ningún plan sin escala conocida sea «disponible».

## 4. Seguridad

- **CSP por página.** `script-src` admite `'self'`, las huellas de los scripts en línea de esa página,
  `cdn.jsdelivr.net` (Pyodide) y `'wasm-unsafe-eval'`. Además: `object-src 'none'`, `frame-ancestors 'none'` y
  `base-uri 'self'`.
- **Cabeceras globales.** `nosniff`, `X-Frame-Options: DENY`, `strict-origin-when-cross-origin`, una
  `Permissions-Policy` que niega cámara, micrófono, ubicación, pagos y USB, y `Cross-Origin-Opener-Policy`.
- **Sin secretos.** No hay claves de API en el sitio ni en el repositorio. No hay cuentas, cookies propias ni
  analítica.
- **Sin rutas locales ni correos personales** en lo publicado: lo comprueba `scripts/verificar_despliegue.py`, y en
  el repositorio, `tests/test_privacy_no_email.py`.
- **Sin acceso abierto.** No hay almacenamiento remoto ni CORS que abrir: los archivos se sirven del mismo origen.

## 5. Calidad

| Comprobación | Dónde |
|---|---|
| Pruebas de código (unas 1600) | `pytest`; CI con Python 3.12 y 3.13 |
| Visor | `npm run check`, `npm run build`, `npm test` en `web/visor`; trabajo «visor (TypeScript)» de la CI |
| Navegador | `tests/test_portal_e2e.py` en Chromium, Firefox y WebKit, con la CSP activa |
| Registros generados | `scripts/inventory.py`, `scripts/algoritmos_registro.py`, `scripts/activos_registro.py`; las pruebas fallan si no están al día |
| Antes de desplegar | `scripts/verificar_despliegue.py` |
| Validación | `docs/portal/FASE7_INFORME_VALIDACION.md` |

Después de cambiar código de `src/` o de `scripts/`, hay que regenerar los tres registros; si no, fallan
`tests/test_inventory.py` y las pruebas de los registros.

## 6. Añadir un conjunto de imágenes al visor

1. Comprobar la licencia **en la ficha del registro de origen**, no en la del proyecto (lección de ERRATA E32), y
   que se trata de imágenes animales. Las imágenes humanas no entran.
2. Añadir el conjunto a `VIEWER_STATE` y una función de construcción en `scripts/build_bioimagen.py` que compruebe la
   huella del original y declare el espaciado y su fuente. Si el archivo no declara el vóxel, el espaciado es `None`:
   no se toma de otra parte sin una decisión registrada.
3. Añadirlo a las licencias publicables de `tests/test_bioimagen.py` y a sus pruebas de origen de las etiquetas.
4. Regenerar `portal/bioimagen.json`, compilar el visor y construir el sitio.
5. Pasar `scripts/verificar_despliegue.py --completo` y las pruebas, y documentar la fase en `docs/portal/`.

## 7. Versiones y ramas

- El trabajo se hace en ramas de desarrollo; esta es `geovida/bioimagen`. `main` y la PR #3 no se tocan sin
  autorización del autor.
- La etiqueta `v1.0.0` (9 dic 2026) no se mueve. Los resultados históricos, los preregistros y la fe de erratas se
  conservan; las correcciones se añaden en `docs/ERRATA.md`.
- `CHANGELOG.md` registra los cambios desde `v1.0.0`.

## 8. Límites conocidos

- La plataforma depende de `cdn.jsdelivr.net` para Pyodide. Sin esa red, el laboratorio y las medidas del visor no
  funcionan; el resto del sitio, sí.
- No hay servidor, así que no hay carga de datos de terceros, ni cuentas, ni trabajos largos en la nube.
  `docs/portal/SEGURIDAD_Y_DESPLIEGUE.md` §5 describe lo que haría falta si algún día lo hubiera.
- Las imágenes derivadas solo se generan donde están los originales; la CI no las tiene.
- El visor volumétrico necesita WebGL2 y dibuja el volumen submuestreado (lado mayor ≤ 192 vóxeles), no la
  resolución nativa: los detalles finos se ven en los cortes.
- OME-Zarr es solo una exportación local. Un MINC reescalado por corte ocupa más en OME-Zarr que el original, porque
  la conversión exacta exige float32. ome-zarr-py 0.21 (el lector de napari) no entiende los ejes de 0.6.
- El asistente no genera texto: busca pasajes, aplica reglas fijas a preguntas cerradas y copia campos del registro
  de estudios. Una pregunta libre solo obtiene pasajes de la documentación.
