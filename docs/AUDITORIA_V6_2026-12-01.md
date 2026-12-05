# Auditoría V6 (1 dic 2026): estado del motor, arquitectura del desarrollo biológico y GEOVIDA-TRACE

> Respuesta al Mandato Maestro V6.0. **Prioridad: el motor científico, no la web.** Las cifras se comprobaron hoy.
> Las de noviembre (66 módulos, 1126 casos) son históricas.

## 1. Fase 0: auditoría y protección

| Comprobación | Resultado (1 dic 2026) |
|---|---|
| Rama remota | `geovida/v0.1-desde-cero`, último commit `903cdf6` («Auditoría v4: H30 en la hoja de ruta») |
| Solicitudes de integración | PR #3 `geovida/v0.1-desde-cero` → `main`, abierta, sin fusionar (no se toca) |
| Copia local | Carpeta de trabajo sin git. Los cambios de V5 y V6 **no están en GitHub**: los sube el autor |
| Módulos | **75** en `src/geovida/` (71 antes de V6, más `series`, `ontology`, `anatomy`, `coverage`, `passport`; menos ninguno) |
| Pruebas | **1174 superadas, 32 omitidas** en la suite completa local antes de V6; las nuevas de V6 se suman en §8 |
| Dependencias | Las de `pyproject.toml`. **V6 no añade ninguna** |
| Resultados de referencia | Sin cambios: ningún estudio cerrado se ha vuelto a ejecutar ni modificado |

**Inventario:** `docs/INVENTARIO_MODULOS.md`, generado por `scripts/inventory.py` con una regla explícita y probado por `tests/test_inventory.py`:

| Estado | Módulos |
|---|---|
| Implementado y probado | 49 |
| Contrastado con referencia independiente | 4 |
| Validado con datos sintéticos | 8 |
| Evaluado con datos biológicos | 6 |
| Evaluado con datos humanos públicos | 4 |
| Exploratorio | 2 |
| Bloqueado por falta de datos o evidencia | 2 |

Todos los módulos tienen al menos una prueba que los importa.

## 2. Arquitectura del motor (capas del Mandato §18 y dónde están)

| Capa | Módulos |
|---|---|
| Ingesta y metadatos | `realdata`, `calibcheck`, `minc`, `manifest`, `provenance`, `h29.read_mha` |
| Preprocesamiento y segmentación | `segment`, `twod`, `imaging`, `h19`/`h23` (redes por estudio) |
| Morfometría | `measure`, `twod`, `biometry`, `landmarks`, `reference` |
| Topología | `topology`, `topomargin` |
| Multiescala | `scaleaxis` |
| Temporal | `traj4d`, `growth`, `trajectory`, **`series`** |
| Incertidumbre y certificación | `certificate`, `domain`, `chainguard`, `h27`–`h30` |
| Estadística | `agreement`, `analysis`, `atlas_effect`, `p3` |
| Desarrollo biológico | `atlas`, **`ontology`**, **`anatomy`**, **`coverage`** |
| Trazabilidad | `provenance`, `demo_runs`, **`passport`** |
| Interfaz de ejecución | `cli`, `geovida_api` (paquete aparte) |

Los módulos de estudio (`h3` … `h30`, `p3`, `onto_map`) siguen en `geovida/`. No se ha hecho la reorganización hacia
un espacio de estudios: exigiría pruebas de equivalencia de imports y de resultados, y no aporta nada a la ciencia
de esta fase.

## 3. Matriz de formatos

| Formato | Estado | Dónde |
|---|---|---|
| NIfTI | Implementado y probado (unidades, espaciado y orientación comprobados por `calibcheck`) | `realdata.load_volume` |
| MINC | Implementado y probado | `minc` |
| MHA (MetaImage) | Implementado, lector propio | `h29.read_mha` |
| PNG / JPEG (2D) | Implementado, con Pillow; la escala viene aparte (CSV o barra impresa) | `h27`, `real2d`, `colorbar` |
| NRRD (`.nrrd`, `.nhdr`) y MetaImage (`.mha`, `.mhd`) | **Contrastado con referencia independiente** (SimpleITK: mismo volumen, vóxel, origen y dirección; 34 pruebas). Las unidades no se suponen: sin ellas, la comprobación de cabeceras exige una declaración citada. Integrado en `realdata.load_volume` y `calibcheck.read_header` | `formats` |
| DICOM, OME-TIFF, Zarr, HDF5 | **No implementados.** No se declara compatibilidad. Se añadirán cuando un conjunto autorizado lo necesite, cada uno con pruebas de unidades, orientación y espaciado | — |

## 4. Fase 2: arquitectura del desarrollo biológico (hecha)

- **`geovida.ontology`:** Carnegie (23 estadios, desde `geovida.atlas`), Theiler (TS1–TS28, **sin edades**: no hay
  fuente verificada en el repositorio) y Kimmel (periodos en horas post fecundación, marcados [PV]). Convenciones temporales explícitas.
  - Rechaza un sistema de estadios de otra especie y la notación E del ratón aplicada a humanos.
  - Se niega a comparar especies sin una homología documentada.
- **`geovida.anatomy`:** catálogo jerárquico de 29 estructuras (organismo → región → sistema → órgano → subestructura → segmentación local), con validación de la jerarquía.
  - Estados de observación: observado, no observable, no evaluable, no segmentado, ausente según anotación experta.
  - «No ver» exige un motivo y nunca equivale a «faltar».
- **`geovida.coverage`** → `docs/COBERTURA_BIOLOGICA.md`: 11 filas, **5 sin datos**. La cobertura humana es solo
  ecografía fetal 2D. La de embriones es de ratón: ecografía 3D E10–E14.5 con cuerpo y ventrículos, y micro-TC E15.5/E18.5 con landmarks craneales. Pez cebra: nada.

## 5. Fase 4: GEOVIDA-TRACE (inicio)

| Propuesta | Estado |
|---|---|
| A. Pasaporte morfométrico | **Implementado y probado** (`geovida.passport`, `tests/test_passport.py`). Seudónimo derivado de la huella del archivo, sin datos personales ni rutas locales. Medidas y topología por estructura. La incertidumbre y la certificación declaran «no estimada» o «sin certificado» cuando no existen. Primeros 4 pasaportes reales (Qiu 2021, E11–E14, cuerpo y ventrículos) en `results/demo/passports.json`, solo en local |
| B. Certificado por estructura y estadio | **Preregistro en borrador**: `docs/trace/PREREGISTRO_TRACE_B_BORRADOR.md`. No se ha abierto ningún dato de prueba. Faltan la aprobación del autor y las decisiones D-1 a D-4 |
| C. Variabilidad técnica frente a biológica | Ya existe la línea MORPHO-TRACE (P3, QC-LM, MT-A, MT-C; MT-D bloqueado). Para separar estadio, espécimen, segmentador y resolución en ecografía 3D hacen falta varias segmentaciones por espécimen, que hoy no existen: **bloqueado por falta de datos** |
| D. Perfil morfo-topológico | Propuesto. El pasaporte es su soporte de datos. Antes hay que fijar reglas de homología entre estadios |

**Hallazgo exploratorio que motiva B** (4 embriones, partición de entrenamiento, no confirmatorio):
- La topología de las máscaras manuales del cuerpo depende mucho de la adyacencia. En E12 hay 60 componentes con 26/6 y 136 con 6/26; en E13, 4 y 30.
- El volumen se comporta de forma estable.
- Los ventrículos miden 3,0, 4,0, 2,5 y 2,9 mm³ en E11–E14; con un embrión por estadio, esa serie no permite concluir nada sobre el desarrollo.

## 6. Lo que no se hizo y por qué

| Pedido | Situación |
|---|---|
| Segmentación multiórgano | Solo hay dos estructuras segmentadas en un conjunto (Qiu 2021). MEMOS (E15.5, 50 estructuras) tiene pesos sin licencia declarada: solo uso local, y no se ha ejecutado |
| Revisión sistemática nueva (§6.6) | No se hizo en esta sesión. Existen R1–R4 (30 nov) y la revisión de MORPHO-TRACE. Queda como D-1 del preregistro |
| Lectores DICOM, NRRD, OME-TIFF, Zarr, HDF5 | No implementados (§3) |
| Registro deformable y correspondencia anatómica entre estadios (§9.3) | No iniciado. MT-A ya mostró que el registro de atlas no superó a la identidad en micro-TC |
| nnU-Net como referencia (§13) | No instalado; instalarlo es una descarga que decide el autor |
| Datos de pez cebra | Ninguno |

## 7. Hoja de ruta (en orden)

1. Subir a GitHub los cambios de V5 y V6 (autor) y comprobar la integración continua.
2. Aprobar o corregir el preregistro TRACE-B y cerrar D-1 a D-4; después, G0 solo en `nii_train`.
3. Lector NRRD u OME-TIFF solo si el siguiente conjunto autorizado lo necesita.
4. Evaluar un conjunto multiórgano con licencia compatible (micro-TC de ratón con segmentaciones publicadas) para la Fase 3.
5. Propuesta D, cuando haya reglas de homología documentadas.

## 8. Pruebas de V6

Nuevas:
- `tests/test_inventory.py`
- `tests/test_ontology_anatomy_coverage.py`
- `tests/test_passport.py`

**Suite completa al cerrar la fase (1 dic 2026): 1192 superadas, 1 fallida y 32 omitidas.**
- **La fallida:** `test_portal_v2::test_demo_runs_when_present_carry_attribution_and_record` esperaba recursos de dibujo para cada ejecución 3D, y las de los ventrículos del pasaporte no los tienen.
- **Corrección:** se hizo explícita la excepción en la prueba y se repitieron los cuatro archivos afectados: 38 superadas.

## 9. Preparación para la web

El contrato entre el motor y la web es el registro de ejecución (`demo_runs.run`) y, para especímenes, el pasaporte.
La API local (`geovida_api`) ya sirve los dos primeros a la interfaz. La web queda en pausa, según el Mandato V6.0.

## 10. Continuación (1 dic 2026, tarde): TRACE-B

- **D-1 hecha en PubMed** (`docs/trace/BUSQUEDA_D1_2026-12-01.md`). Nueve consultas registradas.
  - El control de calidad por estructura ya existe (Roy 2019, Gourine 2026).
  - La contribución posible se reduce a comparar la calibración global con la calibración por estructura, con abstención y guardia.
  - Hallazgo útil para 4D: Aristizábal et al. 2023 publicaron ecografía 3D **longitudinal** de embriones de ratón E11.5–E14.5.
- **Error de diseño corregido.** El borrador proponía abrir `nii_test` de Qiu 2021 como prueba nueva, pero ya se usó en H20 (cuerpo) y en H25 (ventrículos); `nii_train`, con `nii_hard`, se usó en H19, H20 y H23. El borrador lo declara en su §0 y abre la decisión D-5:
  - A: datos nuevos;
  - B: exploratorio con validación cruzada por embrión;
  - C: otro conjunto.
- **`geovida.trace_b`**, código de análisis independiente del conjunto, con 7 pruebas sintéticas:
  - pliegues por embrión;
  - umbrales de máxima cobertura con riesgo objetivo;
  - comparación global frente a por estructura con bootstrap emparejado por embrión;
  - AURC.
- **Riesgo encontrado en simulación.** Si las estructuras se comportan igual, calibrar por estructura sale algo peor (IC −3,3 a −0,02 puntos), porque cada estructura se ajusta con la mitad de los casos. Abre la decisión D-6: simulación de potencia.
- **No se abrió ningún dato.** TRACE-B sigue en borrador, pendiente de las decisiones D-2 a D-6.
## 11. TRACE-B exploratorio, hecho (opción B, decidida por el autor el 1 dic 2026)

- Datos: 145 medidas de 92 embriones, reutilizando las filas de H20 (cuerpo) y H25 (ventrículos). No se volvió a ejecutar ninguna red. Protocolo escrito antes del análisis: `docs/trace/PROTOCOLO_TRACE_B_EXPLORATORIO.md`.
- Resultado principal: calibrar por estructura da un fallo entre verdes del 6,3 %, frente al 8,9 % global (diferencia de 2,7 puntos, IC 0,2 a 6,2), y 64 verdes frente a 56.
- Lectura: la dirección es estable en las 4 semillas, pero la significación es inestable (con 2 de las 3 semillas de sensibilidad el IC incluye 0). El efecto descansa en muy pocos casos de ventrículos (3 frente a 7 verdes).
- Informe: `docs/trace/RESULTADOS_TRACE_B_EXPLORATORIO.md`. Siguiente paso propuesto: datos nuevos (opción A) con un tamaño fijado por potencia (D-6).
## 12. Continuación (1 dic 2026, noche): lectores y métricas

- **`geovida.formats`**: lectores NRRD y MetaImage sin dependencias nuevas, integrados en la lectura y en la comprobación de cabeceras sin cambiar el comportamiento con NIfTI ni con MINC.
  - Contrastados con SimpleITK (`tests/test_formats.py`, 34 pruebas): tres tipos de dato, con y sin compresión, cabecera con datos separados y una dirección que no es la identidad.
  - Rechazan con un mensaje claro: codificaciones no admitidas, unidades mezcladas, datos incompletos, volúmenes 4D y archivos de datos fuera de la carpeta de la cabecera.
- **`geovida.metrics`**: Brier, ECE con probabilidades, AUPRC, matriz de confusión y curva riesgo-cobertura (6 pruebas con valores calculados a mano). Lo que ya existía no se duplicó.
- **`docs/METRICAS.md`**: mapa de cada métrica del Mandato §14.1 con su función y su prueba. La variabilidad intra e interobservador sigue pendiente por falta de anotaciones repetidas.
- **Suite completa: 1243 superadas, 32 omitidas.**
## 13. Continuación: control de máscaras de referencia y CLI

- **`geovida.maskqc`**: describe sin modificar la máscara sus componentes (adyacencia 26 y 6), las piezas diminutas y los números de Betti con las dos convenciones. 5 pruebas.
- **Auditoría de las 451 máscaras manuales de Qiu 2021** (`docs/maskqc/RESULTADOS_QIU_MASCARAS.md`):
  - 48 rechazadas por la comprobación de cabeceras, todas de cuerpo.
  - Cuerpo: solo el 10 % tiene la misma topología con las dos adyacencias (mediana de β₁ = 7). **Su topología fina no sirve como verdad.** β₀ queda en una pieza en el 81 % tras descartar piezas diminutas.
  - Ventrículos: desde E12, la mediana es de 3 piezas grandes.
- **CLI:** `geovida measure` (par imagen–máscara → registro trazable con volumen, superficie, Betti y control de máscara; código de salida 2 si las cabeceras no pasan) y `geovida maskqc`. 3 pruebas.
- **Suite completa: 1251 superadas, 32 omitidas.**
## 14. Continuación: estabilidad 5D por estructura

- **`scaleaxis.mask_scale_profile`** (función nueva; las anteriores no cambian): volumen, superficie y Betti de una máscara a ×1, ×2 y ×4. 3 pruebas.
  - Bola grande: estable.
  - Cáscara fina: pierde la cavidad aunque el volumen solo cambia un 5,7 %. **Un volumen estable no garantiza una topología estable.**
- **Auditoría 5D de 403 máscaras de Qiu 2021** (`docs/scale5d/RESULTADOS_QIU_ESCALA.md`):
  - el volumen del cuerpo converge (deriva mediana 1,1 % a ×2);
  - el de los ventrículos solo aproximadamente (≈ 5 %, p90 10,5 % a ×4, y empeora con el estadio);
  - la superficie de los ventrículos no converge;
  - la topología del cuerpo casi nunca se conserva al engrosar.
- **Consecuencia:** las estructuras difieren en estabilidad de escala, lo que da una base física a TRACE-B, y τ = 5 % en volumen de ventrículos estaría en el orden de la incertidumbre de escala de la propia referencia.
## 15. Continuación (2 dic 2026): perfiles morfo-topológicos (propuesta D)

- **`geovida.profile`** (6 pruebas): da las medidas por estructura con su fiabilidad, según reglas fijas.
  - Volumen y superficie: deriva ×2 ≤ τ/2.
  - Topología: estable con las dos adyacencias y al engrosar.
  - Cocientes: solo con volúmenes fiables.
  - Comparación de perfiles: solo dentro de la especie y por identificador del catálogo anatómico.
- **231 perfiles de Qiu 2021**, con genotipo En1: 36 mutantes, 192 controles y 3 desconocidos. El genotipo sale de `mutant_classification.zip`, dentro del archivo ya descargado.
  - Fiable: volumen del cuerpo 100 %, volumen de los ventrículos 69 %, superficie de los ventrículos 0 %, topología del cuerpo 4 %.
  - En los controles, el volumen del cuerpo crece unas 6 veces entre E10 y E14, pero el de los ventrículos no crece. Queda como **pregunta abierta** (anotación, selección o biología), no como hallazgo.
  - Mutantes frente a controles: no se compara.
- Informe: `docs/trace/RESULTADOS_PERFILES_QIU.md`.

## 16. Continuación (3 dic 2026): volumen ventricular frente a la literatura

- **Selección descartada como explicación principal.** Con todos los volúmenes de ventrículos de controles, fiables o no, la curva por estadio tiene la misma forma: 2,30, 3,43, 3,26, 3,05 y 2,43 mm³ de E10 a E14.
- **La literatura describe la misma forma.** Aristizábal et al. 2013 (doi:10.1016/j.ultrasmedbio.2013.06.015) da un máximo en E11.5 y una vuelta hacia el valor de E10.5 en E14.5. Aristizábal et al. 2023 (doi:10.1016/j.ultrasmedbio.2022.09.008) mantiene la tendencia y no encuentra diferencias de volumen entre En1-ko y controles.
- **Alcance.** Contraste a posteriori y solo de forma. Las fuentes no son independientes (mismo grupo), así que la anotación sigue abierta como explicación. Informe: `docs/trace/CONTRASTE_VENTRICULOS_LITERATURA.md`.
- **Consecuencia para un futuro preregistro de D.** Comparar volúmenes entre mutantes y controles tiene poca promesa. Medir la forma del sistema ventricular (por ejemplo, la conectividad del acueducto) es mejor candidata, aunque la topología de los ventrículos solo es fiable en el 19 % de los perfiles a esta resolución.

## 17. Continuación (3 dic 2026): preregistro TRACE-D en borrador

- **`geovida.trace_d`** (11 pruebas sintéticas). Incluye la AUC estratificada por estadio, que evita el efecto Simpson, la permutación dentro del estrato, el bootstrap y una regla de decisión fija que nunca dice «iguales».
- **`scripts/run_trace_d.py`.** Con `counts` solo da recuentos. `run` se niega si el protocolo no está APROBADO, si el SHA-256 no coincide o si los resultados ya existen.
- **Protocolo.** `docs/trace/PREREGISTRO_TRACE_D_BORRADOR.md`: fracción del volumen ventricular en la pieza mayor, mutantes En1 frente a controles en E12–E13 (22 frente a 107), bilateral, AUC detectable ≈ 0,68.
  - β₀ se descarta antes de mirar, porque está en el techo.
  - El volumen queda como nulo predicho por la literatura.
- **No ejecutado.** Está pendiente de las decisiones D-1…D-3 del autor. Ninguna medida se ha mirado por genotipo.

## 18. Continuación (3 dic 2026): TRACE-D, revisión y versión 2

- **Revisión de la versión 1, pedida por el autor.** Se hizo solo con nombres de archivo y genotipo. Encontró:
  - anotación no ciega: 11 de 22 mutantes con «Mut» en el nombre, ningún control;
  - repeticiones del mismo embrión y un archivo idéntico en E12 y E12.5;
  - exteriorizados desiguales: 4/18 frente a 10/106;
  - falta de control de escala de la medida.
- **Corrección dentro de la revisión.** Los volúmenes en útero y exteriorizados con el mismo número no son el mismo embrión: sus genotipos difieren. El modo pasa a formar parte de la identidad.
- **`geovida.trace_d`, versión 2** (16 pruebas sintéticas): lectura de nombres, regla de embrión, fracción de la pieza mayor, deriva al engrosar ×2 y puerta G0.
- **`run_trace_d.py`.** El orden fijo es aprobar → `g0` → `run`. `run` exige G0 con el mismo SHA-256 y, si G0 no pasa, registra «no evaluable» sin calcular nada.
- **Protocolo v2.** 18 mutantes frente a 106 controles; AUC detectable ≈ 0,69. Interpretación limitada de antemano: un positivo es una diferencia en las máscaras, compatible con el fenotipo o con la anotación.
- **No ejecutado.** Pendiente de las decisiones D-1…D-3. Ninguna medida mirada por genotipo.

## 19. TRACE-D ejecutado (3 dic 2026, aprobado por el autor)

- **Protocolo.** Versión 2 aprobada; SHA-256 `fc2dfbc9…e5b9`, anotado antes de G0 en `docs/trace/PREREGISTRO_TRACE_D_SHA256.txt`.
- **G0 de escala, sin genotipo: superada.** Mediana de la deriva 0,25 %, 124 máscaras.
- **Primaria: no concluyente.** Fracción en la pieza mayor, 18 mutantes frente a 106 controles: AUC 0,641 (IC 0,501–0,779), p = 0,066.
- **Frágil.** La sensibilidad por sesión da «difiere» (AUC 0,670, p = 0,045). La regla obliga a calificarla así y no se convierte en hallazgo.
- **Dirección y nulo predicho.** La dirección es la misma en todos los análisis, y el nulo predicho del volumen se cumple (AUC 0,52, p = 0,77). Sin interpretación anatómica, porque la anotación no fue ciega.
- **Inventario.** `trace_d` pasa a «Evaluado con datos biológicos». Informe: `docs/trace/RESULTADOS_TRACE_D.md`.

## 20. Perfiles multiórgano de MusMorph E15.5 (3 dic 2026)

- **Datos.** 80 especímenes E15.5 ya descargados: todos *Wildtype* (control), C57BL/6N, 40 machos y 40 hembras. Ninguna descarga nueva y ninguna comparación de grupos.
- **Mapa de etiquetas.** `geovida.komp2` asigna los códigos KOMP2 a 12 estructuras del catálogo, con los nombres de `KOMP2.ctbl` (SlicerMEMOS, BSD-2). Las etiquetas dudosas quedan declaradas en `AMBIGUOUS`: la 23 y los ventrículos 18/19.
- **Perfiles.** `profile` gana los campos `modalidad` y `origen_etiquetas`. Con etiquetas propagadas por un atlas, la topología nunca es fiable, y `comparable` rechaza mezclar modalidades u orígenes de etiquetas.
- **Resultado descriptivo.**
  - El volumen es fiable en 10 de 12 estructuras; no lo es en el eje vertebral (3 %) ni del todo en el recto (56 %).
  - La superficie solo es fiable en órganos compactos.
  - Entre el 83 % y el 93 % de las piezas son islas diminutas del registro, pero suman menos del 3 % del volumen (5 % en las suprarrenales).
  - La variación entre controles va de un CV de 0,17 a 0,44.
- **Sensibilidad.** Con la etiqueta 23, los ventrículos cerebrales aumentan un 55 % y la pieza mayor pasa del 39 % al 74 %. Es compatible con que la 23 sea una cavidad, pero no lo verifica: la 23 sigue como ambigua.
- **Cobertura e inventario.** La fila multiórgano de MusMorph pasa a «Medido por el proyecto», con sus límites, y `komp2` entra en el inventario. Informe: `docs/trace/RESULTADOS_PERFILES_MUSMORPH.md`.

## 21. Continuación (3 dic 2026): potencia de TRACE-B (D-6) y planificación de volúmenes

- **`geovida.trace_b_power`** (6 pruebas). Simula el estudio confirmatorio de H-B1 con la regla del borrador.
  - Escenarios con un modelo calibrado al piloto, nulos, y remuestreo de los casos reales del piloto con su propio nulo.
  - El bootstrap vectorizado da el mismo estimador que `trace_b.compare`.
- **Resultado D-6.**
  - En el escenario más favorable, la potencia es del 34 % con 300 embriones nuevos, y el 28 % de los estudios quedan no evaluables porque el certificado global apenas da verdes.
  - Con la señal de los ventrículos en otra escala, no hay ventaja.
  - Los nulos paramétricos se quedan en un máximo del 5,0 % de «apoyada».
  - El nulo del remuestreo llega al 17 %, porque los embriones repetidos estrechan el IC. Por eso el remuestreo se declara inválido para estimar la potencia; no se corrige a posteriori.
- **Propuesta (decide el autor).** No pedir datos nuevos para TRACE-B con este diseño; primero, señales que anticipen el error de los ventrículos. Informe: `docs/trace/POTENCIA_TRACE_B_D6.md`.
- **`geovida.samplesize`** (5 pruebas, una de potencia simulada). Calcula el cambio de volumen detectable y los mutantes necesarios a partir del CV medido entre controles.
  - Con 16 mutantes frente a 80 controles de MusMorph, el cambio detectable va de +14 % (ventrículos cerebrales) a +38 % (vejiga).
  - Recomendación: un solo órgano primario por estudio. Informe: §8 de `docs/trace/RESULTADOS_PERFILES_MUSMORPH.md`.
- **Error propio detectado por las pruebas.** La primera versión de `n_required` invertía la desigualdad; se corrigió antes de usarla.

## 22. Rediseño de las señales de ventrículos (3 dic 2026, aprobado por el autor tras D-6)

- **Protocolo escrito antes de calcular** (`docs/trace/PROTOCOLO_SENALES_VENTRICULOS.md`): 8 señales en una lista cerrada, con una hipótesis física (error relativo ≈ δ·A/V) y una regla de criba fijada de antemano.
- **`geovida.vent_signals`** (6 pruebas): las señales, la AUROC, el bootstrap por embrión, un modelo logístico con validación cruzada por embrión y `relative_floor`.
- **Resultado (exploratorio, 74 casos ya usados): ninguna señal nueva pasa la criba.**
  - La mejor es S4, geometría · (½ + b_flip): AURC 0,281 frente a 0,340 de s_flip, con un IC de la diferencia hasta +0,008.
  - La geometría sola no informa.
  - El modelo combinado sale peor que el azar fuera de pliegue.
- **Causa (descriptiva, a posteriori).** 24 de 31 fallos (77 %) equivalen a menos de medio vóxel de borde: la tolerancia del 10 % pide unos 0,2 vóxeles de exactitud en ventrículos.
- **Propuesta.** Una versión nueva de TRACE-B con el fallo en unidades de borde (e_b > 0,5, regla de H24) y datos no usados; antes, rehacer D-6 con esa definición. Informe: `docs/trace/RESULTADOS_SENALES_VENTRICULOS.md`.

## 23. D-6 v2: potencia con el fallo en unidades de borde (3 dic 2026, pedida por el autor)

- **Plan fijado antes de calcular** (`POTENCIA_TRACE_B_D6.md` §7). Las superficies del cuerpo se calcularon sobre las máscaras manuales, con A_M ≈ A_R como aproximación declarada. El remuestreo queda excluido.
- **El piloto con e_b > 0,5 invierte los papeles.**
  - Cuerpo: falla en el 36,6 % y sus señales apenas lo anticipan (AURC/azar 0,88).
  - Ventrículos: falla en el 9,5 % y sus señales lo anticipan (0,37–0,43).
- **Potencia.** Como máximo el 36 % con 300 embriones nuevos; el nulo, como máximo un 1 % de «apoyada».
- **Propuesta (decide el autor).** Archivar TRACE-B como no factible con los datos y señales actuales. Queda como resultado metodológico: la comparación global frente a por estructura depende de la definición de fallo antes que de la calibración. Para reabrirlo haría falta un segmentador o unas señales mejores para el cuerpo, no más embriones.
- **Código.** `scripts/run_trace_b_power_eb.py`, que reutiliza `trace_b_power` y `h24.area_voxels`.

## 24. TRACE-B archivado (3 dic 2026, decisión del autor: «Sí, archivar»)

- **Estado.** No factible con los datos y señales actuales. No se pidieron datos externos ni se ejecutó ningún confirmatorio, y H-B1 queda **sin evaluar**.
- **Registro.** Cabecera de archivo en `PREREGISTRO_TRACE_B_BORRADOR.md` (el resto se conserva) y fila nueva en `docs/clinico/TRAZABILIDAD.md`.
- **Qué queda.**
  - El resultado metodológico: la comparación global frente a por estructura depende de la definición de fallo.
  - El suelo de discretización `relative_floor`.
  - Las herramientas probadas `trace_b`, `trace_b_power` y `samplesize`.
- **Para reabrirlo.** Hace falta un segmentador de cuerpo con error de borde por debajo de medio vóxel, o señales que anticipen su fallo.
- **Línea D.** La innovación principal sigue viva por la vía humana 2D: H27, H28 y H30 apoyadas, H29 como prueba de estrés. TRACE-B era su extensión a varias estructuras en 3D de ratón.

## 25. H31 aprobado, puerta D superada y congelado (3 dic 2026)

- **Aprobación.** El autor aprobó el borrador tal como estaba escrito y la descarga de la opción A (234 casos de ACOUSLIC-AI no usados).
- **`geovida.h31`** (6 pruebas, una del descargador por rangos sobre un zip local).
- **Umbral.** t = percentil 5 de rim_ratio en las cabezas de ajuste de HC18 = 1,128.
- **Puerta D**, sobre datos ya usados: retención del 94,4 % de las verdes de cabeza y retirada del 65,9 % de las de abdomen. **Superada.**
- **Elegibles.** 234 casos, 425 imágenes anotadas, sin compartir sujeto con H29. El zip de Zenodo los contiene todos (29,6 GB; solo se leyó el directorio central).
- **Congelado.** `29c6a9f8…ceae`, anotado en el preregistro §9.
- **Pendiente.** Subida del autor → descarga → cabeceras → prueba única.

## 26. H31 publicado antes de la descarga; privacidad del correo (4 dic 2026)

- **Publicación.** Commit `0297600` en `geovida/v0.1-desde-cero`: preregistro de H31 con la huella del congelado, código, pruebas y el trabajo pendiente desde el 1 dic (92 archivos). Se comprobó archivo por archivo, por huella de git, que GitHub coincide con la copia local.
  - Fuera a propósito: el PDF del manuscrito, `egg-info` (generado) y las presentaciones de `docs/exposicion/` (3–5 MB cada una).
  - Batería completa antes de subir: 1305 pruebas correctas, 32 omitidas.
- **Herramienta.** Git for Windows 2.56.1 (instalador oficial, firma comprobada). Los commits usan el correo anónimo de GitHub. El inicio de sesión lo hizo el autor.
- **Descarga de H31 en marcha** después de publicar, como fija el preregistro. Unos 5 minutos por caso, unas 20 horas para los 234; los primeros casos pasaron el CRC32.
- **Privacidad.** El correo personal del autor estaba publicado en `manuscript_tuson.tex`, en la carta de presentación y en la lista de envío, en contra de la decisión del 1 dic. Se sustituyó por un campo pendiente (commit `487bbe5`) y se añadió `tests/test_privacy_no_email.py`, que falla si vuelve a aparecer un correo de webmail en un texto versionado.
  - **Límite:** el correo sigue en el historial antiguo del repositorio. Borrarlo de ahí exigiría reescribir la historia de la rama, y eso lo decide el autor.
  - El PDF local del manuscrito también lo contiene; hay que regenerarlo antes de cualquier envío.

## 27. H31: descarga completa y medida única (5 dic 2026)

- **Descarga:** 234 de 234 casos, cada uno con su CRC32 comprobado. El 4 dic se abrió por error una segunda descarga en paralelo; dañó el archivo parcial del caso 149, que no llegó a darse por bueno (falló al descomprimir, antes del CRC). Se borró ese parcial y se volvió a bajar; pasó el CRC.
- **Cabeceras:** 234 archivos, ElementSpacing único (0,28). Solo tres claves fuera de la lista: `ITK_InputFilterName = MetaImageIO`, `ITK_original_direction = 1 0 0 0 1 0 0 0 1` e `ITK_original_spacing = 1 1 1`, las mismas que documentó el preregistro de H29; ningún campo de identificación.
- **Medida única:** huella del congelado comprobada (`29c6a9f8…`), `run_h31.py test` ejecutado una vez, sin casos que falten. **H31a apoyada** (6 de 425 verdes, 1,4 %, IC 0,5–2,6 %); **H31b no apoyada** (cociente 0,35, IC 0,12–0,60).
- **Informe:** `docs/h31/RESULTADOS_H31.md`, generado por `scripts/report_h31.py` (publicado antes de la medida) sin editar a mano. Se añadió una sección 8 fechada después de ver los números: la guardia de H27 también cumpliría H31a en estos datos (4,0 %), así que H31a sola no prueba aporte de la guardia nueva.
- **Sin cambios después de ver el resultado:** ni el umbral, ni el código congelado, ni los criterios. El resultado negativo de H31b se informa igual que el positivo.

## 28. H32: borrador, aprobación, G0 y cierre sin medir (5 dic 2026)

- **Borrador** (commit `b25042a`) con las dos primarias comparadas con la guardia de H27, como pedía la lección de
  H30a y H31a. **Aprobado por el autor** con el paso 1 de la descarga («Aprobar y paso 1»).
- **G0 sin imágenes:** artículo (PubMed Central), `Readme.txt` y, de los zip de Zenodo, solo el directorio central y los
  CSV de píxel. El conjunto es HC18 (999, ya usado en H27) más FETAL_PLANES_DB; 1562 de 1565 cortes transtalámicos ya
  se usaron en H28, H30 y la puerta D de H31. El píxel estimado por los autores se aparta de la calibración de
  Multicentre (mediana +3,5 %).
- **Cierre:** H32b no evaluable; H32a no puede responder la pregunta aprobada. El autor no contestó a la decisión D-4
  («continúa con el desarrollo») y se aplicó el texto aprobado: **no evaluable por diseño**, sin enmienda y sin
  descargar imágenes. Una enmienda sigue siendo posible si el autor la pide.
- **Consecuencia para la línea D:** sin datos públicos nuevos, la guardia no puede volver a probarse en humanos.

## 29. Manuscrito v1.0-draft con la ecografía humana (5 dic 2026)

- **Motivo.** La v0.9 (29 nov) no se envió, porque falta el correo del proyecto. Su límite principal era «un conjunto,
  un equipo, una especie, y la separación sin demostrar». H27 y H28 responden a las dos cosas: el protocolo se trasladó
  sin cambios de fondo a la ecografía 2D humana, y en la réplica externa (H28d) la luz separó aciertos de fallos.
  `RESULTADOS_H27.md` §5 preveía usarlo «como trabajo aparte o en una revisión»; esta es una revisión antes del envío.
- **Cambios en `manuscript_tuson.tex`:** secciones III-F (H27, H28, tabla III) y III-G (H29, H31 y la lección del
  comparador, nuevo ítem P de la tabla I); título, resumen (248 palabras), segundo Highlight (161 caracteres), palabras
  clave, introducción, discusión, conclusión y declaraciones de datos y ética; 4 referencias nuevas, comprobadas en
  Crossref (van den Heuvel 2018, Di Vece 2026, Burgos-Artizzu 2020, Sappia 2025). La fecha de envío vuelve a «TO BE
  COMPLETED».
- **Comprobaciones:** cada cifra nueva se buscó en su documento de resultados (todas presentes) y está en
  `docs/REVIEWERS_GUIDE_EN.md`. Llaves y entornos equilibrados, ninguna referencia o cita sin destino, orden IEEE de
  citas correcto. **No se compiló** (no hay tectonic en este equipo).
- **Actualizados también:** la carta de presentación y la lista de envío. `MANUSCRIPT_MC_EN.md` sigue en la v0.3 y no
  se ha sincronizado.
- **Decisión del autor:** revisar la v1.0 antes de enviar; la v0.9 (solo ratón) está en el historial de git.

