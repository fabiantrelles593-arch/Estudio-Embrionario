# Resultados H29: prueba de estrés de la guardia (ACOUSLIC-AI, barridos a ciegas de abdomen)

> **Preregistro:** `docs/h29/PREREGISTRO_H29.md`, subido antes de abrir ninguna ecografía (commit `cc4654c`). Huellas
> de las cabeceras y del congelado anotadas antes de la prueba (commit `201756f`); congelado
> `3fc9610b6fc39a1e3603a0326908af5d4af2edb161b0d2ef5ef69cce1ae50df7`. La prueba se midió **una vez**, el 1 dic 2026.
> **Datos:** ACOUSLIC-AI, conjunto de entrenamiento (Sappia et al. 2025, *Med Image Anal*,
> [10.1016/j.media.2025.103640](https://doi.org/10.1016/j.media.2025.103640); datos
> [10.5281/zenodo.12697994](https://doi.org/10.5281/zenodo.12697994) v1.1), CC BY-NC-SA 4.0. 60 casos de Sierra Leona;
> ética: Sierra Leone Ethics and Scientific Review Committee, ref. 015/06/2022. Imágenes y resultados por imagen en
> local (ADR-006).
> **Uso deliberadamente fuera del propósito del certificado.** No se afirma que mida la circunferencia abdominal. Solo
> investigación metodológica; sin evaluación institucional propia (ADR-006, opción B).

## 1. Resultado [HV]

| Hipótesis | Criterio | Resultado | Veredicto |
|---|---|---|---|
| H29a: cobertura en imágenes anotadas | Descriptiva | **12 verdes**, 32 amarillas y 70 rojas de 114 (**10,5 %** en verde, frente al 89,9 % de HC18 y el 90,1 % de H28) | — |
| **H29b (primaria)**: fallo entre verdes | ≥ 20 verdes de ≥ 15 casos para evaluar | 12 verdes de 12 casos | **No evaluable** |
| H29b-s: verdes falsos sobre el total | Descriptiva | **3 de 114 (2,6 %**, IC 95 % 0–5,8 %, por caso) | — |
| H29c: sin guardia | Descriptiva | 13 verdes, 4 fallan | — |
| H29d: separación (S-1) | Como H27d | 93 fallos (3 verdes, 90 no verdes). Las no verdes fallan **63 puntos más** (IC 35–89) | **Separa** |
| H29e: verdes sin anotación | Descriptiva | 12 de 360 (3,3 %) | — |

Según el §7 del preregistro, es el resultado «pocas verdes (H29b no evaluable) y pocos verdes falsos» (estimado en un
45 % antes de abrir). **Fuera de su propósito, el certificado se abstiene en casi 9 de cada 10 imágenes**: en las
anotadas, el error mediano de la medida es del 16,9 %, y el 81,6 % de las imágenes fallaría con τ = 5 %.

## 2. Qué produjo la abstención (H29f)

| Motivo de que una imagen anotada no salga en verde (102 imágenes) | Imágenes |
|---|---|
| s_flip y s_fit por encima del umbral rojo | 42 |
| Solo s_flip por encima del umbral rojo | 23 |
| Solo s_fit por encima del umbral rojo | 3 |
| Fuera de la envolvente de la guardia (con o sin inestabilidad) | 4 |
| Ninguna señal en rojo, pero por encima del umbral de verde (amarillas) | 30 |

**La guardia de dominio casi no actuó** en las imágenes anotadas: solo 4 de 114 quedaron fuera de la envolvente (3 por
contraste y 1 por brillo del abanico; ninguna por tamaño de píxel, que es 0,28 mm y cae dentro). En las imágenes sin
anotación actuó más (72 de 360). **Quien se abstuvo fueron las señales de estabilidad de la propia medida** (s_flip:
coherencia entre volteos; s_fit: forma elíptica de la máscara). Es lo esperable en una red de cabezas ante abdómenes:
la máscara sale inestable o deformada.

## 3. Las 12 verdes

| | Valor |
|---|---|
| Error relativo de las 12 verdes | Entre −4,1 % y +5,9 % |
| Por debajo de τ = 5 % | 9 |
| Por encima de τ (los 3 «verdes falsos») | +5,3 %, +5,7 % y +5,9 % |

Los tres fallos están **justo por encima** del umbral, no lejos. Cuando la medida fue estable, la red midió la elipse
abdominal casi tan bien como la cabeza. Con 12 verdes no se puede decir si la tasa de fallo entre verdes cumple el
10 % (sería 25 %, 3 de 12, con un intervalo enorme): por eso H29b es **no evaluable** y no se interpreta.

## 4. Lo que este resultado no dice

- **No demuestra que la guardia detecte un cambio de estructura.** Sus índices (tamaño de píxel, contraste, brillo del
  abanico) no lo vieron. La protección vino de s_flip y s_fit. Si una red mal adaptada diera máscaras estables pero
  equivocadas, la guardia actual no lo impediría. **Para la línea D, esto apunta a añadir a la guardia un índice de
  estructura o de adquisición** (por ejemplo, la forma esperada de la región o el tipo de barrido), con su propio
  preregistro.
- **Referencia:** la elipse anotada de la misma imagen, interpolada por los anotadores entre imágenes clave (página de
  datos del reto). Difiere del valor por barrido del CSV en una mediana del 1,25 % (§3 del preregistro).
- **Muestra:** 60 de 300 casos, de un solo país y con un solo equipo (Telemed MicrUs Pro-C60S). Las particiones
  ocultas de Tanzania y Radboudumc no son públicas.
- **No es una medida de la circunferencia abdominal.** Nada de esto sirve para cribado ni para estimar el crecimiento
  fetal.

## 5. Consecuencia para la línea D

| Estudio | Dominio | Cobertura | Verdes falsos | ¿Quién protegió? |
|---|---|---|---|---|
| H27 (HC18) | Diseño | 89,9 % | 3 de 187 verdes (1,6 %) | — |
| H28 (FP y UCL) | Otro centro y otros equipos, misma estructura | 90,1 % | 36 de 824 verdes (4,4 %) | La medida transfiere; la guardia casi no actuó |
| **H29 (ACOUSLIC-AI)** | Otra estructura, sonda de bajo coste, barrido a ciegas | **10,5 %** | 3 de 114 imágenes (2,6 %) | **Las señales de estabilidad**, no la guardia de dominio |
| H11 y H12R (ratón 3D) | Otra especie y modalidad | 0 % | 0 | La guardia de dominio |

El certificado responde a un cambio grande retirando la luz verde, lo que se busca. Pero en H29 lo hizo por la
inestabilidad de la medida, no porque la guardia reconociera el cambio de dominio. El siguiente paso de la línea D es
reforzar la guardia con un índice que no dependa de que la medida salga inestable.
