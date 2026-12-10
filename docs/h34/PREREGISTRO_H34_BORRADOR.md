# Preregistro H34 (BORRADOR): ¿anticipa el desacuerdo topológico entre escalas el error topológico de una máscara experta engrosada? (línea A)

> **Estado: APROBADO por el autor el 7 dic 2026, tal como estaba escrito** («Apruebo H34»). Este estado se sube a
> GitHub antes de escribir código. *(Texto original del estado: «BORRADOR, 7 dic 2026. Sin aprobar.»)* No necesita descargar nada: usa las máscaras de H33, ya descargadas
> y con su SHA-256 anotado. No se ha calculado nada de H34. Orden después de aprobar: código y pruebas con G1 → G0 →
> huella del código anotada aquí → subida a GitHub y CI en verde → medida única.
> **Solo investigación metodológica** sobre la medición. Sin uso clínico.

## 1. De dónde viene y qué se sabe ya

- **H33 (7 dic, `docs/h33/RESULTADOS_H33.md`)** quedó no evaluable por G0-n: con el engrosamiento por promedio de
  bloques y umbral 0,5, el volumen de una ventana casi nunca cambia más de un 10 %. El error de volumen no da casos.
- **El error topológico no se ha mirado.** H33 calculó y guardó en `results/raw/h33` (fuera de git) filas con triples
  de Betti, pero nadie las abrió. Lo único conocido de esos datos es lo publicado en H33: 1221 ventanas con frontera en
  5 cabezas, 18 y 21 con error de volumen alto, y el pico de memoria.
- H34 **no reutiliza esas filas**: recalcula todo con su propio código. Las de H33 se borran sin abrirlas antes de
  medir H34, y el borrado se anota con fecha en las notas de ejecución.
- **Por qué topología.** El triple de Betti es discreto, así que no hay que elegir una tolerancia después de ver los
  datos. Además, es lo que vigila el certificado de geovida (H9, `topomargin`). En la cápsula nasal, con láminas,
  túneles y forámenes, un engrosamiento puede cerrar un agujero o partir una lámina fina.

## 2. Pregunta e hipótesis

**Pregunta.** Si la cápsula se hubiera medido con un vóxel k₀ veces mayor, ¿el desacuerdo que se observa a esa
resolución (el triple de Betti de k₀ distinto del de 2k₀) anticipa que el triple de k₀ esté mal frente al nativo?

- **Error topológico** de una ventana: triple de Betti (26, 6) de la máscara a k₀ ≠ triple de la máscara nativa.
- **Señal S:** triple a k₀ ≠ triple a 2k₀. Es lo único que se podría observar sin la máscara nativa.

Hipótesis:

- **H34a (primaria):** ΔR = P(error | S) − P(error | no S) > 0. **Apoyada** si el límite inferior del IC 95 % es > 0.
- **H34b (comparador):** S anticipa mejor que el margen topológico de la propia máscara a k₀, que es la señal que ya usa
  el certificado. Se compara AUC(S) frente a AUC(−m), con m = min(tau_ero, tau_dil) de
  `topomargin.topological_margin` a k₀ (menos margen, más riesgo). **Apoyada** si el límite inferior del IC 95 % de
  AUC(S) − AUC(−m) es > 0.
- **H34c (secundaria, descriptiva):** sensibilidad y especificidad de S, con sus IC. No tiene umbral de apoyo.

## 3. Qué se mide

Todo queda fijado antes de calcular nada.

| Elemento | Definición |
|---|---|
| Datos | Las 5 cabezas válidas de H33 (E14.5–E18.5), las mismas pilas con los SHA-256 anotados en H33 §11 |
| Engrosamiento | El de H33: fracción del bloque k³ ≥ 0,5 (= `block_mean` + umbral 0,5). k₀ = 2 (primaria) y k₀ = 4 (secundaria) |
| Ventanas | Las de H33: cubos de 64 vóxeles nativos en la misma rejilla, con entre el 1 % y el 99 % de máscara nativa |
| Betti | `topology.betti_numbers`, adyacencia (26, 6), de la máscara recortada a la ventana en cada escala |
| Margen m | `topomargin.topological_margin` de la ventana a k₀, con vóxel unidad: m = min(tau_ero, tau_dil) ∈ {0; 0,6; 1; 1,5; 2}. Si la ventana está vacía a k₀, m = 0 |
| Ventana vacía a k₀ | Triple (0, 0, 0): hay error si el nativo no es vacío. S compara con 2k₀ igual que en el resto |
| AUC | Mann–Whitney con empates = ½. La de S, binaria, es (sensibilidad + especificidad) / 2 |
| IC | Bootstrap por espécimen (las 5 cabezas con reposición), 2000 réplicas, percentiles 2,5 y 97,5, semilla 20261208 |

## 4. Puertas

| Puerta | Qué se comprueba | Si falla |
|---|---|---|
| G1 | Control sintético, en las pruebas y antes de abrir ninguna máscara. Fantoma de 64 ventanas, semilla 0, cada una con un tubo de radio al azar entre 0,5 y 6 vóxeles o una lámina perforada (grosor de 1 a 8 vóxeles, agujero de radio de 1 a 8 vóxeles), en posición y orientación al azar. Debe dar ΔR ≥ 0,2 a k₀ = 2 | Se revisa el código; no se abre ningún dato |
| G0-r | Las 7 pilas tienen el SHA-256 de H33 §11 | No se usa la que no coincida |
| G0-m | Pico de memoria ≤ 2,5 GB | Se reduce por bloques, sin cambiar definiciones |
| G0-n | Con k₀ = 2: al menos 30 ventanas con error topológico y 30 sin él, cada grupo en al menos 4 cabezas. Se cuenta sin mirar S ni m | Se usa k₀ = 4 como primaria; si tampoco llega, no evaluable |
| G0-s | Con la k₀ primaria: al menos 10 ventanas con S y 10 sin S. Se cuenta sin mirar el error | No evaluable: con menos casos el IC de ΔR no tiene sentido |

## 5. Lo que no se podrá concluir

- **Que S anticipe el error de una adquisición real.** Igual que en H33: engrosar una máscara no imita la PSF, el
  ruido ni la segmentación de un escáner de vóxel mayor.
- **Nada sobre la biología de la cápsula nasal**, ni con n = 1 por edad.
- **Topología de la estructura entera.** Los Betti son de la máscara recortada a cada ventana: el corte de la ventana
  crea piezas que no existen en el órgano completo. Es la misma regla a todas las escalas, así que la comparación
  entre escalas es justa, pero no describe la anatomía.
- **Que la máscara manual sea la verdad topológica.** Un agujero que el anotador no dibujó no existe para H34.

## 6. Significado de cada resultado

| H34a | H34b | Lectura |
|---|---|---|
| Apoyada | Apoyada | El desacuerdo entre escalas anticipa el error topológico mejor que el margen de la máscara: es candidato a señal del certificado, con un estudio confirmatorio en otro conjunto |
| Apoyada | No apoyada | Anticipa el error, pero no añade nada al margen que ya usa el certificado: no se añade |
| No apoyada | — | El eje s no anticipa el error topológico en formas reales; H10d no sale de la simulación |
| No evaluable | — | Se informa la puerta que falló, sin cambiar nada para que pase. **La línea A se cierra con estos datos:** no habrá un H35 sobre las mismas máscaras |

H34c se informa siempre, con sus IC, sin veredicto.

## 7. Predicciones (antes de calcular nada)

| Suceso | Probabilidad |
|---|---|
| Pasan G0-n y G0-s con k₀ = 2 | 55 % |
| H34a apoyada | 70 % |
| H34b apoyada | 40 % |

## 8. Ejecución prevista

- Módulo `src/geovida/h34.py`, que reutiliza la lectura y el engrosamiento de `h33.py` sin cambiarlos.
- Orden `scripts/run_h34.py` con los pasos `gates`, `freeze` y `measure`. `measure` se niega si el código cambió desde
  el congelado o si ya existe un resultado.
- Resultados en `docs/h34/RESULTADOS_H34.md`, sea cual sea el resultado.

## 9. Decisiones abiertas

| Id | Decisión | Quién |
|---|---|---|
| T-1 | Aprobar este preregistro, tal como está o con cambios | Autor: **aprobado tal como está (7 dic)** |

## 11. Notas de ejecución (fechadas)

**7 dic 2026, después de subir la aprobación (`c372166`).**
- **Código:** `src/geovida/h34.py`, `scripts/run_h34.py` y `tests/test_h34.py` (6 pruebas, en verde en local).
  Reutiliza `h33.coarsen`, `h33.crop_box` y `h33.load_crop` sin cambiarlos.
- **G1 superada, por poco:** ΔR = 0,236 frente al umbral de 0,2. Entran 48 de las 64 ventanas del fantoma; las 16
  restantes tienen menos del 1 % de máscara. Solo 5 tienen error topológico y 15 tienen la señal S. No se tocó el
  fantoma ni el umbral.
- **Filas de H33 borradas sin abrir.** Eran 5 archivos `rows_E1x5.json` en `results/raw/h33` (894 KB en total). Nadie
  los leyó.
- **Precisión de implementación:** si en una réplica del bootstrap falta una de las dos clases de S o del error, esa
  réplica no cuenta para el estadístico afectado. `results.json` informa cuántas réplicas válidas tiene cada
  estadístico.

**7 dic, puertas (`run_h34.py gates`; `results/h34/gates.json`).** Solo se miraron recuentos.

| Puerta | Resultado |
|---|---|
| G1 | Superada (ΔR = 0,236) |
| G0-r | Superada: las 5 pilas conservan el SHA-256 de H33 |
| G0-m | Superada: pico de 1,16 GB (E18.5) |
| G0-n, k₀ = 2 | Superada: 422 ventanas con error topológico y 799 sin él, las dos clases en las 5 cabezas |
| G0-n, k₀ = 4 | Superada: 479 con error y 742 sin él |
| G0-s, k₀ = 2 | Superada: 248 ventanas con S y 973 sin S |

**k₀ primaria = 2; evaluable.** La de k₀ = 4 se informará como secundaria si su G0-s también pasa.

**7 dic, congelado (`run_h34.py freeze`; SHA-256 del archivo de trabajo).** `measure` se niega si alguno cambia.

| Archivo | SHA-256 |
|---|---|
| src/geovida/h34.py | 3de5ba91f13f525419d0815e25d9e57d73829c77fe926e0a999b015254939200 |
| scripts/run_h34.py | 46ea01a9aaf28badb7e2008ec4c02ba356b629eed357e55fad33ae66e0e375a2 |
| src/geovida/h33.py | 30893137ad1ef246ba75e30d222dbd50cd848710298dd4974acbdba444665391 |
| src/geovida/topology.py | 558db5245280cbcee3dd0704f7b5a216e785934f8ef8d5abc0770b6cced1e1d8 |
| src/geovida/topomargin.py | cf4d827f6c0890d32a84cda11719d02f1b3b2fd3e1aadf485d4f006fb9bd9763 |

La medida se hará después de subir esto y de que la CI pase en verde.

**7 dic, medida única.**
- La CI de `a6746c4` pasó en verde y después se ejecutó `run_h34.py measure`, una sola vez.
- **H34a apoyada:** ΔR = 0,467 (IC 0,384–0,539).
- **H34b no apoyada:** AUC(S) − AUC(−m) = −0,092 (IC −0,128 a −0,056).
- Resultados en `docs/h34/RESULTADOS_H34.md`.

## 10. Diferencias con H33

| | H33 | H34 |
|---|---|---|
| Desenlace | Error de volumen > 10 % | Triple de Betti distinto del nativo |
| Señal | Deriva de volumen (continua) | Desacuerdo de Betti entre k₀ y 2k₀ (binaria) |
| Comparador | Profundidad media (semáforo de volumen) | Margen topológico (semáforo de topología) |
| Si no es evaluable | Preregistro nuevo posible | Se cierra la línea A con estas máscaras |
