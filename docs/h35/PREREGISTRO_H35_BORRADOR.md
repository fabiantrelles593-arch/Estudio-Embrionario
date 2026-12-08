# Preregistro H35 (BORRADOR): ¿se replica H34a en un atlas embrionario de otro laboratorio? (línea A)

> **Estado: APROBADO por el autor el 8 dic 2026, tal como estaba escrito, con la descarga autorizada** («Approve and
> download»). Este estado se sube a GitHub antes de escribir código. *(Texto original del estado: «BORRADOR, 8 dic
> 2026. Sin aprobar.»)* No se ha descargado nada ni se ha calculado nada de H35.
> Orden después de aprobar: autorización de la descarga (T-2) → código y pruebas con G1 → descarga y G0 → huella del
> código anotada aquí → subida a GitHub y CI en verde → medida única.
> **Solo investigación metodológica** sobre la medición. Sin uso clínico.

## 1. De dónde viene

- **H34 (7 dic, `docs/h34/RESULTADOS_H34.md`)** apoyó H34a: en máscaras expertas de cápsula nasal engrosadas, el
  desacuerdo de Betti entre k₀ y 2k₀ anticipa el error topológico (ΔR = 0,467, IC 0,384–0,539). No apoyó H34b: el
  margen topológico anticipa mejor (AUC(S) − AUC(−m) = −0,092, IC −0,128 a −0,056).
- **Es una sola fuente:** 5 cabezas, un tejido (cartílago), un laboratorio. El §6 de H34 pide un estudio
  confirmatorio en otro conjunto antes de cualquier paso hacia el certificado.
- **La búsqueda R2 (7 dic, `docs/estado_del_arte/BUSQUEDAS_R2_R3_2026-12-07.md` §2.3)** no encontró ningún conjunto
  que cumpla todos los criterios y sea independiente de Matula 2021. El más cercano es el atlas E14.5 de LAMA. El
  autor eligió el 8 dic redactar este preregistro sobre él (opción A).

## 2. Los datos y por qué no son una réplica perfecta

**Registro:** Zenodo [10.5281/zenodo.4559800](https://doi.org/10.5281/zenodo.4559800), versión 1.0.0, publicado el
16 feb 2021, asociado a Horner et al., *Development* ([10.1242/dev.192955](https://doi.org/10.1242/dev.192955)).
**Licencia: CC BY 4.0**, comprobada en la API de Zenodo el 7 y el 8 dic. Exige atribución.

**Solo hacen falta dos archivos** (metadatos leídos de la API el 8 dic, sin descargar):

| Archivo | Bytes | md5 (Zenodo) | Para qué |
|---|---|---|---|
| `E14_5_atlas_v24_40.nrrd` | 1 792 973 | `0522877bd4fadf8648f934f3b81cfe72` | Atlas de etiquetas; vóxel de 14 µm según la descripción del registro |
| `E14_5_atlas_v24_40_4_label_info.csv` | 11 900 | `0393db5257332c0f300745f8e68b8328` | Nombres de las etiquetas |

El promedio de población (`301015_pop_avg.nrrd`, 70 MB) **no se descarga**: H35 trabaja solo con máscaras, igual que
H34. En la búsqueda R2 se había previsto bajar 71 MB; con esto bastan 1,8 MB.

**Diferencias con los datos de H34, declaradas antes de medir:**

| | H34 (Matula 2021) | H35 (LAMA E14.5) |
|---|---|---|
| Especímenes | 5 cabezas reales, una por edad | **Un volumen promedio** de población |
| Segmentación | Manual | **Mixta, manual y semiautomática** (PMC8015254), sin saber qué estructura se hizo de cada forma |
| Estructuras | Cartílago de la cápsula nasal | Hasta 184 etiquetas de todo el embrión |
| Vóxel | El nativo de cada pila (H33 §11) | 14 µm según el registro; se comprueba en la cabecera (G0-v) |
| Unidad del bootstrap | Espécimen | **Etiqueta anatómica** |

Por eso H35 **no es una réplica directa**. Es una prueba de si el resultado de H34a sobrevive a otro laboratorio, otro
protocolo de segmentación y otras estructuras. Un promedio tiene la anatomía más lisa que un espécimen, así que
cabe esperar menos agujeros finos y menos errores topológicos.

## 3. Pregunta e hipótesis

Las definiciones son las de H34, sin cambios. Para cada etiqueta L, la máscara es `atlas == L`.

- **Error topológico** de una ventana: triple de Betti (26, 6) de la máscara a k₀ ≠ triple de la máscara nativa.
- **Señal S:** triple a k₀ ≠ triple a 2k₀.

Hipótesis:

- **H35a (primaria, réplica de H34a):** ΔR = P(error | S) − P(error | no S) > 0. **Apoyada** si el límite inferior
  del IC 95 % es > 0.
- **H35b (réplica de H34b):** AUC(S) − AUC(−m), con m = min(tau_ero, tau_dil) a k₀.
  - Apoyada, como en H34, si el límite inferior del IC es > 0.
  - Además, **el resultado negativo de H34b se replica** si el límite superior del IC es < 0: el margen anticipa
    mejor que S.
  - Si el IC contiene el 0, no se replica ni lo uno ni lo otro.
- **H35c (secundaria, descriptiva):** sensibilidad y especificidad de S, con sus IC. No tiene umbral de apoyo.

## 4. Qué se mide

Todo queda fijado antes de descargar nada.

| Elemento | Definición |
|---|---|
| Datos | `E14_5_atlas_v24_40.nrrd`, leído con `formats.read_nrrd` (codificaciones raw y gzip; otra cosa se rechaza) |
| Etiquetas | Todos los valores enteros distintos de 0 presentes en el volumen. Los nombres salen del CSV solo para el informe |
| Engrosamiento | El de H33 y H34: fracción del bloque k³ ≥ 0,5 (`h33.coarsen`). k₀ = 2 (primaria) y k₀ = 4 (secundaria) |
| Ventanas | Las de H34: cubos de 64 vóxeles nativos en la rejilla que empieza en el vóxel (0, 0, 0) del volumen, con entre el 1 % y el 99 % de la máscara de la etiqueta |
| Betti, margen, ventana vacía, AUC | Exactamente como en H34 §3 (`h34.window_rows`, sin cambiarla) |
| IC | Bootstrap por etiqueta (las etiquetas con al menos una ventana, con reposición), 2000 réplicas, percentiles 2,5 y 97,5, semilla 20261209 |
| Estimación puntual | Todas las ventanas juntas, como en H34. Las etiquetas grandes pesan más; el IC por etiqueta recoge esa agrupación |

## 5. Puertas

| Puerta | Qué se comprueba | Si falla |
|---|---|---|
| G1 | El control sintético de H34 (`h34.gate_phantom`, ΔR ≥ 0,2), más una prueba nueva: un NRRD de etiquetas escrito por la propia prueba se lee y se separa en máscaras sin perder vóxeles. Todo antes de descargar | Se revisa el código; no se descarga nada |
| G0-r | Los dos archivos tienen el md5 de Zenodo. Se anota además su SHA-256 | No se usa el que no coincida |
| G0-v | La cabecera declara un vóxel de 14 µm isótropo (± 0,5 µm) y un tipo entero | Se informa el vóxel real. Si no es isótropo o no hay vóxel, **no evaluable** |
| G0-m | Pico de memoria ≤ 2,5 GB | Se procesa por etiquetas o por bloques, sin cambiar definiciones |
| G0-n | Con k₀ = 2: al menos 30 ventanas con error topológico y 30 sin él, cada grupo en al menos 10 etiquetas. Se cuenta sin mirar S ni m | Se usa k₀ = 4 como primaria; si tampoco llega, no evaluable |
| G0-s | Con la k₀ primaria: al menos 10 ventanas con S y 10 sin S. Se cuenta sin mirar el error | No evaluable |

El mínimo de 10 etiquetas (en H34 eran 4 cabezas de 5) se elige para que el bootstrap por etiqueta tenga sentido. Se
fija ahora, sin conocer cuántas etiquetas tienen ventanas.

## 6. Lo que no se podrá concluir

- **Que S anticipe el error de una adquisición real.** Como en H33 y H34, engrosar una máscara no imita la PSF, el
  ruido ni la segmentación de un escáner de vóxel mayor.
- **Nada sobre la variación entre embriones.** Es un solo volumen promedio: no hay especímenes.
- **Independencia completa entre etiquetas.** Etiquetas vecinas comparten frontera y caen en las mismas ventanas. El
  bootstrap por etiqueta no recoge esa dependencia y el IC puede quedar algo estrecho.
- **Que la segmentación sea la verdad topológica.** Es en parte semiautomática, y lo que su método no separó no existe
  para H35.
- **Topología de la estructura entera.** Como en H34, los Betti son de la máscara recortada a cada ventana.
- **Nada sobre la biología del embrión E14.5.**

## 7. Significado de cada resultado

| H35a | H35b | Lectura |
|---|---|---|
| Apoyada | IC < 0 | H34 se replica entero en otro laboratorio: S anticipa el error, pero el margen anticipa mejor. Se mantiene la decisión de no añadir S al certificado |
| Apoyada | IC > 0 | S anticipa el error y aquí supera al margen. H34b y H35b se contradicen: no se cambia el certificado y se informan las dos |
| Apoyada | IC con 0 | H34a se replica; la comparación con el margen queda sin resolver en estos datos |
| No apoyada | — | H34a no se replica en un atlas promedio. H34 queda como resultado de una sola fuente, declarado así |
| No evaluable | — | Se informa la puerta que falló, sin cambiar nada para que pase. No habrá un H36 sobre este mismo atlas |

H35c se informa siempre, con sus IC, sin veredicto.

## 8. Predicciones (antes de descargar nada)

| Suceso | Probabilidad |
|---|---|
| Pasan G0-n y G0-s con k₀ = 2 | 75 % |
| H35a apoyada | 75 % |
| IC de H35b entero por debajo de 0 | 50 % |

## 9. Ejecución prevista

- Módulo `src/geovida/h35.py`, que reutiliza `h34.window_rows`, `h34.delta_r`, `h34.sens_spec`, `h33.coarsen`,
  `h33.auc` y `formats.read_nrrd` sin cambiarlos. Solo añade la separación por etiquetas, el bootstrap por etiqueta y
  las puertas G0-v y G0-n por etiquetas.
- Orden `scripts/run_h35.py` con los pasos `gates`, `freeze` y `measure`. `measure` se niega si el código cambió desde
  el congelado o si ya existe un resultado.
- Datos en `data/external/lama_e145/` (fuera de git, como todos los datos externos), con una ficha de procedencia que
  da la atribución que pide CC BY 4.0.
- Resultados en `docs/h35/RESULTADOS_H35.md`, sea cual sea el resultado.

## 10. Decisiones abiertas

| Id | Decisión | Quién |
|---|---|---|
| T-1 | Aprobar este preregistro, tal como está o con cambios | Autor: **aprobado tal como está (8 dic)** |
| T-2 | Autorizar la descarga de los 2 archivos del §2 (1 804 873 bytes en total) desde Zenodo | Autor: **autorizada (8 dic)** |

## 11. Notas de ejecución (fechadas)

**8 dic 2026, después de subir la aprobación (`6347324`), antes de descargar.**
- **Código:** `src/geovida/h35.py`, `scripts/run_h35.py` y `tests/test_h35.py` (7 pruebas, en verde en local).
  Reutiliza `h34.window_rows`, `h34.delta_r`, `h34.sens_spec`, `h34.gate_phantom`, `h34.gate_signal`, `h33.auc` y
  `formats.read_nrrd` sin cambiarlos.
- **G1 superada:** el fantoma de H34 da el mismo ΔR que en H34 (0,236 frente al umbral de 0,2). La prueba de lectura escribe un NRRD gzip de 3
  etiquetas y comprueba que se lee igual vóxel a vóxel y que las filas de cada etiqueta recortada coinciden con las de
  su máscara en el volumen entero.
- **Precisiones de implementación, fijadas antes de descargar:**
  - *Unidades del vóxel (G0-v).* Si la cabecera declara `space units`, se usan. Si no, el valor crudo se lee en mm,
    que es la convención de ITK; si el valor crudo está a menos de 0,5 de 14, se lee en µm. `gates.json` dice qué
    regla se aplicó.
  - *G0-v sin 14 µm.* Si el vóxel es isótropo y el tipo es entero pero no mide 14 µm, se informa y el estudio queda
    no evaluable, como dice el §5. Solo la anisotropía o la falta de tipo entero cortan el cálculo antes de contar
    ventanas.
  - *G0-r.* Decide el md5 del atlas. Si el CSV no coincidiera, solo se perderían los nombres de las etiquetas, que no
    entran en ningún cálculo; se informaría.
  - *Memoria.* El atlas se guarda como `uint16` si las etiquetas caben. La comprobación de que son enteras se hace
    por lonchas.
  - *Réplicas sin una de las clases.* Igual que en H34: no cuentan para el estadístico afectado, y `results.json`
    informa cuántas réplicas válidas tiene cada uno.

**8 dic, descarga.** Los dos archivos se bajaron de Zenodo a `data/external/lama_e145`, con el md5 del registro.
Manifiesto con el SHA-256: `data/manifests/lama_e145.csv`.

**8 dic, puertas (`run_h35.py gates`; `results/h35/gates.json`).** Solo se miraron recuentos.
- **G0-v no superada:** la cabecera tiene `space directions: (1,0,0) (0,1,0) (0,0,1)` y ninguna `space units`. El
  vóxel no está declarado; los 14 µm solo aparecen en la descripción de Zenodo.
- G1, G0-r, G0-m, G0-n y G0-s superadas (recuentos en `RESULTADOS_H35.md` §3).
- **No evaluable.** `measure` se niega. Las filas por ventana se borraron sin abrir.

**8 dic, huella del código usado en las puertas (`run_h35.py freeze`).** Solo para trazabilidad: no habrá medida.
Las de `h34.py`, `h33.py`, `topology.py` y `topomargin.py` coinciden con las congeladas en H34.

| Archivo | SHA-256 |
|---|---|
| src/geovida/h35.py | 525e38457bb796d59e73924518da565270d0983b0a1052edc6b210a60220389e |
| scripts/run_h35.py | 8c04fb15e729a08dc0d7939498418f3d96e4058897bb1a8d09a7ded31d6da823 |
| src/geovida/h34.py | 3de5ba91f13f525419d0815e25d9e57d73829c77fe926e0a999b015254939200 |
| src/geovida/h33.py | 30893137ad1ef246ba75e30d222dbd50cd848710298dd4974acbdba444665391 |
| src/geovida/topology.py | 558db5245280cbcee3dd0704f7b5a216e785934f8ef8d5abc0770b6cced1e1d8 |
| src/geovida/topomargin.py | cf4d827f6c0890d32a84cda11719d02f1b3b2fd3e1aadf485d4f006fb9bd9763 |
| src/geovida/formats.py | 4d4a809476ff7c29eea2ace452dfcff44411496f007b18b5338980c2e41a71b8 |

Resultados en `docs/h35/RESULTADOS_H35.md`.
