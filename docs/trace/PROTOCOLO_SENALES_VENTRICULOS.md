# Protocolo: rediseño de las señales de fiabilidad para los ventrículos (exploratorio)

> **Escrito el 3 dic 2026, antes de calcular ninguna señal nueva.** Decisión del autor el mismo día, tras D-6: «Sí,
> rediseñar señales». Su huella SHA-256 la registra el script en la salida.
> **Naturaleza: exploratorio.** Los 74 casos de ventrículos (H25: calibración y prueba) ya se usaron en H23–H25 y en
> TRACE-B. Nada de lo que salga confirma una señal. Solo decide cuál merece un estudio confirmatorio con datos nuevos.

## 1. Motivo

- En el piloto TRACE-B, el segmentador de ventrículos de H23 falla (|error de volumen| > 10 %) en el 42 % de los
  casos.
- Las señales actuales apenas lo anticipan: AURC de s_flip 0,34 y de s_stage 0,30, frente a 0,42 del azar.
- D-6 mostró que, mientras esto siga así, ningún tamaño factible da potencia.

## 2. Hipótesis física (escrita antes de mirar)

Un ventrículo es pequeño y tiene mucha superficie para su volumen. Si el borde se desplaza δ vóxeles, el error
relativo de volumen es aproximadamente

  **error relativo ≈ δ · A / V**,

con A la superficie en caras de vóxel y V el volumen en vóxeles.

H24 ya calculó que medio vóxel de borde equivale a un 21 % del volumen de un ventrículo mediano. Con una tolerancia
del 10 %, basta con menos de un cuarto de vóxel de desplazamiento para fallar. Una señal que mida A/V debería
anticipar el fallo por la geometría, aunque la red no muestre dudas entre volteos.

## 3. Señales candidatas (lista cerrada)

Todas salen de campos ya guardados en `results/h25/*_rows.jsonl`, sin volver a ejecutar la red. Se usan V_0 =
`v_identity`, A_M = `area_m` (superficie de la máscara predicha, sin referencia) y los 8 volúmenes de los volteos.

| Id | Señal (mayor = más riesgo) | Tipo |
|---|---|---|
| S1 | s_flip = (máx V_k − mín V_k) / V_0 | Actual (referencia) |
| S2 | s_stage = b_stage · A_M / V_0 | Actual (referencia) |
| S3 | **g = A_M / V_0** | Nueva: geometría (§2) |
| S4 | **g · (0,5 + b_flip)**: error relativo esperado si el borde es incierto en medio vóxel (límite de discretización, como en H24) más el desacuerdo observado entre volteos | Nueva: física + red |
| S5 | −log V_0 (ventrículo pequeño) | Nueva: tamaño solo, control de S3 |
| S6 | −snr_hat | Calidad de imagen |
| S7 | edge_width | Calidad de imagen |
| S8 | −\|contrast\| | Calidad de imagen |

S5 está para distinguir «la geometría importa» de «lo pequeño falla»: si S3 no supera a S5, la lectura física no se
sostiene.

## 4. Medidas

- **Fallo:** |rel_error_volume| > 0,10, la definición de TRACE-B.
- **Principal:** AURC de cada señal, con su IC 95 % por bootstrap **por embrión** (2000 réplicas, semilla 20261203).
  Se compara con el azar (= fallo base).
- **Secundarias:**
  - AUROC de cada señal;
  - diferencia de AURC frente a S1, emparejada por embrión;
  - un modelo logístico con S3, S1 y S2 (estandarizadas), evaluado con 5 pliegues por embrión (AURC fuera de pliegue).
- **Lectura fijada de antemano.** Una señal nueva «merece confirmación» si cumple las dos condiciones:
  - su AURC es menor que la de S1 con un IC de la diferencia que excluye 0;
  - su IC propio no incluye el azar.
  Con 8 señales y datos ya usados, esto es una criba, no un hallazgo.
- **Consecuencia para TRACE-B.** Si alguna señal merece confirmación, se repite la simulación de D-6
  (`run_trace_b_power.py`, escenario `piloto`), sustituyendo la AURC de los ventrículos por la de esa señal, para ver si
  el estudio pasa a ser factible. El resultado se informa como planificación.

## 5. Lo que no se hará

- No se añadirán señales después de ver los resultados.
- No se cambiará el umbral del 10 %.
- No se volverá a entrenar ni ejecutar la red.
- No se informará ninguna señal como validada.
