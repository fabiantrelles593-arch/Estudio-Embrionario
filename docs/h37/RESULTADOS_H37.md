# Resultados H37: la cadena de medida de `real2d` en ecografía real (HC18)

> **Medida única, 8 dic 2026.** Preregistro: `docs/h37/PREREGISTRO_H37_BORRADOR.md`, aprobado el 8 dic y subido en
> `b117952` antes de las puertas. Puertas y congelado subidos en `7947a2f` con la CI en verde. Salida agregada:
> `results/h37/results.json`. Las cifras por imagen están en `results/raw/h37`, fuera de git.
> **Solo investigación metodológica.** Nada de esto es diagnóstico, cribado ni ayuda clínica, y el software no es un
> dispositivo médico.

## 1. Resultado

| | Valor |
|---|---|
| Imágenes / grupos de exploración | 999 / 806. Ningún fallo de ejecución |
| **Mediana de \|e\|** | **11,2 %** |
| IC 95 % (bootstrap por grupo, 2000 réplicas) | **[10,6 %; 12,3 %]** |
| **Lectura preregistrada** | **Rechazada**: el límite inferior supera el 5 % |
| Casos con \|e\| ≤ 5 % / ≤ 10 % | 23,7 % / 43,9 % |
| Sesgo medio; límites de acuerdo del 95 % | +4,4 %; de −30 % a +39 % |
| ROI recortada por el borde de la imagen | 437 de 999 |

Secundarios (descriptivos, preregistrados):

| Variante | Mediana de \|e\| (IC 95 %) | Sesgo medio | \|e\| ≤ 5 % |
|---|---|---|---|
| Medida nativa, sin remuestreo por desenfoque | 11,0 % (10,2–11,9) | +1,4 % | 24,1 % |
| ROI con margen del 5 % | 9,2 % (8,5–9,8) | −7,0 % | 30,2 % |
| ROI con margen del 30 % | 16,5 % (15,1–18,0) | +16,5 % | 16,7 % |

## 2. Qué significa

- **`real2d` no mide bien una cabeza fetal en ecografía real**, ni siquiera con la escala exacta y una caja centrada
  en la cabeza. El error típico ronda el 11 %, y en 1 de cada 4 casos se va más allá del 20 %.
- **La medida depende mucho de la caja.** Con más margen sobreestima (+16,5 % con el 30 %); con menos, infraestima
  (−7 % con el 5 %). El segmentador (`smoothed_otsu`) recoge tejido brillante que no es el cráneo, y la longitud de
  Feret crece hasta donde llegue la caja.
- **El remuestreo por desenfoque no es la causa.** La medida nativa falla igual (11,0 %).
- **Es coherente con lo que ya declaraba la herramienta.** El semáforo de `real2d` nunca da verde sobre imagen real y
  marca `validated_on_real: false`. Este resultado confirma que ese tope era necesario. Las limitaciones que
  `real2d` declaraba sin verificar (moteado y PSF reales, ganancia del equipo, el objeto lo delimita la ROI) se
  verifican ahora como problemas reales.
- **No dice nada sobre la LCC del primer trimestre** ni sobre la datación (preregistro, §8).

## 3. Exploratorio (no preregistrado; solo para orientar trabajo futuro)

| Subgrupo | n | Mediana de \|e\| | Sesgo medio |
|---|---|---|---|
| La máscara toca el borde de la ROI (aviso de calidad ya presente en `real2d`) | 571 | 14,9 % | +10,9 % |
| La máscara no toca el borde | 428 | 8,0 % | −4,2 % |
| HC < 150 mm (cabezas pequeñas) | 245 | 17,6 % | +6,5 % |
| HC 150–250 mm | 605 | 10,7 % | +4,9 % |
| HC ≥ 250 mm | 149 | 8,8 % | −1,0 % |

- El aviso «toca el borde de la ROI», que `real2d` ya calcula, separa bastante los casos malos. Aun así, sin ese
  aviso el error sigue en el 8 %, por encima del umbral.
- Esto no es una regla nueva: usarla exigiría otro preregistro con datos nuevos.

## 4. Consecuencias

- **Fase 3: cerrada con límite** (ADR-008). El límite es un resultado negativo: el motor 2D de forma no está
  validado sobre ecografía real, y H37 muestra por qué.
- **`real2d` no cambia.** Sigue sin dar verde y con `validated_on_real: false`. Convertir el aviso de borde en un
  bloqueo o en otro color sería una decisión del autor, con su propia propuesta.
- **El manuscrito**, si cita `real2d`, debe citar este resultado.

## 5. Reproducción

```
python scripts/run_h37.py gates
python scripts/run_h37.py freeze    # debe dar las huellas de §11 del preregistro
python scripts/run_h37.py measure   # se niega si results.json ya existe o si el código cambió
```

Necesita HC18 en `data/hc18` (Zenodo 10.5281/zenodo.1327317, CC BY 4.0; van den Heuvel et al. 2018, *PLoS One*,
DOI 10.1371/journal.pone.0200412). Su uso se apoya en ADR-006.
