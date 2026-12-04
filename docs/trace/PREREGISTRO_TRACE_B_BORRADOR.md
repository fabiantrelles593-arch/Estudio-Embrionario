# Preregistro TRACE-B (BORRADOR): ¿certificar por estructura reduce los falsos certificados frente a un certificado global?

> **ARCHIVADO el 3 dic 2026 por decisión del autor («Sí, archivar»): no factible con los datos y señales actuales.**
> - Con cualquiera de las dos definiciones de fallo, ni 300 embriones nuevos dan potencia suficiente: un máximo del
>   34 % con el 10 % relativo y del 36 % con e_b > 0,5 (`POTENCIA_TRACE_B_D6.md`).
> - Ninguna señal nueva de ventrículos pasó la criba (`RESULTADOS_SENALES_VENTRICULOS.md`).
> - No se pidieron datos externos ni se ejecutó ningún estudio confirmatorio.
> - H-B1 queda **sin evaluar**: ni apoyada ni refutada.
> - Lo que queda es el resultado metodológico de §8.4 de `POTENCIA_TRACE_B_D6.md` y las herramientas `trace_b`,
>   `trace_b_power`, `vent_signals` y `samplesize`.
> - Para reabrirlo hace falta un segmentador de cuerpo con error de borde por debajo de medio vóxel, o señales que
>   anticipen su fallo.
> - El resto del documento se conserva tal como estaba, como registro.

> **Estado: BORRADOR, 1 dic 2026.** No se ha abierto ningún dato de prueba. Para pasar a definitivo hace falta la
> aprobación del autor tal como esté escrito y cerrar las decisiones marcadas **[D]**. Después se sube con código y
> pruebas, y solo entonces se ejecuta G0 (solo sobre la partición de desarrollo).
> Línea GEOVIDA-TRACE, propuesta B (Mandato V6.0 §6.3).

## 0. Problema de diseño detectado el 1 dic 2026: no queda partición de prueba sin usar en Qiu 2021

Al revisar los estudios previos para la decisión D-3 se comprobó que **todo el conjunto ya se ha usado**:
- `nii_test` sirvió de prueba para el cuerpo en H20 («la prueba de H18/H19, ya usada») y para los ventrículos en H25 («la prueba de ventrículo queda usada»);
- `nii_train`, incluida la carpeta `nii_hard`, se usó para ajustar y calibrar en H19, H20 y H23.

La versión anterior de este borrador (§4) proponía abrir `nii_test` como prueba nueva: **era un error, y se corrige
aquí**. Opciones, para que decida el autor **[D-5]**:

| Opción | Qué permite concluir | Qué hace falta |
|---|---|---|
| A. Esperar datos nuevos (p. ej. las ecografías longitudinales de Aristizábal et al. 2023, del mismo grupo; ver `BUSQUEDA_D1_2026-12-01.md`) | Un resultado confirmatorio | Pedir los datos al grupo de NYU (la misma petición pendiente de H26) |
| B. Estudio **exploratorio** con validación cruzada por embrión en `nii_train`, declarado no confirmatorio | Una estimación del efecto, sin veredicto | Nada: los datos están; el resultado no puede apoyar ni refutar H-B1 |
| C. Otro conjunto con varias estructuras segmentadas y partición sin usar | Un resultado confirmatorio, en otra modalidad | Identificarlo y verificar su licencia |

**Recomendación:** B ahora, como estudio de diseño que decida si vale la pena pedir datos (A), sin afirmar nada confirmatorio. El código de análisis (`geovida/trace_b.py`) sirve para las tres opciones.

**Versión de la búsqueda D-1 (hecha el 1 dic 2026):** `docs/trace/BUSQUEDA_D1_2026-12-01.md`. El control de calidad por estructura ya existe (Roy 2019, Gourine 2026). La contribución posible se limita a comparar la calibración global frente a la calibración por estructura, con abstención, guardia y señales derivadas de la medida.

## 1. Antecedentes y originalidad (revisión ya registrada)

- El control de calidad **por estructura** no es nuevo. Bayesian QuickNAT (Roy et al. 2019, *NeuroImage*,
  10.1016/j.neuroimage.2019.03.042) da una puntuación de calidad por estructura cerebral (búsqueda R1–R4,
  `docs/estado_del_arte/BUSQUEDAS_R1_R4_2026-11-30.md`).
- Lo que este estudio pone a prueba es una **extensión concreta**: un certificado con abstención, cuyas señales vienen de la física de la medida (s_flip, s_fit, deriva entre escalas) y que lleva guardia de dominio, calibrado **por estructura** en ecografía 3D de embrión de ratón y comparado con el mismo certificado calibrado **globalmente**.
- La originalidad no se afirma: se reevalúa con una búsqueda actualizada antes de cerrar el preregistro [D-1].

## 2. Exploración previa que motiva la pregunta (no confirmatoria)

En cuatro embriones de Qiu 2021 (E11–E14, `results/demo/passports.json`, 1 dic 2026), sobre las máscaras manuales
publicadas:
- El volumen del cuerpo crece de forma ordenada.
- El triple de Betti del cuerpo cambia mucho con la adyacencia: en E12 hay 60 componentes con 26/6 y 136 con 6/26.
- Los ventrículos tienen otra topología y otro tamaño.

Las señales de fiabilidad de dos estructuras del mismo espécimen pueden, por tanto, comportarse de forma distinta. Esta observación se hizo **antes** de este preregistro y con datos de la partición de entrenamiento: no cuenta como evidencia para la hipótesis.

## 3. Pregunta e hipótesis

- **Pregunta:** en ecografía 3D de embrión de ratón, ¿un certificado calibrado por separado para cada estructura
  (cuerpo y ventrículos cerebrales) certifica menos medidas erróneas que un certificado calibrado con las dos
  estructuras juntas, sin perder más cobertura de la que gana en seguridad?
- **H-B1 (primaria):** la proporción de fallos entre las medidas certificadas en verde es menor con calibración por estructura que con calibración global.
  - Estimador: diferencia de proporciones (global − por estructura), con IC 95 % por bootstrap **por embrión**.
  - Apoyada si el límite inferior del IC es mayor que 0 y la cobertura en verde por estructura no baja más de 10 puntos frente a la global.
- **H-B2 (secundaria, descriptiva):** curvas riesgo-cobertura (AURC) por estructura con ambas calibraciones.
- **Fallo de una medida:** |volumen medido − volumen de la máscara manual| / volumen manual > τ, con τ = 10 % [D-2: confirmar τ con la distribución de G0].

## 4. Datos

- **Conjunto:** Qiu et al. 2021 (CC BY 4.0), con la partición de los autores: `nii_train` para desarrollo y
  calibración, y `nii_test` como prueba, que se abre una sola vez. **Superado por §0:** `nii_test` ya está usada; la partición queda pendiente de D-5.
- **Unidad independiente:** el **embrión**. Un embrión aporta dos medidas (cuerpo y ventrículos); el bootstrap
  remuestrea embriones.
- **Exclusión:** pares imagen–máscara que no pasan `calibcheck` sin exenciones. Se cuentan e informan por estadio y partición antes de medir.
- **Tamaño:** el que quede tras las exclusiones. Criterio de evaluabilidad: al menos 20 verdes de al menos 15 embriones en cada brazo; si no se alcanza, se declara «no evaluable».

## 5. Instrumento

- **Segmentador automático:** uno de los ya existentes en el repositorio, congelado antes de G0 [D-3: elegir entre los usados en H19 y H23–H25 y fijar su huella]. No se entrena nada nuevo en este estudio.
- **Señales:** s_flip (volumen entre volteos), s_fit no aplica en 3D [D-4: sustituto o ninguno], deriva entre escalas (`scaleaxis`) y guardia de dominio (envolvente de índices de imagen).
- **Regla de luz:** la misma forma de la regla de H27. Sus umbrales se ajustan en `nii_train`:
  - **global:** un solo juego de umbrales con las dos estructuras;
  - **por estructura:** un juego de umbrales por estructura, con el mismo procedimiento.
  Los dos juegos se congelan con una huella SHA-256 antes de abrir `nii_test`.

## 6. Puertas

- **G0 (solo `nii_train`):**
  - recuento de pares válidos;
  - fallo base por estructura;
  - comprobación de que hay fallos suficientes en cada estructura (al menos 10).
- **Puerta C (solo `nii_train`, validación cruzada por embrión):** el certificado global debe tener al menos 20 verdes; si no, el estudio se cierra como no evaluable por diseño, como ocurrió en H23.

## 6b. Riesgo conocido del diseño (simulación, 1 dic 2026)

Con datos sintéticos en los que las dos estructuras se comportan igual (`tests/test_trace_b.py`, 150 embriones), la
calibración por estructura resultó **algo peor** que la global: diferencia de fallo entre verdes con IC 95 % de −3,3 a −0,02 puntos. La causa es que cada estructura se ajusta con la mitad de los casos.

Cuando las estructuras difieren de verdad (señal en otra escala), la calibración por estructura gana cobertura sin superar el riesgo objetivo.

Consecuencia: con pocos embriones, H-B1 puede fallar por varianza del ajuste aunque la idea sea correcta. El tamaño mínimo de §4 debe revisarse con una simulación de potencia antes de cerrar el preregistro [D-6].

## 7. Qué no se podrá concluir

- Nada sobre embriones humanos ni sobre otras modalidades.
- Nada sobre la calidad anatómica de las máscaras manuales, que son la referencia, no la verdad.
- Una diferencia de topología entre estadios no se interpretará como desarrollo.

## 8. Decisiones abiertas

| Id | Decisión | Quién |
|---|---|---|
| D-1 | Búsqueda bibliográfica actualizada | **Hecha en PubMed** (`BUSQUEDA_D1_2026-12-01.md`); falta OpenAlex o Semantic Scholar antes de un manuscrito |
| D-5 | Partición de prueba: opción A, B o C (§0) | **Autor, 1 dic 2026: B.** Hecho: `RESULTADOS_TRACE_B_EXPLORATORIO.md` (dirección estable a favor de calibrar por estructura, significación inestable). El paso siguiente propuesto es A, con datos nuevos |
| D-6 | Tamaño mínimo revisado con una simulación de potencia (`geovida.trace_b`) | **Hecha el 3 dic 2026** (`POTENCIA_TRACE_B_D6.md`): con el diseño actual, ni 300 embriones nuevos dan potencia suficiente (34 % en el escenario más favorable). Propuesta: no pedir datos para este diseño y rediseñar primero las señales de los ventrículos. **Aprobado por el autor el 3 dic 2026** («Sí, rediseñar señales»): no se piden datos para este diseño. Rediseño hecho el mismo día (`RESULTADOS_SENALES_VENTRICULOS.md`): ninguna señal nueva pasa la criba. El 77 % de los fallos de ventrículos están por debajo de medio vóxel de borde, así que la tolerancia del 10 % queda por debajo de la resolución. Propuesta: una versión nueva con el fallo definido en unidades de borde (e_b > 0,5). **D-6 v2, rehecha con e_b el 3 dic 2026** (autor: «Sí, rehacer D-6»; `POTENCIA_TRACE_B_D6.md` §7–§8). Los papeles se invierten: el cuerpo falla en el 37 % y sus señales apenas informan. La potencia máxima con 300 embriones es del 36 %. Propuesta: archivar TRACE-B como no factible con los datos y señales actuales; decide el autor |
| D-2 | Valor de τ | Autor, con la distribución de G0 |
| D-3 | Segmentador y su huella. Candidatos: la U-Net 3D de dos etapas de H19 para el cuerpo (en embriones nuevos, H20c: Dice mediano 0,939, \|error\| de volumen mediano 2,6 %) y la de H23 para los ventrículos (en calibración no dio ninguna verde). El de H23 fallaba con la guardia de contraste; H25 lo corrigió con una guardia sin signo | Autor |
| D-4 | Señal de forma en 3D | Autor |
