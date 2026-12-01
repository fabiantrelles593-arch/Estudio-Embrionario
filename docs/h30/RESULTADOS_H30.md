# Resultados H30: un índice de estructura para la guardia del certificado

> **Preregistro:** `docs/h30/PREREGISTRO_H30.md`, subido con la huella del congelado antes de abrir ninguna imagen de
> fémur o de abdomen (commit `4dac3af`). Congelado `790215f944e481b75926ac9e2550cfa6d219d1ebee75b788a70aa9cd9ee7bc60`.
> Prueba única, el 1 dic 2026.
> **Datos:** Multicentre Fetal Biometry v2 (Di Vece et al. 2026,
> [10.1038/s41598-026-47854-3](https://doi.org/10.1038/s41598-026-47854-3); datos
> [10.5522/04/30819911.v2](https://doi.org/10.5522/04/30819911.v2), CC BY-NC-SA 4.0), subconjuntos FP y UCL; envolvente
> calibrada con el ajuste de HC18. Imágenes y resultados por imagen en local (ADR-006). **Solo investigación
> metodológica**; sin evaluación institucional propia (ADR-006, opción B).

## 1. Resultado formal [HV]

| Hipótesis | Criterio | Resultado | Veredicto |
|---|---|---|---|
| **H30a**: verdes en fémur (toda verde es falsa) | ≤ 5 % y límite superior del IC ≤ 10 % | **0 de 864** (IC 0–0 %) | **Apoyada** |
| **H30b**: retención en cabezas de otro centro | ≥ 90 % de las verdes de H27 siguen verdes, y H27b apoyada | **692 de 732 (94,5 %)**; fallo entre las verdes nuevas **5,2 %** (IC 3,4–7,1 %, 692 verdes de 427 sujetos) | **Apoyada** |
| H30c: abdomen (descriptivo) | — | Verdes: **217 → 128** (de 792); verdes falsas frente a la elipse de TAD y APAD: 11 → 8 | — |

Exclusiones: 3 fémures y 2 cabezas sin escala. **Según el §4 del preregistro, H30 queda apoyada.**

## 2. Lo que el resultado formal no dice: H30a no prueba que el índice aporte

**Con la guardia de H27 sola, el fémur ya daba 0 verdes de 864**: 827 rojas y 37 amarillas. La red de cabezas produce en
un fémur máscaras alargadas e inestables, y s_flip y s_fit las paran antes de que actúe ninguna guardia. El criterio
de H30a pedía pocas verdes con la guardia nueva, **no menos verdes que con la antigua**. Por eso se cumple sin que el
índice tenga que hacer nada. El preregistro lo previó como una posibilidad (§5, segunda fila), pero no la convirtió en
criterio: **es un fallo de diseño de la hipótesis, y se declara aquí**. El fémur resultó un control negativo demasiado
fácil.

**Donde el índice sí actúa es en el abdomen**, y su efecto es parcial:

| Estructura | rim_ratio (P5 · mediana · P95) | axis_ratio (P5 · mediana · P95) | Dentro de la envolvente de estructura | Verdes (H27 → nueva) |
|---|---|---|---|---|
| Cabeza (FP y UCL) | 1,33 · 3,05 · 9,35 | 0,73 · 0,80 · 0,87 | 783 de 846 (92,6 %) | 732 → 692 |
| Abdomen | 0,79 · 1,09 · 1,53 | 0,67 · 0,87 · 0,96 | 453 de 792 (57,2 %) | 217 → 128 |
| Fémur | 0,54 · 1,20 · 3,79 | 0,41 · 0,62 · 0,88 | 189 de 864 (21,9 %) | 0 → 0 |

- **Separación:** el índice distingue cabezas de abdómenes en promedio. En una cabeza el borde es unas 3 veces más
  brillante que el interior; en un abdomen, casi igual (1,09).
- **Por qué pasan los abdómenes:** el límite inferior de la envolvente (0,89, el percentil 1 de HC18) deja pasar a la
  mayoría. Es el límite declarado en el §2 del preregistro. Se retiran 89 de las 217 verdes de abdomen (41 %) y quedan
  128.
- **Cómo son las verdes que quedan en abdomen:** miden bien una elipse (error mediano del 1,5 % frente a la referencia
  de TAD y APAD). Pero el certificado es de **circunferencia cefálica**: una verde en un abdomen es una etiqueta de
  medida equivocada, aunque el número sea bueno.
- **Coste:** se pierde el 5,5 % de las verdes de cabeza (40 de 732), sin que empeore la tasa de fallo entre las que
  quedan (5,2 %, frente al 5,5 % de H28 en la misma partición).

## 3. Lectura para la línea D

- **Formalmente**, la guardia con el índice de estructura cumple los dos criterios preregistrados.
- **En sustancia**, el índice reduce las verdes fuera de propósito en abdomen en un 41 %, pero no las elimina. En
  fémur no hacía falta. La protección principal frente a otra estructura siguen siendo s_flip y s_fit, como en H29.
- **Siguiente paso posible (no hecho):** un umbral de estructura elegido con un criterio de discriminación sobre un
  conjunto de desarrollo con cabezas y no cabezas, preregistrado antes de mirar un conjunto de prueba nuevo. **No se
  ajusta a posteriori sobre estos datos**: los cortes de abdomen y fémur de Multicentre Fetal Biometry ya están usados.

## 4. Límites

- La retención (H30b) se midió sobre imágenes de cabeza ya usadas en H28 (no para calibrar el índice).
- Un solo conjunto externo (FP y UCL), equipos GE y Aloka, planos elegidos por ecografistas.
- No es una medida clínica de nada: ni circunferencia abdominal ni longitud femoral.
