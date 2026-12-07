# Resultados — MT-E: transferencia automática de los landmarks 17–22 entre los dos atlas (6 dic 2026)

> Preregistro: `docs/morpho_trace/PREREGISTRO_TRANSFERENCIA_ATLAS.md`, aprobado por el autor el 6 dic y subido en
> 4b2e498, antes del código y de cualquier cálculo. Código: `src/geovida/auto_transfer.py` y
> `scripts/mte_transferencia.py` (065ebac), con CI en verde en f622349. Datos: MusMorph/IMPC en FaceBase (CC BY 4.0,
> Devine et al. 2022, doi:10.1038/s41597-022-01338-x). Resultados brutos fuera de git: `results/morpho_trace/mte/`
> (`registros.json`, `gates.json`, `gates.log`). Solo datos animales; nada humano ni clínico.
> Etiquetas: [HV] verificado · [EI] evidencia indirecta · [HIP] hipótesis · [PROP] propuesta.

## 1. Veredicto

**MT-E1, MT-E2 y MT-E3: no evaluables.** Falló la puerta **G1-s** (control positivo sintético): ningún candidato
recuperó la deformación conocida en el atlas E18.5 [HV, `gates.json`]. Según el §6 y el §8 del preregistro, el estudio
se para aquí: **no se ejecutó `analyze` y no se ha calculado ningún q ni ningún r** con los puntos reales. Los puntos
transferidos quedan guardados en `registros.json`, sin usar.

Es el quinto intento de registro no evaluable del proyecto (MT-A v1.0, v1.1, v2, v3 y MT-E). Los 20 registros (10
reales y 10 sintéticos) tardaron 4473 s (unos 75 min).

## 2. Puertas

| Puerta | Criterio | Resultado | Estado |
|---|---|---|---|
| **G1-s** · control positivo | Mediana de las 5 semillas de q_sim en [0,75; 1,25] en los dos atlas | Ningún candidato en E18.5 (tabla del §3) | **Fallida** [HV] |
| G1-r · referencias | Mediana de las 4 referencias ≤ 0,5 · mediana \|aᵢ\| (17–22) = 0,0294, en los dos sentidos | C1, C2 y C3 la cumplen (§4) | Superada [HV] |
| Selección | Al menos un candidato que pase G1-s y G1-r | Ninguno | **Fallida** [HV] |

## 3. G1-s: q_sim (1 = recupera toda la deformación conocida; 0 = nada)

| Candidato | E15.5: mediana (5 semillas) | E18.5: mediana (5 semillas) | ¿Pasa? |
|---|---|---|---|
| C1 · afín | 0,021 | −0,119 | No |
| C2 · + B-spline 4³ | **0,832** | 0,080 | No |
| C3 · + B-spline 8³ | 0,639 | −0,040 | No |

Valores por semilla en `gates.json`. La dispersión entre semillas es pequeña (E15.5, C2: 0,822–0,838; E18.5, C2:
−0,008–0,209): el fallo no es inestabilidad del optimizador.

La deformación sintética no tenía pliegues: el mínimo del determinante jacobiano de W fue 0,69 (E15.5) y 0,34
(E18.5). El desplazamiento impuesto en los landmarks 17–22 fue de 0,61–1,32 mm en E15.5 y de 0,81–1,90 mm en E18.5,
es decir, de 4 a 9 vóxeles de la imagen reducida de E18.5 (0,216 mm) [HV, `registros.json`].

## 4. G1-r: error de las 4 referencias en el espacio tangente (mediana de las semillas)

| Candidato | E15.5 → E18.5 | E18.5 → E15.5 | ¿Pasa? (límite 0,0294) |
|---|---|---|---|
| C1 | 0,0228 | 0,0146 | Sí |
| C2 | 0,0112 | 0,0092 | Sí |
| C3 | 0,0110 | 0,0074 | Sí |

Las referencias quedaron fuera de la inicialización, así que esto sí es un control independiente: el registro alinea
bien las dos imágenes reales lejos de 17–22. Pero no basta, porque G1-s muestra que en E18.5 el registro no sigue un
cambio local de ese tamaño.

## 5. Predicciones frente a resultado

| Predicción (§7) | Probabilidad dada | Resultado |
|---|---|---|
| Algún candidato pasa G1-s | 55 % | **No** |
| Algún candidato pasa G1-s y G1-r | 25 % | **No** |
| MT-E1 reproducida / no reproducida (si pasan las puertas) | 45 % / 25 % | No se llega a evaluar |
| El candidato elegido es C1 | 50 % | No hay candidato |

La predicción que más falló fue que G1-r sería la puerta difícil: pasó con los tres candidatos, y la que falló fue
G1-s.

## 6. Qué se puede y qué no se puede decir

* **Se puede:** con este registrador y estos parámetros (SimpleITK, imágenes reducidas ×4, B-spline de malla 4³ u
  8³), una correspondencia automática entre los atlas no es capaz de seguir, en E18.5, un desplazamiento local de
  0,8–1,9 mm en los landmarks 17–22, aunque la imagen sea la misma a los dos lados [HV].
* **No se puede:** nada sobre si la diferencia entre atlas en 17–22 es biológica o técnica. MT-E no aporta evidencia
  en ningún sentido.
* **Posibles causas [HIP, no comprobadas]:** la rejilla gruesa de E18.5 tras reducir ×4; una malla B-spline que, sobre
  el recorte de la cabeza de E18.5, es demasiado gruesa para un cambio tan local; o el contraste de la imagen de E18.5
  en esa región. Que C2 casi pase en E15.5 (0,83) y no en E18.5 apunta a algo propio de la imagen de E18.5, pero no se
  ha comprobado.

## 7. Qué sigue (decisión del autor)

Según el §8 del preregistro, **no se insiste con SimpleITK sin decisión del autor**, y no se ha probado ninguna
variante. MT-D, la anotación manual independiente, sigue siendo el único camino aprobado para responder la pregunta, y
sigue esperando a la persona de D1.

[PROP] Si el autor quisiera otro intento automático, haría falta un preregistro nuevo, con G1-s como primera puerta y
probado solo en el control sintético antes de tocar el par real: por ejemplo, el atlas E18.5 a resolución completa o
reducido ×2, o un registrador distinto (elastix o ANTs, lo que exige pedir permiso para descargarlo).

**6 dic 2026:** a petición del autor se redactó ese borrador, y el autor lo aprobó el mismo día:
`docs/morpho_trace/PREREGISTRO_TRANSFERENCIA_ATLAS_v2.md` (MT-F). Reduce E18.5 solo ×2 (0,108 mm, la misma
rejilla que E15.5 ×4), deja converger al optimizador y prueba solo el control sintético antes de tocar el
par real. Al redactarlo se miró en `registros.json` cómo terminó cada optimizador (la afín llegó al máximo de
iteraciones en todos los registros); no se calculó nada nuevo. **6 dic: MT-F también es no evaluable** (falla
G1-s en E18.5 con los cuatro candidatos; `RESULTADOS_TRANSFERENCIA_ATLAS_v2.md`) y se cierra la vía SimpleITK.
