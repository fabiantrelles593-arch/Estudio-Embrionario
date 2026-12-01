# Resultados H28: el certificado congelado de H27 en otros centros (réplica de la línea D)

> **Preregistro:** `docs/h28/PREREGISTRO_H28.md`, subido antes de abrir ninguna imagen (commit `a273c07`). Huella del
> congelado anotada antes de la prueba (commit `f066186`): `757002fbae63d1d50b9aa2ddd54bbe17c14355795bd6378a5a9ba3b198912b90`.
> La prueba se midió **una vez**, el 1 dic 2026.
> **Datos:** Multicentre Fetal Biometry v2 (Di Vece et al. 2026, *Sci Rep*,
> [10.1038/s41598-026-47854-3](https://doi.org/10.1038/s41598-026-47854-3); datos
> [10.5522/04/30819911.v2](https://doi.org/10.5522/04/30819911.v2)), CC BY-NC-SA 4.0. Subconjuntos FP (Burgos-Artizzu
> et al. 2020, [10.1038/s41598-020-67076-5](https://doi.org/10.1038/s41598-020-67076-5)) y UCL; HC18 excluido. Las
> imágenes y los resultados por imagen se quedan en local (ADR-006).
> **Solo investigación metodológica.** No es cribado, diagnóstico ni ayuda clínica. Sin evaluación institucional propia
> de este proyecto (ADR-006, opción B).

## 1. Resultado principal [HV]

| Hipótesis | Criterio (preregistrado) | Resultado | Veredicto |
|---|---|---|---|
| **H28b (primaria)**: fallo entre verdes, referencia cruda | ≤ 10 %; evaluable con ≥ 20 verdes de ≥ 15 sujetos | **36 de 824 verdes fallan: 4,4 %** (IC 95 % 2,9–5,9 %, bootstrap por sujeto); 824 verdes de 446 sujetos | **Apoyada** |
| H28b-c: fallo entre verdes, referencia corregida (b = +2,80 %, estimado en entrenamiento) | Mismos umbrales | 7 de 824: **0,85 %** (IC 0,24–1,6 %) | **Apoyada** |
| H28a: cobertura | Descriptiva | 824 verdes, 80 amarillas y 11 rojas de 915 (**90,1 %** en verde) | — |
| H28c: sin guardia | Descriptiva | 849 verdes, 36 fallan (4,2 %) | — |
| H28d: separación (regla S-1) | ≥ 5 verdes, ≥ 5 no verdes, ≥ 10 fallos, ≥ 1 en cada grupo | 50 fallos (36 verdes, 14 no verdes). Las no verdes fallan **11,0 puntos más** que las verdes (IC 3,6–19,5) | **Separa** |

Exclusiones: ninguna en la prueba (915 de 915 filas medidas).

Según el §7 del preregistro, es el resultado «H28b evaluable y apoyada» (estimado en un 30 % antes de abrir). **El
certificado congelado de H27, sin reentrenar ni recalibrar, mantiene una tasa de fallo baja entre las verdes en otro
centro, otros equipos y otros operadores, con una cobertura parecida a la de HC18** (89,9 % en H27).

## 2. Riesgo-cobertura (H28e, descriptivo)

AURC con los fallos crudos (cuanto más bajo, mejor; tasa global de fallo: 5,5 %):

| Ordenación | AURC |
|---|---|
| s_flip sola | **0,0169** |
| Luz del certificado (verde < amarilla < roja; desempata s_flip) | 0,0179 |
| Entropía media de la red (comparador estándar, §5.4) | 0,0284 |

Las señales del certificado ordenan los fallos mejor que la entropía de la red. Además, s_flip sola lo hace algo mejor
que la luz completa: aquí s_fit y la guardia no añaden nada al orden. Es descriptivo y con una sola prueba; no se
interpreta como superioridad general.

## 3. Por subconjunto

| Subconjunto | Medidas | Verdes | Fallo entre verdes | Veredicto |
|---|---|---|---|---|
| FP (Barcelona) | 880 | 801 (91,0 %) | 4,4 % (IC 2,9–6,0 %) | Apoyada |
| UCL (Londres) | 35 | 23 (65,7 %) | — | No evaluable (4 sujetos con verdes; hacen falta 15) |

## 4. Lo que este resultado no dice

- **La guardia apenas se puso a prueba.** Sin guardia habría 849 verdes en vez de 824 y la tasa de fallo sería casi
  la misma (4,2 % frente a 4,4 %). Los tamaños de píxel de FP y UCL (0,077–0,314 mm) caen dentro de la envolvente de
  HC18 (0,056–0,323 mm), y solo 27 de 915 casos quedaron fuera del dominio. Por eso H28 **no** es una prueba de que la
  guardia detecte un cambio de dominio grande: el cambio fue moderado. La prueba dura para la guardia sigue siendo H11
  y H12R (ecografía 3D de ratón), donde la negó en todos los casos.
- **Ninguna imagen Aloka en la prueba.** Las 358 imágenes Aloka de FP están todas en la partición de entrenamiento: el
  reparto original de FP es cronológico por paciente. La prueba solo tiene equipos GE (Voluson E6, S8 y S10 en FP;
  Voluson en UCL), modelos distintos de los de HC18 (E8 y 730). Dato descriptivo de entrenamiento, que no decide nada:
  entre las verdes de Aloka falla el 8,5 % (24 de 282).
- **La referencia es de calibre**, no un contorno. El sesgo de +2,8 % (nuestra HC algo mayor) se estimó en
  entrenamiento y se repite en la prueba (mediana de las verdes: +2,6 %). Con la referencia cruda, el 4,4 % de fallos
  incluye parte de ese sesgo; con la corregida queda en 0,85 %.
- **Una estructura** (cabeza fetal), **una modalidad** (ecografía 2D), **planos ya seleccionados** por ecografistas
  expertos. Nada de esto se ha probado en barridos crudos, en planos dudosos ni en otras estructuras.
- **Mide la reproducibilidad de una medida frente a otra medida experta**, no la exactitud anatómica ni la utilidad
  clínica.

## 5. Consecuencia para la línea D

- La réplica independiente que pedía la auditoría v4 (§8.2, candidato 1) **está hecha y es positiva** en su pregunta
  primaria.
- Lo pendiente para la línea D es un cambio de dominio que **sí** saque los casos de la envolvente. En esa situación
  es donde la guardia tiene que demostrar que se niega a dar verde. ACOUSLIC-AI (barridos a ciegas con equipos de
  bajo coste) sería el candidato natural. Es una descarga de 38 GB, CC BY-NC-SA 4.0, que necesitaría autorización
  propia (`docs/estado_del_arte/BUSQUEDAS_R1_R4_2026-11-30.md`).
- El análisis riesgo-cobertura (Zenk et al. 2025) queda incorporado como forma de informe. En esta prueba, las señales
  derivadas de la medida (s_flip) ordenan mejor que la entropía de la red.
