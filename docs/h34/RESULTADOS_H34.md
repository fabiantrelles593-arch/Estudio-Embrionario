# Resultados H34 (línea A): el desacuerdo entre escalas anticipa el error topológico, pero el margen anticipa mejor

> 7 dic 2026. Preregistro: `docs/h34/PREREGISTRO_H34_BORRADOR.md`, aprobado el mismo día (`c372166`). Código
> congelado y subido en `a6746c4`, con la CI en verde, antes de medir. Medida única con `run_h34.py measure`; datos en
> `results/h34/results.json`. **Solo investigación metodológica; sin uso clínico.**

## 1. Veredicto

| Hipótesis | Resultado (k₀ = 2, primaria) | Veredicto |
|---|---|---|
| **H34a** ΔR = P(error \| S) − P(error \| no S) > 0 | **0,467** (IC 95 % 0,384–0,539) | **Apoyada** |
| **H34b** AUC(S) − AUC(−m) > 0 | **−0,092** (IC −0,128 a −0,056) | **No apoyada** |
| H34c sensibilidad de S | 0,422 (0,336–0,492) | Descriptiva |
| H34c especificidad de S | 0,912 (0,899–0,931) | Descriptiva |

Según el §6 del preregistro, la lectura es: **S anticipa el error, pero no añade nada al margen topológico que ya usa
el certificado. No se añade.**

El IC de la diferencia queda entero por debajo de 0. No es solo que S no gane: con estos datos, el margen de la
propia máscara (AUC 0,759, IC 0,732–0,777) anticipa el error mejor que el desacuerdo entre escalas (AUC 0,667,
IC 0,625–0,706).

## 2. Las cifras

Son 1221 ventanas con frontera en 5 cabezas (E14.5–E18.5). Los IC salen del bootstrap por espécimen: 2000 réplicas,
todas válidas.

| | k₀ = 2 (primaria) | k₀ = 4 (secundaria) |
|---|---|---|
| Ventanas con error topológico | 422 (34,6 %) | 479 (39,2 %) |
| Ventanas con S | 248 | 280 |
| P(error \| S) | 0,718 (178 de 248) | — |
| P(error \| no S) | 0,251 (244 de 973) | — |
| ΔR | 0,467 (0,384–0,539) | 0,409 (0,296–0,483) |
| AUC(S) | 0,667 (0,625–0,706) | 0,651 (0,606–0,682) |
| AUC(−m) | 0,759 (0,732–0,777) | 0,709 (0,675–0,731) |
| AUC(S) − AUC(−m) | −0,092 (−0,128 a −0,056) | −0,057 (−0,100 a −0,025) |
| Sensibilidad de S | 0,422 (0,336–0,492) | 0,413 (0,341–0,458) |
| Especificidad de S | 0,912 (0,899–0,931) | 0,889 (0,863–0,912) |

P(error | S) y P(error | no S) se calculan a partir de la sensibilidad y de los recuentos de `results.json`. La
secundaria (k₀ = 4) da las mismas conclusiones.

## 3. Qué significa

- **Primera evidencia del eje de escala fuera de la simulación.** Con segmentación experta real, cuando la topología
  cambia al engrosar un paso más, la topología a esa escala está mal en el 72 % de los casos, frente al 25 % cuando no
  cambia. La especificidad es alta (0,91): si S salta, casi siempre hay algo.
- **Pero S se pierde más de la mitad de los errores** (sensibilidad 0,42). Es el «fallo silencioso» de `scaleaxis`:
  un agujero que ya se cerró a k₀ tampoco existe a 2k₀, así que la señal no lo ve.
- **El margen topológico (H9) ya hace mejor ese trabajo.** Mide la cercanía de la máscara a un cambio de topología, y
  eso vale más que comparar con una escala más gruesa. Para el certificado, la conclusión es no añadir S y mantener el
  margen.
- Para la línea A, el eje s sirve como **descriptor** (anticipa el error) y no como señal nueva del certificado.

## 4. Predicciones (§7 del preregistro)

| Predicción | Probabilidad dada | Resultado |
|---|---|---|
| Pasan G0-n y G0-s con k₀ = 2 | 55 % | Sí |
| H34a apoyada | 70 % | Sí |
| H34b apoyada | 40 % | No |

## 5. Límites

- **No es una adquisición real.** Engrosar una máscara con promedio de bloques no imita la PSF, el ruido ni la
  segmentación de un escáner de vóxel mayor: H34 mide solo el componente geométrico.
- **Los Betti son de la ventana, no del órgano.** El recorte crea piezas; la regla es la misma a todas las escalas,
  pero no describe la anatomía de la cápsula nasal.
- **Pocas cabezas.** Son 5, una por edad, y del mismo laboratorio. El IC por espécimen recoge parte de esa variación,
  pero no la de otros tejidos, equipos o anotadores.
- **G1 se superó por poco** (ΔR = 0,236 frente a 0,2, con 5 ventanas con error). El control sintético era débil; el
  resultado real es más claro que el del fantoma.
- **La máscara manual es la referencia, no la verdad.** Un agujero que el anotador no dibujó no existe para H34.
- **Comparación entre señales.** El margen se mide sobre la misma máscara gruesa, sin la nativa: la comparación con S
  es justa, porque las dos señales usan la misma información.

## 6. Reproducción

```
python scripts/run_h33.py scan
python scripts/run_h34.py gates
python scripts/run_h34.py freeze
python scripts/run_h34.py measure
```

Requiere las máscaras de Matula et al. 2021 (GigaDB 10.5524/100862, CC0) en `data/external/matula2021/raw`, con los
SHA-256 de H33 §11. `measure` se niega a repetir la medida o a medir con el código cambiado.
