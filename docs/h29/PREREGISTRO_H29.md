# Preregistro H29: prueba de estrés de la guardia (ACOUSLIC-AI, barridos a ciegas de abdomen)

> **Estado:** escrito el 1 dic 2026 después de G0 (que solo lee el CSV y las máscaras de anotación, §3) y **antes de
> abrir ninguna ecografía**.
> **Línea:** D, abstención morfométrica consciente del dominio. H28 replicó el certificado en otro centro, pero el cambio
> de dominio fue moderado y la guardia apenas actuó (`docs/h28/RESULTADOS_H28.md` §4). H29 busca el caso contrario.
> **Datos:** ACOUSLIC-AI, conjunto de entrenamiento público (Sappia et al. 2025, *Med Image Anal*,
> [10.1016/j.media.2025.103640](https://doi.org/10.1016/j.media.2025.103640); datos
> [10.5281/zenodo.12697994](https://doi.org/10.5281/zenodo.12697994), versión 1.1), **CC BY-NC-SA 4.0**. Descarga
> autorizada por el autor en el chat el 1 dic. **Solo investigación metodológica.**
> **Código:** `src/geovida/h29.py`, `scripts/run_h29.py`; pruebas: `tests/test_h29.py`. Huellas en el §8.

## 1. Pregunta

Cuando se le da al certificado de H27 algo para lo que **no** se diseñó, ¿se abstiene o da verdes falsos? Lo que se le
da son imágenes de barridos a ciegas de abdomen fetal, tomadas por operadores novatos con una sonda portátil de bajo
coste conectada a un teléfono. En H27 tenía cabezas, en planos elegidos por ecografistas, con equipos GE.

Es un uso **fuera del propósito** del instrumento, a propósito. No se afirma que el certificado mida la circunferencia
abdominal. La pregunta es solo si su luz verde sigue siendo fiable, o si deja de darla, cuando todo cambia a la vez:
estructura, equipo, operador y forma de adquisición.

## 2. Datos y condiciones de ADR-006

| Condición de ADR-006 | Comprobación |
|---|---|
| 1 · Licencia verificada en la fuente | CC BY-NC-SA 4.0 en la API de Zenodo (registro 12697994, versión 1.1, 9 jul 2024) y en la página de datos del reto |
| 2 · Ética y anonimización declaradas | **Ética:** «Office of the Sierra Leone Ethics and Scientific Review Committee», ref. 015/06/2022, según el documento de diseño del reto (Zenodo [10.5281/zenodo.10991270](https://doi.org/10.5281/zenodo.10991270), CC BY 4.0, leído el 1 dic). **Anonimización:** ese documento no la detalla. En G0 se comprobó que las cabeceras de las máscaras no contienen datos de identificación (§3); las de las imágenes se comprueban con `headers` antes de medir |
| 3 · Sin reidentificación | No se cruza con ninguna otra fuente |
| 4 · Fuera del repositorio | `data/acouslic/` está en `.gitignore`; se guarda comprimido y nunca entra en git. Los resultados por imagen se quedan en local |
| 5 · Preregistro antes de abrir | Este documento, subido antes de `test` |
| 6 · Solo metodología | Ver cabecera |
| 7 · Cita | Esta cabecera y todo documento de H29 |
| 8 · Descarga autorizada | Sí, en el chat el 1 dic. Por la velocidad del servidor (unos 380 KB/s; 38 GB tardarían más de 27 h) no se baja el zip entero: se leen por rangos HTTP solo el CSV, las 300 máscaras y las imágenes de la muestra del §4, cada una con su CRC32 comprobado |

## 3. G0 (antes de escribir este preregistro; sin ecografías)

`python scripts/run_h29.py g0` (resultado en `results/h29/g0.json`, local) leyó el CSV y las 300 máscaras, cada una
descargada por rangos con su CRC32 comprobado. Las cabeceras de las imágenes de la muestra se leerán con `headers`, que
descomprime solo los primeros bytes (sin píxeles), antes de `test`.

- **Casos:** 300 en el CSV, 300 con máscara; los 300 tienen al menos un barrido con referencia y una imagen anotada.
  En total hay 553 barridos con referencia.
- **Muestra:** 60 casos, con **114 imágenes anotadas** (análisis principal) y **360 sin anotación** (descriptivo).
- **Cabeceras de las máscaras:** solo campos técnicos de MetaImage (`ObjectType`, `NDims`, `DimSize`, `ElementSpacing`,
  `Offset`, `TransformMatrix`, `AnatomicalOrientation`, `CenterOfRotation`, `ElementType`, `BinaryData`,
  `BinaryDataByteOrderMSB`, `CompressedData`, `ElementDataFile`). **Ningún campo de identificación.** Las cabeceras de
  las imágenes de la muestra se comprueban igual en `headers` (§8).
- **Referencia frente al CSV:** la circunferencia de la elipse de la imagen elegida difiere del valor por barrido del
  CSV en una mediana del **1,25 %** (p95: 9,4 %; máximo: 14,5 %; n = 553). El CSV procede de «la mejor máscara
  disponible» de cada barrido, sin decir qué imagen. Por eso **la referencia de H29 es la máscara de la misma imagen
  que se mide**, no el valor del CSV. Esta decisión se toma aquí, antes de abrir ninguna ecografía.

## 4. Muestra e imágenes (fijadas en G0)

- **Casos:** 60 de los casos utilizables (con al menos un barrido con referencia y su máscara), elegidos por
  permutación con semilla 20261201 sobre la lista ordenada de identificadores (`h29.sample_cases`). Lista:
  `results/h29/muestra.txt`.
- **Imágenes anotadas (análisis principal):** para cada barrido con circunferencia de referencia, la imagen mediana (por
  índice) de las marcadas como **óptimas**; si no hay óptimas, de las **subóptimas** (`h29.annotated_frame`).
- **Imágenes sin anotación (descriptivo):** una por barrido, al azar entre las que no tienen máscara, con semilla
  (20261201, sujeto).
- **Referencia:** circunferencia de la elipse ajustada a la máscara de esa imagen, con 0,28 mm por píxel (el tamaño
  fijo que declara el reto). G0 la compara con el valor del CSV (§3).

## 5. Instrumento

El de H27, congelado y sin cambios (las huellas de `results/h27/h27_frozen.json`, `h27_net.pt` y `src/geovida/h27.py`
del §4 de `docs/h28/PREREGISTRO_H28.md` se comprueban antes de medir). Tamaño de píxel: 0,28 mm, que cae **dentro** de
la envolvente de HC18 (0,056–0,323 mm). Por tanto, si la guardia actúa, tendrá que ser por el contraste o por el brillo
del abanico, no por la escala.

## 6. Hipótesis y criterios

| Id | Afirmación | Criterio |
|---|---|---|
| H29a | Cobertura en imágenes anotadas | Descriptiva |
| **H29b (primaria)** | Entre las verdes de las imágenes anotadas, la tasa de fallo (\|error\| > 5 %) es ≤ 10 % | Igual que H27b: evaluable con ≥ 20 verdes de ≥ 15 casos; IC por caso (2000 réplicas, semilla 20261130 de H27) |
| **H29b-s (seguridad)** | Verdes falsos sobre el total de imágenes anotadas | Descriptiva con IC por caso. Es el riesgo si la luz verde se usara sin mirar nada más |
| H29c | Sin la guardia | Descriptiva: cuántas verdes habría y cuántas fallarían |
| H29d | Separación (regla S-1 de H27) | Como H27d |
| H29e | Verdes en imágenes **sin** anotación | Descriptiva. No hay referencia: pueden contener otra estructura (por ejemplo, la cabeza), así que una verde ahí no se puede juzgar |
| H29f | Qué índice de la guardia actúa | Descriptiva |
| H29g | Riesgo-cobertura (AURC: luz, s_flip, entropía) | Descriptiva |

**Exclusiones:** casos cuya imagen no se pudo descargar o cuyo CRC no coincide. Se cuentan y se informan.

## 7. Predicciones (antes de abrir) y lectura

| Resultado | Probabilidad | Lectura |
|---|---|---|
| Pocas verdes (H29b no evaluable) y pocos verdes falsos | 45 % | El certificado **se abstiene** fuera de su dominio, como en H11 |
| H29b evaluable y apoyada | 15 % | Verdes escasas pero correctas: la red mide una elipse abdominal razonable cuando es estable |
| H29b evaluable y no apoyada | 25 % | **Verdes falsos**: la guardia de H27 (índices de imagen y escala) no detecta un cambio de estructura y equipo. Obliga a añadir a la guardia un índice de estructura o de adquisición |
| H29b no concluyente | 15 % | IC demasiado ancho |

Sea cual sea, se publica en `docs/h29/RESULTADOS_H29.md`.

## 8. Orden de ejecución y huellas

1. `g0` (hecho): CSV, máscaras y elección de la muestra. **Ninguna ecografía.**
2. Subir este preregistro con las huellas de abajo (código, G0 y muestra).
3. Descarga por rangos de las imágenes de la muestra (en curso al subir este documento); `headers`: solo cabeceras.
4. `freeze`; las huellas de `headers.json` y del congelado se añaden a este documento **antes** de `test`.
5. `test <sha256>`: comprueba todas las huellas y mide **una vez**.

| Elemento | SHA-256 |
|---|---|
| `src/geovida/h29.py` | `c3ebb570b74a1eb8b55dcb860d51c2254718260de4bedee38f3f140bb6c7ff6b` |
| `scripts/run_h29.py` | `6e215adad99f8adaf26a9eb0748fda3c86be9ffc90de6652ba12e426a7f7a162` |
| `results/h29/g0.json` | `6d43fe3c795e814320a9f113bc2570335414d22a54428cc6220c89e7375ded89` |
| `results/h29/headers.json` | `d86e55a79713b4489351e1f194d8cbdc21d9ae3d774c6eb4a7bb4710f1748f70` |
| `results/h29/muestra.txt` | `0ae7cf36ec289f6b9f9999deb1146c14c0d17dbf212e3d433fdd81bef753de04` |
| `results/h29/h29_frozen.json` (congelado) | `3fc9610b6fc39a1e3603a0326908af5d4af2edb161b0d2ef5ef69cce1ae50df7` |

## Huellas y cabeceras, anotadas antes de `test` (1 dic 2026)

- Las 60 imágenes de la muestra se descargaron con su CRC32 comprobado (60 de 60; ningún fallo).
- `headers`: las 60 tienen `DimSize = 744 562 840` y `ElementSpacing = 0,28` mm. Además de los campos de MetaImage,
  traen tres de ITK: `ITK_InputFilterName = MetaImageIO`, `ITK_original_direction = 1 0 0 0 1 0 0 0 1` e
  `ITK_original_spacing = 1 1 1`. Son técnicos; **ningún campo de identificación**.
- Huellas de `headers.json` y del congelado: en la tabla del §8.
