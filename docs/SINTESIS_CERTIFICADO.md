# Síntesis: el certificado de fiabilidad de MORPHO-TRACE, de la simulación a la ecografía real (H6–H34)

- **Fecha:** 25 nov 2026; H24 y H25 añadidos el 26 nov 2026; la línea en ecografía 2D humana (H27–H31), en §8, el
  5 dic 2026; las señales de escala frente a máscaras expertas (H33–H34), en §9, el 7 dic 2026. Las secciones 1–7
  cubren H6–H25 y no se han cambiado.
- **Qué es:** un resumen de los veredictos ya publicados en cada `RESULTADOS_*.md`. No hay ningún análisis nuevo, ni
  ningún número recalculado ni reinterpretado. Si un número de aquí no coincide con su documento de origen, manda el
  documento de origen.
- **Etiquetas:** [HV] verificado en el documento citado · [HIP] hipótesis · [PROP] propuesta.
- **Datos:** simulación y datos animales publicados (§1–7: Qiu et al. 2021, IEEE DataPort, doi:10.21227/drmd-xq36,
  CC BY; §9: Matula et al. 2021, GigaDB 10.5524/100862, CC0), más ecografía 2D humana pública en §8 (ADR-006). Nada
  clínico.

## 1. La pregunta de la línea

**¿Puede el instrumento decir, caso a caso y sin la referencia, cuándo su medida de volumen es fiable?** Para eso emite
una luz:

- **verde:** la medida está a ≤ 10 % de la referencia;
- **amarilla o roja:** no se garantiza.

El criterio común de todos los estudios: **entre las verdes, como mucho el 10 % puede fallar** (|error| > 10 %).

## 2. Cronología y veredictos [HV]

| Estudio | Datos | Qué se probó | Veredicto principal | Fuente |
|---|---|---|---|---|
| H6 | Sintético | Semáforo de adecuación con solo la máscara y el vóxel | 5 de 5 apoyadas | `docs/RESULTADOS_V03.md` |
| H9 / H10 | Sintético | Certificado calibrado (H9d) y guardia de dominio (H10b) | H9d apoyada (6 de 6 estratos; máximo 7,0 % de verdes falsas); H10b apoyada. **H9g no apoyada:** sin guardia, falla con imágenes desplazadas | `docs/RESULTADOS_V04.md` |
| H12 | Ecografía simulada | Recalibrar con moteado y atenuación | H12c apoyada solo en 2 de 6 estratos; los otros 4 nunca dan verde | `docs/RESULTADOS_V05.md` |
| **H11** | **Ecografía real** (1188 medidas) | El certificado de v0.4 con segmentadores de umbral | **Primaria no evaluable (0 verdes).** H11a apoyada (la guardia rechaza todo); H11c apoyada: sin guardia, 540 de 540 verdes eran falsas | `docs/h11/RESULTADOS_H11.md` |
| H12R | Ecografía real | La calibración de H12 sobre los mismos casos | Primaria no evaluable (0 verdes); 180 de 180 verdes sin guardia, falsas. El simulador no cubre el equipo real | `docs/h11/RESULTADOS_H12R.md` |
| H18 | Ecografía real | Segmentador de umbral con limpieza, calibrado con datos reales | No evaluable por diseño: solo 1 de 136 casos a ≤ 10 % | `docs/h18/RESULTADOS_H18.md` |
| H19 | Ecografía real | Red de dos etapas y certificado con observables de imagen | Puerta S superada (24 de 27 a ≤ 10 %; Dice 0,938). **Puerta C no:** 2 de 16 verdes fallan, peor que dar verde a todo | `docs/h19/RESULTADOS_H19.md` |
| **H20** | **Ecografía real, prueba sellada** | Luz basada en la estabilidad de la propia red (volteos y acuerdo entre etapas) | **H20b apoyada:** 1 de 21 verdes falla (4,8 %; IC 0–14,3 %). La red mide bien en embriones nuevos (93,2 % a ≤ 10 %), **pero la luz apenas separa** aciertos de fallos (H20d: IC de la diferencia incluye 0) | `docs/h20/RESULTADOS_H20.md` |
| H21 | Sintético | Crofton frente a `area_sdf` como estimador de área | No concluyente; se mantiene `area_sdf` | `docs/h21/RESULTADOS_H21.md` |
| H22 | Sintético | Un estado «inservible» además de «fuera de dominio» | No se añade: el rojo ya cubre el 99 % de los fallos groseros | `docs/h22/RESULTADOS_H22.md` |
| H23 | Ecografía real, ventrículos | La regla de H20, sin cambios, en una estructura pequeña | **No evaluable:** puerta S superada (22 de 34), puerta C no (0 verdes de 34). Prueba sin abrir | `docs/h23/RESULTADOS_H23.md` |
| H24 | Ecografía real, ventrículos | Tolerancia y señales en vóxeles de borde (0,5 vóxeles), mismas redes | **No evaluable:** puerta S′ superada (29 de 34), puerta C′ no (3 verdes de 34). La guardia de dominio, sin cambios, deja dentro solo 5 de 34, porque no puede medir una estructura más oscura que el fondo (27 de 34). Prueba sin abrir | `docs/h24/RESULTADOS_H24.md` |
| H25 | Ecografía real, ventrículos, prueba | La regla de H24 con la guardia sin signo de contraste | Puertas superadas (C′: 18 verdes, 1 falla). **Prueba: H25b no evaluable** (19 verdes; hacían falta 20) y **H25d no concluyente** (1 de 19 verdes y 1 de 21 no verdes fallan). La red queda a ≤ 0,5 vóxeles en el 95 % de los casos nuevos. Prueba de ventrículo usada | `docs/h25/RESULTADOS_H25.md` |

## 3. Lo que está establecido [HV]

1. **Sin guardia de dominio, el certificado calibrado en simulación da verdes falsas en datos reales.** Lo mostraron
   H11c y H12R: el 100 % de las verdes sin guardia eran falsas. La guardia es imprescindible, no un adorno.
2. **La guardia funciona como freno:** en H11 y H12R rechazó todas las medidas reales en lugar de dar verdes falsas.
3. **El segmentador era el cuello de botella.** Con segmentadores de umbral, casi ninguna medida real queda a ≤ 10 %
   (H11, H18). Con una red aprendida de dos etapas, la mayoría sí: cuerpo 93,2 % en embriones nuevos (H20) y ventrículos
   65 % en calibración (H23, con D-1).
4. **Los observables de la imagen no anticipan los fallos de una red** (H19, puerta C). **La estabilidad de la propia red
   sí dio una luz verde segura para el cuerpo** en embriones nuevos (H20b, prueba sellada medida una vez).
5. **Esa luz no se traslada tal cual a una estructura pequeña** (H23: 0 verdes). Con umbrales fijos, la estabilidad
   medida depende del tamaño de la estructura. Con la tolerancia en vóxeles de borde (H24), el límite pasó a ser la
   guardia de dominio, que no podía medir una estructura más oscura que el fondo. Corregida la guardia (H25), la red
   queda a ≤ 0,5 vóxeles en el 95 % de los ventrículos nuevos, y hay tan pocos fallos (2 de 40) que la luz no tiene
   nada que separar.
6. **El protocolo funcionó.** Cada prueba sellada se abrió como mucho una vez:
   - H18, H19, H23 y H24 se pararon en sus puertas sin abrirla;
   - H20 y H25 la abrieron una vez cada uno;
   - ningún umbral se cambió después de ver datos de prueba.

## 4. Lo que NO está establecido

- **Que la luz distinga aciertos de fallos.** En H20 casi no había fallos (H20d sin separación), en H23 no hubo verdes
  y en H25 solo hubo 2 fallos en 40 casos (H25d no concluyente). Es la pregunta abierta más importante de la línea, y
  responderla exige datos con más fallos o muchos más casos.
- **Que algo de esto valga fuera de un conjunto, un equipo y una especie.** Todos los datos reales son de Qiu et al.
  2021. No se encontró otro conjunto público con referencia manual y licencia y ética verificadas
  (`docs/h20/CANDIDATOS_REPLICACION.md`).
- **Nada sobre humanos ni sobre uso clínico.**

## 5. Patrones que se repiten [HIP]

- **Simulación → realidad.** Cada vez que un componente calibrado en sintético llegó a datos reales (H11, H12R), falló o
  se negó a emitir. Lo que funcionó con datos reales (H19, H20) se ajustó con datos reales.
- **Las reglas de luz con umbrales absolutos** son frágiles al cambiar de estructura: H12 nunca daba verde en 4 de 6
  estratos, y H23 en ninguno. Una regla relativa a la escala de la estructura es la hipótesis natural.
- **El valor del «no evaluable».** La mitad de los estudios con datos reales acabaron así. No es un fracaso del
  protocolo: es el protocolo evitando una conclusión que los datos no permitían.

## 6. Qué se podría afirmar hoy en una publicación [PROP]

> En ecografía 3D de alta frecuencia de embriones de ratón (un conjunto público), una red de dos etapas mide el volumen
> corporal a ≤ 10 % de la referencia manual en el 93 % de los embriones nuevos. Una luz verde basada solo en la
> estabilidad de la propia red falló en 1 de 21 casos en una prueba sellada medida una sola vez. Esa luz no se traslada
> sin cambios a los ventrículos cerebrales, y no se demostró que separe aciertos de fallos. Un certificado calibrado en
> simulación, sin guardia de dominio, dio un 100 % de verdes falsas en datos reales.

Antes de publicar algo así hacen falta:

- la búsqueda en Scopus o Web of Science y un segundo revisor (P1 del informe);
- la revisión de un asesor externo.

## 7. Huecos y siguientes pasos posibles (cada uno requiere decisión y preregistro)

| Hueco | Paso | Bloqueo |
|---|---|---|
| Otro conjunto o equipo | Replicación directa de H20 | Respuesta del grupo de NYU (mensaje pendiente de envío) |
| ¿Separa la luz aciertos de fallos? | H25 lo intentó en ventrículo con la guardia corregida: no concluyente con 2 fallos en 40. Las pruebas selladas de cuerpo y de ventrículo de este conjunto ya están usadas | Un segundo conjunto, con más casos o más fallos |
| Revisión sistemática completa | Scopus o Web of Science y un segundo revisor | Acceso a esas bases |

## 8. La línea en ecografía 2D humana (H27–H31), añadida el 5 dic 2026 [HV]

Mismo protocolo (preregistro, puertas, congelado con huella, prueba única), aplicado a la circunferencia cefálica en
ecografía 2D humana con datos públicos (ADR-006: CC BY-NC-SA 4.0, las imágenes fuera del repositorio, sin evaluación
institucional propia). Aquí la luz verde dice «esta medida de HC está a ≤ 5 % de la referencia».

| Estudio | Datos | Qué se probó | Veredicto principal | Fuente |
|---|---|---|---|---|
| **H27** | HC18 (un centro) | El protocolo de luz por caso, trasladado a otra especie, modalidad, estructura y equipo | **H27b apoyada:** 3 de 187 verdes fallan (1,6 %; IC 0–3,7 %); H27d no evaluable (8 fallos; hacían falta 10). Cobertura 89,9 % | `docs/h27/RESULTADOS_H27.md` |
| **H28** | Multicentre Fetal Biometry (otros centros, equipos y operadores) | Réplica del certificado congelado de H27, sin reentrenar ni recalibrar | **H28b apoyada:** 36 de 824 verdes fallan (4,4 %; IC 2,9–5,9 %); H28d separa. Cambio de dominio moderado: la guardia apenas actuó | `docs/h28/RESULTADOS_H28.md` |
| H29 | ACOUSLIC-AI (barridos de abdomen, sonda de bajo coste) | Prueba de estrés fuera de propósito: ¿se abstiene? | Se abstiene en casi 9 de cada 10 imágenes; **H29b no evaluable** (12 verdes; hacían falta 20). La abstención vino de s_flip y s_fit, no de la guardia de dominio | `docs/h29/RESULTADOS_H29.md` |
| H30 | Fémur y abdomen (Multicentre) | Índice de estructura para retirar verdes en cortes que no son cabeza | H30a y H30b apoyadas, pero la guardia de H27 ya daba 0 verdes en fémur: H30a no prueba aporte (fallo de diseño declarado). En abdomen el índice retira el 41 % de las verdes | `docs/h30/RESULTADOS_H30.md` |
| H31 | ACOUSLIC-AI (234 casos nuevos) | Guardia de estructura con umbral fijado de antemano | **H31a apoyada** (6 de 425 verdes en abdomen, 1,4 %) y **H31b no apoyada** (cociente frente a H27 0,35; IC hasta 0,60). La guardia de H27 también cumplía H31a (4,0 %) | `docs/h31/RESULTADOS_H31.md` |
| H32 | Large-Scale Annotation Dataset for Fetal Head Biometry (candidato) | Retención de cabezas nuevas y no inferioridad frente a H27 | **Cerrado sin medir, no evaluable por diseño:** G0 mostró que el conjunto es HC18 más FETAL_PLANES_DB, con 1562 de 1565 cortes transtalámicos ya usados | `docs/h32/PREREGISTRO_H32_BORRADOR.md` §10–11 |

**Lo que está establecido:**

1. **El protocolo se trasladó a datos humanos y aguantó una réplica.** La luz verde de HC fue segura en el centro de
   origen (H27b) y en otros centros sin recalibrar (H28b). Es la primera réplica externa de la línea.
2. **En H28 la luz sí separó aciertos de fallos** (H28d). Era la pregunta abierta de §4; con 824 verdes y más fallos,
   hubo datos para responderla en ese conjunto.
3. **Fuera de propósito, el certificado se abstiene casi siempre** (H29), pero no del todo: quedan verdes en cortes de
   abdomen (17 de 425 con la guardia de H27 en H31).
4. **La guardia de estructura de H31 no demostró aportar sobre la de H27.** Dejó menos verdes (6 frente a 17), pero el
   intervalo no excluye que retire menos de la mitad (H31b).

**Lo que NO está establecido:**

- Que la guardia de estructura mejore la seguridad: H30a y H31a no podían mostrarlo por diseño, y H31b no se apoya.
- Nada sobre otros equipos de gama baja o barridos a ciegas para medir HC: H29 y H31 usan la HC fuera de propósito.
- **Nada clínico.** Son datos públicos, sin evaluación institucional propia; el semáforo no es un diagnóstico.

**Lección de diseño [HIP]:** dos veces (H30a, H31a) la hipótesis primaria se cumplía también con la guardia antigua.
En un siguiente preregistro de la línea D, la primaria debería comparar con la guardia anterior, no con un umbral
absoluto.

**Estado de la línea D tras H32:** no queda ningún conjunto público, sin usar y con tamaño de píxel, para seguir
probando la guardia en datos humanos. Seguir exige datos nuevos (una colaboración o un conjunto que se publique).

## 9. Las señales de escala frente a máscaras expertas (H33–H34), añadida el 7 dic 2026 [HV]

Línea A de la auditoría v4. Se usaron máscaras manuales de la cápsula nasal de ratón de Matula et al. 2021 (GigaDB
10.5524/100862, CC0): 5 cabezas válidas, E14.5–E18.5. Cada máscara se engrosó ×2 y ×4 con promedio de bloques y umbral
0,5, y se midió en ventanas de 64 vóxeles. No se usa ninguna imagen: solo se mide la parte geométrica del error.

| Estudio | Qué se probó | Veredicto principal | Fuente |
|---|---|---|---|
| H33 | ¿La deriva de volumen hacia más grueso anticipa el error de volumen > 10 %? | **No evaluable (G0-n):** solo 18 de 1221 ventanas (k₀ = 2) y 21 (k₀ = 4) superan el 10 %; hacían falta 30. No se calculó ninguna AUC | `docs/h33/RESULTADOS_H33.md` |
| **H34** | ¿El desacuerdo de Betti entre k₀ y 2k₀ anticipa que la topología a k₀ esté mal? ¿Mejor que el margen topológico? | **H34a apoyada:** P(error) de 0,72 con desacuerdo frente a 0,25 sin él; ΔR = 0,47, IC 0,38–0,54. **H34b no apoyada:** el margen anticipa mejor, con AUC 0,76 (IC 0,73–0,78) frente a 0,67 (0,63–0,71) | `docs/h34/RESULTADOS_H34.md` |

**Lo que aporta al certificado:**

1. **Hay evidencia con formas anatómicas reales y anotadas a mano.** Antes, el margen topológico (H9) solo tenía
   evidencia con fantomas sintéticos. En H34 era el comparador: con las máscaras gruesas de cartílago, sin ver la
   nativa, ordenó las ventanas con error topológico mejor que al azar (AUC 0,76). No era una hipótesis preregistrada
   sobre el margen, así que se informa como resultado del comparador, no como confirmación.
2. **El desacuerdo entre escalas no se añade al certificado.** Anticipa el error, pero peor que el margen, y no ve más
   de la mitad de los errores (sensibilidad 0,42): es el «fallo silencioso» de `scaleaxis`.
3. **El error de volumen por discretización casi no aparece** a esta escala de ventana con este engrosamiento (H33).

**Lo que NO está establecido:**

- Nada sobre adquisiciones reales a menor resolución: engrosar una máscara no imita la PSF, el ruido ni la
  segmentación de un escáner de vóxel mayor.
- Nada sobre la anatomía de la cápsula nasal: los Betti son de cada ventana recortada.
- Generalización a otros tejidos, equipos o anotadores: son 5 cabezas de un mismo laboratorio.
