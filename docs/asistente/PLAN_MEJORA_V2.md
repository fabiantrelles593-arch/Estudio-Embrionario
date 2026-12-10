# GEOVIDA AI, capa 1: plan de mejora con evaluación separada (9 dic 2026)

> Escrito y subido a git **antes** de cambiar el código, junto con `docs/asistente/EVALUACION_V2.json`. Es una
> evaluación de ingeniería del buscador del portal, no un estudio científico H. Parte de
> `docs/asistente/RESULTADOS_EVALUACION_V1.md`: 6 de 11 fuentes sin indexar y ninguna abstención.

## 1. Conjuntos

- **Desarrollo:** `EVALUACION_V1.json` (11 con respuesta, 2 sin respuesta). Ya se vio su resultado; solo sirve
  para elegir el umbral del §2.2.
- **Prueba:** `EVALUACION_V2.json` (16 con respuesta, 5 sin respuesta), escrito antes del cambio. **No se usa para
  elegir nada.** Se mide una sola vez, al final, con el sistema anterior y con el nuevo.

## 2. Cambios, fijados ahora

### 2.1. Índice ampliado

Además de lo que ya indexa `index_docs()`, el portal indexará:

- todos los `docs/*.md` de primer nivel (preregistros, métodos, errata, auditorías, notas de versión…);
- todos los `docs/h*/*.md` y `docs/e3/*.md`;
- `LICENSE`.

No se indexan `data/`, `results/`, las presentaciones HTML de `docs/exposicion/` ni nada privado.

### 2.2. Abstención

- **Palabras de contenido:** las palabras de la pregunta que aparecen en el 10 % de los pasajes o menos.
- **Cobertura:** fracción de esas palabras presente en el primer pasaje.
- **Regla:** si la cobertura es menor que c, o no hay palabras de contenido, el asistente responde «No consta en la
  documentación indexada» y no muestra pasajes.
- **Cómo se elige c:** de entre {0,3; 0,4; 0,5; 0,6; 0,7}, **solo con V1**. Se toma el valor que más abstenciones
  correctas da en las 2 preguntas sin respuesta de V1 sin ninguna abstención falsa en sus 11 con respuesta. Si hay
  empate, el menor c. Si ninguno lo consigue sin abstenciones falsas, c = 0,3.

## 3. Medidas en V2

Las mismas definiciones que `scripts/eval_asistente.py`:

| Medida | Papel |
|---|---|
| fuente@3 (de 16) | Principal: el documento fuente aparece entre los 3 primeros pasajes |
| Abstenciones correctas (de 5) | Principal |
| Abstenciones falsas (de 16) | Principal: se abstiene ante una pregunta que sí tiene respuesta |
| fuente@1, fuente@8, evidencia@k | Descriptivas |

Se informa de todo, salga mejor o peor. Si el nuevo sistema empeora alguna medida principal frente al anterior en
V2, se dice así, y no se ajusta nada más con V2 a la vista.

## 4. Qué no cambia

- La búsqueda sigue siendo léxica y sin modelo de lenguaje.
- La guardia de consultas diagnósticas no cambia.
- `EVALUACION_V1.json` y `EVALUACION_V2.json` no se editan después de este commit.
