# Preregistro H30: un índice de estructura para la guardia del certificado

> **Estado:** escrito el 1 dic 2026, después de calibrar el índice **solo** con las 594 imágenes de ajuste de HC18 y de
> contar las filas de los CSV (G0). **Antes de abrir ninguna imagen de fémur o de abdomen.**
> **Línea:** D. H29 mostró que, ante otra estructura, el certificado se abstuvo por la inestabilidad de la medida y no
> porque la guardia reconociera el cambio (`docs/h29/RESULTADOS_H29.md` §4). H30 añade a la guardia un índice que
> mira si lo segmentado se parece a una cabeza, y lo pone a prueba.
> **Datos:** HC18 (ajuste de H27, ya usado para entrenar) y Multicentre Fetal Biometry v2 (Di Vece et al. 2026,
> [10.1038/s41598-026-47854-3](https://doi.org/10.1038/s41598-026-47854-3); datos
> [10.5522/04/30819911.v2](https://doi.org/10.5522/04/30819911.v2), CC BY-NC-SA 4.0), subconjuntos FP y UCL, ya
> descargados con autorización (H28). ADR-006 se cumple como en H28. **Solo investigación metodológica.**
> **Código:** `src/geovida/h30.py`, `scripts/run_h30.py`; pruebas: `tests/test_h30.py`. Huellas en el §7.

## 1. Pregunta

¿Puede un índice de estructura, calculado sobre la máscara y la imagen y calibrado solo con cabezas de HC18, retirar la
luz verde en cortes que **no son una cabeza**, sin quitársela a las cabezas de otro centro?

## 2. El índice (fijado antes de mirar)

- **rim_ratio:** mediana de la intensidad en el anillo interior de 3 mm de la máscara de la red, dividida por la mediana
  del interior (la máscara erosionada 4,5 mm). En HC18 la elipse va por el contorno externo del cráneo; el hueso,
  brillante, cae en ese anillo.
- **axis_ratio:** semieje menor / semieje mayor de la elipse ajustada a la máscara.
- **Envolvente:** percentiles 1–99 % de cada índice sobre las máscaras de la red en las 594 imágenes de **ajuste** de
  HC18. Es la misma regla que la envolvente de H27 (su D4). Un índice no calculable deja el caso fuera.
- **Luz nueva:** la de H27 sin cambios (mismos umbrales y misma regla), con `dentro del dominio = guardia de H27 Y
  guardia de estructura`. Solo puede convertir verdes en amarillas; nunca crea verdes.

**Calibración (hecha):** `python scripts/run_h30.py envelope` → `results/h30/envelope_struct.json`.

| Índice | P1 | P5 | P25 | Mediana | P75 | P95 | P99 |
|---|---|---|---|---|---|---|---|
| rim_ratio | 0,890 | 1,128 | 2,327 | 3,145 | 4,052 | 6,367 | 9,783 |
| axis_ratio | 0,690 | 0,719 | 0,766 | 0,790 | 0,819 | 0,875 | 0,915 |

Envolvente: rim_ratio 0,890–9,783; axis_ratio 0,690–0,915. **Límite que se declara ya:** el 1 % inferior de las cabezas
de HC18 tiene un borde no más brillante que el interior (rim_ratio < 1). Por eso un abdomen sin borde brillante, con
rim_ratio ≈ 1, puede quedar dentro de la envolvente. No se cambia la regla del 1–99 % para evitarlo: sería ajustar el
umbral a la conclusión deseada.

## 3. G0 (solo CSV, ninguna imagen)

`python scripts/run_h30.py g0` → `results/h30/g0.json`.

| Conjunto | Filas | Sujetos | Sin escala | Sin imagen en el zip | Uso |
|---|---|---|---|---|---|
| FP · fémur (todas las particiones) | 760 | 629 | 3 | 0 | H30a |
| UCL · fémur | 107 | 32 | 0 | 0 | H30a |
| FP · abdomen | 693 | 586 | 0 | 0 | H30c |
| UCL · abdomen | 99 | 30 | 0 | 0 | H30c |
| FP · cabeza, partición de entrenamiento | 757 | 449 | 2 | 0 | H30b |
| UCL · cabeza, partición de entrenamiento | 91 | 26 | 0 | 0 | H30b |

**Ninguna imagen de fémur ni de abdomen se ha abierto nunca en este proyecto.** Las de cabeza de entrenamiento se
midieron en H28 (puerta T y sesgo), pero el índice nuevo **no** se calibró con ellas. Se usan para medir cuánto se
pierde, no para ajustar nada. La partición de prueba de H28 no se vuelve a usar.

## 4. Hipótesis y criterios

| Id | Afirmación | Criterio |
|---|---|---|
| **H30a (primaria)** | En cortes de **fémur**, donde no hay circunferencia cefálica que medir y toda verde es falsa, la luz nueva casi nunca da verde | **Apoyada** si la fracción de verdes es **≤ 5 %** y el límite superior de su IC 95 % (bootstrap por sujeto, 2000 réplicas, semilla 20261202) es **≤ 10 %**. Se informa también con la guardia de H27 |
| **H30b (primaria)** | En cabezas de otro centro (entrenamiento de H28), la guardia nueva conserva las verdes buenas | **Apoyada** si **≥ 90 %** de las verdes de H27 siguen verdes **y** la tasa de fallo entre las verdes nuevas (referencia cruda de calibre, como H28) cumple H27b (≤ 10 %, con ≥ 20 verdes de ≥ 15 sujetos) |
| H30c | Abdomen | Descriptiva: verdes y verdes falsas (referencia: elipse de semiejes TAD/2 y APAD/2) con la guardia antigua y la nueva |

**H30 se da por apoyada solo si se cumplen H30a y H30b.** Si se cumple H30a pero no H30b, el índice protege a costa
de la cobertura. Si se cumple H30b pero no H30a, no aporta protección.

## 5. Predicciones (antes de abrir)

| Resultado | Probabilidad |
|---|---|
| H30a y H30b apoyadas | 35 % |
| H30a no apoyada (el fémur pasa: la red ya da máscaras raras y la guardia de H27 o s_fit lo paran; o el índice no distingue) | 30 % |
| H30b no apoyada (se pierden demasiadas cabezas buenas) | 20 % |
| Ninguna | 15 % |

Sea cual sea, se publica en `docs/h30/RESULTADOS_H30.md`.

## 6. Límites declarados

- Un solo índice nuevo, de dos componentes, calibrado con un solo centro (HC18).
- La retención (H30b) se mide sobre imágenes ya medidas en H28, aunque no se usaron para calibrar el índice.
- El fémur es un control negativo duro (no hay elipse que medir); el abdomen es un caso más difícil (también es una
  elipse) y por eso es solo descriptivo.

## 7. Orden de ejecución y huellas

1. `envelope` y `g0` (hechos).
2. `freeze` (hecho) y subida de este preregistro con las huellas de abajo.
3. `test <sha256>`: comprueba las huellas y mide **una vez**.

| Elemento | SHA-256 |
|---|---|
| `src/geovida/h30.py` | `aaeaecc1e697be84506ce18bb61817ff6a432ec3238bbed27ccfa04d95549f20` |
| `scripts/run_h30.py` | `777f33d30f07a5aeeff7350515f512f10595f1201aaebe7157f3569c4555af89` |
| `results/h30/envelope_struct.json` | `faf71b8b0a8aa213ee00ed83d4d16afd76a8d0ba92dde0c4c60545ec4b93bef4` |
| `results/h30/g0.json` | `4044a0acc03ac96ecf6d67ef7688c54bd7843fefa58d54b051df704b69647dc8` |
| `results/h30/h30_frozen.json` (congelado) | `790215f944e481b75926ac9e2550cfa6d219d1ebee75b788a70aa9cd9ee7bc60` |
