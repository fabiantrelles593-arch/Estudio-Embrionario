# H27: descarga, partición y puerta G0 (29 nov 2026)

> Preregistro: `docs/h27/PREREGISTRO_H27_BORRADOR.md`. Datos según `docs/adr/ADR-006-datos-humanos-publicos.md`.
> **Solo investigación metodológica.** Las imágenes están en `data/hc18/` (fuera de git; `.gitignore`) y no se
> publican. Este documento solo da números agregados.
> Código: `src/geovida/h27.py`, `scripts/run_h27.py`; pruebas: `tests/test_h27.py`.

## 1. Descarga (autorizada por el autor el 29 nov 2026) [HV]

| Archivo | Tamaño | md5 calculado | Coincide con Zenodo |
|---|---|---|---|
| `training_set.zip` | 132 926 838 bytes | 00eb8198b9a505b2b3a6dfc740382497 | Sí |
| `training_set_pixel_size_and_HC.csv` | 33 688 bytes | c0761518fece2bd2d2ad4218f2cd9777 | Sí |

El primer intento de descargar el zip se cortó a 23 MB y su md5 no coincidía. Se borró y se descargó otra vez con
`curl` y reintentos. No se descargó la prueba oficial de HC18, que no trae referencia.

## 2. Partición, hecha solo con el CSV y los nombres de archivo [HV]

Antes de abrir ninguna imagen: `python scripts/run_h27.py partition`.

| | Ajuste | Calibración | Prueba sellada | Total |
|---|---|---|---|---|
| Grupos de exploración | 483 | 162 | 161 | 806 |
| Imágenes | 594 | 197 | 208 | 999 |

- **Semilla:** 20261130. Estratificada por terciles de la HC del grupo.
- **Archivo:** `results/h27/reparto.json` (local), SHA-256
  `8fac7ba09716b06e162061977e693f47f56682820fa3949a5288b0c764b534ba`. Se puede regenerar con el mismo código y el
  mismo CSV.
- **Agrupamiento:** de los 806 números de exploración, 164 tienen una segunda imagen (`_2HC`), 23 una tercera y 6 una
  cuarta, así que el agrupamiento por número es viable.
- **Dato descriptivo, sin consecuencias en la partición:** dentro de los grupos con varias imágenes, la HC de
  referencia difiere una mediana de 4,3 mm, pero el percentil 95 de la diferencia relativa es del 11,4 %. Lo esperable
  si son medidas repetidas del mismo feto es una diferencia pequeña. Las grandes podrían ser embarazos gemelares en la
  misma exploración **[HIP]**. No afecta a la independencia: todas las imágenes de un grupo están en el mismo conjunto.

## 3. Puerta G0, sobre 20 imágenes de ajuste elegidas con la semilla [HV]

`python scripts/run_h27.py g0` → `results/h27/g0.json` (local).

| Criterio (§7 del preregistro) | Resultado | Pasa |
|---|---|---|
| Los nombres permiten agrupar por exploración | 164 grupos con varias imágenes | Sí |
| Nuestra elipse sobre la anotación reproduce la HC del CSV: diferencia relativa mediana ≤ 1 % | **0,004 %** | Sí |
| Ídem, máxima ≤ 3 % | **0,02 %** | Sí |
| Índices de la guardia calculables en ≥ 95 % | 100 % | Sí |
| ≤ 10 s por imagen | < 1 s por imagen | Sí, pero solo la medida: falta medir el tiempo con la red |

**G0 superada.**

Comprobación añadida: si se mide como se medirá la salida de la red (máscara rellena, componente mayor y elipse
ajustada a su contorno), la diferencia con el CSV es del **0,38 %** de mediana y del **0,69 %** como máximo. Ese
sesgo de la forma de medir es de un orden menor que τ = 5 %.

## 4. Lo siguiente

1. Fijar en el código la arquitectura, las épocas y la semilla de la U-Net, y medir su tiempo por imagen (completa el
   criterio de tiempo de G0).
2. Escribir el preregistro final, con las desviaciones respecto al borrador si las hay, **antes** de entrenar.
3. Entrenar solo con el conjunto de ajuste. Después: calibración, puerta C, congelado y prueba única.
