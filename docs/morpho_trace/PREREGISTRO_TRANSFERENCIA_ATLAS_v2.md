# Preregistro — MT-F: segundo intento de transferencia automática de los landmarks 17–22, con el control sintético como primera etapa (6 dic 2026)

> **Aprobado por el autor el 6 dic 2026, tal como estaba escrito el borrador** (decisiones del §0: las cuatro
> propuestas). Es la decisión del autor que pedía MT-E §8 para volver a usar SimpleITK. Al subirlo no se ha calculado
> nada nuevo: ningún registro, ninguna imagen ×2, ningún q. Después se sube el código con sus pruebas y CI en verde,
> y solo entonces se ejecuta.
>
> **Relación con MT-D y MT-E.** No sustituye a MT-D (`PREREGISTRO_ANOTACION_MANUAL.md`), que sigue aprobado y a la
> espera de la persona de D1; MT-F no le enseña nada al anotador. Repite la pregunta de MT-E
> (`PREREGISTRO_TRANSFERENCIA_ATLAS.md`), con su misma deformación sintética, sus mismas referencias y sus mismos
> criterios de análisis. Cambia **solo el registro**, y lo prueba primero en el control sintético, sin tocar el par
> real (etapa S).
>
> Etiquetas: [HV] verificado · [EI] evidencia indirecta · [HIP] hipótesis · [PROP] propuesta · [PV] pendiente.
> Solo datos animales publicados (MusMorph/IMPC, FaceBase, CC BY 4.0, Devine et al. 2022, *Sci Data* 9:230,
> doi:10.1038/s41597-022-01338-x). Nada humano ni clínico.

## 0. Decisiones del autor (6 dic 2026: se aceptan las cuatro propuestas)

| # | Decisión | Propuesta | Alternativa |
|---|---|---|---|
| F1 | ¿Se hace MT-F? | **Sí**, solo la etapa S primero: unas horas de cálculo, sin datos nuevos ni descargas, y si falla se para sin tocar el par real | **No**: cinco registros no evaluables son argumento suficiente para esperar a MT-D. Es una opción razonable |
| F2 | Registrador | **SimpleITK** (Apache 2.0, ya instalado), con los cambios del §3 | elastix (Apache 2.0) o ANTs (Apache 2.0): exigen pedir permiso para descargarlos e instalarlos, una prueba de la cadena nueva y un borrador distinto |
| F3 | Candidatos | **Los cuatro del §3** (K1–K4) | Solo K1 y K2 (cambiar solo la resolución): más rápido, pero no ataca que la afín nunca convergiera (§2) |
| F4 | Si la etapa S falla | **Se cierra MT-F como no evaluable y no hay MT-G con SimpleITK** | Dejarlo abierto a otro borrador |

## 1. Pregunta

La de MT-E: transferidos por registro de imagen de un atlas al otro, ¿reproducen los landmarks 17–22 la diferencia
entre atlas que encontró MT-C? MT-F añade una pregunta previa, que se responde sola y se publica sea cual sea el
resultado:

**Pregunta S.** Con el atlas E18.5 a la misma rejilla física que E15.5 (0,108 mm) y un optimizador que llegue a
converger, ¿recupera el registro de SimpleITK la deformación sintética conocida en los dos atlas?

## 2. Lo que ya se ha visto (declarado)

Todo MT-A v1.0–v3, MT-B, MT-C y MT-E, en particular [HV, `results/morpho_trace/mte/`]:

* q_sim (mediana de 5 semillas) en E15.5: C1 0,021; C2 0,832; C3 0,639. En E18.5: C1 −0,119; C2 0,080; C3 −0,040.
* G1-r pasó con los tres candidatos (límite 0,0294).
* El atlas E15.5 tiene vóxel de 0,027 mm y el E18.5 de 0,054 mm. Con la misma reducción ×4, la rejilla de E18.5
  (0,216 mm) tiene el doble de lado de vóxel que la de E15.5 (0,108 mm), y unas 8 veces menos vóxeles por mm³. El
  desplazamiento sintético en 17–22 fue de 4 a 9 vóxeles en E18.5.
* **Visto al redactar este borrador, en `registros.json`:** la afín terminó por el máximo de 200 iteraciones en
  **todos** los registros, reales y sintéticos, y la B-spline (L-BFGS-B, 50 iteraciones) terminó con «User
  requested». Los registros sintéticos de E18.5 tardaron 40–64 s frente a 400–415 s en E15.5.

Por eso los parámetros se fijan aquí y no se ajustan después. Los candidatos se eligieron **después** de ver el
fallo de MT-E, a partir de dos causas posibles que el informe de MT-E §6 dejó como [HIP]: la rejilla gruesa de
E18.5 y un optimizador que no llega a converger. Elegir candidatos así, sin ver ningún q del par real, no rompe
ningún ciego, pero sí hace que la etapa S sea **un control del registro y no una prueba de la hipótesis**. Se
declara.

## 3. Método (fijo)

1. **Rejilla común.** E15.5 reducido ×4 (0,108 mm; la caché de MT-E, sin cambios). E18.5 reducido **×2**
   (0,108 mm), leído del MINC del atlas con `ae.stream_volume(..., factor=2)` y guardado en caché aparte
   (`*_x2.npz`). Recorte y máscara como en MT-E (`CROP_MM` 2, `MASK_MM` 1).
2. **Inicialización.** La de MT-E, sin cambios: afín de mínimos cuadrados con los 12 landmarks (1–16 menos 10, 15, 9
   y 8).
3. **Candidatos.** Todos con información mutua de Mattes en la máscara, muestreo regular, 20 % de muestras y
   5 semillas nuevas (20261210 + k, k = 0…4; no coinciden con las de MT-E). C1 (afín sola) no se repite: no puede seguir un cambio local y en MT-E dio
   q_sim ≈ 0.

   | Candidato | Afín | B-spline | Qué cambia frente a MT-E |
   |---|---|---|---|
   | K1 | 200 iteraciones, pirámide [4, 2, 1] | malla 4³, 50 iteraciones, pirámide [2, 1] | Solo la rejilla de E18.5 (C2 a 0,108 mm) |
   | K2 | igual que K1 | malla 8³, igual que K1 | Solo la rejilla de E18.5 (C3 a 0,108 mm) |
   | K3 | **1000** iteraciones, pirámide [4, 2, 1] | malla 4³, **300** iteraciones, pirámide **[4, 2, 1]** | Rejilla y convergencia |
   | K4 | igual que K3 | malla 8³, igual que K3 | Rejilla y convergencia |

   K1 y K2 salen de `ae.register_head` sin cambios. K3 y K4 necesitan pasarle las iteraciones y la pirámide de la
   B-spline como argumentos, con sus valores por defecto iguales a los actuales; MT-A v3 y MT-E se reproducen sin
   cambios (§10.3).
4. **Dos sentidos y transferencia.** Como en MT-E (§3.4 y §3.5), solo en la etapa R.

## 4. Etapas y puertas (en este orden; si una falla, el estudio se para y es no evaluable)

| Etapa / puerta | Qué se comprueba | Criterio |
|---|---|---|
| **G0-m** Memoria | Leer E18.5 ×2, recortarlo y hacer un registro K1 de prueba sin guardar ningún resultado | Pico de memoria del proceso ≤ 2,5 GB (el equipo tiene 3,9 GB). Si no, MT-F no evaluable por diseño, sin más registros |
| **Etapa S · G1-s** Control positivo sintético, por candidato | El de MT-E §6, sin cambios: cada atlas contra una copia de sí mismo deformada con la spline de placa delgada que mueve 17–22 según **a** y deja quietos los otros 16 y las 8 esquinas. Se informa también el mínimo del jacobiano (descriptivo) | Mediana de las 5 semillas de q_sim en [0,75; 1,25] **en los dos atlas**. Si un candidato no la pasa, queda descartado |
| *Parada* | Si ningún candidato pasa G1-s | MT-F se cierra como no evaluable **sin registrar el par real**. Por F4, no hay otro intento con SimpleITK |
| **Etapa R · G1-r** Referencias en el par real | La de MT-E, sin cambios, solo para los candidatos que pasaron G1-s | Mediana de las 4 referencias ≤ 0,5 · mediana de \|**a**ᵢ\| en 17–22 (0,0294), en los dos sentidos |
| **Selección** | Entre los que pasan G1-s y G1-r, el de menor mediana de los 10 errores de referencia. **No usa q** | Al menos un candidato apto |

## 5. Análisis, hipótesis y criterios (los de MT-E, sin cambios)

Solo si hay candidato seleccionado: q, rᵃᵘᵗ, variación y tabla descriptiva como en MT-E §4.

* **MT-F1 (primaria).** *Reproducida* si los 10 valores de q (5 semillas × 2 sentidos) están en [0,75; 1,25]. *No
  reproducida* si los 10 son ≤ 0,50. *No concluyente* en otro caso, incluido que los dos sentidos discrepen.
* **MT-F2 (secundaria).** Sobre los 10 rᵃᵘᵗ: apoyada si todos son ≤ 0,25; refutada si todos son ≥ 0,50.
* **MT-F3 (descriptiva).** Distancias por landmark y q de los candidatos aptos no elegidos, sin veredicto.
* **MT-FS (descriptiva, siempre).** Tabla de q_sim por candidato y atlas. Se publica aunque el estudio se pare en G1-s.
  Permite comparar K1 con C2 y K2 con C3 (mismo registro, distinta rejilla en E18.5) y K3/K4 con K1/K2 (misma rejilla,
  más convergencia), **sin veredicto causal**: hay una sola deformación sintética por atlas.

## 6. Predicciones escritas de antemano

| Predicción | Probabilidad |
|---|---|
| G0-m superada | 80 % |
| Algún candidato pasa G1-s en los dos atlas | 35 % |
| En E18.5, K1 tiene mayor q_sim que C2 de MT-E (0,080) | 60 % |
| Si alguno pasa G1-s: también pasa G1-r | 70 % |
| Si pasan las puertas: MT-F1 reproducida | 45 % |
| Si pasan las puertas: MT-F1 no reproducida | 25 % |

La probabilidad de G1-s es baja porque el fallo de MT-E en E18.5 fue grande (q_sim ≤ 0,21 en todas las semillas) y
en E15.5 ningún candidato pasó de 0,84 con la rejilla que aquí se da a E18.5 [HV para las cifras; HIP para la
predicción].

## 7. Qué significará cada resultado (antes de verlo)

| Resultado | Conclusión | Siguiente paso |
|---|---|---|
| Falla G0-m | El equipo no puede registrar E18.5 a 0,108 mm | MT-F no evaluable por diseño; MT-D decide |
| Falla G1-s (ningún candidato) | Ni igualando la rejilla ni dejando converger al optimizador sigue SimpleITK un cambio local de ese tamaño. Sexto registro no evaluable | Se cierra la línea de transferencia automática con SimpleITK (F4). Solo MT-D, o un borrador nuevo con otro registrador y permiso de descarga |
| Pasa G1-s y falla G1-r | El registro sigue el cambio sintético pero no alinea bien las imágenes reales fuera de 17–22 | Negativo publicado; MT-D decide |
| Reproducida | Una correspondencia de imagen lleva 17–22 adonde MusMorph los puso, en los dos sentidos | MT-D sigue siendo necesaria para una lectura anatómica |
| No reproducida | La correspondencia de imagen no apoya la colocación de 17–22 en uno de los atlas; puede ser anotación o suavizado del registro (G1-s lo acota, no lo descarta) | Mirar sentido y landmarks; MT-D decide |
| No concluyente | Los sentidos o las semillas no se ponen de acuerdo | Documentar; no se repite |

## 8. Qué no se puede concluir

* Que los puntos transferidos sean anatómicamente correctos: el registro iguala intensidades.
* Por qué falló MT-E: con una sola deformación sintética por atlas, MT-FS es descriptivo.
* Nada sobre el error de anotación humana (eso es MT-D) ni sobre humanos o uso clínico.

## 9. Coste y riesgos

* Etapa S: 2 atlas × 5 semillas × 2 llamadas (K1/K2 comparten la afín, K3/K4 otra) = 20 llamadas. A partir de los
  400 s por llamada de E15.5 ×4 en MT-E, del orden de **3–6 h** [HIP]; K3/K4 pueden tardar varias veces más que K1/K2.
  Se ejecuta con `Start-Process` en segundo plano y con un registro de progreso, como MT-E.
* Etapa R, si se llega: hasta 20 llamadas más, del mismo orden.
* Riesgo principal: la memoria (3,9 GB). Lo controla G0-m antes de gastar horas.

## 10. Ejecución (solo si el autor aprueba)

1. Subir el preregistro aprobado (sin «BORRADOR» en el nombre ni en el título) antes de cualquier cálculo.
   Hecho el 6 dic 2026: `PREREGISTRO_TRANSFERENCIA_ATLAS_v2.md`.
2. Código: ampliar `ae.register_head` con `bspline_levels`, `bspline_sigmas` y las iteraciones como argumentos (por
   defecto, los valores actuales); `scripts/mtf_transferencia.py` con las órdenes `memcheck`, `synthetic` (etapa S),
   `real` (etapa R) y `analyze`, reutilizando `auto_transfer` sin cambios.
3. Pruebas antes de tocar los atlas: `register_head` con los argumentos por defecto da el mismo resultado que antes
   (misma semilla, mismo fantoma); la caché ×2 tiene vóxel 0,108 mm y la misma orientación que la ×4; `synthetic` no
   lee el par real; `analyze` se niega a correr si G1-s y G1-r no están superadas en el JSON.
4. CI en verde. Después, `memcheck`; `synthetic`; solo si algún candidato pasa, `real`; solo si hay seleccionado,
   `analyze`.
5. Resultados en `docs/morpho_trace/RESULTADOS_TRANSFERENCIA_ATLAS_v2.md`, sea cual sea el resultado; brutos fuera de
   git en `results/morpho_trace/mtf/`.

## 11. Desviaciones

(Ninguna al subir este preregistro.)

### Notas de ejecución

* **6 dic 2026 — código y pruebas antes de tocar los atlas** (no cambia ningún criterio).
  * Preregistro aprobado en 01c6ca6. Código: `src/geovida/auto_transfer_v2.py` (constantes, candidatos, G0-m) y
    `scripts/mtf_transferencia.py` (órdenes `memcheck`, `synthetic`, `real`, `analyze`; cada una se niega a correr si
    la anterior no está superada, y los registros se guardan uno a uno para reanudar sin repetir). Pruebas:
    `tests/test_mtf_transferencia.py` (9).
  * `ae.register_head` recibe la pirámide de la B-spline como argumento. Comprobado en un fantoma con un solo hilo:
    la versión anterior (la de la rama antes de este cambio) y la nueva con los valores por defecto dan las mismas
    transformadas y métricas con C1, C2 y C3, hasta el último decimal.
  * Detalles fijados en el código antes de ejecutar: en K3/K4 la pirámide [4, 2, 1] de la B-spline lleva suavizado
    [2, 1, 0] (el de la afín; el §3.3 no lo decía). El registro de prueba de G0-m es E18.5 ×2 contra sí mismo, con la
    configuración de K1 y la semilla 0 (fuera del estudio), sin guardar puntos: así G0-m no toca el par real ni el
    control sintético. Al cargar la caché ×2 se comprueba que la rejilla es de 0,108 mm y que tiene la orientación de
    la ×4.
* **6 dic 2026 — G0-m superada** con la CI en verde en 49a2c89: pico de memoria 0,76 GB (límite 2,5 GB), 119 s.
  Rejilla de 0,108 mm en los dos atlas; recortes de cabeza de 98 × 111 × 90 (E15.5) y 79 × 133 × 103 vóxeles
  (E18.5 ×2). Etapa S lanzada a continuación en segundo plano (`results/morpho_trace/mtf/synthetic.log`). Por los
  primeros tiempos (configuración «base» ≈ 8 min y «converge» ≈ 39 min por llamada), la etapa S durará unas 8 h, más
  que las 3–6 h estimadas en el §9; no cambia nada del diseño.
* **7 dic 2026 — etapa S: MT-F no evaluable (G1-s).** 20 llamadas en 18 125 s. En E15.5, K3 0,971 y K4 0,955; en
  E18.5 los cuatro candidatos dan q_sim negativo (K1 −0,132; K2 −0,153; K3 −0,177; K4 −0,206). Según el §4, no se
  registró el par real y no se ha calculado ningún q ni ningún r. Por F4 se cierra la transferencia automática con
  SimpleITK. Después de ver el resultado se comprobó, sin cambiar nada, que la deformación sintética está bien
  construida en E18.5 (error de 1–3 µm). Informe en `docs/morpho_trace/RESULTADOS_TRANSFERENCIA_ATLAS_v2.md`.
