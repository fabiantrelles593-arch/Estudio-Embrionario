# Evaluación de OME-Zarr 0.6 (GEOVIDA 2.0, bloque II)

14 dic 2026 · rama `geovida/bioimagen` · solo investigación, sin uso clínico.

## Qué se pedía

El bloque II pide evaluar OME-Zarr como formato de acceso multiescala con la especificación estable vigente, sin
destruir ni reemplazar los originales, y mantener la compatibilidad con los formatos reales del proyecto (NIfTI, MINC,
NRRD). Esta nota responde a esa pregunta con mediciones sobre originales reales del visor.

## Especificación

* **Versión:** OME-Zarr 0.6, que el índice de la especificación declara como la versión publicada vigente
  (<https://ngff.openmicroscopy.org/specifications/index.html>, consultado el 14 dic 2026). Se apoya en Zarr v3.
* **Lo que usa la evaluación:**
  * Grupo raíz con `attributes.ome.version = "0.6"` y `multiscales` con `coordinateSystems` (0.6 sustituye a los
    `axes` de 0.5).
  * `datasets` con una transformación `scale`, cuyo `input` es `{"path": …}` y cuyo `output` es `{"name": …}`.
  * Grupo `labels`, y por cada imagen de etiquetas su propia `multiscales` (con los mismos niveles que la imagen) e
    `image-label` (`colors`, `properties` y `source`).
  * Arreglos Zarr v3 con rejilla regular, clave por defecto (`c/i/j/k`), códec `bytes` (little-endian) y `gzip`.

## Herramienta

* `src/geovida/omezarr.py` escribe, lee y comprueba estos almacenes sin dependencias nuevas, con la biblioteca
  estándar y numpy.
  * **Escritura:** fragmentos de 64³ comprimidos con gzip de nivel 5. Los fragmentos vacíos no se escriben.
  * **Pirámide:** submuestreo de paso 2 sin interpolar, hasta que el lado mayor del nivel no pase de 64 vóxeles.
  * **Ejes:** se llaman `i0`, `i1` e `i2`, los del arreglo tal como lo da el lector. El módulo no reorienta y la
    orientación del original queda en `metadata`.
* `scripts/evaluar_omezarr.py` elige los especímenes, convierte, vuelve a leer, mide y escribe el informe
  `results/summary/omezarr_evaluacion.json`. Los almacenes van a `results/omezarr/`, fuera de git.
* **Qué comprueba:** `omezarr.validate` revisa las reglas estructurales de la especificación que usa el módulo.
  **No es el validador oficial.** `zarr` y `ome-zarr-py` no están instalados, así que ningún almacén se ha leído
  todavía con la implementación de referencia (ver «Qué queda abierto»).
* **Pruebas:** `tests/test_omezarr.py` cubre:
  * la ida y vuelta, y la lectura parcial;
  * los JSON de Zarr v3;
  * el fragmento del borde, decodificado a mano;
  * la pirámide;
  * los metadatos 0.6;
  * los rechazos y el validador;
  * la coherencia del informe.

## Especímenes

| Espécimen | Formato del archivo | Por qué |
|---|---|---|
| Qiu E10 `20170313_EN1_E10_E1a_reg_filt` | NIfTI, imagen float64 y dos máscaras | El de menor paso del visor |
| Qiu E14 `20170317_En1_E14_E1a` | NIfTI, imagen uint8 y dos máscaras | El mayor de Qiu |
| MusMorph `IMPC_E15.5_0040` | MINC2, uint16 con gzip, y segmentación | El primero de micro-TC |

* **Matula y LAMA no entran.** Solo tienen etiquetas. En OME-Zarr, una imagen de etiquetas cuelga de una imagen;
  guardarlas como imagen haría perder su condición de etiqueta, e inventar una imagen gris no es aceptable.
* **Los valores guardados son los del archivo.**
  * NIfTI: los valores sin escalar de `dataobj`; las tres imágenes tienen `scl_slope` 1 e `scl_inter` 0.
  * MINC: los valores que da `geovida.minc.load_minc`.
  * Las máscaras se guardan en el entero más pequeño que las representa sin pérdida (`omezarr.compact` lo comprueba
    antes de convertir).

## Resultados

Medido el 14 dic 2026 en el equipo del proyecto (Windows, Python 3.13, numpy 2.5.4). El informe guarda todos los
números.

| | Qiu E10 | Qiu E14 | MusMorph 0040 |
|---|---|---|---|
| Forma | 150 × 161 × 141 | 180 × 261 × 281 | 723 × 567 × 486 |
| Tipo guardado | float64 | uint8 | float32 |
| Niveles de la pirámide | 3 | 4 | 5 |
| Original (imagen y etiquetas) | 44,3 MB | 132,0 MB | 71,6 MB |
| OME-Zarr (todos los niveles) | 4,6 MB | 12,5 MB | **128,4 MB** |
| Ida y vuelta, todos los niveles | idéntica | idéntica | idéntica |
| Problemas de `validate` | 0 | 0 | 0 |
| Escritura | 1,2 s | 1,5 s | 13,8 s |
| Lectura del original con el lector del proyecto | 0,45 s | 1,2 s | 71 s |
| Lectura del nivel 0 de OME-Zarr | 0,24 s | 0,15 s | 2,9 s |
| Un corte central del eje 0, nivel 0 | 9 fragmentos, 1,8 MB, 0,07 s | 25 fragmentos, 3,9 MB, 0,06 s | 24 fragmentos, 14,8 MB, 0,18 s |
| Nivel de vista general (≤ 192 vóxeles) | 3,9 MB (nivel 0) | 1,44 MB (nivel 1) | 1,97 MB (nivel 2) |
| Mosaicos PNG del visor 3D | 1,66 MB | 1,39 MB | 0,46 MB |

### Lectura de los resultados

1. **Exactitud.** En los tres casos, cada nivel leído es idéntico vóxel a vóxel a lo esperado. Las máscaras leídas,
   devueltas al tipo del archivo, son iguales a las del archivo. La conversión no pierde nada.
2. **NIfTI comprime mucho.** Los NIfTI de Qiu están sin comprimir y una máscara BODY se guarda en float32. Con gzip
   y la máscara en uint8, todo ocupa unas diez veces menos, pirámide incluida.
3. **MINC crece.** El archivo guarda uint16 y lo reescala corte a corte: hay 508 máximos distintos en `image-max`.
   OME-Zarr 0.6 no tiene un modo de expresar un reescalado por corte. Para que la conversión sea exacta hay que
   guardar float32, y el almacén ocupa 1,8 veces el original. Guardar los uint16 crudos sería pequeño, pero
   cualquier lector de OME-Zarr mostraría cortes con brillo inconsistente, porque no conocería la escala de cada
   corte. Cuantizar perdería exactitud. Ninguna de las dos opciones es aceptable para sustituir el original.
4. **Acceso parcial.** Leer un corte de OME-Zarr exige descomprimir una losa de 64 cortes. Frente a un NIfTI sin
   comprimir, que permite leer un solo corte directamente, no gana nada. Frente al lector MINC del proyecto, que
   carga el volumen entero, va mucho más rápido (0,18 s frente a 71 s). Pero el MINC ya guarda un fragmento por
   corte, así que la mejora vendría igual de un lector MINC por cortes (`minc.minc_slabs` ya lo hace por losas).
5. **Web.** El nivel de vista general no ahorra frente a los mosaicos del visor 3D: pesa entre 1,04 y 4,3 veces
   más. Los mosaicos ya están en 8 bits con la ventana aplicada, y OME-Zarr guarda los valores del archivo. Para
   que el sitio estático leyera OME-Zarr haría falta lo siguiente:
   * un lector Zarr v3 en TypeScript, con gzip mediante `DecompressionStream` del navegador;
   * un derivado de 8 bits con la ventana aplicada, que ya no sería «el original en otro formato»;
   * más transferencia en Netlify.
   La única ganancia sería ver detalle más fino que 192 vóxeles bajo demanda.
6. **Metadatos que OME-Zarr no lleva por sí mismo.** Estos datos no tienen campo propio en la especificación:
   * la orientación de la cabecera;
   * la unidad que la cabecera de Qiu no declara (se toma del artículo);
   * el aviso de que la cabecera de la máscara BODY de Qiu no coincide con la de su imagen.

   Por eso se guardan en `metadata` y en `properties`. Un visor genérico superpondrá la máscara BODY sobre la imagen
   sin mostrar ese aviso. El visor de GEOVIDA sí lo muestra.

## Recomendación

* **No convertir el catálogo ni cambiar de formato de trabajo.** El bloque II prohíbe sustituir los originales. Para
  MINC, además, la conversión exacta duplica el tamaño.
* **Mantener `omezarr` como exportación opcional y verificada.** Sirve cuando alguien necesite abrir un espécimen de
  Qiu en una herramienta del ecosistema OME, como napari o un visor web de OME-Zarr. Cada exportación debe pasar la
  ida y vuelta exacta que hace el script.
* **No cambiar el visor web por ahora.** Los mosaicos de 192 vóxeles cuestan menos y no necesitan un lector nuevo.
  Solo convendría reconsiderarlo si hiciera falta ver resolución nativa en 3D en el navegador.

## Qué queda abierto

* **Validación independiente.** Leer los tres almacenes con `zarr` (v3) y `ome-zarr-py`, o con el validador de
  esquemas de la especificación. Hace falta instalarlos en el entorno virtual, y eso requiere el permiso del autor.
  Hasta entonces, la conformidad con 0.6 se apoya solo en la comprobación propia.
* **Lectura por cortes de MINC.** Leer un corte con `h5py` sin cargar el volumen daría la mayor parte del beneficio
  de acceso sin cambiar de formato. No está hecho.
* **Conjuntos solo de etiquetas.** Matula y LAMA no tienen representación natural en OME-Zarr 0.6 sin una imagen
  madre.
