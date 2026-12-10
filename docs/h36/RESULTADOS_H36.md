# Resultados H36: error de estadificación real en SLICE-2 (fase 6)

> **Medida única, 8 dic 2026.** Preregistro: `docs/h36/PREREGISTRO_H36_BORRADOR.md`, aprobado el 8 dic y subido en
> `2110582` antes de descargar. Puertas y congelado subidos en `53c0d7f` con la CI en verde. Salida:
> `results/h36/results.json`.
> **Solo investigación metodológica.** Sin uso clínico. Especie: *Tribolium castaneum* (insecto).

## 1. Resultado

| | Valor |
|---|---|
| Embriones | 15 (DS0002–DS0016). Ninguno excluido |
| σ_pool (dispersión de la edad de inicio a igual edad nominal) | 2,53 h |
| d̄ (intervalo medio entre sucesos consecutivos) | 12,46 h (14 pares, todos II→III) |
| **σ_s = σ_pool / d̄** | **0,20** |
| IC 95 % (bootstrap por embrión, 2000 réplicas, 0 indefinidas) | **[0,13; 0,26]** |
| **Lectura preregistrada** | **Dentro del rango de H2** (límite superior ≤ 0,5) |

Por suceso:

| Suceso | Embriones | DT de la edad de inicio |
|---|---|---|
| II · Inicio de la gastrulación | 14 | 2,16 h |
| III · Alargamiento de la banda germinal | 15 | 2,83 h |

Los sucesos I, IV, V y VI no tienen ningún inicio válido dentro de la ventana de filmación de ningún embrión. Los 15
tienen la misma incubación declarada (16:00 h), la misma ventana de puesta (01:00 h) y el mismo intervalo (30 min).

## 2. Qué significa

- **Es la primera cifra real de la fase 6.** El error de estadificación que H2 tuvo que suponer existe y se puede
  medir: en estos embriones, a igual edad nominal, el estadio real se desvía alrededor de una quinta parte del
  intervalo entre sucesos.
- **Cae dentro del rango que probó H2** (0–0,5), entre los valores 0,1 y 0,25 de su rejilla. H2 concluyó que en ese
  rango el error de estadificación es de segundo orden y que corregirlo no compensa salvo que σ_s se conozca bien
  (`docs/RESULTADOS.md` §5). Este resultado no cambia esa conclusión: da a la simulación un punto de apoyo real.
- **No dice nada sobre mamíferos ni sobre humanos**, y nada sobre la estadificación clínica.

## 3. Reservas (declaradas en el preregistro, §8)

- **La censura por la ventana es fuerte aquí.** El suceso II empieza en TP0002–TP0004 en 8 de los 14 embriones, muy
  cerca del inicio de la filmación. DS0003 no tiene inicio válido del II: o empezó antes de filmar (TP0001) o no se
  anotó. Es probable que los embriones más adelantados hayan perdido el suceso II. Por eso **σ_pool está
  probablemente infraestimado**, y el sesgo va en la dirección de la lectura obtenida. Un «dentro» con esta reserva
  es más débil que un «fuera».
- **Solo dos sucesos y un solo tipo de intervalo** (II→III). σ_s depende de qué se use como «intervalo entre
  estadios». Aquí es el que había, no uno elegido.
- **La edad nominal es aproximada** («~16:00 h», 23 ± 1 °C). La ventana de puesta de 1 h aporta por sí sola unos
  0,29 h de desviación típica, que se cuenta como parte del error.
- **Un solo laboratorio y un solo protocolo.** Otro laboratorio puede estadificar con más o menos dispersión.

## 4. Reproducción

```
python scripts/run_h36.py gates
python scripts/run_h36.py freeze   # debe dar las huellas de §11 del preregistro
python scripts/run_h36.py measure  # se niega a medir si results.json ya existe o si el código cambió
```

Los 16 archivos (DS0001 para el diseño y DS0002–DS0016 para la prueba) están en `data/manifests/slice2.csv` con su
md5, su SHA-256 y su registro de Zenodo. Cita obligatoria (CC BY 4.0): Krämer F, Münster S, Strobl F (2026),
*Sci Data*, [10.1038/s41597-026-08047-9](https://doi.org/10.1038/s41597-026-08047-9).
