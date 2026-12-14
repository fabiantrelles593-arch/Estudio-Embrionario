# Auditoría previa a la reingeniería «bioimagen» (fase 1, 11 dic 2026)

Responde a la fase 1 del prompt maestro de reingeniería: «entrega primero una matriz de auditoría».
Todo lo marcado se comprobó en el disco, en el código o en el sitio publicado el 11 dic de 2026. No se modificó código
para esta fase.

**Estados**

| Estado | Significado |
|---|---|
| IMPLEMENTADO | El código existe |
| FUNCIONAL | Se ejecutó de punta a punta |
| PROBADO | Hay pruebas automáticas que lo cubren y pasan en la CI |
| PENDIENTE | Falta hacerlo, y no hay un bloqueo externo |
| NO DISPONIBLE | No existe, o no puede existir con lo que hay hoy |
| RESTRINGIDO | Existe, pero la licencia o la privacidad impide publicarlo |

## 1. Qué se publica y desde dónde

- **Origen del sitio.** https://geovida.netlify.app se construye desde `portal/v2/template.html` con
  `scripts/portal_v2_build.py` y `scripts/portal_multipage.py`. Se trabaja en la rama `geovida/web-v10`, no en
  `geovida/v0.1-desde-cero`: el sitio publicado **no** coincide con el portal de la rama de referencia.
- **Despliegue vigente.** 6b1c90ec, del 11 dic. Son 24 páginas estáticas y no hay servidor.
- **Motor en el navegador.** Corre en Pyodide: 22 archivos de `src/geovida` sin cambios, con su huella de git comprobada.
- **Frontend.** Una sola plantilla HTML de 293 KB con CSS y JavaScript en línea. El prompt pide expresamente no
  seguir así (§6.1).

## 2. Motor científico (módulos que nombra el prompt, §13)

Los 14 módulos existen en `src/geovida`. La columna «pruebas» cuenta los archivos de `tests/` que importan el módulo.

| Módulo | Estado | Pruebas | En el navegador |
|---|---|---|---|
| imaging | IMPLEMENTADO · PROBADO | 12 | Sí |
| segment | IMPLEMENTADO · PROBADO | 6 | Sí |
| measure | IMPLEMENTADO · PROBADO | 7 | Sí |
| topology | IMPLEMENTADO · PROBADO | 6 | Sí |
| biometry | IMPLEMENTADO · PROBADO | 9 | Parcial |
| certificate | IMPLEMENTADO · PROBADO | 3 | Sí |
| domain | IMPLEMENTADO · PROBADO | 3 | Sí |
| topomargin | IMPLEMENTADO · PROBADO | 1 | No (depende de gudhi) |
| scaleaxis | IMPLEMENTADO · PROBADO | 4 | Sí |
| agreement | IMPLEMENTADO · PROBADO | 1 | No |
| realdata | IMPLEMENTADO · PROBADO | 4 | No (lee archivos locales) |
| real2d | IMPLEMENTADO · PROBADO | 1 | No |
| atlas | IMPLEMENTADO · PROBADO | 2 | No |
| provenance | IMPLEMENTADO · PROBADO | 3 | Parcial (huellas) |

Las cifras de todo el paquete están en el registro de algoritmos, `docs/software/REGISTRO_ALGORITMOS.md`:

- 97 módulos y 808 elementos públicos;
- ningún módulo sin pruebas que lo importen;
- 1551 pruebas recogidas en local;
- CI #1579 en verde en Chromium, Firefox y WebKit.

**Lectores de formatos.**

| Formato | Lector | Estado |
|---|---|---|
| NRRD, MetaImage | `formats.py` | IMPLEMENTADO |
| MINC | `minc.py`, con nibabel | IMPLEMENTADO; NO DISPONIBLE en el navegador |
| NIfTI | nibabel | IMPLEMENTADO en local; NO DISPONIBLE en el navegador |
| PNG | Pillow | IMPLEMENTADO |
| TIFF / OME-TIFF | — | NO DISPONIBLE: ningún conjunto del proyecto lo usa |
| OME-Zarr 0.6 | `omezarr.py`, sin dependencias | Exportación opcional, evaluada (`EVALUACION_OME_ZARR.md`); validada con ome-zarr-models; NO DISPONIBLE en el navegador |

## 3. Datos en el almacenamiento local (fuera de git)

El disco tiene unos 98 GB en `data/`. `.gitignore` excluye `data/external/`, `data/private/` y los datos crudos.

| Conjunto | Archivos en disco | Licencia | ¿Se puede mostrar en la web? |
|---|---|---|---|
| Qiu 2021, ratón, ecografía 3D, E10–E14.5 | 693 NIfTI (24 GB) | CC BY | **Sí, con atribución.** Hoy se publican 5 mallas y 3 cortes de un volumen |
| MusMorph / IMPC (FaceBase 3-JZA6), micro-TC, E15.5 y E18.5 | 323 MINC y 763 archivos de landmarks (18 GB) | CC BY 4.0 | **Sí, con atribución.** Hoy no se publica nada: **PENDIENTE** |
| Atlas MusMorph (FaceBase 6-2EPY) | En el disco | No declarada | **RESTRINGIDO**: no se redistribuye |
| Matula 2021, cápsula nasal, micro-TC con máscaras manuales | 7 archivos .gz y 8 de texto (31 MB) | CC0 1.0 | Sí. Hoy no se publica: **PENDIENTE** |
| LAMA E14.5, atlas de etiquetas | 1 NRRD | CC BY 4.0 | Sí. Hoy no se publica: **PENDIENTE** |
| Pesos de MEMOS | 1 archivo .pth | No declarada | **RESTRINGIDO** |
| HC18, feto humano, ecografía 2D | 1998 PNG | CC BY 4.0 | Sí: anonimizado, público, con atribución. Hoy se publican 6 imágenes con su contorno |
| Multicentre Fetal Biometry | 1 zip (1,5 GB) | CC BY-NC-SA 4.0 | Posible solo sin fines comerciales y con la misma licencia. **Requiere decisión del autor** |
| ACOUSLIC-AI | 829 archivos (35 GB) | CC BY-NC-SA 4.0 | Como MCFB. **Requiere decisión del autor** |
| SLICE-2, *Tribolium* | 16 hojas xlsx, solo metadatos | CC BY 4.0 | Los metadatos, sí. **No hay imágenes descargadas**, y H36 no las usó |
| `data/private/` | 16 archivos | Privados | **RESTRINGIDO**: no se publican |

## 4. Funcionalidades del sitio: reales o de demostración

| Funcionalidad | Estado | Material |
|---|---|---|
| Laboratorio en el navegador: nueve operaciones (2D, 3D, 4D, 5D y certificado) | FUNCIONAL · PROBADO (paridad 11 de 11 en tres motores de navegador) | **Fantomas sintéticos** y máscaras que sube el usuario. Ninguna imagen biológica |
| Ejecuciones reales mostradas en Motor 2D y Motor 3D | FUNCIONAL (motor ejecutado en local al construir el sitio) | HC18 (6 casos) y Qiu (5 volúmenes). Datos reales, pero no se pueden explorar caso a caso |
| Fichas de los 60 estudios | FUNCIONAL · PROBADO | Documentos del repositorio |
| H36 | FUNCIONAL. Correcto: sin imágenes inventadas | 15 embriones, solo metadatos temporales. σ_s = 0,20 [0,13; 0,26] |
| MT-D | PENDIENTE (bien rotulado: «en curso», falta una persona anotadora) | — |
| Modelos 3D del atlas | FUNCIONAL | 6 modelos de NIH 3D y 6 modelos conceptuales procedimentales, rotulados como tales |
| GeoVida AI | FUNCIONAL como búsqueda documental | Sin modelo de lenguaje |
| API `/api/v1` (algoritmos, estudios, trabajos, certificados) | IMPLEMENTADO · PROBADO; solo en local (127.0.0.1) | — |
| API de conjuntos, especímenes e imágenes (§6.5) | NO DISPONIBLE | — |
| Base de datos (§6.3) | NO DISPONIBLE: los datos viven en archivos JSON | — |
| **Bioimage Viewer** (ficha por imagen, zoom, medición, superposición, cortes, coordenadas físicas; §7) | **NO DISPONIBLE** | Es el núcleo del prompt. Existen piezas: tres cortes de Qiu y mallas sin metadatos por imagen |
| Laboratorio de morfometría sobre imágenes reales (§8.1) | NO DISPONIBLE en la web; FUNCIONAL en local con los scripts | — |
| Laboratorio de topología sobre máscaras reales (§8.2) | NO DISPONIBLE en la web. El de la web usa fantomas | — |
| Segmentación con Dice, IoU, HD95 y ASSD frente a referencia (§8.3) | IMPLEMENTADO en `metrics.py` y ejecutado en H27 y otros; NO DISPONIBLE en la web | — |
| Comparación entre estadios (§8.4) | Parcial: Motor 4D con la serie transversal de Qiu; FUNCIONAL | — |
| Estados de imagen (restringida, ausente, no descargada…; §7) | NO DISPONIBLE como sistema. Los avisos están dispersos en el texto | — |

## 5. Imágenes adjuntas al prompt

Llegaron cuatro imágenes con el prompt:

1. figura de ecografía de Qiu et al. con contornos y reconstrucciones;
2. render de un embrión de ratón segmentado;
3. segmentación celular de un esferoide;
4. un panel de análisis de cohortes de pacientes.

**No se incorporan al sitio.**

- Las tres primeras son figuras de artículos cuya licencia de reproducción no se verificó.
- La cuarta muestra valores y textos que no proceden de ningún dato (p. ej. «Hypretension», «Correlation Thressc»).
  Usarla contradiría el §11 del propio prompt («Indicadores que no procedan de datos»).

Se toman solo como referencia de estilo: cortes con contornos de colores por estructura, superficies 3D por
estructura y paneles de etiquetas sobre la imagen original. Es exactamente lo que permiten los datos de Qiu,
MusMorph y Matula que están en el disco.

## 6. Conflictos con decisiones anteriores del autor (requieren su respuesta)

| Pide el prompt | Decisión vigente | Consecuencia |
|---|---|---|
| Backend FastAPI, base de datos y almacenamiento con control de acceso (§6.2–§6.4) | 9 dic: «sin servidor» | Sin servidor, el visor solo puede usar derivados estáticos publicados en Netlify: cortes, miniaturas y mallas de los conjuntos CC BY / CC0. Los volúmenes completos (24 GB de Qiu, 18 GB de MusMorph) no caben en un sitio estático |
| Frontend React + TypeScript (§6.1) | Plantilla única, sin paso de compilación | Reescribir el frontend es un cambio grande: exige Node en la CI y volver a verificar las 24 páginas, la CSP y las pruebas de tres navegadores |
| Mostrar imágenes fetales humanas de MCFB y ACOUSLIC | Solo se publican 6 de HC18 | Licencia NC-SA: solo sin fines comerciales y bajo la misma licencia. Decisión del autor, con revisión adulta |
| Rama de referencia `geovida/v0.1-desde-cero` | La web se trabaja en `geovida/web-v10` | La auditoría va en una rama nueva, `geovida/bioimagen`, creada desde `geovida/web-v10` |

### Respuesta del autor (11 dic 2026, en el chat)

1. **Servidor: estático primero.**
   - Sigue sin servidor.
   - El visor publica derivados reproducibles de los conjuntos de ratón CC BY y CC0.
   - Los volúmenes completos se quedan en local.
2. **Frontend: el visor, como módulo propio.**
   - El visor nuevo se escribe en TypeScript, con paso de compilación.
   - Las 24 páginas actuales siguen como están y se migran poco a poco.
3. **Imágenes fetales humanas: no por ahora.**
   - Solo se mantienen los 6 casos de HC18.
   - MCFB y ACOUSLIC figuran como «restringido, no publicado» hasta una revisión adulta.

## 7. Lo que se puede construir ya, sin decisiones nuevas

Un **visor de bioimágenes estático** con derivados reproducibles, cada uno con huella, procedencia y licencia:

- **Fuentes.** Cortes axiales, coronales y sagitales a resolución de visualización:
  - de MusMorph IMPC (CC BY 4.0), con sus landmarks;
  - de Qiu (CC BY), con sus máscaras;
  - de Matula (CC0), con sus máscaras manuales.
- **Fichas.** Una ficha por espécimen con los 17 campos del §7: espaciado físico y unidades de la cabecera, estadio,
  licencia y estudios que lo usan.
- **Visor 2D.** Zoom, desplazamiento, opacidad de la máscara, consulta de coordenadas físicas y medición de distancia
  en unidades reales.
- **Laboratorios de morfometría y topología.** En el navegador, el motor real (Pyodide) mide y calcula β₀, β₁, β₂ y χ
  sobre **esas máscaras reales**. No sobre una esfera.
- **Estados explícitos.** Disponible, restringida, no descargada, solo en la fuente externa, análisis no ejecutado.
  El atlas 6-2EPY y los pesos de MEMOS aparecen en el catálogo como restringidos, sin publicar sus archivos.

**Siguiente tarea técnica:** escribir `scripts/build_bioimagen.py`.

1. Leer las cabeceras de los volúmenes CC BY y CC0 con los lectores existentes (`formats`, `minc`).
2. Generar los cortes y las máscaras de visualización, sin alterar los originales.
3. Registrar cada derivado con su huella SHA-256 y su procedencia.
4. Comprobar todo con pruebas, como el registro de activos.
