# Preregistro — MT-K: contraste local de la imagen en los landmarks 17–22 de los dos atlas (6 dic 2026)

> **Aprobado por el autor el 6 dic 2026, tal como estaba escrito el borrador** (decisiones del §0: las cuatro
> propuestas). Al subir la aprobación no se ha calculado nada: ningún gradiente, ningún percentil, ninguna razón.
> Después se sube el código con sus pruebas y la CI en verde, y solo entonces se ejecuta.
>
> **Qué es y qué no es.** Un estudio **descriptivo** de la imagen, sin registro y sin hipótesis biológica. No es un
> intento más de transferencia automática: respeta la decisión F4 de MT-F (no más registros con SimpleITK). No coloca,
> corrige ni sugiere ningún landmark (regla D1 de MT-D). Usa solo las posiciones publicadas de los landmarks de los
> atlas, que ya se han visto en MT-B, MT-C, MT-E y MT-F.
>
> **Para qué sirve.** MT-E y MT-F dejaron como hipótesis [HIP] que la región de los landmarks 17–22 tiene poco contraste
> en el atlas E18.5. Si fuera así, la persona de MT-D (parte A: anotar a mano esos mismos atlas) también tendría
> dificultad para colocarlos, y MT-D podría acabar no evaluable por su propia regla (un landmark con menos de 3
> repeticiones válidas). Conviene saberlo **antes** de empezar a anotar, mientras el autor aún puede decidir sobre MT-D.
>
> Etiquetas: [HV] verificado · [EI] evidencia indirecta · [HIP] hipótesis · [PROP] propuesta · [PV] pendiente.
> Datos: atlas E15.5 y E18.5 de MusMorph (FaceBase 6-2EPY; licencia no declarada en la ficha, rigen los términos de uso
> de FaceBase: **solo uso local**, no se redistribuye ninguna imagen; errata E32). Solo se publican cifras agregadas.
> Nada humano ni clínico.

## 0. Decisiones del autor (6 dic 2026: se aceptan las cuatro propuestas)

| # | Decisión | Propuesta | Alternativa |
|---|---|---|---|
| K1 | ¿Se hace MT-K? | **Sí.** Minutos de cálculo con las imágenes ya reducidas que hay en el equipo; sin descargas, sin instalar nada y sin registro | **No**: esperar a MT-D y ver directamente si el anotador puede colocar los puntos |
| K2 | ¿Cuándo se publican los resultados? | **Después de la parte A de MT-D.** Hasta entonces el archivo de resultados queda fuera de git y en el repositorio solo se sube su SHA-256 (compromiso con fecha). El autor lo lee en local. Así el anotador, que no debe ver resultados sobre estos landmarks (MT-D §3.2), no puede encontrarlos en el repositorio | **Publicarlos ya** y añadir este documento a la lista de lo que el anotador no debe leer. Más transparente al momento, pero confía en que el anotador no lo lea |
| K3 | Resolución | **Principal en la rejilla común de 0,108 mm** (la de MT-F, la misma en los dos atlas). **Sensibilidad a la resolución nativa** de cada atlas (0,027 y 0,054 mm), que es la que verá el anotador, solo si cabe en memoria (G0-m) | Solo la rejilla común: más simple, pero no es lo que verá el anotador |
| K4 | Consecuencias para MT-D | **Ninguna automática.** Si el autor quisiera cambiar MT-D (por ejemplo, más repeticiones), sería una enmienda aparte, aprobada antes de la primera sesión de anotación, como la D-1 | Fijar ya una enmienda condicionada al resultado |

## 1. Pregunta

En la imagen de cada atlas, ¿tiene la región alrededor de los landmarks 17–22 menos estructura de bordes que la de los
otros 16 landmarks anatómicos, y menos en E18.5 que en E15.5?

Es una pregunta sobre la imagen, no sobre la anatomía ni sobre la causa del fallo de MT-E y MT-F. Aunque el resultado
fuera «poco contraste», no demostraría que esa sea la causa: solo la haría más o menos plausible.

## 2. Lo que ya se ha visto (declarado)

* Todo MT-A a MT-F, en particular las posiciones de los 22 landmarks de los dos atlas y la diferencia **a** entre
  ellos (MT-C: el 83 % de \|**a**₂₂\|² está en 17–22).
* **MT-F §4 [EI, 6 puntos]:** en la comprobación de la cadena, la intensidad de la imagen fija en los 6 landmarks
  17–22 fue casi la misma en E18.5 (0,2 en los seis) y más variada en E15.5 (0,2–0,4). Este dato motivó el estudio. Es
  la intensidad en un punto, no una medida de contraste, y no se reutiliza como resultado.
* No se ha mirado ninguna imagen ni ningún gradiente alrededor de los landmarks con este fin.

## 3. Método (fijo)

1. **Imágenes.** Las cachés reducidas de MT-F: E15.5 ×4 y E18.5 ×2, las dos a 0,108 mm, con las comprobaciones de
   `load_atlas` de `scripts/mtf_transferencia.py` (vóxel, orientación y landmarks iguales a los de MT-C). Recorte de
   cabeza `ae.head_box(tags, mte.CROP_MM)`, sin cambios.
2. **Tejido.** Vóxeles del recorte por encima del umbral de Otsu del propio recorte.
3. **Gradiente.** Módulo del gradiente gaussiano, σ = 1 vóxel (0,108 mm):
   `scipy.ndimage.gaussian_gradient_magnitude`.
4. **Medida principal, G.** Para un punto *p* y un radio ρ: mediana del gradiente en la esfera de radio ρ centrada en
   *p* (todos los vóxeles de la esfera), dividida por la mediana del gradiente en el tejido de todo el recorte. Es
   adimensional y no depende de la escala de intensidades de cada atlas. G = 1: tanta estructura de bordes como el
   tejido típico de la cabeza; G < 1: menos.
5. **Medida secundaria, R.** (P90 − P10 de la intensidad en la esfera) / (P99 − P1 de la intensidad en el tejido del
   recorte).
6. **Radios.** ρ = **0,5 mm** (principal), y 0,3 y 0,8 mm (sensibilidad).
7. **Grupos de landmarks.** Objetivo: 17–22 (6 puntos). Comparación: 1–16 (16 puntos).
8. **Distribución de referencia.** G en 500 vóxeles de tejido elegidos al azar en cada recorte (semilla **20261206**),
   con los mismos radios. Sirve para situar cada grupo (percentil), no para decidir.
9. **Sensibilidad a la resolución nativa (K3).** Lo mismo, con σ y radios en mm iguales, sobre el recorte leído a la
   resolución nativa del atlas, solo si G0-m lo permite.

## 4. Puertas (en este orden; si una falla, el estudio se para)

| Puerta | Qué se comprueba | Criterio |
|---|---|---|
| **G0-c** Cadena | Cachés presentes, vóxel 0,108 mm y orientación iguales, landmarks iguales a MT-C (las comprobaciones de MT-F, sin cambios) | Todo correcto |
| **G0-s** Esferas dentro | Cada esfera de 0,8 mm cabe entera en el recorte | Si no cabe, ese landmark queda fuera y se informa. Si quedan fuera más de 1 de los 17–22 en algún atlas, MT-K no evaluable |
| **G1** Control de la medida (en las pruebas de software, antes de tocar los atlas) | Fantoma 3D: esfera de bordes nítidos con ruido gaussiano sobre fondo uniforme | (a) G en el borde ≥ 2 × G en el interior uniforme; (b) G y R cambian menos de un 1 % si la intensidad se multiplica por 3 y se le suma una constante |
| **G0-m** Memoria (solo para la sensibilidad nativa) | Leer y recortar cada atlas a resolución nativa y calcular su gradiente | Pico ≤ 2,5 GB. Si no, la sensibilidad nativa no se hace y se declara; no afecta a lo principal |

## 5. Resultados que se calculan y cómo se clasifican

* **Q1 (principal), por atlas:** mediana de G en 17–22 / mediana de G en 1–16.
* **Q2:** mediana de G en 17–22 de E18.5 / mediana de G en 17–22 de E15.5.
* Lo mismo con R (secundario).

Clasificación de cada razón, fijada antes de calcular:

| Razón | Clase |
|---|---|
| ≤ 0,67 | **Menos contraste** (al menos un tercio menos) |
| 0,80–1,25 | **Similar** |
| ≥ 1,50 | **Más contraste** |
| Otro valor | Intermedio (no se interpreta) |

Una clase es **robusta** si se repite con los tres radios. Con 6 y 16 puntos de una sola imagen por atlas no se hace
ninguna prueba estadística; se dan todos los valores.

* **MT-K1 (principal).** «Poco contraste en 17–22 en E18.5» si Q1(E18.5) es «menos contraste» y robusta.
* **MT-K2.** «Menos contraste en E18.5 que en E15.5 en 17–22» si Q2 es «menos contraste» y robusta.
* **MT-K3 (control).** Q1(E15.5), con la misma regla. Si 17–22 también tienen poco contraste en E15.5, la región es de
  poco contraste en los dos estadios y K1 no distingue al atlas E18.5.

## 6. Predicciones escritas de antemano

| Predicción | Probabilidad |
|---|---|
| G0-c, G0-s y G1 superadas | 90 % |
| MT-K1: poco contraste en 17–22 en E18.5 (robusta) | 45 % |
| MT-K2: menos contraste en E18.5 que en E15.5 (robusta) | 40 % |
| MT-K3: poco contraste en 17–22 también en E15.5 | 20 % |
| La sensibilidad nativa da la misma clase que la principal en Q1(E18.5) | 70 % |

La probabilidad de K1 no es alta porque el indicio de MT-F son 6 intensidades puntuales, y la intensidad en un punto no
dice nada del gradiente alrededor [HIP].

## 7. Qué significará cada resultado (antes de verlo)

| Resultado | Conclusión | Siguiente paso |
|---|---|---|
| Falla una puerta | No se puede medir con esta cadena | Se informa y se para; no hay segundo intento sin decisión del autor |
| K1 sí (y K3 no) | La región de 17–22 del atlas E18.5 tiene poca estructura de bordes. Hace más plausible, sin demostrarla, la hipótesis de MT-E/MT-F, y anticipa un riesgo para MT-D en E18.5 | El autor decide si enmienda MT-D antes de anotar (K4), por ejemplo con más repeticiones o con otro anotador |
| K1 sí y K3 sí | 17–22 están en una región de poco contraste en los dos atlas | Riesgo para MT-D en los dos atlas; misma decisión del autor |
| K1 «similar» o «más contraste» | La hipótesis del contraste pierde apoyo; la causa del fallo de MT-E/MT-F sigue sin conocerse | MT-D sigue tal cual |
| K1 intermedio o no robusta | No se puede decir nada | MT-D sigue tal cual |

En ningún caso se reabre la transferencia automática con SimpleITK (F4) ni se cambia ningún criterio de MT-D sin una
enmienda aprobada antes de la primera sesión.

## 8. Limitaciones (declaradas)

* Cada atlas es **una sola imagen**, y además un promedio de muchos especímenes, más suave que cada espécimen. El
  resultado vale para la parte A de MT-D (los atlas), no para la parte B (especímenes).
* El gradiente es una medida de «bordes», no de lo que un anatomista reconoce. Un landmark puede estar bien definido
  por la forma de la estructura aunque el borde local sea suave.
* La medida principal usa la rejilla reducida, no la resolución que verá el anotador (por eso K3).
* Las posiciones son las publicadas de MusMorph, que MT-D pone en duda en 17–22. Un error de posición de unos pocos
  vóxeles cambia poco una mediana en una esfera de 0,5 mm (unos 4–5 vóxeles de radio), pero no es cero.

## 9. Ejecución prevista

1. Si el autor aprueba: `src/geovida/local_contrast.py` (G, R, esferas, clasificación) y `scripts/mtk_contraste.py`
   con las órdenes `gates` y `measure`, y `tests/test_mtk_contraste.py` con la puerta G1. Se suben con la CI en verde
   antes de tocar los atlas.
2. `measure` escribe `results/morpho_trace/mtk/contraste.json` (fuera de git). Por K2, en el repositorio solo se sube
   su SHA-256 y la fecha hasta que termine la parte A de MT-D; entonces se publica
   `docs/morpho_trace/RESULTADOS_CONTRASTE_LOCAL.md` con todos los valores, coincidan o no con lo predicho.
3. Coste estimado: unos minutos en la rejilla común; la sensibilidad nativa, unos 10–30 min si cabe en memoria [HIP].

## 10. Notas de ejecución

* **6 dic 2026 — código.** `src/geovida/local_contrast.py`, `scripts/mtk_contraste.py` y
  `tests/test_mtk_contraste.py` (11 pruebas, incluida la puerta G1), subidos en 118ea63 con la CI en verde antes de
  leer ningún atlas.
* **6 dic 2026 — `gates`: todas superadas** [HV, `results/morpho_trace/mtk/gates.json`]. G0-c: las comprobaciones de
  MT-F, sin cambios. G1 en el fantoma: G en el borde 10,3 frente a 0,72 en el interior; cambio máximo de G y R con
  I → 3·I + 5 de 3·10⁻⁶. G0-s: ninguna esfera de 0,8 mm queda fuera en ningún atlas. G0-m: pico 1,07 GB (límite
  2,5 GB), así que se hace la sensibilidad nativa; recortes nativos de 390 × 447 × 360 vóxeles de 0,027 mm (E15.5) y
  160 × 269 × 208 de 0,054 mm (E18.5).
* **Detalle de implementación (declarado):** el recorte nativo se lee con `ml.box_slices` (la caja de índices que
  contiene la caja de mundo de MT-F) y no con `ae.crop_to_box` (vóxeles cuyo centro cae en la caja). Cubre la misma
  caja de mundo, con un borde de hasta un vóxel de diferencia; solo afecta a la sensibilidad nativa, a través de los
  normalizadores del tejido.
* **6 dic 2026 — `measure`, hecha una vez** (79 s, pico 1,18 GB). Por la decisión K2, los resultados quedan fuera de
  git hasta que termine la parte A de MT-D. Compromiso: `results/morpho_trace/mtk/contraste.json`, **SHA-256
  02f6f0b8cefe6c019b3c8af37cd712276e9327f480c31368f1355627697337e4**. El autor tiene el resumen. Al publicarlo se
  comprobará que el archivo conserva esta huella.
