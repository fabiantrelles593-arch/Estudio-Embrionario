# Trazabilidad del portal: elemento de la interfaz → motor → prueba → documento → evidencia

> Cada fila enlaza lo que se ve en el portal con la función que lo produce. `tests/test_trazabilidad_portal.py`
> comprueba que cada función existe, que la prueba y el documento existen y que el estado de evidencia es uno de los
> admitidos. Eso verifica la existencia de los enlaces, no la corrección científica de los resultados.

Estados admitidos: Propuesto, En desarrollo, Implementado, Implementado y probado, Validado con datos sintéticos,
Exploratorio, Evaluado con datos biológicos, Contrastado con referencia independiente.

| Elemento de la interfaz | Función del motor | Prueba | Documento | Estado de evidencia |
|---|---|---|---|---|
| Motor 2D · paneles A–F (ejecución real) | `geovida.demo_runs.run_2d_hc18` | `tests/test_demo_runs.py` | `docs/AUDITORIA_V5_2026-12-01.md` | Evaluado con datos biológicos |
| Motor 2D · red y señales del certificado | `geovida.h27.measure_case` | `tests/test_h27.py` | `docs/h27/RESULTADOS_H27.md` | Evaluado con datos biológicos |
| Motor 2D · guardia de dominio | `geovida.h27.inside` | `tests/test_h27.py` | `docs/h27/PREREGISTRO_H27.md` | Evaluado con datos biológicos |
| Motor 2D · panel E (morfometría) | `geovida.demo_runs.morphometry_2d` | `tests/test_demo_runs.py` | `docs/AUDITORIA_V5_2026-12-01.md` | Validado con datos sintéticos |
| Motor 2D · panel F (certificado, 8 campos) | `geovida.demo_runs.certificate_report` | `tests/test_demo_runs.py` | `docs/AUDITORIA_V5_2026-12-01.md` | Implementado y probado |
| Motor 2D · laboratorio sintético | `geovida.twod.measure_mask_2d` | `tests/test_twod.py` | `docs/RESULTADOS_V02.md` | Validado con datos sintéticos |
| Motor 3D · malla, cortes y medidas | `geovida.demo_runs.run_3d_volume`, `geovida.demo_runs.slice_stack` | `tests/test_demo_runs.py` | `docs/AUDITORIA_V5_2026-12-01.md` | Exploratorio |
| Motor 3D · comprobación de cabeceras | `geovida.realdata.load_pair` | `tests/test_calibcheck_incidents.py` | `docs/AUDITORIA_V3_2026-11-29.md` | Implementado y probado |
| Motor 3D · volumen y superficie | `geovida.measure.measure_mask` | `tests/test_measure.py` | `docs/COMPARACION_REFERENCIA.md` | Contrastado con referencia independiente |
| Motor 3D · números de Betti | `geovida.topology.betti_numbers` | `tests/test_topology.py` | `docs/COMPARACION_REFERENCIA.md` | Contrastado con referencia independiente |
| Motor 4D · serie transversal de ratón | `geovida.demo_runs.run_stage_series` | `tests/test_demo_runs.py` | `docs/AUDITORIA_V5_2026-12-01.md` | Exploratorio |
| Motor 4D · tipos de serie y tasas | `geovida.series.growth_rates` | `tests/test_series.py` | `docs/AUDITORIA_V5_2026-12-01.md` | Implementado y probado |
| Motor 4D · simulación de crecimiento | `geovida.traj4d.simulate_cohort` | `tests/test_traj4d.py` | `docs/RESULTADOS.md` | Validado con datos sintéticos |
| Motor 5D · tabla por escala (ejecución real) | `geovida.demo_runs.run_scale` | `tests/test_demo_runs.py` | `docs/adr/ADR-007-significado-5D.md` | Exploratorio |
| Motor 5D · engrosamiento | `geovida.scaleaxis.block_mean` | `tests/test_scaleaxis.py` | `docs/RESULTADOS_V04.md` | Validado con datos sintéticos |
| Topología · margen frente a GUDHI | `geovida.topomargin` | `tests/test_contraste_gudhi_topomargin.py` | `docs/estado_del_arte/COMPARACION_HERRAMIENTAS_MORFOMETRIA_TDA.md` | Contrastado con referencia independiente |
| Laboratorio · API local | `geovida_api.app.make_app` | `tests/test_api.py` | `docs/AUDITORIA_V5_2026-12-01.md` | Implementado y probado |
| Laboratorio · informe exportable | `geovida_api.app.report_markdown` | `tests/test_api.py` | `docs/AUDITORIA_V5_2026-12-01.md` | Implementado y probado |
| Atlas · estadios de Carnegie | `geovida.atlas.CARNEGIE` | `tests/test_atlas_doc.py` | `docs/ATLAS_ESTADIOS.md` | Implementado y probado |
| Evidencia · matriz de estudios | `scripts.portal_build.load_studies` | `tests/test_portal.py` | `docs/clinico/TRAZABILIDAD.md` | Implementado y probado |
| GeoVida AI · búsqueda con fuentes | `scripts.portal_v2_build.passages` | `tests/test_portal_v2.py` | `docs/portal/DISENO_PORTAL_V2.md` | Implementado y probado |
| Asistente generativo con modelo de lenguaje | — | — | `docs/portal/DISENO_PORTAL_V2.md` | Propuesto |
| Modelo contextual (ADR-007) | — | — | `docs/adr/ADR-007-significado-5D.md` | Propuesto |
