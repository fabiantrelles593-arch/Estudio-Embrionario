# Preregistro — MT-E: ¿una correspondencia automática entre las imágenes de los dos atlas reproduce la diferencia en los landmarks 17–22? (5 dic 2026)

> **Aprobado por el autor el 6 dic 2026, tal como estaba escrito el borrador** (decisiones del §0: las cuatro
> propuestas). Al subirlo no se ha calculado nada: ningún registro entre los atlas, ninguna deformación sintética,
> ningún q. Después se sube el código con sus pruebas y CI en verde, y solo entonces se ejecuta.
>
> **Relación con MT-D.** No sustituye a MT-D (`PREREGISTRO_ANOTACION_MANUAL.md`), que sigue aprobado y a la espera de
> la persona de D1. Responde a una pregunta más débil: si una **correspondencia entre imágenes**, sin ojo humano, lleva
> los landmarks 17–22 de un atlas al mismo sitio en que MusMorph los colocó en el otro. Una correspondencia de
> intensidades no es una lectura anatómica, y eso se dice en cada conclusión (§9).
>
> Antecedentes: MT-C (`RESULTADOS_HOMOLOGOS.md`) mostró que la diferencia entre los atlas E15.5 y E18.5 se concentra
> en los landmarks 17–22 (83 % de |a₂₂|²) [HV]. Los landmarks de los especímenes salen de registrar cada imagen al
> atlas de su estadio, así que no separan biología de anotación. MT-A v2 y v3 (`RESULTADOS_ATLAS_v2.md`,
> `RESULTADOS_ATLAS_v3.md`) mostraron que nuestro registro, incluso limitado a la cabeza, **no mejoró** los landmarks
> del atlas sin mover en ninguno de 4 especímenes con B-spline [HV]. Por eso este estudio pone su puerta de registro
> antes que nada y predice que lo más probable es que no pase (§7).
> Etiquetas: [HV] verificado · [EI] evidencia indirecta · [HIP] hipótesis · [PROP] propuesta · [PV] pendiente.
> Solo datos animales publicados (MusMorph/IMPC, FaceBase, CC BY 4.0, Devine et al. 2022, *Sci Data* 9:230,
> doi:10.1038/s41597-022-01338-x). Nada humano ni clínico.

## 0. Decisiones del autor (6 dic 2026: se aceptan las cuatro propuestas)

| # | Decisión | Propuesta | Alternativa |
|---|---|---|---|
| E1 | ¿Se hace MT-E? | **Sí**, ahora: no depende de nadie, cuesta unas horas de cálculo y no toca el ciego de MT-D | No hacerlo: tras cuatro MT-A no evaluables, el registro tiene poca probabilidad de pasar la puerta |
| E2 | Registrador | **SimpleITK** (Apache 2.0, ya instalado) con `register_head` de MT-A v3 sin cambios | elastix o ANTs: exigen instalar y descargar (se pediría permiso antes) y una prueba nueva |
| E3 | Candidatos | **Los tres de MT-A v3**: C1 afín de cabeza, C2 + B-spline 4³, C3 + B-spline 8³ | Solo C1. Es más rápido, pero una afín no puede seguir un cambio local en 17–22 |
| E4 | Cuándo | **Antes de que empiece MT-D**, sin enseñar nada al anotador | Esperar a MT-D. No cambia nada de MT-D, solo el calendario |

## 1. Pregunta

Si la diferencia entre los atlas en los landmarks 17–22 es anatómica y los dos atlas se anotaron de forma coherente,
un registro que alinee bien las dos imágenes de cabeza debería llevar los landmarks 17–22 de un atlas a la posición
que MusMorph les dio en el otro. Si uno de los atlas se anotó de otra forma en esa región, los puntos transferidos
caerán en otro sitio y la diferencia entre atlas se reducirá.

**Pregunta MT-E.** Transferidos por registro de imagen de un atlas al otro, ¿reproducen los landmarks 17–22 la
diferencia entre atlas que encontró MT-C?

## 2. Datos (todos ya en disco)

| Elemento | Origen | Estado |
|---|---|---|
| Imágenes de atlas | `data/external/musmorph/atlas/IMPC_E1{5,8}.5_Body_Atlas.mnc` (FaceBase) | [HV] en disco |
| Landmarks de MusMorph en los atlas | `IMPC_E1{5,8}.5_Head_Atlas_Landmarks.tag`, filas 1–22 | [HV] usados en MT-C |
| Espacio común de imagen y `.tag` | Puerta G0-e de MT-D (enmendada, D-1) | [HV] superada el 24 nov |
| Espacio tangente, **a** y **d** de MT-C | `results/morpho_trace/mtc/analisis.json` y `geovida.atlas_anchor` | [HV] |

**Lo que ya se ha visto (declarado):** todo MT-B y MT-C, incluidos la dirección y el tamaño de **a**ᵢ en cada
landmark, y los resultados de MT-A v2 y v3. Por eso todos los parámetros quedan fijados aquí, antes de ejecutar nada,
y no se ajustan después.

## 3. Método (fijo)

1. **Imágenes.** Cada atlas reducido ×4 (`FACTOR = 4`, como en MT-A v2 y v3) y recortado a la caja de sus 540 puntos
   de MusMorph ampliada 2 mm (`CROP_MM`). La métrica solo se evalúa dentro de la caja ampliada 1 mm (`MASK_MM`). Es lo
   mismo que `prepare` y `register_pair` de `scripts/mta_v3.py`. La caja contiene toda la cabeza: no señala dónde
   están los landmarks 17–22.
2. **Inicialización sin los landmarks objetivo.** Afín de mínimos cuadrados (`ae.landmark_affine`) entre los dos
   atlas usando **solo 12 landmarks: los 1–16 menos las 4 referencias de MT-D (10, 15, 9 y 8)**. No se usan los
   landmarks 17–22 ni los 515 semilandmarks, que se interpolan a partir de los 22 (incluidos los 17–22) y filtrarían
   la respuesta. Las 4 referencias quedan fuera para servir de control independiente (G1-r).
3. **Registro.** `ae.register_head` sin cambios: afín con información mutua de Mattes dentro de la máscara y, sobre
   ella, B-spline de malla 4³ (C2) y 8³ (C3). C1 es la afín sola. **5 semillas de muestreo** por candidato:
   20261205 + k, con k = 0…4.
4. **Dos sentidos.** E15.5 → E18.5 (imagen fija E15.5; se transfieren sus landmarks al espacio de E18.5) y
   E18.5 → E15.5. Cada sentido da su propio resultado; no se promedian.
5. **Transferencia.** `ae.transfer_points` con la transformada fija → móvil, la misma cadena que la nota
   `VERIFICACION_REGISTRO.md` comprobó con una deformación conocida (error mediano 0,007 mm) [HV].

## 4. Análisis (fijo)

1. **Configuración con puntos transferidos.** En el sentido 15 → 18, en la configuración del atlas E18.5 se
   sustituyen las filas 17–22 por los puntos transferidos desde E15.5 (las filas 1–16 son las de MusMorph). En el
   sentido 18 → 15, lo mismo en la del atlas E15.5. Se proyecta al espacio tangente de MT-C y se obtiene **a**ᵃᵘᵗ con
   `ml.manual_atlas_difference`, sin cambios.
2. **q** = ⟨**a**ᵃᵘᵗ₁₇₋₂₂, **a**₁₇₋₂₂⟩ / |**a**₁₇₋₂₂|² (`ml.q_value`), como en MT-D: 1 = la transferencia reproduce
   toda la diferencia de MusMorph en 17–22; 0 = nada.
3. **rᵃᵘᵗ** = |**d**₂₂ − **a**ᵃᵘᵗ| / |**d**₂₂| (`ml.r_manual`), para comparar con el r₂₂ = 0,206 de MT-C.
4. **Variación.** Para el candidato elegido en G1-r, los 10 valores de q (5 semillas × 2 sentidos). Es solo la
   variación del optimizador y del sentido: **no es un intervalo de confianza** y no recoge el error sistemático del
   registro, que solo acotan las puertas.
5. **Descriptivo.** Por landmark y sentido, la distancia en mm entre punto transferido y punto de MusMorph, para los
   22 landmarks (los 12 de la inicialización, las 4 referencias y los 6 objetivo).

## 5. Hipótesis y criterios (fijos)

* **MT-E1 (primaria) — la transferencia automática reproduce la diferencia en 17–22.** *Reproducida* si los 10
  valores de q están en [0,75; 1,25]. *No reproducida* si los 10 son ≤ 0,50. *No concluyente* en otro caso, incluido
  que los dos sentidos discrepen.
* **MT-E2 (secundaria) — con los puntos transferidos sigue habiendo d ≈ a.** Criterio de MT-B1 sobre los 10 rᵃᵘᵗ:
  apoyada si todos son ≤ 0,25; refutada si todos son ≥ 0,50.
* **MT-E3 (descriptiva).** Tabla del §4.5 y valores de q de los candidatos no elegidos (sin veredicto).

## 6. Puertas (en este orden; si una falla, el estudio se para y es no evaluable)

| Puerta | Qué se comprueba | Criterio |
|---|---|---|
| **G1-s** Control positivo sintético (por candidato) | Cada atlas se registra contra **una copia de sí mismo deformada** por una deformación suave conocida (spline de placa delgada) que mueve sus landmarks 17–22 lo mismo que MusMorph los separa entre atlas (vectores llevados al marco de ese atlas con la afín del §3.2) y deja quietos los otros 16. q_sim = Σᵢ⟨T(Mᵢ) − Mᵢ, vᵢ⟩ / Σᵢ\|vᵢ\|² sobre 17–22 | Mediana de las 5 semillas de q_sim en [0,75; 1,25] en los dos atlas. Si un candidato no la pasa, queda descartado |
| **G1-r** Referencias en el par real | Error de los 4 landmarks de referencia transferidos (que no entraron en la inicialización), llevado al espacio tangente de MT-C como en G0-ε de MT-D | Mediana de las 4 ≤ 0,5 · mediana de \|**a**ᵢ\| en 17–22, en los dos sentidos y en la mediana de las semillas |
| **Selección** | Entre los candidatos que pasan G1-s y G1-r, el de menor error mediano de las referencias. **No usa q** | Al menos un candidato apto |

G1-s mide si el registro es capaz de seguir un cambio local del tamaño de la diferencia buscada; con la misma imagen
a los dos lados es una prueba fácil, necesaria pero no suficiente. G1-r mide si alinea bien las dos imágenes reales
fuera de la región objetivo. El sintético usa el tamaño de **a**, que ya se conoce; como no hay ojo humano, eso no
rompe ningún ciego, y se declara.

## 7. Predicciones escritas de antemano

| Predicción | Probabilidad |
|---|---|
| Algún candidato pasa G1-s | 55 % |
| Algún candidato pasa G1-s y G1-r | 25 % |
| Si pasan las puertas: MT-E1 reproducida | 45 % |
| Si pasan las puertas: MT-E1 no reproducida | 25 % |
| El candidato elegido es C1 (afín) | 50 % |

G1-r es baja porque en MT-A v3 ni siquiera el registro dentro del mismo estadio superó a los landmarks sin mover, y
aquí la diferencia de forma y de construcción entre atlas (vóxel de 0,027 frente a 0,054 mm; atlas de origen
distinto) es mayor [HV para los vóxeles; HIP para la consecuencia].

## 8. Qué significará cada resultado (antes de verlo)

| Resultado | Conclusión | Siguiente paso |
|---|---|---|
| Reproducida | Una correspondencia de imagen, en los dos sentidos, lleva 17–22 adonde MusMorph los puso: la anotación de los dos atlas es coherente con sus imágenes en esa región | MT-D sigue siendo necesaria para una lectura anatómica independiente |
| No reproducida | La correspondencia de imagen no apoya la colocación de 17–22 en uno de los atlas. Puede ser anotación o un registro que suaviza un cambio local (G1-s lo acota, no lo descarta) | Mirar en qué sentido y en qué landmarks se concentra; MT-D decide |
| No concluyente | Los sentidos o las semillas no se ponen de acuerdo | Documentar; no se repite con otros parámetros sin preregistro nuevo |
| Falla G1-s | El registro no sigue un cambio local de ese tamaño ni siquiera con la misma imagen | Quinto registro no evaluable; no se insiste con SimpleITK sin decisión del autor |
| Falla G1-r | El registro no alinea las dos imágenes reales lo bastante bien fuera de 17–22 | Igual; el resultado se publica como negativo |

## 9. Qué no se puede concluir

* Que los puntos transferidos sean anatómicamente correctos: el registro iguala intensidades, no reconoce estructuras.
* Nada sobre la variación entre observadores ni sobre el error de anotación humana: eso es MT-D.
* Que una «no reproducción» pruebe un error de anotación en MusMorph: también puede venir del suavizado del registro.
* Dos atlas, solo la cabeza, solo ratón; nada sobre humanos ni uso clínico.

## 10. Ejecución (si el autor aprueba)

1. Subir este preregistro aprobado.
2. Código: `scripts/mte_transferencia.py` (órdenes `gates`, `analyze`) reutilizando `ae.register_head`,
   `ae.landmark_affine`, `ae.transfer_points`, `ml.manual_atlas_difference`, `ml.q_value` y `ml.r_manual` sin
   cambios; la deformación sintética de G1-s, nueva, en `src/geovida/auto_transfer.py`.
3. Pruebas con datos sintéticos, antes de tocar los atlas: q = 1 cuando los puntos transferidos son los de MusMorph;
   q_sim = 1 con una transformada exacta; la inicialización no lee las filas 17–22 ni las referencias (la prueba
   cambia esas filas y comprueba que la afín inicial no cambia).
4. CI en verde. Después, `gates` y, solo si pasan, `analyze`. Coste estimado: 30 registros reales y 30 sintéticos;
   del orden de 1–2 h [HIP, a partir de los 16 min de 12 registros en MT-A v3].
5. Resultados en `docs/morpho_trace/RESULTADOS_TRANSFERENCIA_ATLAS.md`, sea cual sea el veredicto; brutos fuera de
   git en `results/morpho_trace/mte/`.

## 11. Desviaciones

(Ninguna al subir este preregistro.)

### Notas de ejecución

* **6 dic 2026 — código, pruebas y CI antes de tocar los atlas** (no cambia ningún criterio).
  * Preregistro aprobado en 4b2e498; código (`src/geovida/auto_transfer.py`, `scripts/mte_transferencia.py`) y
    pruebas sintéticas (`tests/test_mte_transferencia.py`, 9) en 065ebac. Las pruebas cubren el §10.3 y, además, que
    el campo de deformación de G1-s se pasa a ITK con el orden de ejes correcto (lleva Mᵢ + vᵢ a Mᵢ y deja quietos
    los otros 16).
  * La CI de la rama fallaba desde 0297600 (4 dic) por dos causas ajenas a MT-E: `portal/catalogo.json`, regenerado
    el 1 dic, no se había subido (9c43c5d), y `test_portal_v2` aceptaba en Windows una ruta con «\» final que en Linux
    no existe (f622349). Con las dos corregidas, CI en verde en f622349 (Python 3.12 y 3.13 y navegador).
  * Detalles fijados en el código antes de ejecutar: la selección usa la mediana de los 10 errores de referencia
    (5 semillas × 2 sentidos); en G1-s la spline deja quietas también las 8 esquinas del recorte; el mínimo del
    determinante jacobiano de la deformación sintética se informa (descriptivo, no es puerta). `gates` guarda los
    puntos transferidos sin calcular ningún q; q solo se calcula en `analyze`, si las puertas pasan.
* **6 dic 2026 — puertas: MT-E no evaluable (G1-s).** 20 registros (10 reales, 10 sintéticos) en 4473 s. G1-s falló
  en E18.5 con los tres candidatos (mediana de q_sim: C1 −0,12; C2 0,08; C3 −0,04); G1-r pasó con los tres. Según el
  §6, no se ejecutó `analyze`: no se ha calculado ningún q ni ningún r con los puntos reales. Informe en
  `docs/morpho_trace/RESULTADOS_TRANSFERENCIA_ATLAS.md`.
