# Resultados — MT-F: segundo intento de transferencia automática de los landmarks 17–22 (6–7 dic 2026)

> Preregistro: `docs/morpho_trace/PREREGISTRO_TRANSFERENCIA_ATLAS_v2.md`, aprobado por el autor el 6 dic y subido en
> 01c6ca6, antes del código y de cualquier cálculo. Código: `src/geovida/auto_transfer_v2.py` y
> `scripts/mtf_transferencia.py` (49a2c89), con CI en verde en ese commit. Datos: MusMorph/IMPC en FaceBase (CC BY 4.0,
> Devine et al. 2022, doi:10.1038/s41597-022-01338-x). Resultados brutos fuera de git: `results/morpho_trace/mtf/`
> (`g0m.json`, `etapa_s.json`, `sintetico_parcial.json`, `synthetic.log`). Solo datos animales; nada humano ni clínico.
> Etiquetas: [HV] verificado · [EI] evidencia indirecta · [HIP] hipótesis · [PROP] propuesta.

## 1. Veredicto

**MT-F no evaluable: falla la etapa S (G1-s).** Ningún candidato recupera la deformación sintética conocida en el
atlas E18.5, ni con la rejilla igualada (K1, K2) ni dejando converger al optimizador (K3, K4) [HV, `etapa_s.json`].
Según el §4 del preregistro, el estudio se para aquí: **no se registró el par real, no se ejecutaron las etapas R ni
`analyze`, y no se ha calculado ningún q ni ningún r.**

Por la decisión F4 del autor, **se cierra la transferencia automática con SimpleITK**: no habrá MT-G con este
registrador. Es el sexto intento de registro no evaluable del proyecto (MT-A v1.0, v1.1, v2, v3, MT-E y MT-F).

## 2. Puertas

| Puerta | Criterio | Resultado | Estado |
|---|---|---|---|
| G0-m · memoria | Pico ≤ 2,5 GB en el registro de prueba | 0,76 GB, 119 s | Superada [HV] |
| **G1-s** · control positivo | Mediana de las 5 semillas de q_sim en [0,75; 1,25] en los dos atlas | Ningún candidato en E18.5 (§3) | **Fallida** [HV] |
| G1-r, selección | Solo si algún candidato pasa G1-s | — | No se ejecutan |

## 3. Etapa S: q_sim (1 = recupera toda la deformación conocida; 0 = nada)

Mediana de 5 semillas (20261210–20261214). Entre paréntesis, el mínimo y el máximo de las semillas.

| Candidato | Qué cambia frente a MT-E | E15.5 | E18.5 | ¿Pasa? |
|---|---|---|---|---|
| K1 · B-spline 4³ | Rejilla de E18.5 a 0,108 mm | 0,826 (0,816–0,835) | −0,132 (−0,149 – −0,111) | No |
| K2 · B-spline 8³ | Rejilla de E18.5 a 0,108 mm | 0,640 (0,626–0,659) | −0,153 (−0,172 – −0,147) | No |
| K3 · 4³ + convergencia | Rejilla y más iteraciones | **0,971** (0,967–0,984) | −0,177 (−0,182 – −0,170) | No |
| K4 · 8³ + convergencia | Rejilla y más iteraciones | **0,955** (0,948–0,961) | −0,206 (−0,212 – −0,185) | No |

En MT-E, con E18.5 reducido ×4: C2 0,832 y 0,080; C3 0,639 y −0,040 (E15.5 y E18.5).

* **E15.5:** dejar converger al optimizador funciona. K3 y K4 recuperan el 96–97 % del desplazamiento conocido,
  frente al 83 % del mejor candidato de MT-E [HV].
* **E18.5:** los cuatro candidatos dan q_sim **negativo** en las 20 combinaciones de candidato y semilla. Los puntos
  se mueven un poco en sentido contrario al desplazamiento impuesto. Igualar la rejilla no mejora nada (K1 −0,132
  frente a C2 0,080 en MT-E), y converger empeora un poco [HV].
* Las semillas apenas cambian el resultado: el fallo no es inestabilidad del optimizador [HV].

La etapa S tardó 18 125 s (unas 5 h): 20 llamadas a `register_head`; en E15.5, «base» 400–494 s y «converge»
1806–2439 s por llamada; en E18.5, 264–524 s y 579–763 s.

## 4. Comprobación de la cadena en E18.5 (hecha después de ver el resultado; no cambia el veredicto)

Como un q_sim negativo y estable solo en un atlas podía delatar un error de código, se comprobó sobre los recortes
reales de los dos atlas (`synthetic_moving` sin cambios) [HV]:

* La transformada sintética lleva cada Mᵢ + vᵢ a Mᵢ con un error de 0,001–0,003 mm en E18.5 (0,002–0,006 mm en E15.5).
* Los dos recortes tienen la misma orientación (matriz de dirección identidad en ITK; ejes de NumPy permutados igual)
  y vóxel de 0,108 mm.
* La intensidad de la móvil en Mᵢ + vᵢ es la de la fija en Mᵢ, en los 6 landmarks de los dos atlas.

La deformación sintética está bien construida en E18.5; lo que falla es que el registro no la sigue. Un detalle
descriptivo de esa misma comprobación [EI, 6 puntos]: en la imagen fija, la intensidad en los 6 landmarks 17–22 es
casi la misma en E18.5 (0,2 en los seis) y más variada en E15.5 (0,2–0,4). Es compatible con la hipótesis de MT-E §6
de que la región de 17–22 tiene poco contraste en el atlas E18.5, pero no la comprueba.

El mínimo del determinante jacobiano de la deformación sintética fue 0,69 (E15.5) y 0,34 (E18.5), los mismos valores
que en MT-E: la deformación no tiene pliegues.

## 5. Predicciones frente a resultado

| Predicción (§6) | Probabilidad dada | Resultado |
|---|---|---|
| G0-m superada | 80 % | **Sí** |
| Algún candidato pasa G1-s en los dos atlas | 35 % | **No** |
| En E18.5, K1 tiene mayor q_sim que C2 de MT-E (0,080) | 60 % | **No** (−0,132) |
| Si alguno pasa G1-s: también pasa G1-r | 70 % | No se llega |
| MT-F1 reproducida / no reproducida | 45 % / 25 % | No se llega |

## 6. Qué se puede y qué no se puede decir

* **Se puede:** con SimpleITK (información mutua de Mattes, afín y B-spline de malla 4³ u 8³, hasta 1000 y 300
  iteraciones), un registro de cabeza no recupera, en el atlas E18.5, un desplazamiento local conocido de
  0,8–1,9 mm en los landmarks 17–22, aunque la imagen sea la misma a los dos lados y la rejilla sea la de E15.5,
  donde ese mismo registro recupera el 97 % [HV].
* **Se puede (descriptivo, MT-FS):** el fallo de MT-E en E18.5 no lo explicaban la rejilla gruesa ni la falta de
  convergencia: ninguno de los dos cambios lo arregla. En E15.5, la falta de convergencia sí costaba unos 14 puntos de
  q_sim. Con una sola deformación sintética por atlas no es un veredicto causal.
* **No se puede:** nada sobre si la diferencia entre atlas en 17–22 es biológica o de anotación. MT-F no aporta
  evidencia en ningún sentido.
* **Posibles causas que quedan [HIP, no comprobadas]:** poco contraste en la región de 17–22 del atlas E18.5 (§4); una
  métrica global (información mutua en toda la caja de la cabeza) que no «ve» un cambio local en una región casi
  uniforme.

## 7. Qué sigue

* **MT-D**, la anotación manual independiente, es el único camino aprobado que queda para responder la pregunta, y
  sigue esperando a la persona de D1 (convocatoria redactada el 5 dic).
* Por F4 no habrá otro intento con SimpleITK. [PROP] Un intento con otro registrador (elastix o ANTs) exigiría pedir
  permiso para descargarlo, un preregistro nuevo con G1-s como primera puerta y la decisión del autor. Si la causa es
  el contraste de la imagen, es probable que tampoco funcione [HIP].
