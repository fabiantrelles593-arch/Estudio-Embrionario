# Estabilidad 5D por estructura: el eje de escala sobre las máscaras de Qiu 2021 (1 dic 2026)

> **Descriptivo, sin hipótesis** (ADR-007; Mandato V6.0 §10, «medir estabilidad por estructura»).
> - Código: `scaleaxis.mask_scale_profile` y `scripts/audit_qiu_scale.py`.
> - Filas en `results/scale5d/` (fuera de git).
> - Método: la misma máscara manual, engrosada con promedio de bloques y umbral 0,5 a k = 2 y k = 4 (vóxel de 50, 100 y 200 µm). Deriva = |ln(M_k / M_1)|.
> - Mide la sensibilidad de la **representación** a la escala. No mide una adquisición real a menor resolución: el promedio de bloques no reproduce la PSF.

## 1. Cobertura

- 403 máscaras: 183 de cuerpo y 220 de ventrículos.
- 48 de cuerpo, rechazadas por la comprobación de cabeceras (las mismas que en `docs/maskqc/RESULTADOS_QIU_MASCARAS.md`).
- Ningún objeto se pierde al engrosar.

## 2. Resultado

| | Cuerpo, k = 2 | Cuerpo, k = 4 | Ventrículos, k = 2 | Ventrículos, k = 4 |
|---|---|---|---|---|
| Deriva de volumen, mediana (p90) | 1,1 % (1,5 %) | 0,2 % (0,4 %) | 4,6 % (5,7 %) | 5,6 % (10,5 %) |
| Deriva de superficie, mediana | 3,6 % | 11,6 % | 16,2 % | 99,6 % (factor ≈ 2,7) |
| Misma topología que a la escala nativa | 4 % | 5 % | 33 % | 16 % |
| Mismo β₀ que a la escala nativa | 75 % | 64 % | 76 % | 51 % |

**Por estadio:**
- **Ventrículos:** la deriva de volumen a k = 4 crece con el estadio (E11 3,7 %, E13 7,8 %, E14 9,8 %), igual que la de superficie a k = 2 (E11 9 %, E14 26 %).
- **Cuerpo:** estable en todos los estadios (volumen ≤ 1,5 % a k = 2).

## 3. Lectura

1. **El volumen del cuerpo ha convergido a 50 µm**, porque engrosar ×4 apenas lo cambia. Lo de que a k = 4 la deriva sea menor que a k = 2 es un efecto del umbral sobre bloques más grandes, no una mejora.
2. **El volumen de los ventrículos solo ha convergido de forma aproximada** (≈ 5 %, hasta un 10 % en uno de cada diez). La sensibilidad a la escala crece con el estadio, que es cuando las máscaras tienen varias piezas.
3. **La superficie no es una medida estable para los ventrículos** a esta resolución, y para el cuerpo lo es solo a medias.
4. **La topología no se conserva al engrosar en casi ninguna máscara de cuerpo.** Encaja con el control de máscaras: su topología fina depende de la convención de adyacencia.
5. **Relación con TRACE-B:** el fallo base de la red de H23 en ventrículos (42 %, con τ = 10 % de volumen) coincide con una estructura cuya propia referencia es sensible a la escala en ese orden. Es una coincidencia descriptiva, no una explicación demostrada.

## 4. Consecuencia para el motor y los estudios

- Una regla de certificación por estructura (TRACE-B) tiene base física: las estructuras difieren en estabilidad de escala, no solo en exactitud del segmentador.
- Para los ventrículos de Qiu 2021, un umbral de fallo del 5 % en volumen estaría en el orden de la incertidumbre de escala de la propia referencia. Cualquier estudio futuro debería fijar τ por encima de esa deriva, o justificarlo.

## 5. Límites

- Engrosamiento de la máscara, no reescaneo ni resegmentación.
- Una sola fuente y una sola modalidad.
- La superficie por marching cubes de objetos pequeños a vóxel grueso es muy sensible al umbral de 0,5.
