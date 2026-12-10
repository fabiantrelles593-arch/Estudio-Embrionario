# Preregistro H27 (final): el protocolo de luz por caso en ecografía 2D humana (HC18)

> **Estado:** preregistro final del 29 nov 2026. Escrito después de G0 (`docs/h27/RESULTADOS_G0_H27.md`) y **antes de
> entrenar la red**. Nadie ha visto todavía una imagen de calibración ni de prueba.
> **Base:** `docs/h27/PREREGISTRO_H27_BORRADOR.md` sigue vigente en todo lo que no se fija o se cambia aquí: pregunta
> (§1), datos (§2), partición (§3), tolerancia τ = 5 % (§4), señales y regla (§5), guardia (§6), puertas (§7),
> hipótesis y criterios (§8), predicciones (§9) y significado de cada resultado (§10).
> **Datos:** `docs/adr/ADR-006-datos-humanos-publicos.md`. **Solo investigación metodológica.**
> **Código:** `src/geovida/h27.py` (constantes de abajo), `scripts/run_h27.py`; pruebas: `tests/test_h27.py`.

## 1. Lo que G0 dejó fijado [HV]

- **Partición:** `results/h27/reparto.json`, SHA-256 `8fac7ba09716b06e162061977e693f47f56682820fa3949a5288b0c764b534ba`:
  483, 162 y 161 grupos de exploración (594, 197 y 208 imágenes) para ajuste, calibración y prueba.
- **Medida:** elipse por mínimos cuadrados (OpenCV), perímetro de Ramanujan con semiejes y tamaño de píxel del CSV.
  Sobre la anotación reproduce la HC del ecografista con una diferencia mediana del 0,004 %. Sobre la máscara rellena,
  del 0,38 %.
- **Tiempo:** 0,45 s por imagen en CPU con la red (4 volteos, reescalado y medida), medido sobre 5 imágenes de ajuste
  con una red sin entrenar. Completa el criterio de tiempo de G0 (≤ 10 s).

## 2. Instrumento fijado (constantes de `src/geovida/h27.py`)

| Parámetro | Valor |
|---|---|
| Entrada | Imagen normalizada por percentiles 1–99 a [0, 1] y reducida de 800 × 540 a **256 × 176** px (`INTER_AREA`) |
| Objetivo | Elipse de la anotación rellena, reducida igual y umbralizada a 0,5 |
| Red | U-Net 2D: 4 reducciones, **16 canales** base (16-32-64-128-256), bloques conv 3×3 + InstanceNorm + LeakyReLU(0,1); 1 940 817 parámetros |
| Pérdida | Entropía cruzada binaria + (1 − Dice), como en H19 |
| Optimizador | Adam, tasa **1e-3**, lotes de **8** |
| Épocas | **40**, fijas, sin parada temprana ni selección del mejor punto: la red final es la de la última época |
| Aumento | Volteo horizontal y vertical, cada uno con p = 0,5 (ver D1) |
| Semilla | **20261130** (torch y numpy); 4 hilos de CPU |
| Datos de entrenamiento | Solo las 594 imágenes del conjunto de ajuste |
| Salida | Probabilidad reescalada a 800 × 540 (lineal), umbral 0,5, componente mayor, huecos rellenos |
| HC del caso | La de la entrada **sin voltear** |
| s_flip | (máx − mín) / mediana de las 4 HC (sin volteo, horizontal, vertical, ambos) |
| s_fit | 1 − IoU entre la máscara sin voltear y su elipse ajustada rellena |

## 3. Guardia de dominio fijada

- **Índices:** tamaño de píxel; contraste absoluto entre la máscara y un anillo de 5 mm, dividido por la desviación
  típica del anillo; intensidad media del abanico (píxeles > 5).
- **Envolvente:** percentiles 1–99 % de cada índice, calculados **después de entrenar** con las máscaras de la red
  sobre las 594 imágenes de ajuste. Un caso está dentro del dominio si sus tres índices caen dentro.
- **Si un índice no se puede calcular,** el caso queda fuera del dominio.

## 4. Orden de ejecución

1. `train`: entrena con el ajuste y guarda la red y su SHA-256.
2. `envelope`: calcula la envolvente con el ajuste.
3. `calibrate`: mide la calibración y evalúa la **puerta C** (≥ 10 verdes, ≤ 10 % de verdes fallidas). Si falla,
   se para y la prueba no se abre.
4. `freeze`: escribe en `results/h27/h27_frozen.json` la red, la envolvente, los umbrales, la partición y sus
   huellas. Su SHA-256 se anota en este documento, en «Huella del congelado», **antes** de abrir la prueba.
5. `test`: comprueba las huellas, mide la prueba **una vez** y la marca como usada.

## 5. Desviaciones respecto al borrador (todas decididas antes de entrenar)

| # | Borrador | Final | Motivo |
|---|---|---|---|
| D1 | Volteo horizontal como aumento | Volteo horizontal **y vertical** | s_flip compara 4 volteos, incluido el vertical. Si la red no ha visto entradas volteadas en vertical, s_flip mediría sobre todo que la entrada es rara, no si la medida es inestable. Es lo mismo que en H20, donde la red se entrenó con volteos en todos los ejes |
| D2 | El borrador no decía qué pasa si una señal no se puede calcular | Si s_flip o s_fit no se pueden calcular (máscara vacía en algún volteo), la luz es **roja** | Coherente con «un valor no calculable nunca da verde». La roja es la opción más prudente |
| D3 | «256 px de ancho, conservando la proporción» | 256 × 176 | 540 · 256 / 800 = 172,8. Se redondea a 176, múltiplo de 16, como piden las 4 reducciones. La deformación es del 1,8 % en vertical y se deshace al reescalar |
| D4 | La envolvente se calculaba con el conjunto de ajuste, sin decir con qué máscara | Con las máscaras de la **red** sobre el ajuste | El índice de contraste necesita una máscara, y en calibración y prueba solo existe la de la red |

### Nota operativa (29 nov 2026, no es una desviación metodológica)

El primer entrenamiento se detuvo en la época 7 de 40 al recibir el mandato v3 (`docs/AUDITORIA_V3_2026-11-29.md`
§6). El autor decidió continuar el mismo día y el entrenamiento se relanzó **desde cero**, con los mismos parámetros
y la misma semilla. No se guardó ninguna red del intento interrumpido, y nadie vio imágenes de calibración ni de
prueba entre los dos intentos.

## Huella del congelado

Anotada el 30 nov 2026, **antes** de ejecutar `test`:

| Elemento | SHA-256 |
|---|---|
| `results/h27/h27_frozen.json` (congelado) | `384e54a973e28ccf0f74b6bdae91abd274d6d112176093a4310bd47557898689` |
| `results/h27/h27_net.pt` (red de la época 40) | `1bee0155ab395efcd972b7b323d7eb838d3efde62ccb08d426ab52702607ad8a` |
| `results/h27/reparto.json` (partición) | `8fac7ba09716b06e162061977e693f47f56682820fa3949a5288b0c764b534ba` |
| `src/geovida/h27.py` (código) | `b2601a45da5672affbb9bc5121d78ba62634389395b546c0969fdf4aaf91ae84` |

Puerta C superada en calibración (197 imágenes): 180 verdes, 2 de ellas fallidas (1,1 %); 15 amarillas y 2 rojas.
