# GEOVIDA AI, capa 1: resultado de la mejora con EVALUACION_V2 (9 dic 2026)

> Plan y conjunto de prueba congelados en git antes de tocar el código (`454553e`, `docs/asistente/PLAN_MEJORA_V2.md`).
> Medida única con V2. Salida completa: `results/asistente/evaluacion_v2.json`. **Resultado mixto**: se informa
> de todo, también de lo que empeoró.

## 1. Umbral elegido con V1 (conjunto de desarrollo)

| c | Abstenciones correctas (de 2) | Abstenciones falsas (de 11) | fuente@3 |
|---|---|---|---|
| **0,3** | 0 | **0** | 7 |
| 0,4 | 2 | 2 | 6 |
| 0,5 | 2 | 2 | 6 |
| 0,6 | 2 | 4 | 4 |
| 0,7 | 2 | 7 | 3 |

Por la regla del plan (sin abstenciones falsas; si hay empate, el menor c), **c = 0,3**. Con V1, ese valor no
consigue ninguna abstención correcta: cualquier c que se abstenga en las dos preguntas sin respuesta de V1 también
se abstiene en dos que sí la tienen.

## 2. Resultado en V2 (conjunto de prueba, medido una vez)

| Medida | Antes (índice anterior, sin abstención) | Después (índice ampliado, c = 0,3) |
|---|---|---|
| Pasajes indexados | 832 | 2280 |
| Fuentes de V2 indexadas (de 16) | 11 | **16** |
| **fuente@3 (de 16)** | 11 | 11 |
| **Abstenciones correctas (de 5)** | 0 | 1 |
| **Abstenciones falsas (de 16)** | 0 | **1** |
| fuente@1 | 4 | 5 |
| fuente@8 | 11 | 13 |
| evidencia@1 | 1 | 2 |
| evidencia@3 | 5 | 5 |
| evidencia@8 | 11 | **8** |

- **Mejora:** las 16 fuentes de V2 están ahora en el índice, y la fuente aparece entre los 8 primeros pasajes en 13
  preguntas en lugar de 11.
- **No cambia:** fuente@3, la medida principal, se queda en 11 de 16.
- **Empeora:**
  - Una pregunta con respuesta se abstiene: B03, la ROI recortada en H37, con cobertura 0,14.
  - El dato literal aparece entre los 8 primeros pasajes en 8 preguntas en lugar de 11. Con el triple de pasajes,
    otros documentos (preregistros, estado del arte) desplazan al que contiene el dato.
- **La abstención sirve poco:** acierta en 1 de 5 (N05, cardiopatías). En N01–N04 aparecen pasajes que comparten
  palabras con la pregunta sin responderla.
- **Fuera de los primeros 8:** B07 (licencia de Matula), B10 (licencia MIT) y B11 (fecha de la versión) ganan la
  fuente en el índice, pero los primeros puestos los ocupan documentos de estado del arte que hablan de licencias y
  versiones de otras herramientas.
- **Equivalencia con el portal:** el JavaScript del portal, en el navegador, dio las mismas 21 salidas (las 19
  listas de pasajes por su resumen SHA-256, y las 2 abstenciones). En la interfaz, N05 muestra «No consta en la
  documentación indexada».

## 3. Decisión

- **El cambio se queda en el portal, tal como lo describía el plan.** Mejora la cobertura y la fuente en los
  8 primeros, y empeora en una pregunta concreta (B03) y en evidencia@8.
- **No se ajusta nada más con V2 a la vista.** El conjunto V2 ya está usado: queda como segundo conjunto de
  desarrollo. La próxima mejora necesita un V3 escrito antes de cambiar nada.

## 4. Lectura

- **Cobertura y ordenación son problemas distintos.** El índice ampliado resolvió la cobertura, pero la búsqueda
  léxica no distingue «la licencia de GeoVida» de «la licencia de otra herramienta».
- **El límite de la búsqueda léxica.** Una regla de cobertura de palabras no basta para abstenerse bien: con
  preguntas sin respuesta, la búsqueda léxica casi siempre encuentra pasajes parecidos.
- **Lo que haría falta:** una ordenación que pese los documentos propios del proyecto, o una capa que compruebe si
  el pasaje responde de verdad (capa 2, con modelo de lenguaje, decisión del autor).
