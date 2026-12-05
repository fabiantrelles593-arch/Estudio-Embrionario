# Resultados de H31: umbral de estructura fijado de antemano (línea D)

> Generado por `scripts/report_h31.py` a partir de `results/h31/h31_test.json`. La redacción se fijó y se publicó antes de la medida (4 dic 2026). **Solo investigación metodológica:** no es cribado, diagnóstico ni ayuda clínica, y el semáforo no es un diagnóstico.

- **Preregistro:** `docs/h31/PREREGISTRO_H31_BORRADOR.md` (aprobado el 3 dic 2026).
- **Congelado:** `29c6a9f8a6b372928c792d511c0bf593e849076ff5d97e17b417af7a7043ceae`
- **Medida única:** `run_h31.py test` se ejecutó una sola vez; no se repite.

## 1. Datos y evaluabilidad

| | Valor | Criterio |
|---|---|---|
| Casos con imágenes | 234 de 234 previstos | ≥ 100 |
| Imágenes anotadas | 425 | ≥ 150 |
| Casos que faltan | 0 | — |

Cabeceras comprobadas antes de medir: 234 archivos; claves no esperadas: ITK_InputFilterName, ITK_original_direction, ITK_original_spacing.

## 2. H31a (primaria): imágenes anotadas de abdomen en verde

Toda verde en un abdomen es una etiqueta equivocada: el certificado es de circunferencia cefálica.

| Guardia | Verdes | Proporción | IC 95 % (bootstrap por caso) |
|---|---|---|---|
| H27 (antigua) | 17 de 425 | 4,0 % | 2,2 % – 5,9 % |
| **H31 (nueva)** | **6 de 425** | **1,4 %** | **0,5 % – 2,6 %** |

Criterio: estimación ≤ 5 % y límite superior ≤ 8 %. **H31a: apoyada.**

## 3. H31b (coprimaria): cociente de verdes nueva / H27

Cociente 0,35 (6 de 17), IC 95 % 0,12 – 0,60. Criterio: límite superior ≤ 0,50. **H31b: no apoyada.**

## 4. Conclusión

**H31a apoyada, H31b no apoyada.** Quedan pocas verdes, pero no se puede asegurar que la guardia nueva retire al menos la mitad de las de H27: el IC del cociente supera 0,50.

## 5. Descriptivo (no confirmatorio)

**Por qué se retiran las verdes de H27** (imágenes anotadas):

| Verdes con H27 | Siguen verdes | rim_ratio < t | axis_ratio fuera | rim_ratio por encima | Sin índice |
|---|---|---|---|---|---|
| 17 | 6 | 10 | 1 | 0 | 0 |

**H31d, imágenes sin anotación** del mismo barrido: 1404 imágenes; verdes con H27 57, con H31 39.

**H31c, retención de cabezas:** no hay cabezas nuevas. La única cifra es la de la puerta D, sobre datos ya usados (94,4 %, preregistro §9).

## 6. Predicciones hechas antes de calcular (§7)

| Predicción | Probabilidad dada | Resultado |
|---|---|---|
| Pasa la puerta D | 60 % | Sí (3 dic 2026) |
| H31a apoyada | 55 % | apoyada |
| H31b apoyada | 50 % | no apoyada |

## 7. Lo que no se puede concluir

- Nada sobre la circunferencia abdominal ni sobre el uso clínico.
- Nada sobre la retención de cabezas en datos nuevos.
- Un solo país (Sierra Leona) y un solo equipo (Telemed MicrUs Pro-C60S), con barridos a ciegas.
- Una verde retirada no significa que la medida fuera mala, sino que la estructura no parece una cabeza.
- Las imágenes de ACOUSLIC-AI (CC BY-NC-SA 4.0) se quedan fuera del repositorio (ADR-006); aquí solo hay números agregados.

## 8. Nota añadida después de la medida (5 dic 2026)

Esta sección se escribió después de ver los números; las secciones 1–7 salen tal cual del generador. No cambia ningún veredicto.

- **H31a no muestra por sí sola que la guardia nueva aporte algo.** La guardia antigua de H27 también cumpliría el criterio de H31a en estos datos (17 de 425, 4,0 %, IC 2,2–5,9 %: estimación ≤ 5 % y límite ≤ 8 %). El preregistro previó esto con H31b, que compara las dos guardias, y H31b no está apoyada. Es el mismo tipo de fallo de diseño que se declaró en H30a.
- **Lo que sí se observa** (descriptivo): de las 17 verdes de H27, la guardia nueva retira 11 (10 por rim_ratio bajo, 1 por axis_ratio), y quedan 6. El cociente estimado es 0,35, pero con solo 17 verdes el IC llega a 0,60.
- **En las imágenes sin anotación** la guardia nueva retira menos: de 57 verdes a 39 (cociente 0,68). No es confirmatorio.
- Con tan pocas verdes de partida, la prueba tenía poca capacidad para separar las dos guardias. Repetirla con otro umbral ya no sería confirmatorio: el umbral se fijó de antemano y no se toca después de ver el resultado.
