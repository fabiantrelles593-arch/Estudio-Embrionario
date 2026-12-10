# Perfiles morfo-topológicos de los embriones de Qiu 2021 (GEOVIDA-TRACE D, 2 dic 2026)

> **Descriptivo y transversal.** Cada estadio son embriones distintos: nada de esto es crecimiento de un individuo.
> Sin hipótesis.
> - Código: `geovida.profile` y `scripts/build_qiu_profiles.py`, sobre las filas de los dos controles previos (`docs/maskqc/`, `docs/scale5d/`).
> - Perfiles en `results/profiles/` (fuera de git).
> - Datos: Qiu et al. 2021, CC BY 4.0, ratón, ecografía 3D, máscaras manuales de los autores.

## 1. Reglas (fijadas en `geovida.profile` antes de construir los perfiles)

- **Volumen y superficie:** fiables si su deriva al engrosar ×2 es ≤ τ/2, con τ = 10 % (la proporción de la luz verde de H27 y el τ de H20, H25 y TRACE-B).
- **Topología:** fiable solo si es igual con las dos adyacencias y se conserva al engrosar.
- **Cociente ventrículos/cuerpo:** solo si los dos volúmenes son fiables.
- **Comparación de perfiles:** misma especie y mismo identificador del catálogo anatómico.

## 2. Genotipo

El conjunto incluye embriones **mutantes Engrailed-1** y sus controles. Qiu et al. 2021 los clasifican, y la mutación afecta al encéfalo.

- **Fuente:** `mutant_image_names.txt` y los nombres del conjunto de clasificación, extraídos el 2 dic 2026 del archivo ya descargado (`mutant_classification.zip`, dentro del mismo paquete publicado y bajo la misma licencia) a `data/external/ieee_qiu2021/clasificacion_meta/`. Ningún dato nuevo se descargó.
- **Regla:** mutante si el nombre está en la lista; control si está en el conjunto de clasificación y no en la lista; desconocido en otro caso. Coincidencia exacta de nombre.
- **Resultado:** 36 mutantes, 192 controles y 3 desconocidos, de 231 especímenes.

## 3. Fiabilidad de cada medida (231 perfiles; 183 cuerpos y 220 ventrículos)

| Medida | Fiable |
|---|---|
| Volumen del cuerpo | 100 % |
| Superficie del cuerpo | 88 % |
| Topología del cuerpo | 4 % |
| Volumen de los ventrículos | 69 % |
| Superficie de los ventrículos | **0 %** |
| Topología de los ventrículos | 19 % |

## 4. Controles por estadio (medianas de medidas fiables)

| Estadio | Volumen del cuerpo (n) | Volumen de los ventrículos (n) | Cociente ventrículos/cuerpo (n) |
|---|---|---|---|
| E10 | 42 mm³ (5) | 2,4 mm³ (9) | 0,068 (5) |
| E11 | 54 mm³ (19) | 3,5 mm³ (22) | 0,069 (14) |
| E12 | 103 mm³ (60) | 3,6 mm³ (46) | 0,038 (45) |
| E13 | 162 mm³ (25) | 3,0 mm³ (18) | 0,016 (13) |
| E14 | 247 mm³ (14) | 2,3 mm³ (7) | 0,010 (7) |

En E11.5 y E12.5 no hay volumen de cuerpo fiable: sus máscaras de cuerpo no pasan la comprobación de cabeceras. La carpeta `nii_hard` mezcla estadios y queda fuera de esta tabla.

## 5. Lectura

1. **El volumen del cuerpo de los controles crece de forma ordenada** con el estadio, unas 6 veces entre E10 y E14. Es la única medida fiable en todos los perfiles.
2. **Pregunta abierta, no hallazgo.** El volumen absoluto de los ventrículos **no** crece en la misma serie (2,3–3,6 mm³), así que el cociente cae unas 7 veces. Hay tres explicaciones posibles, y desde estos datos no se puede elegir entre ellas:
   - **Anotación:** qué cavidades se dibujaron en cada estadio. Desde E12 las máscaras tienen varias piezas (`docs/maskqc/`).
   - **Selección:** solo entran los volúmenes fiables, y la proporción de fiables baja con el estadio.
   - **Biología real.**

   **Actualización del 3 dic 2026** (`CONTRASTE_VENTRICULOS_LITERATURA.md`, a posteriori y solo de forma):
   - **Selección:** descartada como explicación principal. Con todos los volúmenes, fiables o no, la curva tiene la misma forma.
   - **Biología real:** gana apoyo. La forma (máximo temprano y vuelta hacia el valor inicial) coincide con la publicada por el mismo grupo (Aristizábal et al. 2013 y 2023).
   - **Anotación:** sigue abierta, porque las fuentes no son independientes.
3. **Actualización del 3 dic 2026.** La comparación de forma se hizo después con un preregistro aparte (`RESULTADOS_TRACE_D.md`): no concluyente y frágil, volumen sin diferencia. Texto original: **mutantes frente a controles, no se compara.** Hay muy pocos mutantes por estadio (3–11), y el diseño no se fijó antes de mirar. Cualquier comparación futura necesita preregistro y la unidad correcta (el embrión, y si es posible la camada).
4. **La superficie de los ventrículos no es fiable en ningún perfil** a esta resolución. La topología, casi nunca. Un perfil que usara esas medidas sin la regla de fiabilidad describiría sobre todo el instrumento.

## 6. Límites

- Una sola fuente y una sola modalidad.
- Las reglas de fiabilidad dependen de τ.
- La genotipificación depende de la coincidencia exacta de nombres (3 sin asignar).
- La transversalidad impide hablar de trayectorias individuales.
