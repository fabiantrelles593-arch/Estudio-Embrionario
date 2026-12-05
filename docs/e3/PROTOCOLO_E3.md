# Protocolo E3: comprobación automática del contenido imagen–máscara

> **Estado:** escrito el 30 nov 2026, **antes** de ejecutar el método sobre ningún volumen real. Hasta ahora solo se
> ha probado con fantomas sintéticos (`tests/test_contentcheck.py`).
> **Origen:** paso E3 de `docs/AUDITORIA_V3_2026-11-29.md` §4. Criterio de aceptación escrito allí el 29 nov:
> «reproduce los 4 casos grandes de D3 en el piloto de P3».
> **Datos:** MusMorph / IMPC E15.5 (FaceBase, CC BY 4.0), ya descargados y verificados para P3; quedan fuera de git.
> Solo animales. **Solo investigación metodológica.**

## 1. Pregunta

¿Puede el software detectar, **sin otro segmentador**, que una máscara publicada está desplazada respecto a su
imagen? En P3 los desfases (D3, D5) se midieron comparando el atlas de MusMorph con las máscaras de MEMOS. E3 los
mide contra la intensidad de la propia imagen.

## 2. Método (fijado)

- **Código:** `src/geovida/contentcheck.py`, función `check_content`.
  SHA-256 del archivo: `5ea2a28f71e0fb42da90a3f3757a6f059e99f4163fb6db54cf89ad15b8605e5a`.
- **Criterio:** traslación entera de la máscara que **minimiza la suma de varianzas de intensidad dentro de cada
  clase** (cada etiqueta más el fondo). Es el criterio de Otsu aplicado a un registro por traslación.
- **Parámetros:** son los valores por defecto del código.
  - Búsqueda gruesa a 1/4 (0,108 mm), con traslaciones de hasta 48 vóxeles nativos por eje.
  - Refinamiento a 1/2 (0,054 mm) en ±2 vóxeles de esa rejilla.
  - Etiquetas reducidas por vecino más cercano, sin mezclar.
- **Marca:** se marca un par si la norma de la traslación supera **4 vóxeles nativos** (0,108 mm). Es la convención
  de D5 de P3, el doble del refinamiento de ±2 vóxeles de D3.
- **Ejecución:** `scripts/e3_contenido.py`. Guarda una línea por espécimen en `results/e3/` (fuera de git).

## 3. Referencia

Es la traslación que P3 estimó contra MEMOS: la mediana por eje de las tres partes de
`results/p3/memos*/memos_rigidity.json`. **No es una verdad**. Es otra estimación, con su propio límite, porque
MEMOS también puede estar mal colocado. Por eso el criterio se formula como acuerdo entre dos métodos
independientes.

| Conjunto | Especímenes | Referencia > 10 vóxeles («grandes») | Entre 4 y 10 vóxeles |
|---|---|---|---|
| Piloto P3 | 20 | `0040` (18,3), `0092` (17,8), `0120` (20,0), `0429` (23,6) | `0422` (4,2) |
| Confirmatorio P3 | 60 | `0005` (11,6), `0029` (29,4), `0433` (28,2), `0434` (31,0), `0442` (29,3), `0449` (19,0) | `0248` (4,1), `0290` (4,1), `0379` (8,1) |

`0120` y `0429` son además no rígidos según D5 (dispersión de 27 y 21 vóxeles).

## 4. Criterios (escritos antes de ejecutar)

1. **Aceptación (auditoría, piloto):** los 4 grandes del piloto quedan marcados.
2. **Validación fuera de muestra (confirmatorio):** se ejecuta con el código y los parámetros **sin cambiar**.
   E3 se da por **apoyado** si se cumplen las dos condiciones:
   - se marcan al menos 5 de los 6 grandes;
   - se marcan como mucho 6 de los 51 especímenes con referencia ≤ 4 vóxeles (≤ 12 %).
3. **Descriptivo:** diferencia por eje entre la traslación de E3 y la de referencia en los grandes, y reducción
   relativa de la varianza dentro de clase.
4. **Si el piloto no cumple el criterio 1,** no se cambia nada a la vista del piloto. Se informa el fallo, y una
   versión nueva tendría que fijarse antes de mirar el confirmatorio y validarse en él.

## 5. Límites declarados

- Solo detecta **traslaciones**. Un giro de unos 4° (D5) aparece como una traslación media.
- Mide alineamiento con la intensidad, no corrección anatómica.
- La referencia de MEMOS no es independiente de la imagen: los dos métodos miran la misma imagen.
- Un solo conjunto (micro-TC de MusMorph) y un solo estadio (E15.5).
- Las segmentaciones de MusMorph están interpoladas (D1 de P3). Al reducir por vecino más cercano y redondear, los
  vóxeles mezclados de los bordes caen en números de etiqueta intermedios: en `0218` aparecen 104 valores distintos.
  Se usan tal cual, como clases pequeñas, sin recuperar etiquetas. Añaden ruido al criterio, no un sesgo de
  dirección. Esto se comprobó leyendo **solo** las formas y los valores de etiqueta de `0218`, sin calcular el
  criterio, para confirmar que la lectura por losas cabe en memoria (3,9 GB).
