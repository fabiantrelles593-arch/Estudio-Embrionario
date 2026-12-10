# Resultados E3: comprobación automática del contenido imagen–máscara

> **Protocolo:** `docs/e3/PROTOCOLO_E3.md`, publicado el 30 nov 2026 **antes** de ejecutar sobre ningún volumen real,
> con la huella del código (`src/geovida/contentcheck.py`, SHA-256 `5ea2a28f…605e5a`). El script se niega a correr si
> la huella cambia.
> **Datos:** MusMorph / IMPC E15.5 (FaceBase 3-JZA6, CC BY 4.0), locales y fuera de git. Solo animales.
> **Salidas:** `results/e3/{piloto,confirmatorio}.jsonl` y sus `.summary.json`, fuera de git.
> **Solo investigación metodológica.**

## 1. Piloto (20 especímenes): criterio de aceptación cumplido [HV]

| Espécimen | Referencia de P3, contra MEMOS (vóxeles) | E3, contra la propia imagen (vóxeles) | Norma E3 | ¿Marcado? | Reducción de varianza |
|---|---|---|---|---|---|
| `0040` | [17, 6, −3] | [16, 6, −6] | 18,1 | Sí | 9,0 % |
| `0092` | [14, −11, 0] | [16, −10, 0] | 18,9 | Sí | 12,2 % |
| `0120` | [−20, 0, 0] (no rígido: tercios [−20, 21, −7], [−27, −6, 0], [−14, 0, 3]) | [−18, 20, −6] | 27,6 | Sí | 15,2 % |
| `0429` | [8, 22, −3] (no rígido) | [8, 26, −4] | 27,5 | Sí | 16,6 % |
| `0422` | [1, −4, 1] (norma 4,2, intermedio) | [2, −4, 0] | 4,5 | Sí | 1,4 % |
| Los otros 15 | Norma ≤ 4 | [0, 0, 0] en 12; norma 2 en 3 (`0124`, `0855`, `1411`) | ≤ 2 | No | ≤ 0,12 % |

- **Criterio 1 del protocolo:** los 4 grandes quedan marcados. **Cumplido.**
- **Especímenes con referencia ≤ 4 vóxeles:** ninguno de los 15 queda marcado.
- **Acuerdo de dirección:** en `0040`, `0092` y `0429` la traslación de E3 difiere de la referencia en ≤ 4 vóxeles
  por eje. En `0120` difiere 20 vóxeles en el segundo eje. Ese espécimen no es rígido (D5 de P3) y la referencia es la
  mediana de tres tercios que no coinciden. E3 coincide con el primero: un método de una sola traslación no puede
  representar un giro.
- **Tiempo:** entre 170 y 250 s por espécimen en el equipo de referencia (4 núcleos, 3,9 GB de RAM).

## 2. Validación fuera de muestra (confirmatorio, 60 especímenes): E3 apoyado [HV]

Ejecutado el 30 nov 2026 con el código y los parámetros **sin cambiar** (misma huella SHA-256). Salidas:
`results/e3/confirmatorio.jsonl` y `results/e3/confirmatorio.summary.json`, fuera de git. Referencia:
`results/p3/memos_confirm/memos_rigidity.json`.

| Espécimen | Referencia de P3 (vóxeles) | E3 (vóxeles) | Diferencia por eje | Norma E3 | ¿Marcado? | Reducción de varianza |
|---|---|---|---|---|---|---|
| `0005` | [11, 2, −3] | [10, 2, −2] | [−1, 0, 1] | 10,4 | Sí | 7,9 % |
| `0029` | [29, 0, −5] | [30, 0, −4] | [1, 0, 1] | 30,3 | Sí | 16,7 % |
| `0433` | [28, 1, −3] | [28, 2, −2] | [0, 1, 1] | 28,1 | Sí | 16,0 % |
| `0434` | [31, −1, −1] | [32, −2, −2] | [1, −1, −1] | 32,1 | Sí | 20,3 % |
| `0442` | [29, 4, 0] | [30, 4, 0] | [1, 0, 0] | 30,3 | Sí | 15,0 % |
| `0449` | [17, −8, −3] | [18, −8, −2] | [1, 0, 1] | 19,8 | Sí | 12,3 % |
| `0379` (intermedio) | [4, −7, −1] (8,1) | [6, −4, −2] | — | 7,5 | Sí | 3,5 % |
| `0248` (intermedio) | [−3, −2, −2] (4,1) | [0, 0, 0] | — | 0 | No | 0 % |
| `0290` (intermedio) | [−1, −4, 0] (4,1) | [0, 0, −2] | — | 2 | No | 0,07 % |
| `0052` (pequeño) | [−2, −3, 1] (3,7) | [−2, −4, 0] | — | 4,5 | **Sí** | 1,6 % |
| Los otros 50 pequeños | Norma ≤ 4 | [0, 0, 0] en 36; norma 2 o 2,8 en 14 | — | ≤ 2,8 | No | ≤ 0,32 % |

- **Condición 1 (≥ 5 de 6 grandes marcados):** 6 de 6. **Cumplida.**
- **Condición 2 (≤ 6 de 51 pequeños marcados):** 1 de 51 (2 %). **Cumplida.** El único, `0052`, tiene una referencia
  de norma 3,7, justo bajo el umbral, y E3 da la misma dirección con 1 vóxel de diferencia por eje: es un caso
  límite, no un desacuerdo de dirección. Cuenta igualmente como falso positivo según el criterio fijado.
- **Conclusión según el §4 del protocolo:** E3 queda **apoyado** fuera de muestra.
- **Descriptivo:** en los 6 grandes, E3 difiere de la referencia en ≤ 1 vóxel por eje (la rejilla fina es de 2
  vóxeles, así que es el máximo acuerdo posible). La reducción de varianza separa los dos grupos sin solaparse: 7,9 % a
  20,3 % en los grandes frente a ≤ 0,32 % en los 50 pequeños no marcados.
- **Tiempo:** entre 170 y 212 s por espécimen.

### Lectura conjunta (80 especímenes, piloto + confirmatorio)

Los 10 grandes quedan marcados; 1 de 66 especímenes con referencia ≤ 4 vóxeles queda marcado; de los 4 intermedios
(4 a 10 vóxeles) se marcan 2 (`0422`, `0379`). Esto es evidencia de acuerdo entre dos estimaciones independientes
sobre las mismas imágenes, no una validación contra una verdad (ver §3).

## 3. Límites

- La referencia (MEMOS) no es una verdad: es otra estimación sobre la misma imagen. El acuerdo entre dos métodos
  independientes es evidencia, no validación.
- Solo traslaciones. Un giro aparece como una traslación media (caso `0120`).
- Un solo conjunto (micro-TC de MusMorph) y un solo estadio. Nada de esto se ha probado en ecografía.
