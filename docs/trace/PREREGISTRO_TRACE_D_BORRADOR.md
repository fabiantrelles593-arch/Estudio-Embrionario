# Preregistro TRACE-D, versión 2: forma ventricular en mutantes En1 frente a controles (borrador, 3 dic 2026)

Estado: APROBADO — por el autor el 3 dic 2026, con la opción «Aprobar y ejecutar». Equivale a D-1 sí y a D-2 y D-3 aceptadas tal como están escritas. Desde aquí el archivo no se modifica: su SHA-256 queda en `PREREGISTRO_TRACE_D_SHA256.txt` y en los resultados.

> **Historial.**
> - La versión 1 (3 dic) se revisó a petición del autor antes de aprobarla.
> - La revisión (§9) encontró anotación no ciega, volúmenes repetidos, modos de adquisición desiguales y falta de control de escala.
> - Esta versión 2 incorpora los cambios. Ninguna medida se ha mirado por genotipo, ni en la revisión ni al preparar esta versión.

## 0. Qué se ha visto ya y qué no

- **Visto:** las máscaras manuales de ventrículos de Qiu 2021, en conjunto y sin genotipo:
  - redes y señales en H19, H20, H23 y H25;
  - control topológico en `docs/maskqc/`;
  - escala en `docs/scale5d/`;
  - perfiles de controles en `docs/trace/RESULTADOS_PERFILES_QIU.md`.

  Dato conocido: desde E12, la mediana es de 3 piezas y la pieza mayor guarda entre el 56 % y el 69 % del volumen.
- **No visto:** ninguna medida separada por genotipo. Del genotipo solo se conocen recuentos y nombres de archivo.
- **Literatura:**
  - Aristizábal et al. 2023 no encuentran diferencias de **volumen** entre En1-ko y controles.
  - Sí describen la falta del acueducto mesencefálico en los ventrículos segmentados de los mutantes.
  - El clasificador de Qiu 2021 se fija en la región mesencéfalo-rombencéfalo.

Es la primera comparación por genotipo de unas máscaras ya usadas para otros fines, no una prueba sobre datos intactos.

## 1. Pregunta

¿Reparten las máscaras de los mutantes En1 el volumen ventricular entre sus piezas de forma distinta que las de los controles del mismo estadio?

**Bilateral:** no se predice la dirección.

## 2. Lo que este estudio puede y no puede concluir (fijado antes de mirar)

**Anotación no ciega.** 11 de los 22 volúmenes de mutantes llevan «Mut» en el nombre del archivo; ningún control lo lleva. Quien dibujó o procesó las máscaras probablemente conocía el genotipo.

| Resultado | Cómo se informa |
|---|---|
| «difiere» | Diferencia en las **máscaras**, **compatible con el fenotipo o con la convención de anotación**. No se atribuye al fenotipo. |
| «sin diferencia detectable» | Se descarta una diferencia de tamaño igual o mayor que la AUC mínima detectable. Nunca «iguales». |

El valor principal del estudio es **metodológico**: es la primera prueba completa del flujo perfil → comparación preregistrada del motor.

## 3. Por qué no se usa β₀

En las máscaras de E13 solo el 4 % tiene una pieza, y en E14 ninguna, con todos los genotipos juntos. Con ese techo, β₀ no puede distinguir a los mutantes. Además, la topología de los ventrículos solo es fiable en el 19 % de los perfiles.

## 4. Datos, unidad y regla de embrión

- **Población.** Máscaras de ventrículos aceptadas (`results/maskqc/qiu_rows.jsonl`, `estado = ok`) de las carpetas E12, E12.5 y E13 de `nii_train` y `nii_test`.
  - Fuera **E10–E11.5**: la medida está en el techo.
  - Fuera **E14**: no hay mutantes.
  - Fuera **`nii_hard`**: mezcla estadios.
- **Genotipo.** `mutant_image_names.txt` y nombres del conjunto de clasificación, con coincidencia exacta. Los desconocidos quedan fuera.
- **Regla de embrión** (`geovida.trace_d.select_embryo_volumes`):
  1. **Identidad = sesión (fecha) + modo + número de embrión.** El modo es «en útero» o «exteriorizado» (prefijo `Ex_`/`Ext_` o sufijo `_ext`). El modo entra en la identidad porque el 19 jun 2017 los volúmenes en útero y exteriorizados con el mismo número tienen **genotipos distintos**: los dos modos numeran por separado.
  2. **Letras** (a, b, c…): repeticiones de adquisición del mismo embrión. Se conserva la primera; «sin letra» va antes que «a».
  3. **Un mismo archivo en dos carpetas de estadio se excluye**, porque su estadio es ambiguo. Es el caso de `20171009_En1_E12_E4a`, idéntico byte a byte en E12 y E12.5.
- **Límite declarado.** Un embrión fotografiado primero en útero y después exteriorizado no puede enlazarse por el nombre, así que podría contar dos veces. La sensibilidad sin exteriorizados (§6) lo elimina.
- **n tras la regla (recuento sin medidas):**

  | Estadio | Controles | Mutantes |
  |---|---|---|
  | E12 | 61 | 10 |
  | E12.5 | 8 | 1 |
  | E13 | 37 | 7 |
  | **Total** | **106** | **18** |

  - Repeticiones colapsadas: 3; ambiguos excluidos: 1.
  - Hay 9 sesiones con los dos genotipos en un mismo estadio.
- **Modo por genotipo:**
  - exteriorizados: 4 de 18 mutantes y 10 de 106 controles;
  - mutantes sin «Mut» en el nombre: 9.

## 5. Puerta G0 de escala (sin genotipo; corre antes del análisis)

- **Qué se mide.** Para cada máscara incluida se compara la fracción de la pieza mayor (adyacencia 26) a escala nativa y al engrosar ×2. Se usa `block_mean` con umbral 0,5, como el eje 5D. La deriva es |ln(f×2 / f×1)|.
- **Regla.** Pasa si la **mediana de la deriva es ≤ τ/2 = 0,05**, con τ = 10 % como en los perfiles. Si el objeto se pierde al engrosar, la deriva cuenta como infinita: inestable, no descartada.
- **Si no pasa.** El estudio termina como **no evaluable**: la medida dependería de la resolución más que de la anatomía. `run` lo registra sin calcular ninguna comparación.

## 6. Medidas y análisis (fijados en `geovida.trace_d.PROTOCOL`, versión 2)

- **Primaria:** `fraccion_mayor_26`.
- **Efecto.** AUC estratificada por estadio: la probabilidad de que un mutante supere a un control del mismo estadio, con los empates a 0,5.
- **Prueba.** Permutación del genotipo dentro de cada estadio, con 10 000 permutaciones, semilla 20261203 y p bilateral.
- **Intervalo.** Bootstrap dentro de cada estadio y genotipo, con 5 000 réplicas y percentiles al 95 %.
- **Sensibilidades:**
  - **por sesión:** estratos de estadio × sesión;
  - **sin exteriorizados:** 14 mutantes. Por debajo del mínimo de 15 su veredicto saldrá «no evaluable»; se informa **solo de forma descriptiva** (AUC e intervalo) y se compara su dirección con la primaria.
- **Secundarias (descriptivas, sin corrección y sin conclusión propia):**
  - `fraccion_mayor_6`: para ver si depende de la adyacencia;
  - `piezas_grandes_26`: piezas de 27 vóxeles o más;
  - `voxeles`: el volumen. Es el **nulo predicho** por la literatura; si difiriera, sería señal de alarma sobre los datos o sobre el análisis.
- **Subconjunto descriptivo.** Mutantes sin «Mut» en el nombre (9) frente a todos los controles. Solo AUC e intervalo, sin veredicto.
- **Potencia (aproximación normal).** Con 18 frente a 106, la AUC mínima detectable al 80 % es **≈ 0,69**.

## 7. Regla de decisión (fijada en `geovida.trace_d.verdict`)

| Condición | Veredicto |
|---|---|
| G0 no superada | no evaluable |
| Menos de 15 mutantes en estratos informativos | no evaluable |
| p < 0,05 **y** el IC 95 % excluye 0,5 | difiere (interpretado según el §2) |
| Solo una de las dos condiciones | no concluyente |
| Ninguna de las dos | sin diferencia detectable, con la AUC mínima detectable |

Si la sensibilidad por sesión contradice a la primaria, o si la de sin exteriorizados va en dirección opuesta, el veredicto se informa como **frágil**.

## 8. Orden de ejecución y qué no se hará

**Orden de ejecución:**
1. El autor aprueba y se anota el SHA-256 de este archivo.
2. `run_trace_d.py g0 --sha …`.
3. `run_trace_d.py run --sha …`, una sola vez.
4. Informe en `docs/trace/RESULTADOS_TRACE_D.md`, sea cual sea el resultado.

**Qué no se hará:**
- Cambiar la medida, los estadios, τ, la regla de embrión o la de decisión después de abrir G0 o los resultados.
- Repetir con otra medida si el resultado es nulo y presentarla como primaria.
- Borrar un resultado negativo.
- Interpretarlo como diagnóstico, o extrapolarlo a otra especie o a otra modalidad.

## 9. Revisión de la versión 1 y cambios

Hecha solo con nombres de archivo y genotipo.

| Problema | Gravedad | En la versión 2 |
|---|---|---|
| Anotación no ciega (11/22 «Mut» en el nombre, 0 controles) | grave, no corregible | Interpretación limitada de antemano (§2) y subconjunto descriptivo sin «Mut» |
| Volúmenes repetidos y un archivo en dos estadios | grave | Regla de embrión (§4): 22/107 → 18/106 |
| Modo de adquisición desigual (exteriorizados 4/18 frente a 10/106) | moderada | Sensibilidad sin exteriorizados |
| Estabilidad de escala de la medida no comprobada | moderada | Puerta G0 (§5) |
| Camada aproximada por la fecha | menor | Se mantiene la sensibilidad por sesión, declarada como aproximación |

**Corrección dentro de la propia revisión.** La revisión inicial supuso que un volumen en útero y uno exteriorizado con el mismo número eran el mismo embrión. Los genotipos lo desmienten: el 19 jun 2017 difieren en los números 1, 2, 3 y 4. La regla final trata el modo como parte de la identidad.

## 10. Decisiones que necesita el autor

- **D-1.** ¿Aprobar esta versión 2? Si se aprueba: anotar el SHA-256, correr G0 y ejecutar el análisis una sola vez. Las alternativas son pedir más cambios o dejarla en borrador.
- **D-2.** ¿Aceptar la fecha del nombre como sesión de imagen para la sensibilidad?
- **D-3.** ¿Basta la potencia (AUC detectable ≈ 0,69) y el alcance limitado del §2?
