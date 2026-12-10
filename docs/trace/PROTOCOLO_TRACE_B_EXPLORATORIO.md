# Protocolo TRACE-B exploratorio (opción B, aprobada por el autor el 1 dic 2026)

> **Exploratorio, no confirmatorio.** Los datos ya se usaron en H19–H25, así que este análisis **no puede apoyar ni
> refutar H-B1**: estima un efecto para decidir si vale la pena pedir datos nuevos (opción A). Este protocolo se
> escribió antes de ejecutar el análisis. Su huella SHA-256 queda en `results/trace_b/resultado.json`. **No se subió a
> GitHub antes del análisis**, porque el autor hace las subidas a mano; queda constancia aquí.

## 1. Datos (medidas ya existentes; ninguna red se vuelve a ejecutar)

| Estructura | Archivo | Casos | Segmentador |
|---|---|---|---|
| Cuerpo | `results/h20/cal_signals.jsonl` + `results/h20/test_rows.jsonl` | 27 + 44 | U-Net 3D de dos etapas de H19 (congelada) |
| Ventrículos cerebrales | `results/h25/cal_rows.jsonl` + `results/h25/test_rows.jsonl` | 34 + 40 | U-Net 3D de dos etapas de H23 (congelada) |

Se toman todas las filas. Se excluyen las que tengan s_flip, s_stage o el error no finitos; el número de exclusiones se informa.

## 2. Variables (iguales para las dos estructuras)

- `s_flip` = (máx − mín de los 8 volúmenes con volteos) / volumen sin voltear.
- `s_stage` = |volumen de la etapa 1 − volumen sin voltear| / volumen sin voltear.
  - Cuerpo: el campo `s_stage` de H20.
  - Ventrículos: `b_stage · area_m / v_identity` (H24 lo normalizó por la superficie; aquí se devuelve a la escala del volumen).
- `rel_err` = error relativo del volumen sin voltear frente a la máscara manual: `rel_error_identity` en la calibración de H20, `rel_error_volume` en el resto.
- **Fallo:** |rel_err| > τ = 10 % (D-2; el mismo umbral de fallo que H20 y H25).
- **Embrión:** el campo `embryo_id`. Unidad de remuestreo.
- **Guardia de dominio:** no interviene (`in_domain` = verdadero en todos los casos). Las guardias de H20 y H25 son distintas y compararlas no es la pregunta (D-4: sin señal de forma).

## 3. Análisis (`geovida.trace_b`)

1. Luz fuera de pliegue con `cross_validate`:
   - 5 pliegues por embrión, semilla 20261201;
   - verde si s_flip ≤ a y s_stage ≤ b;
   - umbrales de máxima cobertura con un fallo entre verdes de ajuste ≤ 5 %;
   - una calibración global y otra por estructura.
2. `compare`: fallo entre verdes y cobertura con cada calibración, y diferencias (global − por estructura) con IC 95 % por bootstrap emparejado por embrión (2000 réplicas).
3. Por estructura: fallo base, cobertura y fallo entre verdes con cada calibración. AURC de s_flip y de s_stage.
4. Sensibilidad: el mismo análisis con las semillas 1, 2 y 3. Se informa el rango.

## 4. Lectura (fijada antes de ver los números)

- Que la calibración por estructura reduzca los fallos entre verdes **o** aumente la cobertura sin aumentarlos, con un IC que excluya 0, se leerá como «indicio a favor; merece datos nuevos».
- Un IC que incluya 0 se leerá como «sin indicio con este tamaño». El efecto que podría detectarse con datos nuevos se estima a partir de él.
- Nada de esto es un veredicto sobre H-B1.
