# Preregistro H28: el certificado congelado de H27 en otros centros y equipos (réplica de la línea D)

> **Estado:** escrito el 30 nov 2026 después de G0 (que solo lee los CSV de anotación, §3) y **antes de abrir
> ninguna imagen** de los subconjuntos FP y UCL.
> **Línea:** D, abstención morfométrica consciente del dominio (`docs/AUDITORIA_V4_FASE0_2026-11-30.md` §8),
> aprobada por el autor el 30 nov.
> **Datos:** Multicentre Fetal Biometry v2 (Di Vece et al. 2026, *Sci Rep*,
> [10.1038/s41598-026-47854-3](https://doi.org/10.1038/s41598-026-47854-3); datos
> [10.5522/04/30819911.v2](https://doi.org/10.5522/04/30819911.v2)), **CC BY-NC-SA 4.0**. Descarga autorizada por el
> autor en el chat el 30 nov. Condiciones de ADR-006 en el §2. **Solo investigación metodológica**: nada de esto es
> cribado, diagnóstico ni ayuda clínica.
> **Código:** `src/geovida/h28.py`, `scripts/run_h28.py`; pruebas: `tests/test_h28.py`. Huellas en el §8.

## 1. Pregunta

¿Mantiene el certificado de H27, **sin reentrenar ni recalibrar nada**, una tasa de fallo baja entre las medidas que
marca en verde cuando se aplica a imágenes de **otros centros, otros equipos y otros operadores**? Y si no da verdes,
¿lo dice (se abstiene) en vez de dar verdes falsos?

Es la réplica independiente que la auditoría v4 pide para la línea D. En H27 el certificado se diseñó, calibró y probó
dentro de HC18 (un centro, dos equipos GE). Aquí cambia todo lo demás.

## 2. Datos y condiciones de ADR-006

| Condición de ADR-006 | Comprobación (30 nov 2026) |
|---|---|
| 1 · Licencia verificada en la fuente | CC BY-NC-SA 4.0 en la API de Figshare (registro 30819911, versión 2). NC: solo investigación, sin redistribuir |
| 2 · Ética y anonimización declaradas | **FP:** comité HCB 2018/0031, consentimiento escrito, imágenes sin cabecera (Burgos-Artizzu et al. 2020, [10.1038/s41598-020-67076-5](https://doi.org/10.1038/s41598-020-67076-5)). **UCL:** IRAS 230125, consentimiento escrito, seudonimización (Di Vece et al. 2026) |
| 3 · Sin reidentificación | No se cruza con ninguna otra fuente |
| 4 · Fuera del repositorio | `data/mcfb/` está en `.gitignore`. A `results/h28/` solo van números por imagen; esos archivos también se quedan en local. Al repositorio van resultados agregados |
| 5 · Preregistro antes de abrir | Este documento, subido antes de `train` |
| 6 · Solo metodología | Ver cabecera |
| 7 · Cita | Esta cabecera y todo documento de H28 |
| 8 · Descarga autorizada | Sí, en el chat el 30 nov; archivo `Multicentre-Fetal-Biometry-2026.zip`, 1 588 458 514 bytes, md5 `246e61808dacc92efa54a1380288ef71` |

**Qué se usa:** solo los **cortes de cabeza** de los subconjuntos **FP** (BCNatal, Barcelona; equipos GE Voluson E6,
S8, S10 y Aloka) y **UCL** (University College London Hospital; GE Voluson). **Se excluye HC18** entero: ya se usó en
H27 y sus puntos derivan de las mismas elipses.

**Particiones:** las del propio conjunto, separadas por sujeto. La de **entrenamiento** solo sirve para la puerta T y
para estimar el sesgo de convención (§5.3). La de **prueba** se mide **una vez**.

## 3. G0 (hecho antes de escribir este preregistro; solo CSV, ninguna imagen)

`python scripts/run_h28.py g0` (resultado en `results/h28/g0.json`, local). Leyó el md5, la lista de archivos del zip, las
cabeceras y las filas de los CSV de anotación y los README. **No abrió ninguna imagen.** Lo que fija:

- **md5 del zip:** coincide con el de Figshare.
- **CSV usados:** `annotations/FP/Head.csv` y, para UCL, `annotations/UCL/px_to_mm/Head.csv`. Según README-UCL.md son
  las 126 imágenes de cabeza con calibración en milímetros; el `Head.csv` general de UCL incluye 33 sin ella.
- **Sentido de `px_to_mm_rate`:** milímetros por píxel. Se decidió con HC18, que ya se usó en H27: en 999 de 999 filas
  coincide con el tamaño de píxel del CSV original de HC18 a menos del 1 %.
- **Marco de coordenadas y fórmula de referencia:** con los puntos de HC18 (derivados de sus elipses), la HC de
  Ramanujan de semiejes OFD/2 y BPD/2 reproduce la HC original con una diferencia mediana del **0,06 %**.
- **Sujeto:** `SubjectID` en FP. En UCL está vacío, así que el sujeto es el número inicial del nombre (`020_2HC.jpeg`
  → 020), según la convención de README-UCL.md. Ningún sujeto aparece en las dos particiones, ni en FP ni en UCL.
- **Convención de calibre:** README-FP.md define el BPD «entre los bordes externos de los huesos parietales»
  (exterior-exterior), igual que la elipse exterior. README-UCL.md no lo precisa. El análisis corregido (§5.2) se
  mantiene para cubrir UCL y cualquier diferencia de trazado.
- **Equipo:** la columna `Algo` marca las imágenes Aloka de FP (`AlokaFit`); el resto es GE. Se usa solo para un
  desglose descriptivo de la cobertura.

| Subconjunto · partición | Filas | Sin escala o sin puntos | Sin imagen en el zip | Sujetos |
|---|---|---|---|---|
| FP · entrenamiento | 757 | 2 | 0 | 449 |
| FP · prueba | 880 | 0 | 0 | 460 |
| UCL · entrenamiento | 91 | 0 | 0 | 26 |
| UCL · prueba | 35 | 0 | 0 | 5 |

Con 5 sujetos, UCL no puede ser evaluable por sí solo (H27b pide ≥ 15 sujetos con verdes): su desglose es
descriptivo y el análisis primario es sobre FP y UCL juntos.

## 4. Instrumento: el de H27, congelado

Se usa sin cambios todo lo del §2 y §3 de `docs/h27/PREREGISTRO_H27.md`: red de la época 40, entrada reducida a
256 × 176, cuatro volteos, s_flip y s_fit, guardia con su envolvente (tamaño de píxel 0,056–0,323 mm, contraste y
brillo medio del abanico) y regla de luz derivada de τ = 5 %. `scripts/run_h28.py` se niega a medir si alguna huella
de H27 no coincide:

| Elemento | SHA-256 |
|---|---|
| `results/h27/h27_frozen.json` | `384e54a973e28ccf0f74b6bdae91abd274d6d112176093a4310bd47557898689` |
| `results/h27/h27_net.pt` | `1bee0155ab395efcd972b7b323d7eb838d3efde62ccb08d426ab52702607ad8a` |
| `src/geovida/h27.py` | `b2601a45da5672affbb9bc5121d78ba62634389395b546c0969fdf4aaf91ae84` |

Las imágenes de FP y UCL no tienen el tamaño de 800 × 540 de HC18 ni el mismo encuadre. **No se adapta nada:** la
entrada se reduce a 256 × 176 como en H27, sea cual sea su proporción. Si eso saca los casos del dominio, la guardia
tiene que notarlo. Es justo lo que se pone a prueba.

## 5. Medida, referencia y reglas

### 5.1 Medida y referencia

- **Medida:** la HC de H27 (elipse ajustada a la máscara de la red, sin voltear; perímetro de Ramanujan) con el tamaño
  de píxel del CSV del conjunto.
- **Referencia:** HC de la elipse de semiejes OFD/2 y BPD/2 tomados de los puntos de calibre del CSV, en mm.
- **Error relativo:** (HC medida − HC de referencia) / HC de referencia. **Fallo:** |error| > τ = 5 %. Un error no
  calculable cuenta como fallo, como en H27.

### 5.2 Límite de la referencia, declarado antes de mirar

En FP y UCL los puntos son de calibre clínico. Según las guías, el BPD puede medirse de borde exterior a borde
interior, mientras la elipse de HC18 y la de la red van por el contorno exterior. Eso puede crear un **sesgo
sistemático de convención** de varios puntos porcentuales sin que la medida esté mal. Por eso hay dos análisis:

- **Primario (crudo):** la referencia tal cual.
- **Secundario (corregido):** se quita un sesgo multiplicativo constante b, estimado **solo con la partición de
  entrenamiento**: la mediana del error relativo de sus verdes. El error corregido es (1 + e) / (1 + b) − 1.

### 5.3 Puerta T (antes de abrir la prueba)

Con la partición de entrenamiento de FP y UCL:

- **Puerta T:** al menos **10 verdes**. Si no se alcanza, **la prueba no se abre**. H28 se cierra con el resultado «el
  certificado no da verdes fuera de HC18», que se informa con las cifras de entrenamiento (cobertura, verdes sin
  guardia y su tasa de fallo).
- **Sesgo b:** estimable con al menos 10 verdes; si no, el análisis corregido es «no evaluable».

### 5.4 Comparador estándar (descriptivo)

Tras R4 (`docs/estado_del_arte/BUSQUEDAS_R1_R4_2026-11-30.md`), el informe adopta el análisis riesgo-cobertura de
Zenk et al. 2025. Se calcula el AURC con los fallos crudos para tres ordenaciones:

1. la luz (verde < amarilla < roja; desempata s_flip);
2. s_flip sola;
3. un comparador de confianza estándar: la **entropía binaria media** de la probabilidad promediada sobre los
   cuatro volteos, en la unión de sus máscaras dilatada 3 píxeles.

Es descriptivo: no decide ninguna hipótesis.

## 6. Hipótesis y criterios (sobre la partición de prueba)

| Id | Afirmación | Criterio |
|---|---|---|
| H28a | Cobertura | Descriptiva: fracción de verdes, amarillas y rojas, en total, por subconjunto y por equipo (GE, Aloka) |
| **H28b (primaria)** | Entre las verdes, la tasa de fallo con la referencia cruda es ≤ 10 % | Igual que H27b: evaluable con ≥ 20 verdes de ≥ 15 sujetos. **Apoyada** si la estimación es ≤ 10 %; **no apoyada** si el límite inferior del IC 95 % (bootstrap por sujeto, 2000 réplicas, semilla 20261130) supera el 10 %; si no, **no concluyente** |
| H28b-c | Lo mismo con la referencia corregida (§5.2) | Mismos umbrales; no evaluable si b no lo es |
| H28c | Sin la guardia | Descriptiva: cuántas verdes habría y qué fracción falla, como en H11 |
| H28d | Las verdes fallan menos que las no verdes | Regla S-1 de H27d (≥ 5 verdes, ≥ 5 no verdes, ≥ 10 fallos, ≥ 1 en cada grupo); IC por sujeto |
| H28e | Riesgo-cobertura | Descriptiva (§5.4) |

**Exclusiones:** filas sin escala, sin puntos o sin imagen en el zip. Se cuentan y se informan; no se sustituyen.

## 7. Predicciones (antes de abrir) y qué significa cada resultado

| Resultado | Probabilidad estimada | Lectura |
|---|---|---|
| Puerta T no superada | 35 % | La guardia de H27 rechaza otro centro: abstención correcta, pero ninguna medida útil. Es el patrón de H11 |
| H28b evaluable y apoyada | 30 % | El certificado transfiere a otros centros con la referencia cruda |
| H28b no apoyada y H28b-c apoyada | 15 % | La diferencia es de convención de calibre, no de la medida |
| H28b y H28b-c no apoyadas | 10 % | **Verdes falsos fuera de HC18**: la guardia no detecta el cambio de dominio. Es el resultado que más obliga a cambiar el método |
| Prueba abierta pero H28b no evaluable | 10 % | Pocos verdes en la prueba |

Sea cual sea, se publica en `docs/h28/RESULTADOS_H28.md`.

## 8. Orden de ejecución y huellas

1. `g0` (hecho): md5, lista del zip, CSV y escala. **Ninguna imagen.**
2. Subir este preregistro con las huellas de abajo.
3. `train`: mide la partición de entrenamiento; puerta T y sesgo b.
4. `freeze`: escribe `results/h28/h28_frozen.json`; su SHA-256 se añade a este documento **antes** de `test`.
5. `test <sha256>`: comprueba todas las huellas, mide la prueba **una vez** y deja constancia de que ya se usó.

| Elemento | SHA-256 |
|---|---|
| `src/geovida/h28.py` | `3212fb3120c03542b747b361f746d450c6b4d4edb639a85e3dee73f9f48754de` |
| `scripts/run_h28.py` | `d1d7d64e2eb0e63e4759ff3c4fd2e71d55b5c83121b9c2b6d1f76537edae869f` |
| `results/h28/g0.json` | `113b781452dc03c5f70a9c06cf7144eacecabaf69521adbe9cd881dbc50f067d` |

## Huella del congelado

Anotada el 1 dic 2026, **antes** de ejecutar `test`:

| Elemento | SHA-256 |
|---|---|
| `results/h28/h28_frozen.json` (congelado) | `757002fbae63d1d50b9aa2ddd54bbe17c14355795bd6378a5a9ba3b198912b90` |
| `results/h28/h28_train.json` (medidas de entrenamiento) | `6c1e3c02e49e69e1ccdfa93b399a94472cd99e7cfc232188fa4e448cf1d90e1b` |

**Puerta T superada** con la partición de entrenamiento (846 medidas de 848 filas; 2 sin escala): 732 verdes, 92
amarillas y 22 rojas (86,5 % de cobertura). **Sesgo de convención b = +2,80 %** (mediana del error de las 732 verdes).
Como referencia descriptiva, que no decide nada: entre las verdes de entrenamiento fallan el 5,5 % con la referencia
cruda (IC 95 % 3,8–7,4 %); sin guardia habría 758 verdes y fallaría el 5,9 %.
