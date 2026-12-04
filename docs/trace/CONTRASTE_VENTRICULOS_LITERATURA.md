# Volumen de los ventrículos cerebrales frente a la literatura publicada (3 dic 2026)

> **Contraste cualitativo y a posteriori, no preregistrado.** Se hizo después de ver los perfiles (`RESULTADOS_PERFILES_QIU.md`, §5.2), para examinar una pregunta abierta, no para confirmar una hipótesis.
> - Solo se compara la **forma** de la curva por estadio, no valores absolutos: los artículos dan los valores en figuras, no en el texto, y no se digitalizaron.
> - Fuentes leídas en texto completo en PubMed Central. Nada descargado al repositorio.

## 1. La pregunta

En los perfiles de Qiu 2021, el volumen de los ventrículos de los **controles** no crece entre E10 y E14, mientras el cuerpo crece unas 6 veces. Se dejaron abiertas tres explicaciones: anotación, selección (solo entran volúmenes fiables) o biología real.

## 2. Selección: descartada como explicación principal

La curva se recalculó con **todos** los volúmenes de ventrículos de controles, fiables o no (mismo archivo `results/profiles/qiu_profiles.json`):

| Estadio | Todos: mediana (n) | Todos: p25–p75 | Solo fiables: mediana (n) |
|---|---|---|---|
| E10 | 2,30 mm³ (15) | 1,98–2,50 | 2,38 mm³ (9) |
| E11 | 3,43 mm³ (23) | 3,05–3,91 | 3,47 mm³ (22) |
| E12 | 3,26 mm³ (62) | 2,76–4,01 | 3,55 mm³ (46) |
| E13 | 3,05 mm³ (37) | 2,69–3,40 | 3,02 mm³ (18) |
| E14 | 2,43 mm³ (14) | 2,16–2,78 | 2,30 mm³ (7) |

La forma es la misma con y sin el filtro de fiabilidad: sube de E10 a E11 y luego baja lentamente hasta cerca del valor inicial. El filtro no la crea.

## 3. Lo que dice la literatura

| Fuente | Datos | Lo que informa sobre el volumen de los ventrículos (en el texto) |
|---|---|---|
| Aristizábal et al. 2013, *Ultrasound Med Biol* 39:2321 ([DOI](https://doi.org/10.1016/j.ultrasmedbio.2013.06.015)) | 148 embriones Swiss Webster, E10.5–E14.5, ecografía 40 MHz, segmentación semiautomática por umbral | Máximo en E11.5, cerca de un **75 % más** que en E10.5. Después baja despacio hasta E14.5, a un valor **cercano al de E10.5**. El cociente ventrículos/cabeza es cercano al 15 % en E10.5 y disminuye. Los autores lo describen como "relativamente constante" pese al cambio de forma. |
| Aristizábal et al. 2023, *Ultrasound Med Biol* 49:356 ([DOI](https://doi.org/10.1016/j.ultrasmedbio.2022.09.008)) | En1-ko y controles, E11.5–E14.5, segmentación con la red de Qiu 2021 | Volúmenes de controles un 20–25 % mayores que en 2013, con la **misma tendencia relativa**. Sin reducción significativa en E13.5, de acuerdo con su RM in utero previa. Sin diferencias de volumen entre En1-ko y controles en ningún estadio. |

## 4. Comparación de forma

| | E10 → E11 | E11 → E14 | E14 frente a E10 |
|---|---|---|---|
| Aristizábal 2013 (texto) | ≈ +75 % | bajada lenta | cercano |
| Perfiles GEOVIDA, todos los volúmenes | +49 % | 3,43 → 2,43 mm³ | 2,43 frente a 2,30 mm³ |

**Lectura.** La forma de nuestra curva coincide cualitativamente con la publicada: hay un máximo temprano y luego la curva baja hacia el valor inicial. Esto inclina la pregunta abierta hacia la **biología real**: el volumen de líquido ventricular se mantiene casi constante mientras el embrión crece. La magnitud del primer salto es menor en nuestros datos (+49 % frente a ≈ +75 %).

## 5. Por qué esto no es una validación

- **Independencia parcial.** El mismo laboratorio, la misma modalidad y probablemente convenciones de anotación parecidas. Una forma compartida puede reflejar en parte cómo se dibujan las cavidades en cada estadio. La anotación como explicación **no queda descartada**.
- **Etiquetas de estadio.** Las carpetas de Qiu 2021 se llaman E10, E11…; los artículos hablan de E10.5, E11.5… Se supone que se corresponden, pero no se ha verificado.
- **Solo forma.** Los valores absolutos no se compararon.
- **A posteriori.** Se hizo después de ver los datos: es coherencia, no confirmación.

## 6. Consecuencias para el proyecto

1. `RESULTADOS_PERFILES_QIU.md` §5.2 se actualiza:
   - la selección queda descartada como explicación principal;
   - la biología real gana apoyo bibliográfico;
   - la anotación sigue abierta.
2. El cociente ventrículos/cuerpo **no** debe leerse como medida de "tamaño cerebral" ni de anomalía: su caída con el estadio es la esperada si el volumen ventricular es casi constante.
3. Los mutantes En1 tampoco difieren en volumen en la literatura (2023). Una comparación de volumen entre mutantes y controles probablemente no detectaría nada aunque se preregistrara. La forma del sistema ventricular (la falta del acueducto mesencefálico descrita en 2023) es candidata mejor para un preregistro de innovación D.
