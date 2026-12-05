# Preregistro H31 (BORRADOR): umbral de estructura fijado de antemano para la guardia del certificado (línea D)

> **Estado: APROBADO por el autor el 3 dic 2026, tal como estaba escrito, con la descarga de la opción A.**
> No se ha abierto ninguna imagen nueva. Orden que sigue: código y pruebas → puerta D → congelado con huella anotada
> aquí → subida a GitHub por el autor → descarga y medida única.
> *(Texto original del estado: «BORRADOR, 3 dic 2026. Para pasar a definitivo hacen falta la aprobación del autor tal
> como esté escrito, las decisiones [D] y la autorización de la descarga (§4.3). Después se sube con código y pruebas,
> y solo entonces se descarga y se mide».)*
> **Solo investigación metodológica.** No es cribado, diagnóstico ni ayuda clínica. Sin evaluación institucional
> propia (ADR-006, opción B).

## 1. De dónde viene

- **H29 (ACOUSLIC-AI, barridos de abdomen):** el certificado de circunferencia cefálica dio verde en el 10,5 % de las
  imágenes anotadas (12 de 114). La guardia de dominio casi no actuó: la abstención vino de s_flip y s_fit.
- **H30 (Multicentre Fetal Biometry):** se añadió un índice de estructura (`h30.struct_indices`: rim_ratio y
  axis_ratio) con envolvente en los percentiles 1–99 de las cabezas de HC18.
  - Retiró el 41 % de las verdes de abdomen (217 → 128) y conservó el 94,5 % de las verdes de cabeza.
  - **Dos fallos de diseño declarados:**
    - H30a no exigía menos verdes que la guardia antigua, y el fémur ya daba 0 sin el índice.
    - El límite inferior del percentil 1 (rim_ratio 0,89) deja pasar la mayoría de los abdómenes (mediana 1,09).
  - H30 propuso, sin hacerlo, «un umbral de estructura elegido con un criterio de discriminación sobre un conjunto de
    desarrollo, preregistrado antes de mirar un conjunto de prueba nuevo».
- **H31 es esa propuesta.** Corrige los dos fallos: compara con la guardia antigua en las mismas imágenes y fija el
  umbral por una regla, no por un percentil extremo.

## 2. Pregunta e hipótesis

- **Pregunta:** en barridos de abdomen nuevos, ¿una guardia de estructura con un umbral fijado de antemano retira la
  mayor parte de las verdes fuera de propósito que deja la guardia de H27, sin que haya hecho falta mirar esos barridos?
- **H31a (primaria):** proporción de imágenes anotadas de abdomen en verde con la guardia nueva. **Apoyada si la
  estimación es ≤ 5 % y el límite superior del IC 95 % (bootstrap por caso) es ≤ 8 %.**
  - Toda verde en un abdomen es una etiqueta equivocada, aunque el número sea bueno: el certificado es de
    circunferencia cefálica.
- **H31b (coprimaria):** cociente verdes nuevas / verdes con la guardia de H27, en las mismas imágenes. **Apoyada si
  el límite superior del IC 95 % es ≤ 0,50.** Es decir: retira al menos la mitad de las verdes.
  - La guardia nueva solo puede quitar verdes, nunca añadirlas. Por eso el cociente está entre 0 y 1, y se compara
    con un umbral fijo y no con 1.
- **H31c (descriptiva):** retención de verdes de cabeza. **No hay cabezas sin usar.** Se informa en HC18 (prueba de
  H27) y en Multicentre Fetal Biometry (H28/H30), ya usados. **No es confirmatoria.**
- **H31d (descriptiva):** imágenes sin anotación del mismo barrido (como H29e).

## 3. El umbral: regla fijada antes de calcularlo

- **Índice:** rim_ratio de `h30.struct_indices`, con la máscara de la red de H27 congelada (SHA-256 del congelado de
  H27, ya anotado).
- **Regla:** t = **percentil 5** de rim_ratio en las máscaras de la red sobre las **594 imágenes de ajuste de HC18**, las
  mismas con las que H30 calculó su envolvente. La guardia nueva retira la verde si rim_ratio < t.
- **Motivo:** conservar por construcción el 95 % de las cabezas del conjunto de diseño. Es un criterio de retención,
  elegido sin mirar ningún abdomen.
  - El percentil 1 de H30 era demasiado permisivo.
  - Un umbral optimizado sobre los abdómenes de Multicentre Fetal Biometry estaría ajustado a datos que se usaron
    para describir el problema.
- **axis_ratio:** se mantiene la envolvente de H30 (percentiles 1–99), sin cambios.
- **Todo lo demás sin cambios:** s_flip, s_fit, la guardia de dominio, τ = 5 % y la regla de luz son los de H27.

## 4. Datos

### 4.1. Desarrollo (ya usados; solo para la puerta D)

- HC18, las 594 imágenes de ajuste (máscaras de la red ya calculadas en H30): fijan t.
- Multicentre Fetal Biometry, cabezas y abdómenes de FP y UCL (filas de `results/h30/h30_test.json`): puerta D.

### 4.2. Prueba (nueva, se abre una sola vez)

- ACOUSLIC-AI, conjunto de entrenamiento público (Sappia et al. 2025, doi:10.1016/j.media.2025.103640; datos
  doi:10.5281/zenodo.12697994 v1.1, **CC BY-NC-SA 4.0**; ética: Sierra Leone Ethics and Scientific Review Committee,
  ref. 015/06/2022).
- **Casos:** los 240 que no entraron en la muestra de H29.
  - Se excluyen los casos de los **6 sujetos** que ya estaban en H29, para que ningún sujeto esté en las dos pruebas.
- **Imágenes:** las anotadas, elegidas con la regla de H29 (`h29.annotated_frame`) sobre las máscaras, que ya se
  leyeron en el G0 de H29. Son **439 imágenes anotadas** en los 240 casos, antes de excluir los 6 sujetos.
- **Unidad de remuestreo:** el caso.

### 4.3. Descarga [D-1, la autoriza el autor]

- Imágenes `.mha` de los casos de prueba, leídas por rangos HTTP del zip de Zenodo, con su CRC32 comprobado, como en
  H29.
- **Tamaño medido** sobre los 60 archivos de H29: **121 MB de media por caso**.

| Opción | Casos | Tamaño aproximado | Tiempo a ~380 KB/s | Precisión esperada de H31a si la tasa real es del 5 % |
|---|---|---|---|---|
| **A (recomendada)** | Todos los elegibles (~234) | **~28 GB** | **~20 h** (reanudable) | Límite superior del IC ≈ 7,3 % |
| B | 120 al azar (semilla fijada) | ~14 GB | ~10 h | Límite superior ≈ 8,2 %: H31a podría fallar solo por tamaño |

- La precisión se calculó con la aproximación normal, unas 1,83 imágenes por caso y un efecto de diseño supuesto de
  1,2 por agrupar varias imágenes del mismo caso.
- Las imágenes se quedan en `data/acouslic/`, fuera del repositorio (ADR-006).
- Al repositorio solo van números agregados.

## 5. Puertas

- **G0:** recuento de casos e imágenes elegibles, solo con las máscaras ya leídas. Sin imágenes.
- **Puerta D (desarrollo, antes de descargar):** con t fijado, en Multicentre Fetal Biometry:
  - se conservan ≥ 90 % de las verdes de cabeza (H30 conservaba 94,5 % con el percentil 1);
  - se retiran ≥ 50 % de las verdes de abdomen (H30 retiraba el 41 %).
  - Si no se cumple, H31 se cierra **sin descargar**, como «no evaluable por diseño».
- **Congelado:** t, envolventes, red de H27 y lista de casos, con huella SHA-256 anotada en este documento antes de la
  prueba.
- **Evaluabilidad:** ≥ 150 imágenes anotadas de ≥ 100 casos; si no, «no evaluable».

## 6. Lo que no se podrá concluir

- Nada sobre la circunferencia abdominal ni sobre el uso clínico.
- Nada sobre la retención de cabezas en datos nuevos (H31c es descriptiva).
- Un solo país y un solo equipo (Telemed MicrUs Pro-C60S), barridos a ciegas.
- Una verde retirada no significa que la medida fuera mala, sino que la estructura no es una cabeza.

## 7. Predicciones (antes de calcular nada)

| Predicción | Probabilidad |
|---|---|
| Pasa la puerta D | 60 % |
| H31a apoyada, dado que se abre la prueba | 55 % |
| H31b apoyada, dado que se abre la prueba | 50 % |

## 8. Decisiones abiertas

| Id | Decisión | Quién |
|---|---|---|
| D-1 | Autorizar la descarga: opción A (~28 GB, ~20 h) o B (~14 GB, ~10 h) | **Autor, 3 dic 2026: opción A** |
| D-2 | Aprobar el borrador tal como está o pedir cambios | **Autor, 3 dic 2026: aprobado tal como está escrito** («Aprobar, opción A») |

## 9. Desarrollo, puerta D y congelado (3 dic 2026, antes de descargar ninguna imagen nueva)

Código: `src/geovida/h31.py` (6 pruebas en `tests/test_h31.py`) y `scripts/run_h31.py`.

| Paso | Resultado |
|---|---|
| t = percentil 5 de rim_ratio en las 594 cabezas de ajuste de HC18 | **1,1278** (H30 usaba el percentil 1: 0,8898) |
| Envolvente de H31 | rim_ratio 1,1278–9,7831; axis_ratio 0,6895–0,9146 (la de H30) |
| Puerta D: retención de verdes de cabeza (Multicentre Fetal Biometry) | 691 de 732 = **94,4 %** (criterio ≥ 90 %) |
| Puerta D: retirada de verdes de abdomen | 217 → 74 = **65,9 %** (criterio ≥ 50 %) |
| **Puerta D** | **Superada** |
| G0: casos elegibles (sin la muestra de H29 ni sus 6 sujetos) | **234 casos, 425 imágenes anotadas, 221 sujetos** |
| Comprobación del zip de Zenodo (solo el directorio central) | Los 234 casos están; **29,6 GB** que bajar; todos deflate |

**Nota de implementación** (§3 no lo detallaba): el límite superior de rim_ratio se mantiene en el de H30 (percentil
99, 9,78). Solo cambia el límite inferior.

**Congelado:** `results/h31/h31_frozen.json`, SHA-256

`29c6a9f8a6b372928c792d511c0bf593e849076ff5d97e17b417af7a7043ceae`

Recoge el código de H31 y de H30, el ejecutor, el congelado de H27, `develop.json`, la lista de casos y el G0 de H29.
`run_h31.py test` se niega a medir si alguna huella no coincide.

**Siguiente, en este orden:** el autor sube a GitHub este documento con el código y las pruebas → `download` (~29,6 GB,
reanudable) → `headers` → `test 29c6a9f8…` una sola vez.
