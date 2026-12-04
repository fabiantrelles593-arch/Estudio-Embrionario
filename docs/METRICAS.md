# Métricas de evaluación: dónde están en el código (Mandato V6.0 §14.1)

> Ninguna métrica resume sola la calidad de un modelo. Cada estudio declara en su preregistro cuáles usa y por qué.
> Comprobado el 1 dic 2026.

| Métrica | Función | Prueba | Nota |
|---|---|---|---|
| Error absoluto y relativo | En cada estudio (p. ej. `h27.measure_case`, `measure.relative_errors`) | `tests/test_h27.py`, `tests/test_measure.py` | El fallo se define con un umbral τ preregistrado |
| Dice, IoU | `agreement.compare_masks` | `tests/test_agreement.py` | Concordancia entre dos máscaras, **no** exactitud frente a una verdad que no existe |
| HD95 | `agreement.compare_masks` (`hd95_pooled` y `hd95_max`, dos convenciones), `measure.surface_distance_stats` | `tests/test_agreement.py` | Se declara qué convención se usa |
| ASSD | `agreement.compare_masks` | `tests/test_agreement.py` | |
| Bland–Altman | `agreement.bland_altman` (sesgo, límites de acuerdo e IC) | `tests/test_agreement.py` | |
| Brier | `metrics.brier` | `tests/test_metrics.py` | Necesita probabilidades |
| Error de calibración | `metrics.ece` (probabilidades), `analysis.calibration_error` (modelos logísticos congelados) | `tests/test_metrics.py` | Contenedores de igual anchura |
| Sensibilidad, especificidad, precisión, recall | `metrics.confusion` | `tests/test_metrics.py` | Recall = sensibilidad |
| AUROC | `analysis.auc_score` | `tests/test_metrics.py` (consistencia) | |
| AUPRC | `metrics.auprc` | `tests/test_metrics.py` | Precisión media sin interpolar, empates en bloque |
| Curva riesgo-cobertura y AURC | `metrics.risk_coverage`, `trace_b.aurc` | `tests/test_metrics.py`, `tests/test_trace_b.py` | La recomendada para la detección de fallos (Zenk et al. 2025) |
| Intervalos de confianza | `analysis.wilson_interval` (proporciones); bootstrap por espécimen en cada estudio (`trace_b.compare`, H27–H30) | `tests/test_trace_b.py` | La unidad de remuestreo es el **espécimen**, nunca la imagen o el corte |
| Variabilidad intra e interobservador | **Pendiente.** Requiere varias anotaciones por espécimen; MT-D (anotación manual independiente) está bloqueado | — | No hay datos para estimarla hoy |
