# Fase 7 — Informe de validación (13 dic 2026)

Responde a la fase 7 del prompt maestro de reingeniería: «Ejecutar pruebas unitarias, integración, reproducción y
pruebas de interfaz. Entregable: informe real de validación». El mapa de abajo pone cada prueba mínima de §14 junto a
las pruebas que la cubren. `tests/test_validacion_fase7.py::test_every_test_cited_by_the_validation_report_exists`
falla si este informe cita una prueba que no existe.

Rama `geovida/bioimagen`. Todo lo que dice «pasa» sale de una ejecución registrada en §4; lo que no se pudo ejecutar
aquí lo dice §5.

## 1. Qué añadió esta fase

| Hueco encontrado al mapear §14 | Prueba nueva |
|---|---|
| Ninguna prueba abría un TIFF por la orden de línea | `tests/test_validacion_fase7.py::test_the_cli_opens_a_tiff_stack_exactly_and_declares_no_voxel` (pilas de 1 a 6 cortes) |
| Ningún error explícito para un formato no admitido | `tests/test_validacion_fase7.py::test_the_cli_refuses_an_unsupported_format_and_names_it` |
| Que una abstención del certificado no oculte la imagen solo constaba en el código | `tests/test_validacion_fase7.py::test_a_certificate_abstention_keeps_the_image_slices_and_the_record` |
| Las pruebas de navegador probaban escritorio y teléfono, no tableta | `tests/test_portal_e2e.py::test_every_page_loads_under_its_csp_without_errors_or_horizontal_scroll`, ahora con 768 × 1024 |
| En la CI el visor nunca llegaba a dibujar: las tiras derivadas no se versionan, así que solo se probaba «derivado_no_generado» | `tests/test_portal_e2e.py::test_viewer_navigates_slices_with_original_indices_and_controls_the_overlay` y `tests/test_portal_e2e.py::test_viewer_names_the_failure_and_keeps_the_card_when_a_strip_is_bad` |
| No se reproducía ningún estudio cerrado desde sus archivos originales | `scripts/fase7_reproducir.py` (H36, §3) |

Las dos pruebas nuevas del visor sirven al navegador, por enrutado de Playwright y solo dentro de la prueba, una ficha
del catálogo real con dos tiras sintéticas de 4 cortes de 8 × 8 px. Nada de eso se publica ni se guarda en el
catálogo. Comprueban que el corte muestra su índice en el original, que el teclado no sale del intervalo, que la
opacidad de las etiquetas cambia, y que una tira alterada da `huella_no_coincide` y una ausente
`derivado_no_disponible`, en los dos casos con la ficha del espécimen visible.

### Fallo encontrado: ERRATA E33

La prueba de TIFF falló al escribirla. `geovida certify` leía los TIFF con `skimage.io.imread`, que toma una pila en
gris de exactamente 3 o 4 cortes por una imagen RGB o RGBA y pasa ese eje al final: (4, 5, 6) se leía como (5, 6, 4).
Con 1, 2, 5, 8 o 20 cortes se leía bien. `tifffile`, que ya llega con scikit-image, leyó bien todos los tamaños.

- Componente: orden de línea. Archivo: `src/geovida/cli.py`. Función: `_load`, que solo usa `geovida certify`.
- Entrada: TIFF en gris de 3 o 4 páginas. Excepción: ninguna; la forma salía cambiada sin avisar.
- Causa raíz: la heurística de canales de un lector de propósito general.
- Corrección: `tifffile.imread`, el lector que ya usa `geovida.h33`.
- Prueba de regresión: la de TIFF, con 1 a 6 cortes.

Ningún resultado publicado pasó por esa ruta: los estudios leen NIfTI, MINC, NRRD, PNG o los TIFF de Matula con
`tifffile`. Está anotado en `docs/ERRATA.md`.

### Fallo de la prueba, no del producto: el arnés de Node en Windows

Con Node en el PATH, `tests/test_prototype_core.py::test_measure_warns_when_the_object_has_few_pixels` falló aquí.
El arnés leía la salida de Node, que es UTF-8, con la página de códigos de Windows, y «píxeles» llegaba deformado.
En UTF-8 (`PYTHONUTF8=1`) pasaban las 27. Se corrigió la prueba: `subprocess.run` pide ahora `encoding="utf-8"`.
La CI corre en Linux, con UTF-8 por defecto, y no lo veía. El prototipo no cambió.

## 2. Mapa de §14

### Pruebas de backend

El sitio publicado es estático (decisión del autor, 11 dic), así que «backend» son el catálogo, el constructor y la
API local, que no se publica.

| §14 | Pruebas |
|---|---|
| Consultar datasets | `tests/test_bioimagen.py::test_every_catalogue_dataset_has_an_explicit_viewer_state`, `tests/test_api_v1.py::test_catalogue_lists_exactly_the_engine_operations` |
| Consultar especímenes | `tests/test_bioimagen.py::test_physical_spacing_and_its_source_are_declared`, `tests/test_portal_e2e.py::test_bioimage_viewer_shows_the_catalogue_and_a_declared_state` |
| Cargar archivos autorizados | `tests/test_bioimagen.py::test_only_openly_licensed_animal_datasets_have_derivatives`, `tests/test_visor.py::test_the_built_site_carries_only_declared_fingerprinted_derivatives` |
| Rechazar recursos no autorizados | `tests/test_formats.py::test_detached_data_outside_header_folder_is_refused`, `tests/test_api.py::test_wrong_method_unknown_routes_and_path_traversal`, `tests/test_api_v1.py::test_only_engine_operations_and_json_are_accepted`, `tests/test_portal_e2e.py::test_injected_inline_script_is_blocked_by_the_csp` |
| Validar hashes | `tests/test_bioimagen.py::test_every_derivative_is_fingerprinted_and_located_under_its_specimen`, `tests/test_bioimagen.py::test_local_derivatives_match_their_fingerprints`, `tests/test_portal_e2e.py::test_viewer_names_the_failure_and_keeps_the_card_when_a_strip_is_bad` |
| Verificar metadatos | `tests/test_formats.py::test_nrrd_without_units_is_flagged_and_gzip_works`, `tests/test_minc.py::test_non_millimetre_units_are_rejected`, `tests/test_bioimagen.py::test_no_physical_storage_paths_are_published` |
| Registrar ejecuciones | `tests/test_demo_runs.py::test_run_record_has_every_traceability_field`, `tests/test_demo_runs.py::test_failures_are_recorded_not_hidden`, `tests/test_weblab.py::test_records_carry_input_hash_code_hashes_and_the_original_request`, `tests/test_api.py::test_run_returns_traceable_record_and_logs_it` |

### Pruebas de imágenes

| §14 | Pruebas |
|---|---|
| Abrir PNG y TIFF de prueba | `tests/test_real2d.py::test_load_gray_drops_metadata_and_hashes_the_file`, `tests/test_weblab_corte.py::test_an_rgb_png_is_not_taken_as_a_label_strip`, `tests/test_validacion_fase7.py::test_the_cli_opens_a_tiff_stack_exactly_and_declares_no_voxel` |
| Abrir NIfTI o MINC | `tests/test_realdata.py::test_load_volume_reads_spacing_and_squeezes`, `tests/test_minc.py::test_minc2_phantom_keeps_geometry`, `tests/test_minc.py::test_realdata_load_volume_dispatches_minc`, `tests/test_formats.py::test_matches_simpleitk_voxels_spacing_origin_direction` |
| Abrir volúmenes grandes | Parcial. Las pilas de Matula (hasta 1438 × 1473 × 1981 vóxeles) las leen por cortes desde el tar `scripts/build_bioimagen.py` y `scripts/build_estadios.py`, en local. Las pruebas comprueban que lo publicado coincide con el recuento a resolución completa que guardó H33: `tests/test_bioimagen.py::test_matula_specimens_are_the_files_h33_analysed` y `tests/test_estadios.py::test_rows_are_the_files_h33_analysed_and_keep_every_native_voxel`. Ninguna prueba abre un volumen grande (§5) |
| Verificar dimensiones y unidades | `tests/test_formats.py::test_nrrd_micrometres_are_converted_to_mm`, `tests/test_realdata.py::test_load_volume_converts_micrometres`, `tests/test_formats.py::test_metaimage_never_claims_units` |
| Comprobar overlays | `tests/test_bioimagen.py::test_segmentations_say_whether_they_are_manual_or_propagated`, `tests/test_bioimagen.py::test_landmarks_are_propagated_and_overlaid_only_when_aligned`, `tests/test_portal_e2e.py::test_viewer_navigates_slices_with_original_indices_and_controls_the_overlay` |
| Comprobar navegación por cortes | `tests/test_bioimagen.py::test_slice_positions_stay_inside_the_labelled_box`, `tests/test_portal_e2e.py::test_viewer_navigates_slices_with_original_indices_and_controls_the_overlay` |
| Una abstención del certificado no oculta la imagen | `tests/test_validacion_fase7.py::test_a_certificate_abstention_keeps_the_image_slices_and_the_record`, `tests/test_visor.py::test_the_viewer_does_not_compute_biology_in_javascript` (el visor no consulta el certificado para mostrar) |

### Pruebas científicas

| §14 | Pruebas |
|---|---|
| Comparar cálculos con el motor Python original | `tests/test_weblab.py::test_every_operation_runs_on_its_parity_case`, `tests/test_weblab.py::test_parity_check_passes_against_itself_and_flags_a_change`, `tests/test_weblab_corte.py::test_real_strips_give_what_the_engine_gives_directly`, `tests/test_portal_e2e.py::test_lab_loads_the_real_engine_and_passes_parity_under_the_csp` |
| Consistencia entre máscaras y mediciones | `tests/test_demo_runs.py::test_disk_morphometry_matches_analytic_truth`, `tests/test_estadios.py::test_published_masks_give_the_stored_reference`, `tests/test_weblab_corte.py::test_a_ring_has_one_hole_and_two_discs_are_two_components` |
| Escalas y unidades | `tests/test_weblab.py::test_inputs_without_a_declared_scale_are_refused_not_guessed`, `tests/test_visor.py::test_label_only_sets_get_no_substitute_image_and_no_scale_without_a_declared_voxel`, `tests/test_scaleaxis.py::test_pyramid_doubles_the_spacing_at_each_level` |
| Métricas de segmentación | `tests/test_metrics.py`, `tests/test_agreement.py` (archivos completos) y `tests/test_certificate.py::test_barely_resolved_object_is_red` |
| Reproducir estudios seleccionados | `scripts/fase7_reproducir.py` (§3), `tests/test_estadios.py::test_published_masks_give_the_stored_reference`, `tests/test_h22.py::test_classify_reproduces_the_volume_light_of_the_certificate`, `tests/test_certificate.py::test_packaged_frozen_models_match_the_versioned_summary` |
| Los resultados negativos no se transforman en positivos | `tests/test_portal_v10.py::test_key_verdicts_are_shown_as_they_came_out`, `tests/test_portal_v10.py::test_every_entry_cites_an_existing_results_document_and_a_known_status`, `tests/test_real2d.py::test_real_images_never_get_green_even_when_simulation_would`, `tests/test_h35.py::test_margin_beats_signal_is_reported_as_negative_replication` |

### Pruebas de interfaz

| §14 | Pruebas |
|---|---|
| Ordenador, tableta y móvil | `tests/test_portal_e2e.py::test_every_page_loads_under_its_csp_without_errors_or_horizontal_scroll` (1280 × 900, 768 × 1024 y 375 × 812, cada página, sin errores de consola ni desplazamiento horizontal) |
| Navegación | `tests/test_portal_e2e.py::test_the_study_page_without_a_study_lists_every_study`, `tests/test_portal_v10.py::test_every_github_link_in_the_page_points_to_a_file_that_exists` |
| Visor | `tests/test_portal_e2e.py::test_bioimage_viewer_shows_the_catalogue_and_a_declared_state`, `tests/test_portal_e2e.py::test_viewer_navigates_slices_with_original_indices_and_controls_the_overlay` |
| Filtros | El visor no tiene filtros: tiene grupos por conjunto, que comprueba `tests/test_portal_e2e.py::test_bioimage_viewer_shows_the_catalogue_and_a_declared_state`. La comparación entre estadios: `tests/test_portal_e2e.py::test_stage_comparison_lists_seven_stages_with_caveats_and_a_declared_state` |
| Estados de error | `tests/test_portal_e2e.py::test_viewer_names_the_failure_and_keeps_the_card_when_a_strip_is_bad`, `tests/test_visor.py::test_the_worker_refuses_to_run_with_missing_pyodide_packages`, `tests/test_api.py::test_internal_errors_do_not_leak_tracebacks` |
| Accesibilidad | `tests/test_portal_e2e.py::test_every_page_has_a_sound_accessible_structure`, `tests/test_portal_accesibilidad.py::test_text_colours_reach_wcag_aa_on_every_background`, `tests/test_portal_accesibilidad.py::test_every_page_has_a_skip_link_to_the_main_content` |
| Carga de imágenes | `tests/test_portal_e2e.py::test_asset_registry_lists_every_asset_and_figures_load`, `tests/test_portal_v10.py::test_no_image_is_loaded_from_another_site` |
| Informes | `tests/test_real2d.py::test_report_contains_no_path_or_filename`, `tests/test_demo_runs.py::test_certificate_report_has_the_eight_fields_and_no_abstention_when_green` |

## 3. Reproducción de un estudio cerrado: H36

`scripts/fase7_reproducir.py` vuelve a calcular H36 desde las 15 hojas de metadatos de SLICE-2 (Zenodo, CC BY 4.0):
comprueba el md5 de cada una contra Zenodo, recalcula σ_s, el intervalo bootstrap con la semilla del módulo y el
veredicto, y compara cada número con `results/h36/results.json`. No escribe en `results/h36`: la medida
preregistrada es única. El registro queda en `results/validacion/reproduccion_h36.json`.

Resultado: 15 de 15 hojas con el md5 de Zenodo; 16 campos comparados, 0 diferencias (tolerancia absoluta 1e-12);
veredicto guardado y reproducido «dentro del rango de H2». Es una reproducción del cálculo con las mismas entradas,
no una replicación con datos nuevos.

## 4. Ejecuciones registradas

Todas en Windows 11, Python 3.13 del entorno del proyecto, desde la rama `geovida/bioimagen`.

| Orden | Resultado |
|---|---|
| `npm run check`, `npm run build`, `npm test` en `web/visor` | tipos y compilación sin errores; 7 de 7 pruebas |
| `pytest -o addopts="" -q -rs` (sin Node en el PATH, antes de escribir este informe) | 1586 pasadas, 2 fallidas, 32 omitidas. Las 2 fallidas: la que exige este informe, que aún no existía, y `tests/test_inventory.py::test_inventory_document_is_in_sync`, porque el inventario no estaba regenerado. Se regeneraron el inventario y los dos registros |
| `pytest -o addopts="" -q -rs` completo, con Node en el PATH y este informe escrito | 1614 pasadas, 1 fallida, 5 omitidas. La fallida era la del arnés de Node (§1); tras corregirla, `tests/test_prototype_core.py` da 27 de 27 |
| `python scripts/fase7_reproducir.py --data <datos locales>` | H36 reproducido: 16 campos, 0 diferencias |

Las 32 omitidas de la primera ejecución, con su motivo real:

- 2 archivos de navegador (`tests/test_portal_e2e.py`, `tests/test_prototype_ui.py`): Playwright no está instalado
  en este equipo. Corren en la CI, en Chromium, Firefox y WebKit.
- 27 de `tests/test_prototype_core.py`: necesitan Node en el PATH. Corren en la CI; aquí, en la segunda ejecución.
- 3 dependen de archivos que no están en git: `tests/test_h23.py` (manifiesto local), `tests/test_h36.py` (DS0001,
  que se usó solo para el diseño y no se descargó) y `tests/test_portal_v2.py` (ejecuciones locales).

## 5. Lo que esta fase no pudo validar

- **Las pruebas de navegador no se ejecutaron en este equipo**: no hay Playwright, e instalarlo es una descarga que
  no se pidió. Su resultado es el de la CI (§6).
- **Volúmenes grandes**: ninguna prueba abre un volumen grande. Los leen los constructores, en local y con los
  originales, que no se versionan; las pruebas solo comprueban que lo publicado coincide con lo que registró H33.
- **Solo un estudio reproducido desde sus archivos**. H27, H28 y H29 necesitan la red de H19 y horas de cálculo;
  H33 a H35 necesitan leer los tar completos. Siguen reproducibles con `docs/REPRODUCCION.md`, pero no se
  repitieron en esta fase.
- **Accesibilidad**: se comprueban la estructura, el contraste AA, el enlace de salto y las etiquetas. No se probó con
  un lector de pantalla real ni con personas.
- **No es una validación clínica ni experimental.** Valida que el software hace lo que dice con las entradas
  descritas; no valida ninguna medida biológica para uso clínico.

## 6. Resultado final

- Local, con Node: 1614 pasadas y 5 omitidas por falta de Playwright o de archivos fuera de git; la única fallida
  era de la prueba y quedó corregida (27 de 27 en su archivo).
- `npm test` del visor: 7 de 7.
- H36 reproducido desde sus archivos: 0 diferencias en 16 campos.
- CI #1591 (commit 6327c5e): pytest 3.12 y 3.13 y visor en verde; los tres trabajos de navegador en rojo. En los tres
  fallaron solo las 3 pruebas nuevas del visor, por un error de la prueba: Playwright llama al manejador de la ruta con
  `(route, request)` y la petición ocupaba el parámetro de la tira («TypeError: object of type 'Request' has no
  len()»). Las otras 17 pruebas de navegador pasaron, tableta incluida. Corregida la firma del manejador.
- CI #1592 (commit e7acb1b): los seis trabajos en verde. pytest 3.12 y 3.13, visor (TypeScript) y navegador en
  Chromium, Firefox y WebKit, con las 20 pruebas de navegador, las 3 nuevas del visor incluidas.

## 7. Siguiente tarea técnica

Fase 8 del prompt maestro (publicación): manuales de instalación, de usuario y técnico, política de datos y registro
de versiones de la versión desplegable.
