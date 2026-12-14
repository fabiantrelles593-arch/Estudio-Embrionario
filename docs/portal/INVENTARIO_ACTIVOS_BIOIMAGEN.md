# Inventario central de activos de bioimagen (GEOVIDA 2.0, bloque II · 13 dic 2026)

**Archivo:** `data/manifests/bioimage_assets.json` · **Generador:** `scripts/inventario_activos.py` ·
**Pruebas:** `tests/test_inventario_activos.py` (20 pruebas, corren en la CI sin los datos).

## Qué registra

Un registro por archivo, con estos campos: identificador, conjunto, espécimen, papel (imagen, máscara, landmarks…),
archivo, localizador, formato, bytes, dimensiones, canales, cortes, espaciado, unidades, orientación, modalidad,
especie, procedencia, DOI, licencia, SHA-256, estado, restricciones, estudios asociados y derivados públicos.

Las dimensiones, el espaciado, las unidades y la orientación salen de la **cabecera** de cada archivo, sin leer las
intensidades. Los lectores son nibabel para NIfTI, `geovida.minc`, `geovida.formats` para NRRD y MetaImage,
`geovida.h29.header_only` para los `.mha.deflate` de ACOUSLIC y Pillow para PNG. Si no se pudo leer, el campo
`lectura` dice por qué.

El inventario recoge cinco orígenes:

1. **Los archivos de la carpeta de datos local:** 4455 archivos y 84,4 GB.
2. **Las listas de descarga del proyecto** (`data/manifests/*.csv`). Un archivo declarado que no está en disco sería
   `NOT_DOWNLOADED`; hoy no hay ninguno. Si la huella de un archivo no coincide con la de la lista, queda
   `PENDING_VERIFICATION`, salvo que otra copia en disco con el mismo nombre sí coincida.
3. **Los derivados que publica el sitio:**
   * 109 tiras PNG del visor;
   * 7 volúmenes engrosados de la comparación entre estadios;
   * las vistas de los 6 casos HC18 en Motor 2D.
4. **Los 15 embriones de Tribolium de H36** (`METADATA_ONLY`). No tienen archivo de imagen y no se les genera ninguna
   miniatura.
5. **Los 8 archivos de imágenes de H32**, cerrado en G0 sin descargarlas (`EXTERNAL_ONLY`).

**Qué queda fuera:**
* `data/private` (correspondencia y borradores de envío): se cuenta sin listar nombres.
* `fi1s` (hojas de diseño sintético).

Ningún localizador lleva rutas de la máquina: son `data/…`, `site:…`, una URL o la fuente.

## Estados

| Estado | Significado |
|---|---|
| `AVAILABLE_PUBLIC` | Visible en el sitio público, con su huella. Solo los derivados: un original nunca lo es |
| `AVAILABLE_RESTRICTED` | En local; la licencia o una decisión del autor impide publicarlo |
| `AVAILABLE_LOCAL_ONLY` | En local; la licencia lo permitiría, pero el original completo no se publica (sitio estático, decisión del 11 dic). Sus vistas públicas se enlazan en `derivados_publicos` |
| `EXTERNAL_ONLY` | Existe en la fuente; el proyecto decidió no descargarlo |
| `METADATA_ONLY` | Solo metadatos; no hay imagen en el proyecto |
| `NOT_DOWNLOADED` | Declarado en una lista de descarga y ausente del disco |
| `MISSING` | Un catálogo publicado lo declara y el archivo no está |
| `FORMAT_UNSUPPORTED` | En disco, sin lector en GEOVIDA |
| `PENDING_VERIFICATION` | La huella no coincide con la registrada |

El estado describe la **disponibilidad**, no la fiabilidad. Las tres máscaras de cuerpo de Qiu cuya cabecera no
coincide con la imagen (ERRATA E34) siguen como `AVAILABLE_LOCAL_ONLY`, con la nota en `restricciones`.

## Resultado del 13 dic 2026

Columnas: PUB = AVAILABLE_PUBLIC, RESTR = AVAILABLE_RESTRICTED, LOCAL = AVAILABLE_LOCAL_ONLY, EXT = EXTERNAL_ONLY,
META = METADATA_ONLY, NODESC = NOT_DOWNLOADED, FALTA = MISSING, FMT = FORMAT_UNSUPPORTED, PEND = PENDING_VERIFICATION.

| Conjunto | PUB | RESTR | LOCAL | EXT | META | NODESC | FALTA | FMT | PEND | Total |
|---|---|---|---|---|---|---|---|---|---|---|
| acouslic | 0 | 595 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 595 |
| h32_alzubaidi | 0 | 0 | 13 | 8 | 0 | 0 | 0 | 0 | 0 | 21 |
| hc18 | 6 | 0 | 2000 | 0 | 0 | 0 | 0 | 0 | 0 | 2006 |
| lama_e145 | 3 | 0 | 2 | 0 | 0 | 0 | 0 | 0 | 0 | 5 |
| matula2021 | 28 | 0 | 15 | 0 | 0 | 0 | 0 | 0 | 0 | 43 |
| mcfb | 0 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 |
| memos_pesos | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 3 |
| mtd_anotacion | 0 | 24 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 24 |
| musmorph_atlas | 0 | 7 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 7 |
| musmorph_impc | 36 | 0 | 1081 | 0 | 0 | 0 | 0 | 0 | 0 | 1117 |
| qiu2021 | 49 | 0 | 698 | 0 | 0 | 0 | 0 | 0 | 0 | 747 |
| slice2 | 0 | 0 | 16 | 0 | 15 | 0 | 0 | 0 | 0 | 31 |
| **Total** | **122** | **630** | **3825** | **8** | **15** | **0** | **0** | **0** | **0** | **4600** |

**Criterio de aceptación del bloque II (§2.4).** El 100 % de los activos existentes queda inventariado: 4600
registros, ninguno `MISSING` ni `PENDING_VERIFICATION`. El 100 % de los autorizados para visualización (122
derivados) está en el sitio con su huella. Cada activo no visible tiene su causa en `restricciones`.

## Hallazgos de la auditoría

* **Ejecuciones reales perdidas (ERRATA E35).** Motor 2D y Motor 3D habían dejado de mostrar las 33 ejecuciones
  reales del motor: los 6 casos HC18 y los volúmenes de Qiu. `results/demo` está fuera de git y no se copió al clon
  desde el que se construye el sitio. Se repuso. `verificar_despliegue --completo` rechaza ahora un sitio sin ellas.
* **Rutas de la máquina en trazas de error.** Las trazas de las ejecuciones de Qiu que fallaron llevaban la ruta del
  equipo. Al publicar se quita solo ese prefijo.
* **Archivos `_prebv` de Qiu.** 11 volúmenes de Qiu traen `…_prebv.nii` donde los demás traen `…_BV_labels.nii`. El
  nombre no dice qué contienen. Como en H11 (`docs/PREREGISTRO_H11.md`), no se presentan como máscara.
* **Licencia del atlas 6-2EPY.** La lista de descarga del 19 nov anotó «CC BY 4.0», pero la ficha de FaceBase no
  declara licencia. Prevalece la ficha: el atlas sigue restringido. La lista histórica no se modifica.
* **Dos copias de los landmarks del atlas** (`atlas/` de FaceBase y `atlas_github/`). Tienen el mismo nombre y
  huellas distintas. La copia de FaceBase coincide con su lista; la otra se anota como otra versión.
* **Volúmenes de MT-D.** Quedan restringidos: publicarlos rompería el cegado de la anotación en curso.

## Cómo regenerarlo

```
python scripts/inventario_activos.py --data ../Estudio-Embrionario-geovida-v0.1-desde-cero/data
```

La primera ejecución calcula el SHA-256 de unos 84 GB. Las huellas quedan en una caché dentro de la carpeta de datos,
fuera de git, y las siguientes ejecuciones tardan segundos.

## Página pública `/inventario/`

`scripts/portal_multipage.py` (`export_inventory`) publica `assets/inventario/activos.json`, una versión compacta del
inventario de 0,9 MB en lugar de 5 MB. Las cadenas repetidas van en tablas y solo los activos públicos llevan su
localizador. También publica una miniatura por espécimen del visor: el corte central de su tira del eje 0. Si no hay
imagen se usa la máscara, rotulada como tal.

La página (`web/visor/src/inventario.ts`) muestra:
* los totales de §2.4;
* la tabla por conjunto y estado;
* la galería: cada miniatura se muestra solo si su SHA-256 coincide;
* la lista completa, con filtros por estado y conjunto y un buscador.

`verificar_despliegue --completo` exige una miniatura por espécimen con su huella, y rechaza un inventario con activos
ausentes o con la huella por verificar.

## Qué falta del bloque II

* **OME-Zarr (§2.5).** Evaluado el 14 dic con la versión 0.6 (`docs/portal/EVALUACION_OME_ZARR.md`). Conversión
  exacta en tres especímenes; no se adopta como formato de trabajo. Falta la validación con `zarr`/`ome-zarr-py`.
* **API `/api/v1/images` (bloque III).** Bloqueada: el autor reconfirmó el 13 dic que el sitio sigue sin servidor.
