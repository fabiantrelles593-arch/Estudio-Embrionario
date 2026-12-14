# Laboratorio 5: modelos morfológicos sintéticos

> **MODELO MORFOLÓGICO SINTÉTICO — SIMULACIÓN COMPUTACIONAL.** Todo lo de este laboratorio son objetos matemáticos
> en una rejilla adimensional (paso h = 1). No son embriones ni imágenes experimentales, y no se usan como evidencia
> biológica. Ninguna salida se expresa en milímetros.

Código: `src/geovida/morphogen.py`. Operaciones del navegador: `sint.flujo`, `sint.rd` y `sint.deformacion` en
`src/geovida/weblab.py`. Página: `/morfogenesis/` (`web/visor/src/morfogenesis.ts`). Pruebas: `tests/test_morphogen.py`.

## Por qué estos tres modelos

GEOVIDA 2.0 pide no incluir métodos «por decoración». Cada modelo se eligió porque tiene una pregunta y una verdad que
no depende de la implementación.

| Modelo | Ecuación | Verdad con la que se comprueba | Pregunta abierta (H38, borrador) |
|---|---|---|---|
| Flujo por curvatura (level set) | φ_t = κ\|∇φ\| | r² = r0² − 2t; el agujero del anillo se cierra en ri²/2 y el área se conserva hasta entonces; Grayson: una curva cerrada simple no se divide | ¿Con qué cuello se divide la pesa por culpa de la rejilla? |
| Reacción-difusión de Gray-Scott | u_t = Du∇²u − uv² + F(1 − u); v_t = Dv∇²v + uv² − (F + k)v | Sin reacción la masa se conserva; u = 1, v = 0 es fijo; la misma semilla da el mismo patrón | ¿En qué parte de (F, k) es la topología del patrón independiente del umbral? |
| Deformación por un campo | T(x) = A(x − c) + c + a·(sin 2πy/λ, sin 2πx/λ) | Una aplicación afín multiplica el área por det A; ∫ det J y el área del contorno transformado son la misma integral (Green) | ¿Separa el signo de min det J los casos en los que la imagen sigue a ∫ det J? |

## Validación (ejecutada el 13 dic 2026)

Todas estas comprobaciones se ejecutan en `tests/test_morphogen.py`:

- Círculo (r0 = 30, rejilla 96): el error relativo de r² es menor que el 1 % mientras r² ≥ r0²/4. En la sonda con
  r0 = 40 y rejilla 128, fue como mucho del 0,12 %.
- Anillo (r0 = 30, ri = 12): el cierre del agujero cae dentro del intervalo de muestreo que contiene ri²/2 = 72. En
  el navegador, ese intervalo fue 68,4–72,2. El área varía menos del 1 % hasta el cierre.
- Pesa con cuello 6: no se divide.
- Gray-Scott sin reacción: la masa de u y de v se conserva con una tolerancia relativa de 10⁻⁹. El estado homogéneo
  no cambia.
- Afín: ∫ det J, el área del contorno y el área de la imagen coinciden con det A · área inicial; las dos primeras
  con una tolerancia del 1 % y la del contorno del 0,01 %.
- Campo que pliega (a = 6, λ = 24): el área de la imagen supera a ∫ det J en más del 2 %.

## Límites

- Esquemas explícitos. El flujo se niega con dt > 0,25 y Gray-Scott con dt·4·D > 1.
- La topología usa `twod.betti_2d` con adyacencia (8, 4). Un cambio de (β0, β1) solo se localiza dentro del intervalo
  de muestreo, y la página da ese intervalo.
- La imagen de una deformación se rasteriza con 4 × 4 subpíxeles por píxel y un cierre de una celda. Ese error es
  menor del 1 % en los casos sin pliegue de las pruebas.
- Gray-Scott tiene bordes sin flujo, no periódicos. Un patrón que toca el borde se cuenta tal como queda recortado.
- Las rejillas tienen como máximo 192 × 192 (160 en la página) y 20 000 pasos, para que el navegador termine en
  segundos.

## Lo que no hace

- No reconstruye ni simula ningún embrión.
- No ajusta sus parámetros a datos biológicos.
- No produce figuras para presentar como observaciones. Cada fotograma lleva la etiqueta de modelo sintético grabada
  en sus píxeles.
