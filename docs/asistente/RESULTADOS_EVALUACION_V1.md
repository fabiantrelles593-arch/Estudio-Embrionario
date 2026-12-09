# GEOVIDA AI, capa 1: evaluación con EVALUACION_V1 (9 dic 2026)

> Entrega C de la plataforma (`docs/portal/PLATAFORMA_V8_AUDITORIA_Y_ARQUITECTURA.md`). Mide la búsqueda documental
> del portal v2 tal como está publicada. **Evaluación descriptiva**: no había umbral de aprobado fijado de antemano,
> así que no se declara «aprobada» ni «rechazada».

## 1. Qué se evaluó

- **Sistema:** la búsqueda léxica de `portal/v2/template.html`, en modo Geo-Research, sobre los 819 pasajes que genera
  `scripts/portal_v2_build.py` el 9 dic. Devuelve como mucho 8 pasajes y no redacta respuestas.
- **Conjunto:** `docs/asistente/EVALUACION_V1.json`, escrito el 30 nov, antes de construir el asistente. Tiene
  11 preguntas con respuesta (fuente y fragmento literal) y 2 sin respuesta en la documentación.
- **Evaluador:** `scripts/eval_asistente.py` reproduce en Python la misma búsqueda. Salida completa en
  `results/asistente/evaluacion_v1.json`.
- **Equivalencia con el portal:** las 13 preguntas se ejecutaron también con el JavaScript real del portal, en el
  navegador, el 9 dic. Las 13 listas de pasajes (título y ruta, en orden) coinciden con las del evaluador; se
  comparó su resumen SHA-256.

## 2. Medidas

Fijadas en el evaluador antes de ejecutarlo una sola vez:

- **fuente@k:** entre los k primeros pasajes hay uno del documento fuente. Es el criterio del conjunto: un dato sin
  la fuente correcta cuenta como error.
- **evidencia@k:** algún pasaje de los k primeros contiene el fragmento literal, venga del documento que venga.
- **Fuente indexada:** el documento fuente está entre los que indexa el portal.
- **Abstención:** en una pregunta sin respuesta, la búsqueda no devuelve nada o la guardia la rechaza.

## 3. Resultado

| Medida | k = 1 | k = 3 | k = 8 |
|---|---|---|---|
| fuente@k (11 preguntas) | 1 | 4 | 5 |
| evidencia@k (11 preguntas) | 5 | 6 | 7 |

- **Fuente indexada: 5 de 11.** Las otras 6 fuentes no están en el índice del portal: `docs/PREREGISTRO_H11.md`
  (Q01–Q03), `docs/ERRATA.md` (Q07), `docs/e3/PROTOCOLO_E3.md` (Q09) y `docs/AUDITORIA_V3_2026-11-29.md` (Q10).
  En esas 6 preguntas, fuente@k no puede cumplirse.
- **Con la fuente indexada, fuente@8 = 5 de 5**, y la fuente aparece en primer lugar en una sola (Q05).
- **El dato aparece aunque la fuente no esté:** Q01 y Q02 se responden con la ficha de Qiu 2021 del catálogo, que
  contiene el vóxel y los 231 volúmenes. Según el criterio estricto del conjunto, siguen contando como error.
- **Abstención: 0 de 2.** Para Q12 (sensibilidad clínica) y Q13 (pez cebra) la búsqueda devuelve 8 pasajes cada
  una, porque comparten palabras con documentos que no responden la pregunta. La interfaz dice «Búsqueda léxica; no es
  una respuesta generada» y no inventa ninguna cifra, pero tampoco dice «no consta en la documentación».
- **Guardia diagnóstica:** no se activó en ninguna de las 13 preguntas, y no debía: ninguna pide un diagnóstico.

## 4. Lectura

1. La búsqueda encuentra la fuente cuando está indexada, pero rara vez la pone primera. Quien la use tiene que leer
   varios pasajes.
2. Hay una brecha de cobertura: 6 de las 11 fuentes del conjunto no están indexadas. Es el defecto más grande y el
   más fácil de corregir.
3. La búsqueda léxica no sabe abstenerse. Para cumplir el criterio de las preguntas sin respuesta hace falta un
   umbral de puntuación o una capa que compruebe si los pasajes responden de verdad (la capa 2 de la arquitectura).

## 5. Qué no se hace con este resultado

- **No se retoca el índice ni la puntuación para que estas 13 preguntas salgan mejor.** Cualquier cambio (ampliar el
  índice, poner un umbral de abstención) se evaluará con un conjunto nuevo, escrito antes del cambio, y también con
  este conjunto para comparar.
- No se presenta la capa 1 como un asistente que responde: es un buscador de pasajes con su fuente.
