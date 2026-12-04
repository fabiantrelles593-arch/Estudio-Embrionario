# TRACE-B, decisión D-6: simulación de potencia del estudio confirmatorio (3 dic 2026)

> **Planificación, no resultado.** Datos sintéticos, más un remuestreo de los casos del piloto exploratorio, que ya
> estaban usados. Nada aquí apoya ni refuta H-B1.
> Código: `src/geovida/trace_b_power.py` (6 pruebas en `tests/test_trace_b_power.py`) y `scripts/run_trace_b_power.py`.
> Salida: `results/trace_b_power/potencia.json` (fuera de git).
> Escenarios, tamaños, repeticiones y semilla fijados en el script antes de ejecutar.

## 1. Pregunta

Si se pidieran datos nuevos (opción A del borrador), ¿cuántos embriones harían falta para que el estudio
confirmatorio de H-B1 tuviera una potencia razonable (≥ 80 %), con la regla de decisión del borrador tal como está?

La regla del borrador:
- **Apoyada:** el límite inferior del IC 95 % de la diferencia de fallo entre verdes (global − por estructura) es
  > 0, y la cobertura por estructura no baja más de 10 puntos.
- **No evaluable:** algún brazo tiene menos de 20 verdes o de 15 embriones con verde.

## 2. Diseño

- Calibración con 92 embriones, los mismos que hay hoy.
- Prueba con 30, 60, 100, 150, 200 o 300 embriones nuevos.
- 300 estudios simulados por celda, bootstrap de 1000 y semilla 20261204.
- El bootstrap vectorizado da el mismo estimador que `trace_b.compare`; hay una prueba que lo comprueba.

| Escenario | Qué representa |
|---|---|
| `piloto` | Modelo con el fallo base del piloto (8,5 % cuerpo, 41,9 % ventrículos) y con la capacidad de s_flip para anticipar el error calibrada a la AURC observada. s_flip en la misma escala en las dos estructuras |
| `piloto_escala_x3` | Igual, con la s_flip de los ventrículos en una escala 3 veces mayor |
| `nulo_mezcla`, `nulo_cuerpo` | Dos estructuras idénticas: sin ventaja real. Controlan la tasa de falsos «apoyada» |
| `remuestreo_piloto` | Sin modelo: casos reales del piloto, remuestreados por embrión, con calibración y prueba sacadas de mitades disjuntas |
| `remuestreo_nulo` | Igual, con las etiquetas de estructura barajadas: su control nulo |

## 3. Resultados (proporción de los 300 estudios)

| Escenario | n nuevos | Apoyada | No evaluable | Diferencia mediana (puntos) | Verdes global / por estructura (mediana) |
|---|---|---|---|---|---|
| piloto | 100 | 0,14 | 0,63 | +8,1 | 14 / 85 |
| piloto | 200 | 0,22 | 0,38 | +7,9 | 26 / 176 |
| piloto | 300 | **0,34** | 0,28 | +7,3 | 38 / 268 |
| piloto_escala_x3 | 100 | 0,04 | 0,01 | −0,9 | 71 / 85 |
| piloto_escala_x3 | 300 | 0,07 | 0,00 | −1,2 | 222 / 268 |
| nulo_mezcla | 300 | 0,047 | 0,09 | −1,1 | 78 / 119 |
| nulo_cuerpo | 300 | 0,033 | 0,00 | −0,4 | 476 / 476 |
| remuestreo_piloto | 100 | 0,18 | 0,01 | +0,2 | 76 / 77 |
| remuestreo_piloto | 300 | 0,35 | 0,00 | +0,7 | 227 / 229 |
| **remuestreo_nulo** | 100 | **0,08** | 0,00 | −0,9 | 77 / 78 |
| **remuestreo_nulo** | 300 | **0,17** | 0,00 | −0,5 | 227 / 235 |

Las 36 celdas completas están en `potencia.json`.

## 4. Lectura

1. **Los nulos paramétricos se comportan bien.** Con estructuras idénticas, la tasa de «apoyada» no pasa del 5 % en
   ningún tamaño (máximo 5,0 %). La regla no inventa ventajas cuando el modelo es correcto.
2. **El remuestreo no sirve para estimar la potencia, y lo dice su propio control.**
   - Con las etiquetas barajadas da «apoyada» hasta en el 17 % de los casos, más del triple del 5 % nominal.
   - La causa es que cada mitad del piloto tiene unos 46 embriones. Para simular 300 embriones nuevos hay que
     repetirlos, y el bootstrap trata las copias como si fueran independientes, así que el IC sale demasiado
     estrecho.
   - Por eso su 35 % de «apoyada» no se puede leer como potencia: la mitad es artefacto.
   - El control nulo se incluyó antes de ejecutar justo para detectar esto. Se informa tal cual y no se corrige el
     método después de ver el resultado.
3. **En el escenario más favorable (`piloto`), la potencia no llega al 80 %.** Con 300 embriones nuevos es del 34 %.
   El motivo:
   - el certificado global apenas da verdes (mediana de 38 con 300 embriones), así que el 28 % de los estudios son
     no evaluables por la regla de los 20 verdes;
   - cuando sí hay verdes, el IC es ancho.
4. **Si la señal de los ventrículos está en otra escala (`piloto_escala_x3`), la ventaja desaparece.** El umbral
   global ya separa las estructuras, y calibrar por estructura sale algo peor (−1 punto), como en la simulación del
   borrador (§6b).
5. **¿Qué escenario se parece al piloto?** Observación posterior a lanzar la simulación, solo descriptiva: en el
   piloto, la mediana de s_flip es 0,078 en ventrículos y 0,049 en cuerpo (1,6 veces), y la de la deriva de estadio
   es 0,144 y 0,017 (unas 8 veces). La realidad queda entre los dos escenarios y, por la deriva, más cerca de
   «otra escala», que es donde no hay ventaja.

## 5. Decisión D-6 (propuesta del proyecto; la aprobación es del autor)

- **No hay un tamaño factible que dé potencia suficiente con el diseño actual.** Ni siquiera con 300 embriones
  nuevos, más de tres veces el conjunto de Qiu 2021, en el escenario más favorable.
- **No se recomienda pedir datos nuevos para TRACE-B tal como está** (opción A). Sería pedir un esfuerzo a un grupo
  externo con una probabilidad baja de obtener un resultado concluyente.
- **El cuello de botella está en el instrumento, no en el tamaño.** El segmentador de ventrículos falla en el 42 % de
  los casos, y sus señales apenas lo anticipan (AURC 0,34 frente a 0,42 del azar). Un rediseño debería empezar por ahí:
  señales que de verdad anticipen el error de los ventrículos, o un segmentador mejor, antes de volver a comparar
  calibraciones.
- **Lección de método para el proyecto.** Los análisis de potencia por remuestreo de un piloto pequeño hacia
  tamaños mucho mayores necesitan un control nulo. Sin él, este habría dado una potencia inflada.

## 6. Límites

- Los modelos paramétricos dejan la deriva sin información. En el piloto sí informaba, sobre todo en los
  ventrículos (AURC de s_stage 0,30 frente a 0,42).
- Los parámetros salen de un piloto de 92 embriones con sus propios errores de estimación.
- Solo se simuló la regla del borrador. Otra regla de evaluabilidad (menos verdes mínimos) cambiaría las cifras de
  «no evaluable», pero cambiarla ahora sería ajustar criterios después de ver resultados. Si se cambia, tiene que
  ser en una versión nueva del preregistro, justificada.

## 7. D-6 v2: el fallo en unidades de borde. Plan fijado antes de calcular (3 dic 2026)

Lo pidió el autor («Sí, rehacer D-6») después de `RESULTADOS_SENALES_VENTRICULOS.md`.

- **Fallo:** e_b = |V_M − V_R| / A_R > 0,5 vóxeles, la regla de H24, fijada por la discretización.
- **Parámetros del piloto, con los mismos 145 casos:**
  - **ventrículos:** e_b, b_flip y b_stage tal como están en las filas de H25.
  - **cuerpo:** las filas de H20 no guardan superficies. Se calcula A_R sobre la máscara manual con
    `h24.area_voxels`. Entonces e_b = |error relativo| · V_R / A_R.
  - **aproximación del cuerpo, declarada:** la superficie de la máscara predicha no está guardada y la red no se
    vuelve a ejecutar, así que se toma A_M ≈ A_R. Por tanto b_flip ≈ (máx − mín) / A_R y b_stage ≈ s_stage · V_0 / A_R.
    Con un Dice mediano de 0,94 el error de la aproximación es pequeño, pero existe.
- **Escenarios** (mismo modelo, calibración con 92 embriones, prueba con 30–300, 300 repeticiones, semilla 20261204):
  - `piloto_eb`: fallo base de cada estructura con e_b; la señal del modelo, con el cociente AURC / fallo base de
    **b_flip** en cada estructura (la equivalente de s_flip en v1);
  - `piloto_eb_bstage`: igual, con el cociente de **b_stage** (sensibilidad);
  - `nulo_eb`: dos estructuras idénticas, con los parámetros del cuerpo con e_b.
- **El remuestreo queda fuera:** su control nulo falló en v1 (§4.2).
- **Lectura:** la misma regla de H-B1 y el mismo umbral del 80 % de potencia. Si ningún tamaño de hasta 300 lo
  alcanza, se propone archivar TRACE-B como «no factible con los datos y señales actuales».

## 8. D-6 v2: resultados (3 dic 2026)

Script: `scripts/run_trace_b_power_eb.py`. Salida: `results/trace_b_power/potencia_eb.json`. Las superficies del cuerpo
están en caché en `areas_cuerpo.jsonl` (fuera de git).

### 8.1. El piloto con el fallo en unidades de borde

| Estructura | Casos | Fallos (e_b > 0,5) | Fallo base | AURC b_flip / azar | AURC b_stage / azar |
|---|---|---|---|---|---|
| Cuerpo | 71 | 26 | **36,6 %** | 0,88 | 0,89 |
| Ventrículos | 74 | 7 | **9,5 %** | 0,43 | 0,37 |

**Los papeles se invierten.** Medio vóxel de borde es un 3,8 % del volumen del cuerpo (H24 §5.1). Así, la definición en
unidades de borde es mucho más estricta para el cuerpo que el 10 % relativo.
- El cuerpo pasa a ser la estructura difícil, y sus señales apenas anticipan el fallo.
- En los ventrículos quedan solo los errores gruesos, y las señales sí los anticipan.

### 8.2. Potencia (proporción de 300 estudios)

| Escenario | n nuevos | Apoyada | No evaluable | Verdes global / por estructura (mediana) |
|---|---|---|---|---|
| piloto_eb | 100 | 0,09 | 0,62 | 14 / 80 |
| piloto_eb | 200 | 0,32 | 0,37 | 26 / 160 |
| piloto_eb | 300 | **0,33** | 0,26 | 38 / 238 |
| piloto_eb_bstage | 300 | **0,36** | 0,28 | 35 / 247 |
| nulo_eb | 300 | 0,007 | 0,68 | 13 / 29 |

### 8.3. Lectura

- **Ningún tamaño de hasta 300 embriones nuevos alcanza el 80 %.** El máximo es el 36 %. Se cumple la condición fijada
  en §7 para proponer el archivo.
- La causa estructural es la misma que en v1, ahora con la estructura difícil cambiada. Cuando una estructura falla
  mucho y sus señales no lo anticipan, el certificado global se vuelve muy conservador: unas 38 verdes de 600 medidas.
  Una de cada cuatro veces ni siquiera llega a 20 verdes. Calibrar por estructura gana cobertura, pero el IC de la
  diferencia de fallo entre verdes sigue siendo ancho.
- El nulo no da falsos «apoyada» (máximo 1 %), aunque casi siempre es no evaluable: con los parámetros del cuerpo hay
  muy pocas verdes.

### 8.4. Propuesta (decide el autor)

**Archivar TRACE-B como «no factible con los datos y señales actuales».** Lo que deja:

1. **Un resultado metodológico publicable como nota.** Si el fallo se define con una tolerancia relativa, los
   ventrículos (objeto pequeño) fallan por discretización. Si se define en unidades de borde, falla el cuerpo
   (objeto grande). Ninguna definición única sirve a la vez para estructuras de tamaño tan distinto con este
   segmentador. Comparar «global frente a por estructura» depende, por tanto, de la definición de fallo antes que del
   método de calibración.
2. **Herramientas reutilizables, probadas:** `trace_b`, `trace_b_power` (con su lección sobre el remuestreo),
   `vent_signals.relative_floor` y `samplesize`.
3. **Para reabrirlo haría falta** un segmentador de cuerpo con error de borde por debajo de medio vóxel, o señales
   que anticipen su fallo (hoy AURC/azar = 0,88). Más embriones no basta.
