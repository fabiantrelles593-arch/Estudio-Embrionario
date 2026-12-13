# Geometría de la Vida (`geovida`) v1.0.0

**Un instrumento de medida de formas que sabe cuándo no fiarse de sí mismo.**

Antes de comparar la forma de dos embriones con imágenes hay que saber cuánto error meten la
resolución, el vóxel alargado, el desenfoque, el ruido y la segmentación. Este proyecto mide ese
error sobre objetos cuya verdad (volumen, área, topología) se conoce exactamente, y con eso
construye un **certificado por medida**: una luz verde, amarilla o roja para el volumen y para la
topología, calculada sin conocer la respuesta, que se niega a certificar imágenes distintas de
las que vio al calibrarse.

> **Uso previsto: solo investigación y educación.** No está destinado a uso clínico, diagnóstico,
> cribado, estimación de riesgo fetal ni selección de embriones. Un software con finalidad médica
> es un dispositivo médico regulado.
>
> **Estado (9 dic 2026): fases 0–9 cerradas o cerradas con su límite declarado; queda la fase 10 (publicación),
> que depende del autor.** Datos usados, siempre públicos y con licencia comprobada: ecografía 3D y micro-TC de
> embriones de ratón (Qiu et al. 2021; MusMorph/IMPC), ecografía fetal 2D humana pública y anonimizada (HC18,
> Multicentre Fetal Biometry, ACOUSLIC-AI; [ADR-006](docs/adr/ADR-006-datos-humanos-publicos.md)), máscaras
> expertas de ratón (Matula et al. 2021) y embriones de *Tribolium* con tiempo real (SLICE-2). Estado al día:
> [`INFORME_DE_PROGRESO.md`](docs/INFORME_DE_PROGRESO.md) y [`QUE_FALTA_PARA_CULMINAR.md`](docs/QUE_FALTA_PARA_CULMINAR.md).
> No hay revisión científica externa.

## Qué puede hacer hoy

```bash
pip install -e ".[dev]"
geovida plan                      # ¿cuántos vóxeles necesito para que el volumen sea fiable?
geovida certify imagen.npy --spacing 1 1 2 --segmenter otsu --profile realistic --json cert.json
```

`geovida plan` responde antes de adquirir (guía derivada de fantomas, no una garantía):

| Segmentador · perfil | Bola (diámetro) | Cilindro (diámetro) | Lámina (grosor) |
|---|---|---|---|
| global · realistic | 6.7 vóxeles | 5.0 | 3.3 |
| otsu · realistic | 8.0 | 6.0 | 4.0 |
| smoothed_otsu · realistic | 13.2 | 9.9 | 6.6 |

`geovida certify` responde después de medir: luz del volumen, luz de la topología, dónde está el
punto más frágil de la forma (por ejemplo, el cuello que une dos partes) y si la imagen cae dentro
del dominio de calibración.

También hay un laboratorio interactivo en el navegador (`docs/laboratorio/`), una exposición
interactiva con demostraciones en vivo y cuestionario (`docs/exposicion/`) y un visor 4D para
Unity, sin compilar, archivado en la rama `archive/unity-viewer` (ADR-003).

## Resultados, prueba por prueba

Cada prueba fijó criterios y predicciones en git **antes** de ejecutarse. Detalle en `docs/`.

| Prueba | Pregunta | Resultado |
|---|---|---|
| H1 (v0.1) | ¿Basta contar vóxeles a través del rasgo más fino? | Refutada en parte: vale para la topología, no para el volumen (bola: ~8 vóxeles; cáscara: ~2). H1c **falsada** |
| H2 (v0.1) | ¿Cuánto distorsiona una trayectoria 4D el error de estadificación? | Sesgo ≤ 4.3 %; corregirlo cuesta más varianza de la que quita; con n ≤ 3 el intervalo cubre ~70 % |
| H3 (v0.2) | ¿Predice mejor V/(S·h) que el grosor? | Apoyada (usa V y S verdaderos) |
| H4 (v0.2) | ¿Mejora el área un estimador por distancia con signo? | Apoyada; no sirve por debajo de ~3 vóxeles |
| H5 (v0.2) | ¿Aguanta una imagen 2D tipo ecografía? | 3 de 5; la topología con moteado no se recupera |
| H6 (v0.3) | ¿Puede saber, sin la verdad, si su volumen es fiable? | **5 de 5.** Verde falso 0.4–2.6 % |
| H7 (v0.3) | ¿Arregla la topología 2D una limpieza que escala con el objeto? | 1 de 3 |
| H8 (v0.3) | ¿Mejora la tasa de crecimiento 4D al descartar las etapas en rojo? | **3 de 3.** Error mediano de 3–64 % a 1–2 %; con suavizado, 70–89 % de series sin tasa |
| H9 (v0.4) | ¿Puede saber si la topología medida es correcta? | **Primaria apoyada** (verde falso ≤ 7.0 % en los 6 estratos; ≤ 7.8 % con formas nuevas). 4 de 6 apoyadas, 1 parcial, 1 no: sin guardia, 2 de 8 estratos de imágenes desplazadas superan 10 % |
| H10 (v0.4) | ¿Se da cuenta de que una imagen está fuera de su calibración? | **4 de 4.** Sin guardia, el semáforo de volumen daba hasta 97 % de verdes falsos con el doble de ruido; con guardia, 10 de 12 estratos quedan sin verdes y los otros 2 en ≤ 4.1 %. Deja pasar 28 verdes con 21 % de falsas en un caso |
| H12 (v0.5) | ¿Se puede recalibrar para ecografía 3D **simulada** (moteado, atenuación)? | **Primaria apoyada solo en 2 de 6 estratos** (`smoothed_otsu`: 0–0.2 % de verdes falsos de volumen, 6.6 % de topología); `global` y `otsu` nunca dan verde. 6 de 8 apoyadas, 1 parcial y 1 no apoyada (H12a: v0.4 sin guardia no daba verdes falsos, solo quedaba vacío); dos de las apoyadas lo son por margen mínimo. Mancuerna: 11 de 30 verdes de topología falsos (no evaluable) |

Documentos: [`RESULTADOS.md`](docs/RESULTADOS.md) (v0.1), [`RESULTADOS_V02.md`](docs/RESULTADOS_V02.md),
[`RESULTADOS_V03.md`](docs/RESULTADOS_V03.md), [`RESULTADOS_V04.md`](docs/RESULTADOS_V04.md),
[`RESULTADOS_V05.md`](docs/RESULTADOS_V05.md) (ecografía simulada),
[`ERRATA.md`](docs/ERRATA.md) (30 errores propios, con causa y prevención) y
[`ANTECEDENTES_V04.md`](docs/ANTECEDENTES_V04.md) (qué existe ya en la literatura).

## v0.5: ecografía simulada (H12), resultado

Se añadió un simulador de ecografía (moteado, atenuación) y se recalibró el certificado, con criterios
fijados antes de calibrar ([`PREREGISTRO_H12.md`](docs/PREREGISTRO_H12.md)) y el modelo congelado antes de los
barridos de confirmación. Resultado ([`RESULTADOS_V05.md`](docs/RESULTADOS_V05.md)): la primaria (H12c)
queda **apoyada solo en 2 de 6 estratos**; en el resto el certificado nunca da verde. Donde se evalúa
(`smoothed_otsu`), 0–0.2 % de verdes falsos de volumen y ≈ 60–66 % de las medidas correctas con verde
(v0.4 con su guardia: ≈ 0 %). Puntos débiles publicados: la topología de la mancuerna (11 de 30 verdes
falsos, por debajo del tamaño mínimo preregistrado), H12g apoyada por un solo estrato (11.2 %), y que
solo un segmentador de tres es certificable en ecografía. **Solo simulación.**

## v0.6 · Programa B: biometría temprana con certificado (H13, H14), resultado

Un segundo programa, que reutiliza el instrumento de incertidumbre pero lo propaga hasta una pregunta que
alguien tendría que contestar: **¿cuántos días puede estar equivocada una datación por longitud cráneo-rabadilla?** y
**¿está el grosor medido del mismo lado de un umbral que el verdadero?** Fantomas 2D con verdad exacta, modelo de error
congelado, confirmación con semillas nuevas ([`PREREGISTRO_H13.md`](docs/PREREGISTRO_H13.md),
[`RESULTADOS_V06.md`](docs/RESULTADOS_V06.md)). Los cuatro criterios agregados quedaron apoyados (falso verde 0.5 % en
datación y 1.8 % en decisión), **pero** la ranura con función de dispersión > 3.5 px tiene 18.5 % de falsos verdes
(exploratorio), el control `otsu` falla (30 %), y una datación certificada no es una datación correcta (domina la
variación biológica). Módulos nuevos: `geovida.dating` (INTERGROWTH-21st, Robinson), `geovida.atlas` (estadios de
Carnegie), `geovida.biometry`, `geovida.h13`, `geovida.labeling` (validador de manifiestos de anotación con
compuerta para datos humanos). **H14** ([`PREREGISTRO_H14.md`](docs/PREREGISTRO_H14.md)) probó con casos nuevos una compuerta
de «tasa de medidas utilizables»: cinco criterios apoyados, pero H14a se cumple porque la compuerta **se niega a certificar**
el estrato difícil (no lo arregla), cuesta 12 % de los verdes de la ranura, y en casos nuevos el fallo original fue menor que en
H13 (6.6 % de los verdes frente a 18.5 %; el estrato lo elegí después de verlo). Atlas de los 23 estadios con rotulado y niveles de evidencia:
[`ATLAS_ESTADIOS.md`](docs/ATLAS_ESTADIOS.md); protocolo de revisión de panel (propuesta; el panel aún no existe):
[`PANEL_DE_REVISION.md`](docs/PANEL_DE_REVISION.md). **Solo simulación; sin uso clínico.**

## v0.7 · De simulador a instrumento que mide una imagen real (H15), resultado

Lo nuevo es una **orden para medir una imagen 2D real** y, sobre todo, una prueba de cuánto hay que fiarse de ella:

```bash
geovida real2d FOTO.jpg --roi X0 Y0 X1 Y1 --ruler X1 Y1 X2 Y2 --ruler-mm 10 --printed-crl-mm 12.3 --out ../informe_privado
```

Saca la escala de la regla impresa, mide una longitud dentro de una región que fija una persona, aplica el modelo de error
congelado para cada desenfoque posible (en mm; la foto no dice cuál es) y escribe un informe con control de calidad y
superposición. Privacidad por diseño: sin EXIF, solo el SHA-256 del archivo, informes fuera del repositorio; con `--human` exige
una nota de autorización que queda como **declaración sin verificar**. **Sobre imagen real el semáforo no sale verde**, y ahora hay un
dato que lo justifica: la hipótesis **H15** ([`PREREGISTRO_H15.md`](docs/PREREGISTRO_H15.md),
[`RESULTADOS_V07.md`](docs/RESULTADOS_V07.md)) simuló la cadena pantalla → impresión → foto y encontró que el certificado de datación
**no resiste**: 11.9 % de falsos verdes (IC 95 % 9.7–14.1 %, veredicto *no concluyente* por la regla fijada) frente a 1.2 % sin cadena,
probabilidades demasiado optimistas (ECE 0.195) y un error que crece con la compresión logarítmica (4.3 %, 9.3 %, 22.0 %). El certificado de
decisión sí aguanta (0.8 %). El semáforo no se entera de la cadena (776 verdes con ella, 774 sin ella). **Todo es simulación y la cadena es mía.**
Otros documentos: [`REAL2D_METODO.md`](docs/REAL2D_METODO.md) (método, límites y lo descartado: un estimador del desenfoque que
fracasó), [`PREREGISTRO_REAL2D_PILOTO.md`](docs/PREREGISTRO_REAL2D_PILOTO.md) (el piloto n = 1, escrito antes de medir ninguna imagen real),
[`RUTA_DE_VALIDACION_REAL.md`](docs/RUTA_DE_VALIDACION_REAL.md) (compuertas G0–G4 y tamaños de muestra) y
[`ARQUITECTURA.md`](docs/ARQUITECTURA.md). **Todavía no se ha medido ninguna imagen real, y el uso es solo de investigación y educación.**

## v0.8 · Primera ecografía 2D real medida (n = 1) y trayectoria de referencia

* **Piloto REAL2D** ([`RESULTADOS_V08.md`](docs/RESULTADOS_V08.md)): el usuario aportó una ecografía (con la declaración, sin verificar, de que
  tiene el permiso legal). Con escala, región y segunda lectura fijadas antes de correr la medida, `geovida real2d` midió una longitud cráneo-nalga de **37.57 mm**
  frente a **37.4 mm** impresos por el equipo (+0.5 %), sin moverse al cambiar de segmentador ni de región. **Es una imagen y no valida nada**: la escala sale de un supuesto (10 mm entre marcas),
  la cifra impresa tiene operador desconocido y la imagen es una foto de una impresión con mapa de color, un caso donde H15 vio que el certificado de datación falla. Mis predicciones sobre el piloto
  fueron malas (3 de 6; Brier 0.31). Nada identificable está en el repositorio.
* **`geovida trajectory`**: franja de la referencia poblacional INTERGROWTH-21st (ecuaciones leídas en el texto abierto y comprobadas contra su Tabla 2) en las semanas siguientes, con el error de medida y
  la incertidumbre de la edad propagados y dos escenarios extremos. **No predice el crecimiento ni el aspecto de ningún feto**, solo calcula entre 58 y 105 días, y sus dos escenarios no están validados:
  **H17** ([`PREREGISTRO_H17.md`](docs/PREREGISTRO_H17.md)) pide datos seriados reales que no tengo.

## v0.9 · Plan externo incorporado con verificación, módulos de acuerdo y de color

* **PDF externo** ([`INTEGRACION_PDF_EXTERNO.md`](docs/INTEGRACION_PDF_EXTERNO.md)): un plan generado con otra IA se incorporó **verificando** cada referencia contra PubMed y las editoriales.
  Las 8 principales existen; encontré 3 errores del PDF y 1 contradicción interna. Se adoptaron las etiquetas de evidencia, «el individuo es la unidad» y métricas de acuerdo; **no** se adoptaron el `robustness_index`,
  la homología persistente ni la línea de cartílago nasal de ratón (motivos escritos).
* **`geovida.agreement`** (Dice, IoU, HD95, ASSD, diferencia relativa, Bland–Altman) y **`geovida.colorbar`** (linealiza un mapa de color con la barra de la propia captura): 30 pruebas, con mutaciones comprobadas.
* **Sensibilidad al mapa de color en la imagen real** ([`RESULTADOS_V09.md`](docs/RESULTADOS_V09.md)): por la regla fijada de antemano el resultado es **no interpretable** (distancia 0.0642 contra un límite de 0.06).
  Descriptivamente, la longitud no cambió (37.568 mm con luminancia y con la barra) y el área sí, −1.7 %. **n = 1; no valida nada.**

## v0.10 · H16: una guardia que se entera, solo con la imagen, de que el certificado dejó de valer (simulación)

* **Pregunta** ([`PREREGISTRO_H16.md`](docs/PREREGISTRO_H16.md)): H15 mostró que el semáforo «no se entera» de que la imagen pasó por pantalla, impresión y foto. ¿Puede enterarse **usando solo la imagen**, sin cadena declarada ni verdad?
* **`geovida.chainguard`**: dos índices de la propia imagen, un soporte por régimen y una **recalibración de la probabilidad condicionada a la imagen**; fuera del soporte no hay luz verde. 34 pruebas, con daños deliberados al código comprobados.
* **Resultado** ([`RESULTADOS_V10.md`](docs/RESULTADOS_V10.md), solo simulación): con cadenas vistas, los falsos verdes de CRL bajan de 13.9 % a 5.6 % y la probabilidad queda calibrada (ECE 0.034), conservando el 64 % de los verdes correctos.
  Con una cadena **nueva** (otra curva de tono, mapa de color inventado) son 2.9 %, pero **solo conserva el 30 %** de los verdes correctos: es seguridad **por rechazo**, y así estaba escrito de antemano.
  El primer diseño (sumar varianza) quedó como secundario: casi no deja verdes y su probabilidad no está calibrada. La imagen real n = 1 **cae fuera del soporte**: la guardia se niega a certificarla y el tope amarillo de `geovida.real2d` no cambia.
* **No es evidencia sobre ninguna ecografía real**; la novedad de la combinación no se verificó en la literatura.

## v0.11 · Calibre Geovida: un prototipo que corre en el navegador

* **Qué es** ([`PROTOTIPO.md`](docs/PROTOTIPO.md)): una página de un solo archivo (`prototype/calibre_geovida.standalone.html`) para abrir una imagen, calibrar la escala con la regla, medir la CRL con el ratón y ver la edad con su incertidumbre, el semáforo, la huella de la imagen y la franja de tamaño de referencia de las semanas siguientes. La imagen no sale del navegador.
* **Qué la distingue**: se niega fuera de rango o sin datos, **no emite verde** sobre imagen sin validar, separa lo que mide de lo que supone y dice cuánto pesa la medida en el error de edad (poco: la variación biológica domina).
* **Cómo se comprueba**: el núcleo matemático se ejecuta con Node y se compara con `geovida.dating`, `geovida.trajectory` y `geovida.chainguard` (`tests/test_prototype_core.py`); la interfaz se recorre en Chromium (`tests/test_prototype_ui.py`). Construir: `python scripts/build_prototype.py`.
* **Lo que no es**: no está validado con imágenes reales ni con lectores humanos (la incertidumbre al marcar es un supuesto); no predice el crecimiento ni el aspecto de nadie.

## v0.12 · Datos reales de ratón (16–26 nov 2026)

Todos estos estudios fijaron criterios en git antes de medir. Los veredictos completos están en cada documento
de resultados y en [`TRAZABILIDAD.md`](docs/clinico/TRAZABILIDAD.md); aquí solo se resume qué se aprendió.
Cómo rehacerlos: [`REPRODUCCION.md`](docs/REPRODUCCION.md).

| Estudio | Datos | Qué se aprendió |
|---|---|---|
| H11, H12R ([H11](docs/h11/RESULTADOS_H11.md), [H12R](docs/h11/RESULTADOS_H12R.md)) | Ecografía 3D real, 213 embriones | La guardia de dominio funcionó: se negó a dar verde, y sin ella el 100 % de los verdes habrían sido falsos. La primaria no fue evaluable: el certificado calibrado en simulación no transfiere al equipo real |
| H18, H19, H20 ([H18](docs/h18/RESULTADOS_H18.md), [H19](docs/h19/RESULTADOS_H19.md), [H20](docs/h20/RESULTADOS_H20.md)) | Ecografía 3D real, prueba sellada medida una vez | Una red de dos etapas mide bien el volumen en embriones nuevos (93 % a ≤ 10 %); la luz verde basada en su estabilidad acertó (H20b apoyada), pero separa poco los fallos |
| H23, H24, H25 ([H23](docs/h23/RESULTADOS_H23.md), [H24](docs/h24/RESULTADOS_H24.md), [H25](docs/h25/RESULTADOS_H25.md)) | Ecografía 3D real, ventrículos cerebrales; prueba medida una vez en H25 | La red mide bien los ventrículos en embriones nuevos (95 % a ≤ 0,5 vóxeles de borde), pero con 2 fallos en 40 casos no se puede saber si la luz separa aciertos de fallos. Ninguna primaria dio veredicto |
| P3 ([resultados](docs/p3/RESULTADOS_P3.md)) | Micro-TC MusMorph E15.5, 60 especímenes | Cuánta variación de cada estructura es técnica y cuánta del espécimen; H-P3a apoyada, H-P3b no interpretable |
| ONTO-MAP ([resultados](docs/onto_map/RESULTADOS_P4.md)) | Landmarks MusMorph, 259 + 458 | Resultado negativo: la dirección E15.5 → E18.5 no se puede atribuir al desarrollo porque cada estadio usa un atlas distinto |
| QC-LM ([resultados](docs/morpho_trace/RESULTADOS_QC_LANDMARKS.md)) | Landmarks e imágenes MusMorph, 60 + 60 | Un tercio de los especímenes E15.5 tiene landmarks publicados desplazados, pero no explican la diferencia entre estadios |
| MT-A v1.0–v3 ([v3](docs/morpho_trace/RESULTADOS_ATLAS_v3.md)) | Imágenes y atlas MusMorph | Las cuatro versiones, no evaluables: ningún registro propio supera a no registrar |
| MT-B, MT-C ([MT-B](docs/morpho_trace/RESULTADOS_ANCLAJE_ATLAS.md), [MT-C](docs/morpho_trace/RESULTADOS_HOMOLOGOS.md)) | Landmarks publicados MusMorph, sin registro | A lo largo de la dirección E15.5 → E18.5, la separación entre estadios es la diferencia entre los dos atlas; se concentra en los landmarks 17–22. Falta saber si es biológica o de anotación (MT-D, a la espera de un anotador) |

**Ninguno de estos resultados es clínico ni se refiere a humanos.**

## v0.13 · Protocolo en imagen humana pública y estabilización (27–30 nov 2026)

| Trabajo | Qué se hizo |
|---|---|
| H27 ([resultados](docs/h27/RESULTADOS_H27.md)) | Se aplicó el protocolo de luz por caso a ecografía fetal 2D humana pública (HC18, CC BY 4.0) y se abrió la prueba sellada una sola vez. Fallaron 3 de 187 verdes (1,6 %): H27b apoyada. La separación (H27d) no fue evaluable, con solo 8 fallos. Es un ejercicio metodológico, sin uso clínico y sin evaluación institucional propia |
| Auditoría v3 ([documento](docs/AUDITORIA_V3_2026-11-29.md)) | Estado comprobado del proyecto y plan por fases. La fase 1 (estabilización) está casi cerrada: comprobación de cabeceras en los lectores (E1), vóxel de Qiu 2021 confirmado en la publicación (E2), regresión por incidencia (E5) y CI con código y navegador separados (E6) |
| E3 ([protocolo](docs/e3/PROTOCOLO_E3.md)) | Detecta, solo con la intensidad de la imagen, una máscara publicada desplazada respecto a su imagen. Se está validando en MusMorph |
| Portal y asistente | Prototipo estático del portal, generado desde el repositorio (`scripts/portal_build.py`), y un conjunto de evaluación del futuro asistente (`docs/asistente/EVALUACION_V1.json`), escrito antes de construirlo |
| Errata E32 ([fe de erratas](docs/ERRATA.md)) | El atlas de MusMorph (FaceBase 6-2EPY) no declara licencia. Ahora se anota la licencia por registro de la fuente, no por proyecto |

## v0.14 · Réplicas, eje de escala y cierre de fases con límite (1–8 dic 2026)

| Estudio | Datos | Qué se aprendió |
|---|---|---|
| H28 ([resultados](docs/h28/RESULTADOS_H28.md)) | Multicentre Fetal Biometry (otros centros, equipos y operadores) | El certificado congelado de H27 mantiene la luz verde segura: fallan 36 de 824 verdes (4,4 %) |
| H29, H30, H31 ([H29](docs/h29/RESULTADOS_H29.md), [H30](docs/h30/RESULTADOS_H30.md), [H31](docs/h31/RESULTADOS_H31.md)) | ACOUSLIC-AI y cortes que no son cabeza | Fuera de propósito el certificado se abstiene casi siempre; una guardia de estructura con umbral fijado de antemano deja 6 verdes falsas de 425 (1,4 %), pero no retira tantas como se predijo (H31b no apoyada) |
| H32 ([preregistro](docs/h32/PREREGISTRO_H32_BORRADOR.md)) | — | No evaluable por diseño: no había cabezas nuevas sin usar. Se cerró sin descargar nada |
| H33, H34, H35 ([H33](docs/h33/RESULTADOS_H33.md), [H34](docs/h34/RESULTADOS_H34.md), [H35](docs/h35/RESULTADOS_H35.md)) | Máscaras expertas de ratón (Matula 2021); atlas de LAMA | El eje de escala anticipa el error topológico (H34a apoyada), pero no mejor que el margen del certificado (H34b no apoyada). La réplica (H35) no fue evaluable porque la cabecera no declaraba el vóxel; de ahí la regla D-1 y `geovida header` |
| H36 ([resultados](docs/h36/RESULTADOS_H36.md)) | SLICE-2, 15 embriones de *Tribolium* con tiempo real | Primer error de estadificación real: σ_s = 0,20 (IC 0,13–0,26), dentro del rango que H2 simuló. Insecto, y probablemente subestimado por censura |
| H37 ([resultados](docs/h37/RESULTADOS_H37.md)) | HC18, 999 ecografías con escala y ROI conocidas | **Rechazada:** `real2d` mide con una mediana de error del 11,2 % (umbral 5 %) y depende mucho del margen de la ROI. Sigue sin dar luz verde en imagen real |

Con [ADR-008](docs/adr/ADR-008-cierre-v1-con-limites.md) (aceptada el 8 dic), las fases que solo un tercero podía
hacer avanzar quedan **cerradas con su límite escrito**, y pueden reabrirse si llegan datos o personas.

## Lo que este proyecto NO afirma

* No reconstruye embriones humanos. Mide embriones de ratón reales solo a partir de conjuntos publicados, con fines
  de método, y no extrae conclusiones biológicas que esos estudios no autoricen. La única imagen humana usada es la
  de conjuntos públicos de ecografía fetal 2D anonimizados por sus autores (HC18, Multicentre Fetal Biometry,
  ACOUSLIC-AI), medidos como ejercicio metodológico.
  Este proyecto no tuvo evaluación institucional propia
  ([ADR-006](docs/adr/ADR-006-datos-humanos-publicos.md)).
* «4D» es **pseudo-tiempo transversal**: cada espécimen se mide una vez y se asigna a una etapa. La única medida con
  tiempo real del mismo individuo (H36) es de embriones de insecto y solo estima el error de estadificación.
* «5D» no es una dimensión biológica. En bioimagen ya significa x, y, z, canal y tiempo. Lo que
  aquí se añade es un **eje de escala de medición**: la misma imagen, medida otra vez más gruesa.
* Las ideas sueltas no son nuevas (persistencia topológica, convergencia entre escalas, detección
  de fallos en segmentación). Lo que no hemos identificado en la literatura es su combinación como
  probabilidad por medida calibrada contra verdad conocida. Es una ausencia en nuestra búsqueda,
  no una prueba de novedad.
* Un rasgo que la imagen ya perdió por completo no deja rastro: ningún semáforo lo detecta.
* No es una herramienta diagnóstica ni clínica, y no reduce la mortalidad neonatal ni mejora
  diagnósticos: eso requeriría validación clínica que no existe.
* «Pruebas en humanos» aquí significaría, como mucho, probar el *software* sobre una imagen,
  nunca un experimento con personas, y solo con las condiciones de
  [`DATOS_REALES_Y_ETICA.md`](docs/DATOS_REALES_Y_ETICA.md).

## Reproducir

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest                                           # 1452 casos y 28 omitidos (9 dic 2026); el prototipo en navegador necesita Playwright y Chromium
python scripts/run_h6.py --phase test && python scripts/analyze_h6.py     # ~17 min, 2 núcleos
python scripts/run_h7.py && python scripts/analyze_h7.py                  # ~1 min
python scripts/run_h8.py && python scripts/analyze_h8.py                  # ~5 min
python scripts/run_h9.py --set cal && python scripts/calibrate_h9.py      # ~19 min
for s in test unseen shift; do python scripts/run_h9.py --set $s; done    # ~45 min
python scripts/analyze_h9.py
```

Semillas deterministas por celda: el resultado no depende del número de procesos, y dos corridas
del mismo barrido dan tablas idénticas (comprobado en H8). Los estudios con datos reales se reproducen con
[`REPRODUCCION.md`](docs/REPRODUCCION.md) (entorno, descargas con MD5, orden de los pasos y huella del código).

## Plataforma web

El sitio publicado (https://geovida.netlify.app) se construye y se comprueba con los documentos de [`docs/plataforma/`](docs/plataforma/): [instalación](docs/plataforma/MANUAL_INSTALACION.md), [uso](docs/plataforma/MANUAL_USUARIO.md), [manual técnico](docs/plataforma/MANUAL_TECNICO.md) y [política de datos](docs/plataforma/POLITICA_DE_DATOS.md). Los cambios desde la versión 1.0.0 están en [`CHANGELOG.md`](CHANGELOG.md).

## Estructura

| Módulo | Qué hace |
|---|---|
| `phantoms.py`, `twod.py` | 12 formas 3D y 4 formas 2D con volumen, área, Betti y rasgos mínimos analíticos |
| `imaging.py` | Volumen parcial, anisotropía, PSF, ruido, orientación aleatoria; perfiles de calibración y perfiles «desplazados» |
| `segment.py`, `measure.py`, `topology.py` | Segmentadores preregistrados; V, S (3 estimadores), profundidad media, Betti con adyacencia explícita |
| `budget.py`, `h6.py` | Semáforo de volumen por profundidad media (H6) |
| `topomargin.py` | Margen de persistencia topológica (geométrico y de intensidad) y localización del punto frágil |
| `scaleaxis.py` | Eje de escala: re-medición a ×2 y ×4 |
| `domain.py` | Guardia de dominio: ruido y ancho de borde medidos en la imagen |
| `h9.py`, `certsweep.py` | Calibración, congelado y veredictos de H9/H10 |
| `certificate.py`, `cli.py` | Certificado por medida y línea de órdenes |
| `growth.py`, `traj4d.py` | Series de crecimiento con semáforo (H8) y cohortes con error de estadificación (H2) |
| `experiment.py`, `analysis.py`, `h3.py`, `h5.py`, `h7.py` | Barridos factoriales preregistrados y su análisis, con veredictos de tres estados |
| `provenance.py` | Commit y estado del código al empezar cada corrida |
| `calibcheck.py`, `contentcheck.py`, `incidents.py` | Coherencia de cabeceras y de contenido imagen–máscara antes de medir; registro de incidencias |
| `realdata.py`, `minc.py` | Lectura de NIfTI y MINC; `load_pair` comprueba las cabeceras antes de leer |
| `prototype/` | Calibre Geovida: página del navegador (fuentes en `prototype/src/`, ensamblada con `scripts/build_prototype.py`) |

## Método de trabajo (por qué se puede confiar en el proceso, no en mí)

* Criterios y predicciones se confirman en git **antes** de correr cada barrido; los modelos se
  congelan **antes** de la confirmación.
* Un valor no calculable es «no evaluable», nunca «no apoyada».
* Toda expectativa numérica nueva en una prueba sale de un piloto citado.
* Una pieza calibrada se prueba también con condiciones que su calibración no vio.
* La suite completa corre antes de cada commit; cada figura se mira antes de publicarla.
* Los hallazgos *post hoc* se marcan como tales.
* Las reglas comunes que debe seguir todo preregistro nuevo están en
  [`REGLAS_PREREGISTRO.md`](docs/REGLAS_PREREGISTRO.md).

## Origen y transparencia

Reescrito desde cero a partir de una revisión crítica de las versiones 2.5–4.1 del proyecto (cuya
validación real era nula). **Fue desarrollado con asistencia de IA (Claude, Anthropic); no ha
tenido revisión científica humana externa.** Autor del proyecto: Fabián Trelles.

## Siguiente paso real

Esta es la **versión 1.0.0 de investigación** (9 dic 2026; notas en [`NOTAS_VERSION_1_0.md`](docs/NOTAS_VERSION_1_0.md)).
El manuscrito está aprobado por el autor y falta enviarlo a IEEE Transactions on Ultrasonics. Contacto del proyecto:
exilyungeovida@gmail.com. La lista de comprobación está en
[`LISTA_CIERRE_V1.md`](docs/LISTA_CIERRE_V1.md). Más allá de la 1.0, lo que más aportaría es la anotación manual
independiente de MT-D, un segundo conjunto con licencia verificada y revisión externa. Esto sigue siendo una
herramienta de método, no un resultado biológico ni clínico.

## Licencia

MIT. Cita: ver `CITATION.cff`.
