# Resultados E3: comprobación automática del contenido imagen–máscara

> **Protocolo:** `docs/e3/PROTOCOLO_E3.md`, publicado el 30 nov 2026 **antes** de ejecutar sobre ningún volumen real,
> con la huella del código (`src/geovida/contentcheck.py`, SHA-256 `5ea2a28f…605e5a`). El script se niega a correr si
> la huella cambia.
> **Datos:** MusMorph / IMPC E15.5 (FaceBase 3-JZA6, CC BY 4.0), locales y fuera de git. Solo animales.
> **Salidas:** `results/e3/piloto.jsonl` y `results/e3/piloto.summary.json`, fuera de git.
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

## 2. Validación fuera de muestra (confirmatorio, 60 especímenes)

En curso, con el código y los parámetros sin cambiar. Los criterios están en el §4 del protocolo: al menos 5 de 6
grandes marcados, y como mucho 6 de 51 marcados entre los especímenes con referencia ≤ 4 vóxeles.

## 3. Límites

- La referencia (MEMOS) no es una verdad: es otra estimación sobre la misma imagen. El acuerdo entre dos métodos
  independientes es evidencia, no validación.
- Solo traslaciones. Un giro aparece como una traslación media (caso `0120`).
- Un solo conjunto (micro-TC de MusMorph) y un solo estadio. Nada de esto se ha probado en ecografía.
