# Preregistro H38 (BORRADOR): qué conserva y qué rompe la discretización de los modelos sintéticos del laboratorio 5

> **Estado: BORRADOR, 13 dic 2026. Sin aprobar.** No se ha ejecutado ninguna de las rejillas de §4. Según
> `docs/REGLAS_PREREGISTRO.md`, nada se mide hasta que el autor lo apruebe; después se congelan los parámetros y su
> SHA-256 se anota aquí antes de abrir la prueba.
>
> **MODELO MORFOLÓGICO SINTÉTICO — SIMULACIÓN COMPUTACIONAL.** H38 estudia objetos matemáticos en una rejilla
> adimensional. No dice nada sobre embriones y su resultado no es evidencia biológica.

## 1. De dónde viene

GEOVIDA 2.0 (bloque IV, laboratorio 5) pide modelos propios con «una pregunta matemática clara y pruebas
verificables». `src/geovida/morphogen.py` tiene tres modelos y `tests/test_morphogen.py` los valida frente a verdades
analíticas: r² = r0² − 2t, el cierre del agujero del anillo en ri²/2, la conservación de la masa sin reacción y det A.

Esas pruebas validan el método en casos cómodos. H38 pregunta dónde deja de valer: qué propiedad matemática se rompe
primero al discretizar, y si el motor lo detecta.

### Lo que ya se ha visto (para que conste antes de medir)

Durante el desarrollo, el 13 dic 2026, se ejecutaron estas configuraciones. **No forman parte de las rejillas de §4 y
no se usarán para decidir:**

- Pesa con cuello 6 y r0 = 40 (rejilla 128) o r0 = 28 (rejilla 96): nunca se dividió (β0 = 1 hasta la extinción).
- Gray-Scott, F = 0,037 y k = 0,06, rejilla 96, 3000 pasos, semilla 1: la topología final cambió con el umbral
  (0,2: β0 = 1, β1 = 9; 0,25: β0 = 1, β1 = 6; 0,3: β0 = 68, β1 = 0).
- Deformación de un círculo de radio 30 (rejilla 128; A = diag(1,2; 0,9); λ = 24), amplitudes 0, 2, 4, 6 y 8. Hasta la
  amplitud 2, el área de la imagen difirió de ∫ det J en menos del 0,1 %. Con la amplitud 4 (det J mínimo −0,015) la
  diferencia fue del 0,1 %; con la 6, del 3 %; con la 8, del 10 %.

Estas observaciones inspiraron las predicciones. Por eso las rejillas de §4 usan otros valores.

## 2. Preguntas

- **H38a (Grayson discreto).** En el flujo por curvatura, ¿hay una anchura de cuello por debajo de la cual la pesa se
  divide en dos (β0 = 2) antes de desaparecer? En el continuo eso no puede ocurrir (Grayson, 1987); si ocurre, es un
  artefacto de la rejilla.
- **H38b (pliegue).** En la deformación, ¿separa el signo de min det J los casos en los que el área de la imagen sigue
  a ∫ det J de los casos en los que no?
- **H38c (topología de los patrones).** En Gray-Scott, ¿en qué fracción del plano (F, k) tiene el patrón final una
  topología que no depende del umbral?

## 3. Predicciones (con su probabilidad, antes de medir)

| Hipótesis | Predicción | Probabilidad |
|---|---|---|
| H38a | Hay división espuria con cuello ≤ 2 px en las tres r0, y ninguna con cuello ≥ 4 px | 0,55 |
| H38b | Sin pliegue (min det J ≥ 0,1): diferencia < 1 % en todos los casos. Con pliegue claro (min det J ≤ −0,1): > 1 % en todos | 0,70 |
| H38c | Menos de la mitad de las celdas (F, k) con patrón tienen la topología estable frente al umbral | 0,65 |

## 4. Diseño (rejillas fijas)

**H38a.**
- Pesa en una rejilla de 128.
- r0 ∈ {20; 30; 36}.
- Cuello ∈ {1; 1,5; 2; 2,5; 3; 3,5; 4; 4,5}.
- dt = 0,2, hasta t = 1,05 · A0/(2π), con A0 el área inicial: en el flujo por curvatura el área de una curva cerrada baja exactamente 2π por unidad de tiempo.
- Se registra β0 cada paso de muestreo (`curvature_flow`, 120 muestras), en 24 ejecuciones deterministas.
- **Decisión:**
  - *Apoyada* si las 9 ejecuciones con cuello ≤ 2 se dividen y las 9 con cuello ≥ 4 no.
  - *No apoyada* en cualquier otro caso.
  - Además se informa del cuello crítico de cada r0.

**H38b.**
- Círculo y anillo, radio 26, rejilla 128.
- A = rotación de 20° · [[1,15; 0,2]; [0; 0,85]].
- λ ∈ {16; 24; 40}.
- Amplitud ∈ {0; 0,5; 1; 1,5; 2; 3; 4; 5; 7}.
- Son 54 casos.
- Los casos con −0,1 < min det J < 0,1 se informan, pero no deciden.
- **Decisión:**
  - *Apoyada* si se cumplen las dos mitades de la predicción.
  - *No evaluable* si alguno de los dos grupos tiene menos de 5 casos.

**H38c.**
- F ∈ {0,018; 0,026; 0,034; 0,042; 0,050; 0,058}.
- k ∈ {0,045; 0,051; 0,057; 0,063; 0,069}.
- Rejilla 96, 5000 pasos, semilla 7.
- Una celda «tiene patrón» si v final no es uniforme (máx − mín > 0,05).
- «Estable» significa el mismo (β0, β1) con los umbrales 0,2, 0,25 y 0,3.
- **Decisión:**
  - *No evaluable* con menos de 6 celdas con patrón.
  - Si no, se informa de la fracción y se compara con 0,5.

## 5. Qué no se puede concluir

- Nada sobre embriones, tejidos ni morfogénesis real.
- Nada fuera de la rejilla, del esquema (Euler explícito, diferencias centradas) y de los parámetros fijados.
- H38a no dice si otro esquema numérico respetaría a Grayson.
- H38c no dice si los patrones de Gray-Scott se parecen a ningún tejido.

## 6. Pendiente antes de medir

1. Aprobación del autor.
2. Script `scripts/run_h38.py` que ejecute exactamente §4, con pruebas.
3. Congelar los parámetros en `docs/h38/h38_parametros.json` y anotar aquí su SHA-256.
4. CI en verde. Después, una sola ejecución.
