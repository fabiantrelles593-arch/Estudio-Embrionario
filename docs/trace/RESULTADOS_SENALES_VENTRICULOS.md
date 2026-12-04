# Resultados: rediseño de las señales de ventrículos (exploratorio, 3 dic 2026)

> Protocolo: `docs/trace/PROTOCOLO_SENALES_VENTRICULOS.md`, escrito antes de calcular las señales.
> SHA-256 del protocolo `48481e60…e8cc`; del código, `50ec809c…f9c8`. La primera ejecución, con `11821c4d…1220`, dio las mismas cifras; se repitió tras añadir `relative_floor`, que no interviene en el análisis.
> Código: `src/geovida/vent_signals.py` (6 pruebas) y `scripts/run_vent_signals.py`. Salida:
> `results/vent_signals/resultado.json` (fuera de git).
> **Exploratorio, con datos ya usados en H23–H25 y TRACE-B.**

## 1. Datos

- 74 medidas de ventrículos de 73 embriones (Qiu 2021, ecografía 3D de ratón, CC BY 4.0), segmentadas con la red de
  H23.
- Ninguna exclusión.
- Fallo (|error de volumen| > 10 %): 31 de 74, el **41,9 %**.

## 2. Resultado principal (AURC; el azar es 0,419; menor es mejor)

| Señal | AURC (IC 95 %) | AUROC | AURC − S1 (IC 95 %) | ¿Mejor que el azar? |
|---|---|---|---|---|
| S1 s_flip (actual) | 0,340 (0,200–0,504) | 0,61 | — | No (el IC incluye el azar) |
| S2 s_stage (actual) | 0,297 (0,187–0,428) | 0,61 | −0,043 (−0,180 a 0,077) | Sí |
| S3 geometría A/V | 0,344 (0,209–0,501) | 0,56 | +0,004 (−0,131 a 0,135) | No |
| **S4 geometría · (½ + b_flip)** | **0,281 (0,163–0,422)** | 0,65 | −0,059 (−0,149 a **0,008**) | Sí |
| S5 tamaño (−log V) | 0,422 (0,254–0,579) | 0,52 | +0,082 | No |
| S6 −SNR | 0,393 | 0,54 | +0,053 | No |
| S7 ancho de borde | 0,462 | 0,41 | +0,122 | No |
| S8 −\|contraste\| | 0,384 | 0,50 | +0,044 | No |
| Logístico S3+S1+S2 (fuera de pliegue) | 0,480 | 0,43 | +0,141 | No (peor que el azar) |

**Según la regla fijada, ninguna señal nueva «merece confirmación».**

- S4 es la mejor: supera al azar y tiene la AURC más baja. Pero el IC de su diferencia con S1 roza el 0 sin excluirlo
  (límite superior +0,008).
- La geometría sola (S3) no anticipa nada. **La hipótesis física del protocolo (§2) no se sostiene como señal
  independiente.**
- El modelo combinado sale peor que el azar fuera de pliegue: con 74 casos, ajustar tres pesos ya es demasiado.
- Como ninguna señal pasó la criba, no se rehízo la simulación de potencia.

## 3. Por qué ninguna señal puede anticipar estos fallos (descriptivo, a posteriori)

Para entender el resultado negativo se miró el tamaño de los fallos con campos que ya estaban en las filas de H25. Es
una observación posterior y no cambia el veredicto de §2.

| | Valor |
|---|---|
| Fallos con desplazamiento de borde equivalente e_b ≤ 0,5 vóxeles | **24 de 31 (77 %)** |
| Fallos con e_b ≤ 0,25 vóxeles | 5 de 31 |
| Error relativo de los fallos: mediana (p25–p75) | 14 % (12–20 %) |
| Fallos con error relativo > 25 % | 4 de 31 |
| e_b mediano: fallos / aciertos | 0,32 / 0,09 vóxeles |
| Dice mediano: fallos / aciertos | 0,87 / 0,90 |

Lectura:

- **Tres de cada cuatro «fallos» de ventrículos están por debajo del límite de discretización.** Equivalen a
  desplazar todo el borde menos de medio vóxel (25 µm).
- Con ventrículos de este tamaño a 50 µm, la tolerancia del 10 % exige una exactitud de unos 0,2 vóxeles. Eso queda
  por debajo de lo que la propia máscara manual de referencia puede garantizar.
- Así, la mayoría de esos fallos no son errores de la red distinguibles del muestreo, y ninguna señal puede
  anticiparlos de forma fiable. Solo unos 7 de 31 son errores gruesos (e_b > 0,5).
- Esto explica a la vez por qué el fallo base es tan alto (42 % frente al 8,5 % del cuerpo) y por qué las señales
  apenas informan. **El cuello de botella de TRACE-B no era la señal, sino una tolerancia por debajo de la resolución
  para esta estructura.**
- Es coherente con lo que H24 ya razonó antes de mirar datos: medio vóxel es un 21 % del volumen de un ventrículo
  mediano.

## 4. Consecuencias propuestas (decide el autor)

1. **No hay una señal nueva para confirmar.** S4 puede volver a evaluarse en un estudio futuro, pero no como
   candidata principal.
2. **Cualquier versión nueva de TRACE-B debería definir el fallo en unidades de borde**: e_b > 0,5 vóxeles, la regla
   de H24, fijada por la física antes de ver datos. Una tolerancia relativa común para estructuras de tamaño muy
   distinto mezcla errores reales con ruido de discretización. Es un cambio de criterio motivado por esta exploración,
   así que solo vale en un preregistro nuevo, con datos no usados, y declarando su origen.
3. Con e_b, el fallo base de los ventrículos bajaría a unos 7 de 74 (≈ 9 %), parecido al del cuerpo. Eso cambia la
   premisa de TRACE-B: la ventaja de calibrar por estructura venía sobre todo de la diferencia de fallo base. Antes de
   pedir datos habría que rehacer D-6 con esa definición, y es probable que la ventaja se reduzca.
4. **Lección de método para el proyecto.** Una tolerancia relativa debe compararse siempre con el límite de
   discretización de cada estructura (δ = ½ vóxel → error relativo ≈ ½·A/V) antes de usarla como definición de fallo.
