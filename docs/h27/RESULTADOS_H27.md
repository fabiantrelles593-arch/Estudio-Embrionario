# Resultados H27: el protocolo de luz por caso en ecografía 2D humana (HC18)

> **Estado:** prueba sellada abierta **una sola vez** el 30 nov 2026 a las 01:08 (hora local), después de anotar y
> subir la huella del congelado en `docs/h27/PREREGISTRO_H27.md`. Estos resultados son definitivos para H27; no se
> repite la prueba ni se cambia ningún umbral.
> **Preregistros:** `docs/h27/PREREGISTRO_H27_BORRADOR.md` (hipótesis, criterios y predicciones) y
> `docs/h27/PREREGISTRO_H27.md` (instrumento, desviaciones D1–D4 y huella).
> **Datos:** HC18, Zenodo 10.5281/zenodo.1327317, CC BY 4.0; van den Heuvel et al., *PLoS One* 2018,
> DOI 10.1371/journal.pone.0200412. Las imágenes no están en el repositorio.
> **Ética:** el uso de HC18 se apoya en la aprobación del comité de ética local (CMO Arnhem-Nijmegen) y en la
> anonimización declaradas por los autores originales. **Este proyecto no tuvo evaluación institucional propia**
> (`docs/adr/ADR-006-datos-humanos-publicos.md`, opción B de `docs/AUDITORIA_V3_2026-11-29.md` §6).
> **Solo investigación metodológica.** Nada de esto es diagnóstico, cribado ni ayuda clínica, y el software no es un
> dispositivo médico.

## 1. Resumen

| Hipótesis | Criterio preregistrado | Resultado | Veredicto |
|---|---|---|---|
| **H27b (primaria)**: fallos entre las verdes | Apoyada si la estimación es ≤ 10 %; evaluable con ≥ 20 verdes en ≥ 15 grupos | 3 de 187 verdes fallan: **1,6 %**, IC 95 % 0–3,7 % (bootstrap por exploración, 2000 réplicas); 187 verdes en 147 grupos | **Apoyada** |
| H27a: cobertura | Descriptiva | 187 de 208 casos en verde (**89,9 %**); 21 amarillas, 0 rojas | — |
| H27c: acuerdo de la red | Descriptiva | Error absoluto mediano **1,04 %**; **96,2 %** de casos a ≤ 5 %; Dice mediano 0,978 | — |
| H27d: separación | Evaluable con ≥ 5 verdes, ≥ 5 no verdes, ≥ 10 fallos y ≥ 1 en cada grupo | 8 fallos en total (3 verdes, 5 no verdes) | **No evaluable** |

Es el resultado que §10 del borrador describía así: «H27b apoyada y H27d no evaluable: el mismo patrón que en ratón.
La luz verde es segura, pero separar aciertos de fallos necesita más fallos».

## 2. Recorrido del protocolo [HV]

| Paso | Resultado | Archivo (local, fuera de git salvo los documentos) |
|---|---|---|
| Partición por exploración | 594 / 197 / 208 imágenes (483 / 162 / 161 grupos) | `results/h27/reparto.json`, SHA-256 `8fac7ba0…` |
| G0 | Superada | `docs/h27/RESULTADOS_G0_H27.md` |
| Entrenamiento | 40 épocas, pérdida final 0,0838, 126 min en CPU. Relanzado desde cero tras una pausa (nota operativa del preregistro final) | `results/h27/h27_net.pt`, SHA-256 `1bee0155…` |
| Envolvente | Píxel 0,056–0,323 mm; contraste 0,0037–1,519; abanico 28,2–86,7 | `results/h27/envelope.json` |
| Puerta C (calibración, 197 imágenes) | 180 verdes, 2 fallidas (**1,1 %**; límite 10 %), 15 amarillas, 2 rojas | `results/h27/calibration.json` |
| Congelado | Huella anotada y subida antes de la prueba | `results/h27/h27_frozen.json`, SHA-256 `384e54a9…` |
| Prueba única | 208 imágenes, 161 grupos; marcada como usada | `results/h27/test_results.json`, SHA-256 `d3424f49…`; `results/h27/test_used.json` |

## 3. Detalle

### H27c por tercil de HC de referencia

| Tercil | n | Casos a ≤ 5 % |
|---|---|---|
| 1 (cabezas más pequeñas) | 69 | 89,9 % |
| 2 | 69 | 100 % |
| 3 | 70 | 98,6 % |

### Los 8 fallos (descriptivo)

| Luz | Error relativo | HC de referencia (mm) | s_flip | s_fit |
|---|---|---|---|---|
| Verde | +9,3 % | 72,1 | 0,021 | 0,050 |
| Verde | +5,6 % | 75,9 | 0,020 | 0,042 |
| Verde | +5,2 % | 284,0 | 0,008 | 0,028 |
| Amarilla | +20,0 % | 60,3 | 0,067 | 0,064 |
| Amarilla | +11,8 % | 71,9 | 0,046 | 0,059 |
| Amarilla | +7,3 % | 76,6 | 0,038 | 0,025 |
| Amarilla | +6,7 % | 62,9 | 0,026 | 0,036 |
| Amarilla | +6,1 % | 82,3 | 0,043 | 0,019 |

(Error = (HC medida − HC de referencia) / HC de referencia. La tabla no incluye nombres de archivo.)

- **Los 8 fallos sobrestiman la HC**: la máscara de la red es mayor que la elipse del ecografista. Ningún fallo la
  subestima.
- 7 de los 8 fallos tienen una HC de referencia por debajo de 83 mm, es decir, las cabezas más pequeñas del conjunto
  (rango 59–335 mm). Coincide con lo previsto en §9 del borrador: el primer trimestre concentra los fallos [HIP
  confirmada de forma descriptiva, sin prueba formal].
- Dos de las tres verdes fallidas están justo en el borde de la regla (s_fit = 0,050 con umbral 0,05; s_flip = 0,020
  con umbral 0,025). Se informa, pero **no** se ajusta ningún umbral a la vista de la prueba.
- Fallan el 1,6 % de las verdes (3/187) frente al 23,8 % de las no verdes (5/21). Es una diferencia **descriptiva**:
  con 8 fallos la regla S-1 no permite evaluar la separación y no se presenta como evidencia de que la luz separa.

### Guardia de dominio

- 97,1 % de los casos de prueba están dentro del dominio. Los 6 casos fuera habrían sido verdes sin guardia y
  **ninguno de ellos falla**: sin guardia habría 193 verdes con los mismos 3 fallos.
- En esta prueba la guardia no evitó ningún fallo; tampoco hizo daño a la seguridad de la luz verde. No se saca
  ninguna conclusión sobre su utilidad a partir de 6 casos.

## 4. Predicciones escritas de antemano (§9 del borrador)

| Predicción | Probabilidad declarada | Resultado |
|---|---|---|
| Pasa G0 | 85 % | Sí |
| Pasa la puerta C | 55 % | Sí |
| H27b evaluable, dado que se abre la prueba | 75 % | Sí |
| H27b apoyada, dado que es evaluable | 60 % | Sí |
| H27c: ≥ 80 % de los casos a ≤ 5 % | 55 % | Sí (96,2 %) |
| H27d evaluable (≥ 10 fallos) | 50 % | No (8 fallos) |

## 5. Interpretación y límites

- **Qué apoya:** el protocolo del manuscrito (tolerancia fijada, regla derivada de τ, guardia, puertas, congelado con
  huella y prueba única) se pudo transferir sin cambios de fondo a otra especie, otra modalidad (2D), otra estructura,
  otros equipos y otra medida, y la luz verde resultó segura con el criterio preregistrado.
- **Qué no apoya:** que la luz separe aciertos de fallos. La red falla tan poco (8 de 208) que la separación no es
  evaluable, como pasó en ratón.
- **Límites:**
  - un solo conjunto (HC18), un solo centro (Radboudumc) y una sola referencia (un ecografista);
  - la referencia es una elipse dibujada, no una medida independiente: la tolerancia del 5 % está en el orden del
    desacuerdo entre observadores;
  - la red es pequeña y se entrenó con 594 imágenes; no se compara con el estado del arte de HC18, que no era la
    pregunta;
  - los terciles de HC aproximan la edad gestacional, que el CSV no trae;
  - sin evaluación institucional propia (ver encabezado).
- **Relación con el manuscrito para T-USON (envío previsto el 1 dic 2026):** ninguna modificación. Si se usa, será como trabajo aparte o en una
  revisión, citando este documento y sus huellas.
