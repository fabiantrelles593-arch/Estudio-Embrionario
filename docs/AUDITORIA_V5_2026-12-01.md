# Auditoría V5 de continuidad (1 dic 2026): motor, 5D, innovación, API y primer incremento

> Respuesta a las órdenes «V4.1 — Scientific Software Continuation» y «V5.0 — Complete Website Transformation».
> Comprobado sobre la copia local de `geovida/v0.1-desde-cero` (último commit remoto: `903cdf6`, «Auditoría v4: H30
> en la hoja de ruta»). **Regla:** cada afirmación cita un archivo o una ejecución; lo no comprobado se marca [PV].

## 1. Inventario

| # | Elemento | Estado comprobado |
|---|---|---|
| 1 | Módulos funcionales | 71 módulos en `src/geovida/` (lista en el portal, vista Software de v1). Núcleo: `twod`, `measure`, `topology`, `topomargin`, `certificate`, `domain`, `chainguard`, `scaleaxis`, `traj4d`, `realdata`, `calibcheck`, `contentcheck`, `agreement`, `atlas`, `provenance`, `h27`–`h30` |
| 2 | Parcialmente funcionales | `real2d` (piloto n = 1), `traj4d`/`growth` (solo simulación), `manual_landmarks` (MT-D sin anotar), `printchain`/`print_measure` (simulación; la imagen real queda fuera del soporte, H16) |
| 3 | Pruebas existentes | 102 archivos `tests/test_*.py` (100 + `test_portal_v2.py` + `test_demo_runs.py`) |
| 4 | Pruebas ejecutadas | Suite completa local el 1 dic: todas pasan (las omitidas lo están por falta de datos locales); resultado en §8 |
| 5 | Resultados científicos | Matriz `docs/clinico/TRAZABILIDAD.md`: 54 filas; H27–H30 cerrados el 30 nov–1 dic |
| 6 | Comparaciones independientes | P1/REF (`docs/COMPARACION_REFERENCIA.md`), `topomargin` frente a GUDHI, CAL-C frente a MEMOS (E3) |
| 7 | Datos biológicos locales | HC18 (999 imágenes + anotaciones), Qiu 2021 (693 archivos NIfTI), MusMorph (1088), MEMOS, Multicentre Fetal Biometry, ACOUSLIC-AI (60 casos) |
| 8 | Datos sintéticos | Fantomas 2D/3D (`phantoms`, `twod`), simulación 4D, eje de escala |
| 9 | Errores pendientes | Ver §3 |
| 10 | No existe todavía | API web, seguimiento longitudinal real, modelo contextual (ADR-007), asistente generativo, despliegue público, imágenes de pez cebra |

## 2. Estado de los motores

| Motor | Escalón alcanzado | Evidencia | Límite principal |
|---|---|---|---|
| 2D | Evaluado con datos biológicos | H27 (3/187 verdes fallan, 1,6 %, IC 0–3,7 %), H28 (4,4 %) | Una sola medida (HC) en ecografía fetal 2D; no es un embrión temprano |
| 3D | Comparado con referencia independiente | P1/REF, CAL-C | La referencia son otras implementaciones, no anatomía |
| 4D | Verificado con datos sintéticos | H2, H8 | Sin datos longitudinales reales; H17 espera datos |
| 5D (escala) | Verificado con datos sintéticos; **primera ejecución sobre una máscara real** (§5) | H10d; `motor5d.escala` del 1 dic | No hay estudio preregistrado con datos biológicos |
| Topología | Comparado con referencia independiente | GUDHI, recuento V − A + C | Sin estudio confirmatorio en estructuras embrionarias |
| Certificado | Evaluado con datos biológicos | H11/H12R (no evaluables: 0 verdes), H20, H25, H27–H30 | Varios diseños en ratón no superaron sus puertas |
| MORPHO-TRACE | Evaluado con datos biológicos, parcial | P3, QC-LM, MT-A (no evaluable), MT-C | MT-D en curso |

## 3. Correcciones prioritarias

1. **Subida pendiente.** Los archivos del portal v2 del 1 dic no están en GitHub (comprobado con la API: faltan los
   seis; `portal/catalogo.json` remoto sigue en `b162969`). Los sube el autor.
2. **Perímetro en la morfometría de demostración (corregido hoy).** El perímetro de skimage con vecindad de 8
   sobreestimaba un 25–27 % en discos y daba circularidades de 0,6 en cabezas casi elípticas. Se usa el de Crofton
   (`twod`), con error ≤ 1,6 %. Prueba: `tests/test_demo_runs.py`.
3. **Fin de línea.** Dos parches con Python dejaron CRLF en la plantilla del portal; normalizado. Recomendación: un
   `.gitattributes` con `* text=auto eol=lf` [decisión del autor].
4. **Etiquetas de estado.** El portal pasa a las etiquetas de V5.0 §15 (Disponible, Implementado y probado,
   Verificado con datos sintéticos, Evaluado con datos biológicos, Comparado con referencia independiente) y marca
   «Validación externa pendiente» en todos los motores, porque es cierto para todos.
5. **Correo de contacto.** Sigue sin publicarse: la orden lo condiciona a que su publicación sea «apropiada y
   supervisada», y el autor es menor de edad. Falta la confirmación de un adulto responsable.

## 4. Especificación 5D (canónica)

- **Decisión vigente:** ADR-007 (aceptado el 30 nov 2026). `README.md` (línea 194) y `docs/INFORME_DE_PROGRESO.md`
  (fila 7) ya dicen lo mismo: «5D» es un **eje de escala de medición**, no una dimensión biológica. El «contexto
  biológico» de documentos anteriores pasa a ser el **modelo contextual** de ADR-007, no iniciado. **No hay
  discrepancia abierta.**
- **Modelo:** 𝓜(x, y, z, t, s), con s = k ∈ {1, 2, 4} el factor de engrosamiento del vóxel nativo
  (`scaleaxis.block_mean` y umbral 0,5 sobre la máscara, o resegmentación a cada escala con `scale_observables`).
- **Observables por escala:** volumen, superficie (marching cubes), triple de Betti; derivas |ln(M_k / M_1)|; acuerdo
  del triple de Betti con la escala nativa.
- **Lectura:** una medida con deriva pequeña está convergida respecto al vóxel (condición necesaria, no suficiente).
- **Prototipo funcional:** `demo_runs.run_scale` (entrada: máscara y vóxel; salida: tabla por escala y registro),
  probado en una esfera sintética (deriva < 5 %, Betti constante) y ejecutado sobre la máscara de cuerpo de un
  embrión de ratón de Qiu 2021: **volumen convergido (deriva ≤ 1,5 %), superficie no (5,4 % y 15,5 %), topología no
  (β₁ 11 → 6 → 3; β₂ 1 → 0)**. Es una ejecución descriptiva, no un estudio.
- **Siguiente paso:** un preregistro con varios volúmenes reales, que fije de antemano qué deriva se considera
  convergencia y lo compare con un estimador de resolución mínima.

## 5. Primer incremento funcional probado

**Qué es:** `src/geovida/demo_runs.py` y `scripts/build_demo_runs.py`. Ejecutan funciones reales del motor sobre
muestras de demostración con licencia que permite mostrarlas y producen un **registro por ejecución** con
identificador, entrada (archivo, SHA-256, licencia, atribución), versión (paquete y huella de blob de cada módulo),
parámetros, resultado, estado, errores, hora, duración y procedencia.

| Ejecución | Datos | Funciones reales | Resultado |
|---|---|---|---|
| `motor2d.hc18` × 6 | HC18, partición de prueba de H27, 6 imágenes equiespaciadas | `h27.measure_case` (red congelada, 4 volteos), `guard_indices`, `inside`, `light`; morfometría | 5 verdes, 1 amarilla; reproduce **exactamente** los valores de H27 (HC, s_flip, s_fit, guardia) |
| `motor3d.qiu2021` | Primer volumen de `nii_test` con máscara de cuerpo | `realdata.load_pair` (calibcheck), `measure.measure_mask`, `topology` | 57,33 mm³; 104,3 mm²; β = (1, 11, 1) |
| `motor5d.escala` | La máscara anterior | `scaleaxis.block_mean`, `measure` | Ver §4 |

**Desviaciones declaradas:**
- La regla inicial (las 4 primeras imágenes) dio 4 amarillas, porque el principio del orden alfabético no
  representa la lista (21 amarillas de 208 en H27). Se cambió a 6 equiespaciadas. Ninguna regla mira la luz.
- El volumen de Qiu no declara unidades: `load_pair` lo rechazó (comportamiento correcto). Se pasa la declaración
  de H11 (`h11.QIU2021_UNITS`, vóxel de 50 µm según el artículo), que queda en el registro y como aviso.

**Integración en el portal:** el motor 2D muestra los paneles A–F de V5.0 §7.1 (original, región de interés,
segmentación, contorno frente a la anotación, medidas, fiabilidad) con datos de la ejecución. El motor 3D muestra la
malla, cortes axial, coronal y sagital por el centroide y las medidas. El motor 5D muestra la tabla por escala.
Cada bloque enseña su registro JSON y su atribución.

## 6. API de integración (diseño; no implementada)

- **Separación:** el motor sigue siendo el paquete `geovida`; la API es un paquete aparte (`geovida_api`) con
  FastAPI, que solo importa funciones del motor.
- **Ejecución:** cada llamada produce el mismo registro que `demo_runs.run`. El registro es el contrato.
- **Puntos de acceso:**
  - `GET /datasets`: el catálogo (`portal/catalogo.json`) con licencia.
  - `GET /demos`: muestras autorizadas para demostración (HC18 y Qiu 2021, CC BY 4.0).
  - `POST /runs {demo_id, module, params}`: ejecuta `run_2d_hc18`, `run_3d_volume` o `run_scale` y devuelve el registro.
  - `GET /runs/{id}`: devuelve un registro guardado.
  - `GET /runs/{id}/report`: devuelve el informe de una ejecución.
- **Fuera del primer lanzamiento:** no hay carga de archivos de visitantes. Las entradas son identificadores de
  muestras autorizadas, nunca imágenes subidas.
- **Seguridad y registro:** sin credenciales en el frontend. Límites de tiempo y de tamaño, errores controlados (el
  registro guarda el error y no lo oculta), y registros en JSON Lines.
- **Por qué no está hecha:** necesita alojamiento con Python y decidir proveedor, coste y responsable. El portal
  actual es estático y muestra ejecuciones reales precalculadas, con su registro.

## 7. Plan de innovación

- **Contribución candidata (línea D, ya en curso):** señales de fiabilidad derivadas de la física de la medida,
  calibradas contra verdad conocida, con una guardia que se abstiene fuera de dominio. H27–H30 la apoyan en
  ecografía 2D de cabeza. La novedad es la **combinación**: las piezas por separado son conocidas (búsquedas R1–R4).
- **Siguiente hipótesis falsable (propuesta, no preregistrada):** «El acuerdo entre escalas (5D) predice el error
  frente a la referencia mejor que s_flip en volúmenes 3D reales».
  - Datos: Qiu 2021, con la partición del autor.
  - Comparadores: s_flip y la entropía de la red.
  - Métrica: AUC riesgo-cobertura.
  - Preregistro antes de abrir la prueba.
- **No se reescribe nada:** ONTO-MAP (P4, negativo) y los no evaluables de H11, H12R, H18, H19, H23 y H24 se quedan
  como están.

## 8. Lo que se comprobó hoy

- `tests/test_demo_runs.py`: 11 pruebas, todas pasan. Verdad analítica de disco y elipse, invariancia de Hu, anillo,
  registro completo, fallos registrados, eje de escala en una esfera, cortes y malla.
- `tests/test_portal_v2.py`: pasa con y sin las ejecuciones locales (CI no tiene datos).
- Portal revisado en el navegador: paneles 2D con las 6 muestras, malla 3D, cortes, tabla 5D; sin errores en consola.

## 9. Imágenes aportadas en el chat el 1 dic

Seis imágenes: dos ilustraciones de un feto poligonal, un atlas 3D en colores con un logotipo institucional, una
micro-TC de ratón con barra de 5 mm, y capturas de dos programas clínicos comerciales (volumen renal y aorta de
adultos). **No se incorporan al portal**: su procedencia y su licencia no constan, y las dos capturas clínicas no
tienen relación con el desarrollo embrionario. Se usan como referencia de composición (paneles comparativos, tablas
junto a la imagen, superposición de segmentación). Si el autor tiene la fuente y la licencia de alguna, se
reevaluará.

## 10. Mandato maestro (1 dic 2026, tarde): laboratorio, API, 4D real y trazabilidad

**Arquitectura.** Tres capas separadas:
- **Motor:** el paquete `geovida`. Este mandato añade `series.py` y amplía `demo_runs.py`.
- **API:** `geovida_api`, sobre WSGI de la biblioteca estándar. Solo llama a funciones del motor y no acepta archivos.
- **Interfaz:** el portal estático que genera `scripts/portal_v2_build.py`.

| Pieza | Qué hace | Prueba |
|---|---|---|
| `geovida.series` | Series 4D con identidad del espécimen. Rechaza lo transversal presentado como longitudinal y la mezcla de especies o escalas de estadios | `tests/test_series.py` (10) |
| `demo_runs.run_stage_series` | Serie transversal real de ratón (Qiu 2021): un embrión distinto por estadio | `tests/test_demo_runs.py` |
| `geovida_api.app` | `/api/health`, `/api/capabilities`, `/api/demos`, `POST /api/runs`, `/api/runs/<id>` y `/report`. También sirve el portal | `tests/test_api.py` (13) |
| Portal, vista «Laboratorio» | Ocho pasos de la muestra al informe | Verificación en el navegador, ver abajo |
| `docs/portal/TRAZABILIDAD_PORTAL.md` | Matriz elemento de la interfaz → función → prueba → documento → estado | `tests/test_trazabilidad_portal.py` |

El laboratorio tiene dos modos:
- **En directo**, cuando lo sirve la API: el botón ejecuta el motor.
- **Sin servidor**, como en el artefacto: muestra el registro de una ejecución real ya hecha, con su fecha, y lo dice.

**Resultado real de la serie 4D (descriptivo, no preregistrado):**
- Se midió un embrión por estadio en E11, E12, E13 y E14: volúmenes de 40,3, 86,3, 136,3 y 228,0 mm³. La tendencia de la cohorte en ln V es 0,566 por día.
- E10, E11.5 y E12.5 quedan sin punto: todos los archivos probados (6, 4 y 6) fueron rechazados por la comprobación de cabeceras. La máscara declara otro vóxel y el origen está desplazado 1,73 vóxeles, el mismo defecto que se documentó en H11. No se aplicó ninguna exención.

**Verificado en el navegador (1 dic):**
- Modo en directo con la API: HC18 254_HC dio verde con un error del 0,4 %, igual que H27. El embrión E10 fue rechazado por la comprobación de cabeceras.
- Modo sin servidor: muestra los registros precalculados.
- La vista 4D funciona con el deslizador y la reproducción.

**Ejecutar en local:**
```
python scripts/build_demo_runs.py      # ejecuciones reales (necesita data/ y results/h27/)
python scripts/portal_v2_build.py      # genera portal/site_v2/index.html
python -m geovida_api.app              # portal y API en http://127.0.0.1:8792/
```

**Pendiente:**
- Desplegar la API en público: alojamiento, HTTPS, límites y revisión, según `docs/portal/PUBLICACION_PUBLICA.md`.
- Asistente generativo: hace falta elegir modelo, proveedor y política de datos.
- Atlas humano con imágenes por estadio: no hay fuentes con licencia.
- Pez cebra: no hay datos.
- Fichas de estudio con los 18 campos del mandato: hoy cada estudio enlaza su preregistro y sus resultados, pero no se ha extraído cada campo.