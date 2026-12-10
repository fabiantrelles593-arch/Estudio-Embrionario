# Preregistro H37 (BORRADOR): la cadena de medida de `real2d` en ecografía real (HC18, fase 3)

> **Estado: APROBADO por el autor el 8 dic 2026, tal como estaba escrito** («Approve H37»). Se sube a GitHub antes
> de ejecutar las puertas. *(Texto original: «BORRADOR, 8 dic 2026. Sin aprobar.»)* No se ha ejecutado `real2d` sobre ninguna imagen de HC18. El código
> y sus pruebas existen, pero solo se han probado con cortes sintéticos.
> **Solo investigación metodológica.** Nada de esto es diagnóstico, cribado ni ayuda clínica, y el software no es un
> dispositivo médico.

## 1. De dónde viene

- **El hueco de la fase 3** (`docs/QUE_FALTA_PARA_CULMINAR.md` §2): `real2d` se ha probado en **una sola imagen
  real**.
  - `real2d` mide la longitud máxima (Feret) del objeto brillante dentro de una caja (ROI) que da la persona.
  - Usa la escala de la regla de la imagen o una escala declarada, y el segmentador `smoothed_otsu`.
  - Su calibración es solo de simulación, y por eso su semáforo nunca sale verde sobre una imagen real.
- **HC18 ya está en local.** Lo bajó H27 (30 nov), con md5 comprobado, y ADR-006 permite usarlo.
  - 999 cortes de cabeza fetal con el tamaño de píxel y la elipse de referencia dibujada por un ecografista.
  - H27–H32 lo usaron para probar una red y el certificado. **Ninguna parte de `real2d` se ajustó con HC18**: su
    segmentador y su calibración vienen de la simulación (v0.4–v0.6). Por eso las 999 imágenes sirven de prueba sin
    fuga.
- **No hace falta descargar nada.**

## 2. Pregunta

**Con la escala conocida y una caja razonable alrededor de la cabeza, ¿mide `real2d` el eje mayor de la cabeza con
un error mediano de como mucho el 5 %?**

## 3. Datos

- HC18, conjunto de entrenamiento (van den Heuvel et al. 2018, *PLoS One*, DOI 10.1371/journal.pone.0200412).
  Zenodo 10.5281/zenodo.1327317, CC BY 4.0. Copia local en `data/hc18`, fuera de git.
- Se usan las 999 imágenes, salvo aquellas en las que no se pueda ajustar la elipse de referencia (§6, G0-ref).
- La prueba oficial de HC18 (335 imágenes) no se usa: no trae referencia pública.
- Las imágenes no entran en el repositorio. Los resultados por imagen van a `results/raw/h37`, fuera de git. En git
  solo quedan las cifras agregadas.

## 4. Medida (todo fijado en `src/geovida/h37.py`)

| Elemento | Definición |
|---|---|
| Referencia | Eje mayor de la elipse ajustada a la anotación (OpenCV `fitEllipse`, el mismo ajuste que H27), 2·max(a, b)·píxel, en mm |
| Escala dada a `real2d` | El tamaño de píxel del CSV de HC18, como escala declarada |
| ROI | Caja de la elipse de referencia, ampliada un 15 % de su tamaño por cada lado y recortada a la imagen |
| Medida de `real2d` | La que la herramienta da como resultado: mediana de las filas dentro de la caja calibrada o, si no hay ninguna, la medida nativa (`measure_roi(...)["dating_formula"]["crl_mm_used"]`) |
| Error | e = (medida − referencia) / referencia |
| Fallo de ejecución | Si `real2d` falla o da 0, el caso **cuenta con \|e\| = 1**. No se excluye |

## 5. Estadístico y lectura (fijados antes de ejecutar `real2d` en HC18)

- **Primario:** la mediana de |e|, con su IC del 95 % por bootstrap de grupos de exploración (las imágenes de una
  misma exploración van juntas, como en H27), con 2000 réplicas y semilla 20261211.

| Resultado | Condición |
|---|---|
| **Apoyada** | Límite superior del IC ≤ 5 % |
| **Rechazada** | Límite inferior del IC > 5 % |
| **No concluyente** | Cualquier otro caso |
| **No evaluable** | Falla una puerta |

- **Secundarios, solo descriptivos:**
  - fracción de casos con |e| ≤ 5 % y ≤ 10 %;
  - sesgo medio y límites de acuerdo de Bland–Altman (en relativo);
  - lo mismo con la medida nativa, sin el remuestreo por desenfoque;
  - lo mismo con márgenes de ROI del 5 % y del 30 % (sensibilidad a la caja);
  - número de casos con la ROI recortada por el borde de la imagen y número de fallos de ejecución.

## 6. Puertas

| Puerta | Condición | Si falla |
|---|---|---|
| G1 | En 3 cortes sintéticos (anillo brillante con moteado, ejes mayores de 35, 60 y 95 mm), \|e\| ≤ 5 % con la misma cadena | No evaluable |
| G0-r | md5 de `training_set.zip` y del CSV iguales a los de Zenodo (los mismos que comprobó H27) | No evaluable |
| G0-ref | La elipse ajustada reproduce el perímetro cefálico del CSV con un error de como mucho el 2 % en al menos el 95 % de las imágenes | No evaluable: la referencia no sería fiable |
| G0-n | Al menos 500 imágenes con referencia, de al menos 300 grupos | No evaluable |

G1 ya pasa con el código actual: errores de 1,2 %, 1,6 % y 1,1 %. `gates` **no ejecuta `real2d` sobre HC18**: solo
ajusta las elipses de referencia y las compara con el CSV.

## 7. Procedimiento

1. El autor aprueba este preregistro. No hace falta descarga.
2. Se sube la aprobación y se ejecuta `python scripts/run_h37.py gates`.
3. Se ejecuta `python scripts/run_h37.py freeze`. Las huellas cubren el código de H37, `real2d`, el segmentador, la
   biometría y la calibración `results/summary/h14_frozen.json`. Se anotan aquí y se sube con la CI en verde.
4. Se ejecuta `python scripts/run_h37.py measure` una sola vez y se escribe `docs/h37/RESULTADOS_H37.md`.

## 8. Lo que puede sesgar el resultado (declarado antes de medir)

- **La caja sale de la referencia.** En el uso real la dibuja una persona. Una caja centrada en la cabeza favorece a
  `real2d`. Los márgenes del 5 % y del 30 % miden cuánto depende de eso, pero no imitan los errores de una persona.
- **La referencia no es la verdad.** Es la elipse de un ecografista, con su propia variabilidad.
- **El objeto es la cabeza, no el embrión.** `real2d` nació para la longitud cráneo-caudal (LCC) del primer
  trimestre. H37 valida la cadena «longitud de un objeto brillante dentro de una caja», no la LCC ni la datación.
  La datación no se evalúa.
- **Convención del borde.** Feret mide el borde exterior de lo que segmenta, mientras que la elipse de HC18 sigue el
  contorno que dibujó el ecografista. Una diferencia sistemática entre ambos aparecerá como sesgo y se dará aparte.
- **Una sola fuente**: un centro, unos equipos y unos operadores.

## 9. Qué no se hará

- No se cambiarán la definición, el margen, el umbral ni las puertas después de ver los datos.
- No se ajustará `real2d` a HC18. Si el resultado es malo, se informa como tal.
- **El tope del semáforo no cambia.** Un resultado «apoyada» no hace que `real2d` dé luz verde: cambiar
  `validated_on_real` o el tope sería otra decisión del autor, con su propia propuesta.

## 10. Decisiones abiertas

| Id | Decisión | Quién |
|---|---|---|
| H37-1 | Aprobar este preregistro, tal como está o con cambios | Autor: **aprobado tal como está (8 dic)** |

## 11. Notas fechadas

**8 dic 2026: puertas.**
- G1 pasa (errores de 1.2 %, 1.6 %, 1.1 %).
- G0-r pasa: los md5 coinciden con Zenodo.
- G0-ref pasa: el 100 % de las imágenes queda a ≤ 2 % del perímetro del CSV, con una diferencia mediana de
  0.004 %. La elipse no se pudo ajustar en 0 imágenes.
- G0-n pasa: 999 imágenes de 806 grupos.
- **Evaluable.** `real2d` no se ejecutó sobre HC18 antes de congelar.

**Congelado** (`results/h37/freeze.json`):

| Archivo | SHA-256 |
|---|---|
| `src/geovida/h37.py` | `147d7d55f30e9412b87fa560e4cfac4e5c5ebca23f24e6e3e74374cbc3e389a2` |
| `scripts/run_h37.py` | `62fd6149a3d82e20a27d8b126f135903db64d0fbf399b68072bca31c98a4594d` |
| `src/geovida/real2d.py` | `2e9018b71127d0d6b6e2bf1ffd58b9c6eca0a128d61db27b0fb8682e527356c0` |
| `src/geovida/h27.py` | `b2601a45da5672affbb9bc5121d78ba62634389395b546c0969fdf4aaf91ae84` |
| `src/geovida/biometry.py` | `44e82319b48354f55dcadd5a0252fc3455896f5ada0cdc548a857576fe4425db` |
| `src/geovida/twod.py` | `9808250a57635e6a37be2fdefc654e6ed335d6b3e8ca3a2da73adaa05b6a93e5` |
| `results/summary/h14_frozen.json` | `676c7c841b8a3d2b85e25cdfa8347fe5659df13179229308f2ed7f736d7aeb97` |
