# Resultados H33 (línea A): no evaluable por la puerta G0-n

> 7 dic 2026. Preregistro: `docs/h33/PREREGISTRO_H33_BORRADOR.md`, aprobado el mismo día (`7c34684`).
> **No se calculó ninguna AUC.** Solo investigación metodológica; sin uso clínico.

## 1. Veredicto

**H33 queda cerrado como no evaluable.**

- La puerta G0-n exige al menos 30 ventanas con error de volumen alto (> 10 %) y 30 con error bajo, cada grupo en al
  menos 4 cabezas.
- No se cumple con k₀ = 2 (18 ventanas de error alto) ni con k₀ = 4 (21).
- El §5 dice que en ese caso el estudio no es evaluable. No se cambió ningún criterio. `measure` no se ejecutó: se niega
  si `gates.json` dice que no es evaluable.
- H33a, H33b y H33c quedan sin respuesta.

## 2. Puertas

| Puerta | Resultado |
|---|---|
| G1 (fantoma, semilla 0) | Superada: AUC de D = 0,84 (umbral 0,8), con 11 de 64 ventanas de error alto |
| G0-l (licencia) | Superada: CC0 1.0 en el readme; SHA-256 de cada archivo en `results/h33/scan.json` |
| G0-f (formato) | Superada con 5 cabezas. E12.5 y E13.5 quedan fuera: una sola etiqueta junta condensaciones y cartílago |
| G0-i (interpolación) | Superada en las 5: ningún par de cortes no vacíos consecutivos es idéntico, en ninguno de los tres ejes |
| G0-m (memoria) | Superada: el pico más alto es 2,05 GB (E18.5, recorte de 832 × 896 × 1216 vóxeles); el límite es 2,5 GB |
| **G0-n (k₀ = 2)** | **No superada:** 18 ventanas de error alto y 1203 de error bajo (5 cabezas cada grupo) |
| **G0-n (k₀ = 4)** | **No superada:** 21 ventanas de error alto y 1200 de error bajo (5 cabezas cada grupo) |

Ventanas con frontera por cabeza (cada una aparece una vez por k₀): E14.5 143, E15.5 151, E16.5 259, E17.5 305 y
E18.5 363, en total 1221. El registro completo está en `results/h33/gates.json` y `results/h33/gates_stdout.txt`.

## 3. Qué se puede decir (sin veredicto)

- **El error alto es raro.** Al engrosar ×2 o ×4 las máscaras manuales de cartílago, con promedio de bloques y umbral
  0,5, el volumen de una ventana de 64 vóxeles cambia más de un 10 % solo en el 1,5 % (k₀ = 2) o el 1,7 % (k₀ = 4) de
  las ventanas.
- **La causa está en el método.** El umbral 0,5 sobre la fracción de cada bloque tiende a conservar el volumen en
  promedio. El error de discretización que H33 quería anticipar casi no aparece en volumen a esta escala de ventana.
- **El fallo es de diseño, no de los datos.** Con la tolerancia del 10 % heredada de H11–H25, la pregunta no tiene
  suficientes casos positivos. Se declara como fallo de diseño del preregistro.
- **El fantoma no lo anticipó.** Sus láminas (1–12 vóxeles) eran más finas en proporción que el cartílago real.
- **Ninguna de las predicciones del §8 se puede contrastar.** «Pasan todas las puertas con k₀ = 2» (60 %) no se
  cumplió. Las demás quedan sin evaluar.

## 4. Lo que no cambia

- La línea A sigue sin evidencia con segmentación experta real. El eje s sigue siendo un prototipo validado solo en
  simulación (ADR-007, H10d).
- **Las filas por ventana ya existen**, con D y T calculados, en `results/raw/h33`, fuera de git. **Nadie las ha mirado:
  no se calcularon ni AUC ni distribuciones de D o T.** Un estudio nuevo con estas máscaras debería declarar que se
  conocen los recuentos de G0-n y la tasa de error alto.
- Hay dos caminos posibles. Ninguno empieza sin un preregistro nuevo aprobado por el autor:
  - **tolerancia más fina**, por ejemplo el 2 %;
  - **error topológico** (el triple de Betti) como desenlace principal.

## 5. Reproducción

```
python scripts/run_h33.py scan
python scripts/run_h33.py gates
```

Necesitan las máscaras en `data/external/matula2021/raw` (GigaDB 10.5524/100862, CC0), con los SHA-256 del §11 del
preregistro. Código en `src/geovida/h33.py` y `scripts/run_h33.py`; pruebas en `tests/test_h33.py`, con G1.
