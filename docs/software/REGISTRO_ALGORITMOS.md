# Registro de algoritmos de geovida

> Generado por scripts/algoritmos_registro.py a partir del código; no se edita a mano.

- Módulos: 104; funciones y clases públicas: 857.
- En el navegador (Pyodide): 26 módulos; 53 elementos llamados directamente por el laboratorio web.
- Operaciones del laboratorio web: 2d.acuerdo, 2d.comparar, 2d.corte, 2d.fantoma, 2d.mascara, 3d.acuerdo, 3d.fantoma, 3d.mascara, 3d.perfil, 4d.estadificacion, 4d.serie, 5d.escala, cert.fantoma, cert.volumen, sint.deformacion, sint.flujo, sint.rd.
- Pipelines de investigación (scripts): 71.
- Módulos que ninguna prueba importa directamente: ninguno.

## Algoritmos de uso general y herramientas (63)

| Módulo | Qué hace | Navegador | Pruebas | Elementos públicos |
|---|---|---|---|---|
| `agreement` | Acuerdo entre dos segmentaciones y entre dos lectores (solo investigación y educación). | sí | 3 | **compare_masks**, bland_altman |
| `analysis` | Análisis preregistrado de H1 (ver docs/PREREGISTRO_H1.md, secciones 4-6). | sí | 4 | wilson_interval, find_t_star, spread_in_steps, add_predictors, success_by_level, compare_predictors, t_star_table, ratio_spread, add_vq_predictors, fit_frozen_logit, predict_frozen, logloss, calibration_error, x_at_probability, tristate_all, status_label, auc_score, fit_logit_multi, predict_logit_multi |
| `anatomy` | Catálogo anatómico jerárquico (Mandato V6.0 §5): organismo → región → sistema → órgano → subestructura. | sí | 2 | Structure, AnatomyError, validate_catalog, lineage, observation |
| `atlas` | Atlas de estadios de Carnegie del desarrollo embrionario humano. | no | 2 | Stage, embryonic_to_clinical_days, clinical_ga_days, stages_for_age, stages_for_length, voxels_across |
| `atlas_anchor` | MT-B (docs/morpho_trace/PREREGISTRO_ANCLAJE_ATLAS.md): ¿la separación entre estadios es la diferencia entre atlas? | no | 4 | project_to_tangent, shape_space, decompose, verdict_mtb1, verdict_mtb2, anchor_decomposition, gate_d, gate_projection, gate_tangent, sensitivity_in_gpa, sensitivity_regpa, split_halves, sensitivity_halves, subset_rows, landmark_contributions, verdict_mtc2, gate_order |
| `atlas_effect` | MT-A (MORPHO-TRACE): efecto del atlas sobre la forma, con los mismos especímenes registrados a dos atlas. | no | 4 | to_sitk, downsample, world_to_index, fraction_inside, stream_volume, distance_to_tissue, register, transfer_points, head_box, box_mask, crop_to_box, landmark_affine, affine_to_sitk, register_head, gate_g1_identity, published_direction, verdict_mta1, atlas_effect, gate_g1 |
| `biometry` | Biometría fetal temprana simulada (Programa B, H13). | no | 9 | make_body, make_slot, largest_component, feret_length_mm, gap_thickness_mm, measure, spec_for, run_case, ErrorModel, models_to_json, models_from_json, certify_body, certify_slot, expected_calibration_error |
| `budget` | Semáforo de adecuación de resolución (v0.3): el instrumento juzga su propia fiabilidad. | sí | 3 | h_geo, q_hat_over_hgeo, add_measured_q, feature_value, p_volume_ok, traffic_light, adequacy |
| `calibcheck` | Comprobación de la calibración espacial de un volumen y de su máscara (mandato v3, §6.2). | no | 2 | Issue, CalibrationError, spacing_from_affine, direction_from_affine, check_spacing, check_affine, check_pair, summary, read_header, check_pair_files, check_files, gate |
| `certificate` | Certificado vectorial de una medida (v0.4): volumen, topología y dominio. | sí | 3 | load_frozen, **certify**, min_depth_for_green, planning_table |
| `certsweep` | Barridos del certificado vectorial (v0.4): diseños, semillas y observables. | sí | 2 | design_cal, design_unseen, design_shift, design_us_cal, design_us_unseen, design_us_shift, cert_extra |
| `chainguard` | Guardia de cadena (H16): el certificado condiciona su incertidumbre a lo que la propia imagen delata (solo investigación y educación). | no | 3 | image_indices, Regime, ChainModel, fit_chain_model, AdjustedModel, certify, RecalRegime, RecalModel, fit_recal_model, certify_recal |
| `cli` | Línea de órdenes de geovida. | no | 7 | main |
| `colorbar` | Linealización de un mapa de color con la barra de color de la propia captura (solo investigación y educación). | no | 1 | ColorLUT, lut_from_bar, linearize |
| `contentcheck` | Comprobación del **contenido** imagen–máscara: ¿la máscara cae sobre la anatomía de su imagen? (paso E3). | no | 1 | read_reduced, within_class_cost, best_offset, check_content, issues_from |
| `coverage` | Matriz de cobertura biológica (Mandato V6.0 §4.3 y §15.3): qué hay, qué está a medias y qué no tiene datos. | no | 1 | Row, validate, markdown |
| `dating` | Datación por longitud cráneo-rabadilla (CRL) con presupuesto de incertidumbre de medida. | no | 4 | in_formula_range, ga_days_intergrowth, sd_ga_days_intergrowth, ga_days_robinson, dga_dcrl, weeks_days, prob_within, certify_dating, certify_side |
| `deidentify` | Anonimización local de imágenes (fotos o capturas de ecografía) antes de cualquier análisis. | no | 1 | load_pixels, to_pixel_box, redact, save_clean, check_clean, preview, anonymize |
| `demo_runs` | Ejecuciones reales del motor sobre muestras de demostración autorizadas, con un registro trazable por ejecución. | sí | 5 | sha256_file, code_versions, **run**, **morphometry_2d**, roi_box, certificate_report, run_2d_hc18, central_slices, slice_stack, **surface_mesh**, run_3d_volume, stage_days, run_stage_series, **run_scale** |
| `domain` | Guardia de dominio (v0.4): el certificado debe saber cuándo no sabe. | sí | 3 | domain_observables, fit_envelopes, in_domain, in_domain_column |
| `experiment` | Barrido factorial de H1: ¿t/h predice el error de V, S y topología? | sí | 9 | Condition, full_design, h6_design, h3_design, run_condition, run_sweep |
| `formats` | Lectores NRRD (``.nrrd``, ``.nhdr``) y MetaImage (``.mha``, ``.mhd``) para volúmenes 3D (Mandato V6.0 §18). | sí | 2 | FormatError, header_nrrd, read_nrrd, header_meta, read_metaimage, is_supported, **load**, header |
| `growth` | H8: el semáforo de adecuación en la estimación de crecimiento 4D. | no | 2 | Series, stage_sizes, design_h8, run_series, run_h8, fit_rate, rates_table, evaluate_h8 |
| `headercheck` | Inspección de la cabecera de un solo volumen, antes de fijar puertas sobre él (lección de H35). | no | 1 | is_placeholder, compare_expected, inspect |
| `imaging` | Simulación de adquisición: volumen parcial, anisotropía, PSF y ruido. | sí | 14 | **ImagingSpec**, Rendered, spec_for_t_over_h, speckle_field, **render** |
| `incidents` | Registro estructurado de incidencias del software (mandato v3, §6.1). | no | 2 | Incident, record, load, from_calibration |
| `labeling` | Rotulado: validación de manifiestos de anotación. | no | 2 | validate_manifest |
| `landmarks` | Morfometría geométrica de landmarks: lectura MNI .tag, Procrustes generalizado y trayectorias. | no | 2 | read_tag, centroid_size, preshape, procrustes_distances, gpa, tangent_coordinates, angle_deg, allometry_vector, random_angle_quantile, correspondence_check |
| `local_contrast` | Contraste local de la imagen alrededor de puntos del mundo (MT-K, docs/morpho_trace/PREREGISTRO_CONTRASTE_LOCAL.md). | no | 1 | spacing_of, gradient_magnitude, tissue_mask, world_to_index, sphere_fits, sphere_index, ImageStats, measure, group_median, classify, robust_class, gate_spheres, percentile_in, summarize, phantom, gate_phantom |
| `manifest` | Manifiesto de datos externos (ADR-005). | no | 1 | sha256_file, build_manifest, write_manifest, read_manifest, verify_manifest, main |
| `manual_landmarks` | MT-D (docs/morpho_trace/PREREGISTRO_ANOTACION_MANUAL.md): anotación manual independiente de los landmarks 17–22. | no | 2 | label, parse_label, read_markups, write_markups, write_template, check_annotation, points_array, box_slices, shifted_affine, save_nifti, world_to_index, phantom, gate_space, gate_phantom, choose_references, plan_sessions, repeat_stats, replace_rows, manual_atlas_difference, q_value, r_manual, verdict_mtd1, bootstrap_q, gate_precision, gate_references, discrepancy_table, kabsch, specimen_offsets |
| `maskqc` | Control topológico de máscaras de referencia (Mandato V6.0 §11.4): ¿sirve su topología como verdad? | sí | 3 | components, drop_small, **topology_qc**, summarize |
| `measure` | Estimadores sobre una máscara binaria y comparación con la verdad. | sí | 6 | **measure_mask**, **relative_errors**, dice, surface_distance_stats |
| `metrics` | Métricas de detección de fallos y de calibración (Mandato V6.0 §14.1) que faltaban en el motor. | no | 1 | brier, ece, auprc, confusion, risk_coverage |
| `minc` | Lector de volúmenes MINC (.mnc) para el piloto con MusMorph (ADR-005). | no | 3 | minc_format, world_axes, load_minc, minc_slabs, minc_box_reader, minc_header |
| `morphogen` | Laboratorio 5 de GEOVIDA 2.0: modelos morfológicos sintéticos. | sí | 1 | **ModelError**, flow_initial, curvature_flow, flow_check, gray_scott_initial, gray_scott, deformation |
| `multiscale` | Laboratorio 6 — validación multiescala sobre especímenes reales (solo investigación y educación). | no | 1 | mask_axis, image_axis, certificate_summary, dataset_drift, limits |
| `omezarr` | OME-Zarr 0.6 (Zarr v3) sin dependencias: escritura, lectura y comprobación estructural (GEOVIDA 2.0, bloque II). | no | 1 | compact, pyramid, write_array, read_array, write_image, read_level, store_bytes, validate |
| `ontology` | Ontología del desarrollo por especie (Mandato V6.0 §4.2): sistemas de estadios y convenciones temporales. | no | 2 | StageSystem, OntologyError, StageRecord, gestational_from_postovulatory, compare_stages |
| `passport` | Pasaporte morfométrico del espécimen (GEOVIDA-TRACE, propuesta A; Mandato V6.0 §6.2). | no | 1 | PassportError, pseudonym, structure_entry, build_passport |
| `phantoms` | Fantomas geométricos con verdad analítica (volumen, área, Betti, grosores). | sí | 21 | Truth, Phantom, **make_phantom** |
| `planner` | Planificador de análisis y resúmenes técnicos del asistente (GEOVIDA 2.0, bloque VIII). | no | 1 | plan, all_plans, technical_summary, build_payload |
| `print_measure` | FI-1 (docs/prenatal/PREREGISTRO_FOTO_IMPRESION.md): medir sobre la foto de una impresión de ecografía. | no | 3 | homography, warp_points, rectify, photo_aspect_estimate, scale_mm_per_unit, scale_cv, edge_bend_deg, distance_mm, measure_photo, gate_photo, gate_ethics, relative_errors, verdict_fi1a, verdict_fi1b, analyze |
| `printchain` | Cadena pantalla → impresión → foto → JPEG (H15). Solo simulación. | no | 1 | tone_b, sample_chain, sample_chain_b, apply_chain |
| `profile` | Perfil morfo-topológico del espécimen (GEOVIDA-TRACE, propuesta D; Mandato V6.0 §6.5). | sí | 3 | structure_features, **build_profile**, comparable |
| `provenance` | Procedencia de una corrida: commit y si el CÓDIGO tenía cambios sin commitear. | sí | 4 | git_blob_sha, code_fingerprint, compare_fingerprint, git_state |
| `real2d` | Rama de imagen 2D real: medir una longitud sobre una ecografía fotografiada o exportada. | no | 1 | Scale, scale_from_ruler, scale_from_ticks, caliper_mm, LoadedImage, load_gray, working_geometry, measure_roi, compare_printed, save_overlay, report_dict, report_markdown |
| `realdata` | Lector y comparador para imágenes reales (v0.5). | no | 4 | load_volume, load_pair, datasheet, scan, crop_to_reference, compare_case |
| `reference` | Estimadores de referencia independientes para verificar el motor 3D (tarea P1 del informe de progreso). | no | 3 | euler_cubical, crofton_weights, crofton_area, voxelize |
| `reliability` | Laboratorio 7 — ficha de fiabilidad técnica de cada espécimen del visor (solo investigación y educación). | no | 1 | sites, domain_report, certificate_rows, agreement_rows, reference_margin, verdict, annotate, limits |
| `report` | Informe de investigación de 13 apartados a partir de un registro de ``geovida.weblab`` (GEOVIDA 2.0, bloque IX). | sí | 2 | record_sha256, sections, markdown |
| `samplesize` | Planificación de tamaño muestral para comparar volúmenes de órganos entre dos grupos (p. ej. mutantes frente a | no | 1 | log_sd, detectable_ratio, n_required |
| `scaleaxis` | Eje de escala de medición (v0.4): la misma imagen, medida otra vez más gruesa. | sí | 5 | **block_mean**, pyramid_levels, scale_observables, **mask_scale_profile** |
| `segment` | Segmentadores preregistrados (los tres comparados en la hipótesis H1). | sí | 9 | working_image_and_threshold, clean_report, **segment** |
| `series` | Series temporales con identidad del espécimen: la base de datos del motor 4D (x, y, z, t). | sí | 1 | **SeriesError**, **Observation**, **TemporalSeries**, observed_structure, validate, **growth_rates** |
| `stagecomp` | Laboratorio 4 de GEOVIDA 2.0: comparación morfológica entre estadios con el embrión como unidad. | no | 2 | parse_name, embryo_units, summarize, consecutive_ratios, topology_summary, build |
| `topology` | Topología digital 3D con adyacencia explícita. | sí | 6 | Betti, betti_numbers |
| `topomargin` | Margen de persistencia topológica (v0.4): ¿cuánto aguanta la topología medida? | sí | 1 | topological_margin, critical_sites, intensity_margin |
| `traj4d` | Banco de pruebas 4D sintético (pseudo-tiempo). | sí | 1 | smoothed_truth, simulate_cohort, estimator_matrix, **evaluate_cell**, measurement_bias_function |
| `trajectory` | Trayectoria de referencia: dónde cae el tamaño de referencia poblacional en semanas posteriores, con la incertidumbre propagada. | no | 2 | crl_mean_mm, crl_sd_mm, projection, report_markdown |
| `twod` | Módulo 2D (v0.2): fantomas planos con verdad exacta, imagen tipo ecografía | sí | 5 | Truth2D, Phantom2D, **make_phantom2d**, Spec2D, Rendered2D, **spec2d_for**, **render2d**, **segment2d**, clean_report_2d, Betti2D, betti_2d, **measure_mask_2d**, **relative_errors_2d**, Condition2D, design_2d, run_condition_2d, design_h7, run_condition_h7, run_sweep_2d |
| `variables` | Diccionario de variables del motor (fase 2 de la hoja de ruta, auditoría v4 §9): definición, unidades, supuestos, | no | 1 | Check, Variable, run_checks |
| `vent_signals` | Señales de fiabilidad candidatas para la medida de volumen de los ventrículos | no | 1 | signals, relative_floor, auroc, bootstrap_by_embryo, cv_logistic_risk |

## Módulos de estudios preregistrados (pipelines de investigación) (40)

| Módulo | Qué hace | Navegador | Pruebas | Elementos públicos |
|---|---|---|---|---|
| `auto_transfer` | MT-E (docs/morpho_trace/PREREGISTRO_TRANSFERENCIA_ATLAS.md): transferencia automática de los landmarks 17–22 | no | 2 | direction_key, init_rows, initial_affine, apply_affine, synthetic_vectors, synthetic_moving, jacobian_min, q_synthetic, gate_synthetic, tangent_ref_error, target_norms, gate_references, select_candidate, transferred_difference, verdicts |
| `auto_transfer_v2` | MT-F (docs/morpho_trace/PREREGISTRO_TRANSFERENCIA_ATLAS_v2.md): segundo intento de transferencia automática de | no | 1 | candidates_of, configs_for, gate_memory, check_spacing, gate_synthetic, stage_r_candidates, verdicts, peak_memory_bytes |
| `fi1s` | FI-1s (docs/prenatal/PREREGISTRO_FOTO_IMPRESION_SINTETICA.md): hojas sintéticas y análisis de FI-1 sin datos humanos. | no | 1 | frame_corners, frame_midpoints, ticks, design_sheet, design_all, speckle, render_sheet, plan, gate_print, build_rows, analyze |
| `h11` | H11: transferencia del certificado congelado a ecografía 3D real de embrión de ratón. | no | 2 | run_cases, evaluate_h11 |
| `h12` | H12: certificado recalibrado para ecografía 3D simulada (v0.5). Aplica ``docs/PREREGISTRO_H12.md``. | no | 2 | freeze_us, evaluate_confirmation, evaluate_unseen, evaluate_shift, evaluate_baseline, evaluate_modality, evaluate_benefit |
| `h13` | H13 — biometría fetal temprana simulada con certificado de incertidumbre (Programa B). | no | 2 | calibration_cases, confirmation_cases, run_calibration, fit_models, ClampedModel, score_body, score_slot, run_confirmation, false_green_verdict, calibration_verdict, guard_verdict, human_yardstick, measurement_share_summary, evaluate_h13 |
| `h14` | H14 — compuerta de «tasa de medidas utilizables» sobre el certificado de H13. | no | 1 | wide_psf_slot, wrong_green_rate_verdict, retention, evaluate_h14 |
| `h15` | H15 — ¿resiste el certificado una imagen que pasó por pantalla, impresión y foto? (solo simulación) | no | 1 | chain_cases, run, paired_shift, retention, compression_terciles, evaluate_h15 |
| `h16` | H16 — ¿puede el certificado enterarse, solo con la imagen, de que pasó por una cadena? (solo simulación) | no | 1 | cases, run, training_table, fit, fit_recal, freeze_to_json, freeze_from_json, chain_models_to_json, chain_models_from_json, apply_chain_aware, apply_recal, retention_verdict, clean_cost, evaluate_h16, gamma_strata |
| `h18` | H18: segmentador y certificado calibrados con ecografía real, validados en embriones no vistos. | no | 1 | split_cases, smooth_lcc, grid_rows, config_key, select_config, observables, feature_matrix, fit_envelope, inside, fit_certificate, lights, embryo_folds, out_of_fold, green_failure, feasibility_gate, sha256_file, freeze, check_frozen, evaluate_test |
| `h19` | H19: segmentador aprendido de dos etapas para ecografía 3D de embrión de ratón, con certificado. | no | 3 | fit_calibration_split, downsample, normalize, pad_to, upsample_prob, bbox, UNet3D, train, predict, save, load, coarse_sample, fine_sample, segment_full, feature_matrix, fit_certificate, lights, out_of_fold, gates, uncertain_band |
| `h20` | H20: certificado con señales de fiabilidad de la propia red de H19, con una regla fija sin ajuste. | no | 4 | largest_component, coarse_volume, flip_volumes, signals, rule, lights, out_of_fold, gate_c, g0, evaluate_test |
| `h21` | H21 (docs/PREREGISTRO_H21.md): ¿Crofton como estimador principal de área en lugar de ``area_sdf``? | no | 1 | design, crofton_extra, cell_table, verdicts, descriptive, summary_numbers |
| `h22` | H22 (docs/h22/PREREGISTRO_H22.md): ¿puede la guardia distinguir «fuera de dominio» de «inservible»? | no | 1 | design, guard_extra, log_excess, classify, verdicts, by_stratum, crosstab, sensitivity |
| `h23` | H23: las señales de fiabilidad de H20, sin cambios, en ventrículos cerebrales (docs/h23/PREREGISTRO_H23.md). | no | 1 | cases, coarse_voxels, largest_fraction, segment_all, coarse_volume_all, g0_scale, gate_s, separation, evaluate_test |
| `h24` | H24: luz de fiabilidad con la tolerancia medida en vóxeles de borde (docs/h24/PREREGISTRO_H24.md). | no | 4 | area_voxels, boundary_error, signals, rule, bad, lights, out_of_fold, g0, gate_s, gate_c, green_failure, separation, evaluate_test |
| `h25` | H25: la luz de H24 con una guardia de dominio que no depende del signo del contraste (docs/h25/PREREGISTRO_H25.md). | no | 1 | domain_observables_abs, observables, old_guard_view, positive, g0, out_of_fold, evaluate_test |
| `h26` | H26: replicación con el instrumento congelado de H20 (cuerpo) y H25 (ventrículos) en volúmenes nuevos. | no | 1 | body_bad, ventricle_bad, separation_s1, evaluate_body, evaluate_ventricle, g0_datos |
| `h27` | H27: el protocolo de luz por caso en ecografía 2D humana (HC18). Partición, medida de la elipse y guardia. | no | 5 | group_of, read_csv, partition, ramanujan, fit_ellipse, hc_from_outline, filled_from_outline, hc_from_mask, ellipse_mask, s_fit, guard_indices, normalize, to_net, target_to_net, UNet2D, train, predict_flips, measure_case, light, fails, fit_envelope, inside, gate_c, green_failure, separation |
| `h28` | H28: réplica de la línea D. El certificado congelado de H27 sobre otros centros y equipos (Multicentre Fetal Biometry). | no | 1 | mm_per_px, subject_of, head_rows, entropy_score, corrected, convention_bias, gate_t, coverage, without_guard, aurc, risk_coverage, analyse |
| `h29` | H29: prueba de estrés de la guardia. El certificado congelado de H27 (cabeza, HC18) ante barridos a ciegas de abdomen | no | 1 | read_mha, inflate, header_only, sweep_of, frame_labels, annotated_frame, unannotated_frames, reference_circumference, sample_cases, false_green_share, guard_breakdown, analyse |
| `h3` | Veredictos de la confirmación H3 (Q) y de la evaluación H4 (área SDF). | no | 2 | grade, evaluate_h3, evaluate_h4 |
| `h30` | H30: un índice de ESTRUCTURA para la guardia del certificado de H27. | no | 1 | struct_indices, fit_envelope, inside, lights, anatomy_rows, green_share, femur_verdict, retention, abdomen_summary |
| `h31` | H31: umbral de estructura fijado de antemano para la guardia del certificado de H27 (``docs/h31/PREREGISTRO_H31_BORRADOR.md``, | no | 1 | threshold, envelope, relight, gate_d, eligible, analyse |
| `h33` | H33 (línea A): ¿anticipa la deriva entre escalas el error de una máscara experta engrosada? | no | 2 | read_voxel_mm, iter_slices, scan, crop_box, load_crop, coarsen, identical_fraction, interior_depth, window_rows, auc, ppv_gain, statistics, gate_counts, phantom_slabs, gate_phantom |
| `h34` | H34 (línea A): ¿anticipa el desacuerdo topológico entre escalas el error topológico de una máscara experta engrosada? | no | 2 | margin, window_rows, delta_r, sens_spec, statistics, gate_counts, gate_signal, phantom, gate_phantom |
| `h35` | H35 (línea A): ¿se replica H34a en un atlas embrionario de otro laboratorio? | no | 2 | load_atlas, voxel_um, gate_voxel, label_boxes, label_rows, statistics, gate_counts, write_label_nrrd, reader_phantom, gate_reader, gate_g1 |
| `h36` | H36 (docs/h36/PREREGISTRO_H36_BORRADOR.md): error de estadificación real en SLICE-2. | no | 1 | file_name, read_metadata, incubation_h, laying_window_h, tp_interval_h, onset_tps, embryo_row, sigma_s, bootstrap, verdict, gate_counts, phantom, gate_g1 |
| `h37` | H37 (docs/h37/PREREGISTRO_H37_BORRADOR.md): validar la cadena de medida de ``real2d`` en ecografía real (HC18). | no | 1 | reference, roi_from_ellipse, measure_case, statistics, verdict, gate_reference, gate_counts, phantom, gate_g1 |
| `h5` | Veredictos de la prueba de estrés 2D (``docs/PREREGISTRO_2D.md``). | no | 1 | evaluate_h5 |
| `h6` | Calibración y veredictos del semáforo H6 (``docs/PREREGISTRO_H6.md``, tal como está escrito). | no | 1 | add_features, predict_p, logloss_p, ece_p, false_green, loso_logloss, select_feature, freeze_models, evaluate_h6, wrong_profile_table, by_shape_table, lights_by_level_table |
| `h7` | Veredictos de H7: limpieza 2D que escala con el objeto (``docs/PREREGISTRO_H7.md``). | no | 1 | paired_table, evaluate_h7 |
| `h9` | H9/H10: semáforo topológico por margen de persistencia y guardia de dominio. | no | 2 | without_scale, add_features, fit_set, predict_set, loso, select_set, p_volume, p_topology, freeze, light_metrics, evaluate_in_domain, evaluate_unseen, evaluate_shift, silent_failures |
| `komp2` | Etiquetas KOMP2 del atlas de cuerpo E15.5 (IMPC) y su correspondencia con el catálogo anatómico de GEOVIDA. | no | 1 | validate, group_mask |
| `onto_map` | ONTO-MAP, piloto P4 (``docs/onto_map/PROTOCOLO_ONTOMAP.md``): selección, comprobaciones y análisis. | no | 1 | landmark_name, select, prechecks, verdict, analyze |
| `p3` | Análisis del preregistro P3 (``docs/PREREGISTRO_P3.md``, §4–§6): variación técnica frente a la del espécimen. | no | 1 | select_specimens, degrade_mask, label_boxes, p3_measure, specimen_rows, condition_table, technical_fraction, groups_from_atlas, spearman, partial_spearman, evaluate, label_variation, mixed_technical_fraction, order_agreement, agreement_rows |
| `p3_data` | Datos del piloto P3: qué archivos hacen falta y comprobaciones previas (``docs/PREREGISTRO_P3.md`` §3). | no | 2 | p3_units, required_files, index_folder, recover_labels, load_labels, precheck |
| `trace_b` | Análisis de TRACE-B: certificado calibrado globalmente frente a calibrado por estructura (Mandato V6.0 §6.3). | no | 3 | lights, fit_thresholds, fit_global, fit_per_structure, folds_by_embryo, cross_validate, false_green, compare, aurc |
| `trace_b_power` | Simulación de potencia de TRACE-B (decisión D-6 del borrador): ¿cuántos embriones **nuevos** hacen falta? | no | 1 | StructureModel, simulate_cases, expected_aurc_ratio, calibrate_rho, bootstrap_compare, decide, one_study, plasmode_study, power |
| `trace_d` | TRACE-D: comparación preregistrada de la forma ventricular entre mutantes En1 y controles (protocolo en borrador). | no | 1 | session_of, parse_specimen, embryo_key, select_embryo_volumes, largest_fraction, fraction_drift, g0_gate, stratified_auc, informative, permutation_test, bootstrap_ci, mde_auc, verdict, analyze |

## Laboratorio web (1)

| Módulo | Qué hace | Navegador | Pruebas | Elementos públicos |
|---|---|---|---|---|
| `weblab` | Laboratorio web: operaciones del motor real expuestas al navegador (Pyodide) con un registro trazable. | sí | 11 | **InputError**, **op_2d_phantom**, **op_2d_mask**, **op_2d_slice**, **op_2d_compare**, **op_2d_agreement**, **op_3d_profile**, **op_3d_phantom**, **op_3d_mask**, **op_3d_agreement**, **op_cert_phantom**, **op_cert_volume**, **op_5d_scale**, **op_synth_flow**, **op_synth_rd**, **op_synth_deform**, **op_4d_series**, **op_4d_staging**, **execute**, **certificate_id**, **verify**, **environment**, **parity_run**, **parity_check** |

En negrita, los elementos que el laboratorio web ejecuta.

## Pipelines de investigación

| Script | Qué hace |
|---|---|
| `scripts/analyze_2d.py` | Análisis de la prueba de estrés 2D según docs/PREREGISTRO_2D.md. |
| `scripts/analyze_h1.py` | Análisis preregistrado de H1: tablas, veredictos y figuras. |
| `scripts/analyze_h12.py` | Análisis confirmatorio de H12 según docs/PREREGISTRO_H12.md (no cambia criterios). |
| `scripts/analyze_h13.py` | Análisis de H13 con las reglas de docs/PREREGISTRO_H13.md. |
| `scripts/analyze_h14.py` | Análisis de H14 con las reglas de docs/PREREGISTRO_H14.md (solo simulación). |
| `scripts/analyze_h15.py` | Análisis de H15 con las reglas de docs/PREREGISTRO_H15.md (solo simulación). |
| `scripts/analyze_h16.py` | Análisis de H16 con las reglas de docs/PREREGISTRO_H16.md (solo simulación). Un solo análisis, sobre los dos conjuntos de confirmación. |
| `scripts/analyze_h2.py` | Veredictos preregistrados de H2 y figuras. |
| `scripts/analyze_h3.py` | Análisis confirmatorio H3/H4 según docs/PREREGISTRO_H3.md (no cambia criterios). |
| `scripts/analyze_h6.py` | Análisis confirmatorio H6 según docs/PREREGISTRO_H6.md (no cambia criterios). |
| `scripts/analyze_h7.py` | Análisis de H7 según docs/PREREGISTRO_H7.md (no cambia criterios). |
| `scripts/analyze_h8.py` | Análisis de H8 según docs/PREREGISTRO_H8.md (no cambia criterios). |
| `scripts/analyze_h9.py` | Análisis confirmatorio de H9/H10 según docs/PREREGISTRO_H9_H10.md (no cambia criterios). |
| `scripts/build_bioimagen.py` | Catálogo de bioimágenes: derivados de visualización reproducibles de los conjuntos publicables (fase 3). |
| `scripts/build_comparacion.py` | Laboratorio 4 (GEOVIDA 2.0): genera ``portal/comparacion_qiu.json`` desde los perfiles de Qiu 2021. |
| `scripts/build_demo_runs.py` | Ejecuta el motor sobre las muestras de demostración y deja registros y recursos de dibujo en ``results/demo/``. |
| `scripts/build_early_models.py` | Modelos 3D conceptuales de la primera semana del desarrollo humano (estadios de Carnegie 1 a 3). |
| `scripts/build_embryo_models.py` | Mallas ligeras de embriones humanos de referencia para el portal (mandato web V10, §20.3). |
| `scripts/build_estadios.py` | Catálogo de la comparación entre estadios (fase 6): máscaras manuales de Matula et al. 2021 en una rejilla común. |
| `scripts/build_fiabilidad.py` | Laboratorio 7: ficha de fiabilidad técnica de cada espécimen del visor (``portal/fiabilidad.json``). |
| `scripts/build_multiescala.py` | Laboratorio 6: validación multiescala de los especímenes del visor (``portal/multiescala.json``). |
| `scripts/build_musmorph_profiles.py` | Perfiles multiórgano (GEOVIDA-TRACE D) de los especímenes E15.5 de MusMorph ya descargados. |
| `scripts/build_planificador.py` | Asistente, bloque VIII: escribe ``portal/planificador.json`` con ``geovida.planner``. |
| `scripts/build_prototype.py` | Ensambla el prototipo del navegador (prototype/src/*) en dos archivos. |
| `scripts/build_qiu_profiles.py` | Perfiles morfo-topológicos (GEOVIDA-TRACE D) de los embriones de Qiu 2021, a partir de los controles ya hechos. |
| `scripts/build_volumen3d.py` | Volúmenes completos para el visor volumétrico 3D (GEOVIDA 2.0, criterio 4). |
| `scripts/calibrate_h12.py` | Calibración de H12: ajusta y congela los modelos de volumen y topología y las envolventes de la |
| `scripts/calibrate_h6.py` | Calibración H6: elige la variable por validación cruzada (una forma fuera) y congela los modelos. |
| `scripts/calibrate_h9.py` | Calibración de H9/H10: elige el conjunto de variables, ajusta los modelos y las |
| `scripts/freeze_h3_models.py` | Congela, con los datos de H1, los modelos que H3 evaluará SIN reajustar. |
| `scripts/pilot_area_sdf.py` | EXPLORACION (descartable): ¿una superficie de distancia con signo reduce el sesgo de area? |
| `scripts/pilot_h6.py` | Piloto de H6 (semilla 20261115, NO usada en el barrido de H6). |
| `scripts/pilot_h9.py` | Piloto de H9/H10 (semilla 20261122, NO usada en calibración ni confirmación). |
| `scripts/run_2d.py` | Ejecuta la prueba de estrés 2D (docs/PREREGISTRO_2D.md). |
| `scripts/run_h1.py` | Ejecuta el barrido factorial de H1 y escribe resultados + manifiesto. |
| `scripts/run_h11.py` | H11: aplica el certificado congelado a ecografía 3D real de embrión de ratón (docs/PREREGISTRO_H11.md). |
| `scripts/run_h12.py` | Barridos de ecografía 3D simulada (v0.5, H12). |
| `scripts/run_h13.py` | H13 — biometría fetal temprana simulada con certificado de incertidumbre (Programa B). |
| `scripts/run_h14.py` | H14 — compuerta de «tasa de medidas utilizables» (solo simulación). |
| `scripts/run_h15.py` | H15 — robustez a pantalla/impresión/foto (solo simulación). |
| `scripts/run_h16.py` | H16 — ¿puede el certificado enterarse, solo con la imagen, de que pasó por una cadena? (solo simulación) |
| `scripts/run_h18.py` | H18: segmentador y certificado con ecografía real, en este orden fijo (docs/PREREGISTRO_H18.md §4). |
| `scripts/run_h19.py` | H19: red de dos etapas y certificado con ecografía real, en este orden fijo (docs/PREREGISTRO_H19.md §4). |
| `scripts/run_h2.py` | Ejecuta el barrido de H2 (banco de pruebas 4D) y la demostración de acople H1->4D. |
| `scripts/run_h20.py` | H20: señales de fiabilidad de la red de H19 y regla fija, en este orden (docs/h20/PREREGISTRO_H20.md §4). |
| `scripts/run_h21.py` | H21 (docs/PREREGISTRO_H21.md): Crofton frente a ``area_sdf`` en máscaras segmentadas de formas nuevas. |
| `scripts/run_h22.py` | H22 (docs/h22/PREREGISTRO_H22.md): estado «inservible» de la guardia, en imágenes sintéticas. |
| `scripts/run_h23.py` | H23: red de dos etapas de H19 y señales de H20 en ventrículos, en este orden fijo (docs/h23/PREREGISTRO_H23.md §6). |
| `scripts/run_h24.py` | H24: tolerancia en vóxeles de borde, en este orden fijo (docs/h24/PREREGISTRO_H24.md §6). |
| `scripts/run_h25.py` | H25: la luz de H24 con la guardia sin signo de contraste (docs/h25/PREREGISTRO_H25.md). |
| `scripts/run_h26.py` | H26: replicación con el instrumento congelado (docs/h26/PREREGISTRO_H26_BORRADOR.md, base aprobada). |
| `scripts/run_h27.py` | H27 (HC18): partición y puerta G0. Preregistro: docs/h27/PREREGISTRO_H27_BORRADOR.md. |
| `scripts/run_h28.py` | H28: réplica del certificado congelado de H27 en Multicentre Fetal Biometry (docs/h28/PREREGISTRO_H28.md). |
| `scripts/run_h29.py` | H29: prueba de estrés de la guardia con ACOUSLIC-AI (docs/h29/PREREGISTRO_H29.md). |
| `scripts/run_h3.py` | Ejecuta el barrido confirmatorio H3 (formas nuevas, semilla nueva). |
| `scripts/run_h30.py` | H30: índice de estructura para la guardia (docs/h30/PREREGISTRO_H30.md). |
| `scripts/run_h31.py` | H31: umbral de estructura fijado de antemano (docs/h31/PREREGISTRO_H31_BORRADOR.md, aprobado el 3 dic 2026). |
| `scripts/run_h33.py` | H33 (docs/h33/PREREGISTRO_H33_BORRADOR.md): deriva entre escalas frente al error de una máscara experta engrosada. |
| `scripts/run_h34.py` | H34 (docs/h34/PREREGISTRO_H34_BORRADOR.md): desacuerdo topológico entre escalas frente al error topológico. |
| `scripts/run_h35.py` | H35 (docs/h35/PREREGISTRO_H35_BORRADOR.md): réplica de H34a en el atlas E14.5 de LAMA. |
| `scripts/run_h36.py` | H36 (docs/h36/PREREGISTRO_H36_BORRADOR.md): error de estadificación real en SLICE-2. |
| `scripts/run_h37.py` | H37 (docs/h37/PREREGISTRO_H37_BORRADOR.md): la cadena de medida de real2d en ecografía real (HC18). |
| `scripts/run_h6.py` | Barridos del semáforo H6: fase de calibración (--phase cal) y de confirmación (--phase test). |
| `scripts/run_h7.py` | Ejecuta el barrido de H7 (docs/PREREGISTRO_H7.md): limpieza 2D pareada. |
| `scripts/run_h8.py` | Ejecuta el barrido de H8 (docs/PREREGISTRO_H8.md): series de crecimiento con semáforo. |
| `scripts/run_h9.py` | Barridos del certificado vectorial (v0.4, H9/H10). |
| `scripts/run_trace_b.py` | TRACE-B exploratorio (docs/trace/PROTOCOLO_TRACE_B_EXPLORATORIO.md): calibración global frente a por estructura, |
| `scripts/run_trace_b_power.py` | Decisión D-6 de TRACE-B: potencia del estudio confirmatorio (opción A) según el número de embriones nuevos. |
| `scripts/run_trace_b_power_eb.py` | D-6 v2 de TRACE-B: potencia con el fallo en unidades de borde (e_b > 0,5 vóxeles). |
| `scripts/run_trace_d.py` | TRACE-D v2: forma ventricular, mutantes En1 frente a controles (docs/trace/PREREGISTRO_TRACE_D_BORRADOR.md). |
| `scripts/run_vent_signals.py` | Rediseño de señales de ventrículos (docs/trace/PROTOCOLO_SENALES_VENTRICULOS.md), exploratorio. |
