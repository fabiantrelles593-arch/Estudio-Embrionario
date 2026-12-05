# Resultados de TRACE-D: forma ventricular en mutantes En1 frente a controles (3 dic 2026)

> **Preregistrado, ejecutado una sola vez.**
> - Protocolo: `PREREGISTRO_TRACE_D_BORRADOR.md`, versión 2, aprobado por el autor el 3 dic 2026.
> - SHA-256 del protocolo: `fc2dfbc917fb5f58c07742dcf2a735a02361bbc0d2ddbc167b6eebc9b190e5b9`, anotado en `PREREGISTRO_TRACE_D_SHA256.txt` antes de correr G0. Es el SHA de los bytes locales: si al subirlo cambian los finales de línea, cambiará.
> - Código: `geovida.trace_d` y `scripts/run_trace_d.py`. Resultados completos en `results/trace_d/` (fuera de git).
> - Datos: Qiu et al. 2021, CC BY 4.0, ratón, ecografía 3D, máscaras manuales de los autores.
> - **Recordatorio del §2 del protocolo:** la anotación no fue ciega al genotipo, así que ningún resultado de aquí se atribuye al fenotipo.

## 1. Puerta G0 de escala (sin genotipo)

| n | Mediana de la deriva | Percentil 90 | Objetos perdidos | Umbral | Resultado |
|---|---|---|---|---|---|
| 124 | 0,25 % | 1,7 % | 0 | 5 % | **superada** |

La fracción de la pieza mayor es estable al engrosar ×2: la medida no depende de la resolución a esta escala.

## 2. Resultado primario

| Medida | Mutantes | Controles | AUC | IC 95 % | p | AUC mínima detectable | Veredicto |
|---|---|---|---|---|---|---|---|
| Fracción en la pieza mayor (26) | 18 | 106 | 0,641 | 0,501–0,779 | 0,066 | 0,693 | **no concluyente** |

El intervalo excluye 0,5 por muy poco y el p no llega a 0,05. Según la regla fijada, cuando se cumple solo una de las dos condiciones el resultado es «no concluyente».

## 3. Sensibilidades y secundarias

| Análisis | Mutantes / controles | AUC | IC 95 % | p | Veredicto según la regla |
|---|---|---|---|---|---|
| Por sesión (estadio × fecha) | 18 / 54 | 0,670 | 0,564–0,771 | 0,045 | difiere |
| Sin exteriorizados (descriptivo) | 14 / 96 | 0,656 | 0,506–0,804 | 0,076 | no evaluable (< 15 mutantes) |
| Sin «Mut» en el nombre (descriptivo) | 9 / 69 | 0,688 | 0,486–0,866 | 0,083 | no evaluable |
| Fracción en la pieza mayor (adyacencia 6) | 18 / 106 | 0,649 | 0,506–0,790 | 0,052 | no concluyente |
| Piezas grandes (≥ 27 vóxeles) | 18 / 106 | 0,380 | 0,263–0,495 | 0,059 | no concluyente |
| Volumen (nulo predicho) | 18 / 106 | 0,523 | 0,359–0,680 | 0,77 | sin diferencia detectable |

## 4. Veredicto

**No concluyente y frágil.**

- **Frágil.** La sensibilidad por sesión da «difiere» mientras la primaria da «no concluyente». El §7 del protocolo obliga a calificar el veredicto así.
- **No es un hallazgo.** El protocolo no permite convertir la sensibilidad en resultado principal.

## 5. Lectura (dentro de lo que el protocolo permite)

1. **La dirección es la misma en todos los análisis.** En las máscaras de los mutantes, el volumen está algo más concentrado en la pieza mayor y hay algo menos de piezas grandes. Las AUC de la fracción van de 0,64 a 0,69, y la de las piezas grandes es 0,38: la misma tendencia vista desde el otro lado.
   - La tendencia se mantiene sin exteriorizados y en los 9 mutantes sin «Mut» en el nombre.
   - Esto último debilita algo, pero no elimina, la explicación por anotación: el resto de las máscaras de mutantes también pudo dibujarse sabiendo el genotipo.
2. **El efecto, si existe, está en el límite de lo detectable.** La AUC observada (0,64) es menor que la mínima detectable (0,69). El estudio no tenía potencia para un efecto de este tamaño, y el resultado es coherente con eso.
3. **El nulo predicho se cumplió.** El volumen no difiere (AUC 0,52, p = 0,77), igual que en la literatura (Aristizábal et al. 2023). Es una comprobación de cordura superada sobre los datos y el análisis.
4. **Sobre la biología, nada.** La intuición ingenua («sin acueducto, más piezas») apuntaría en la dirección contraria a la observada. Con anotación no ciega y un resultado no concluyente, no se interpreta anatómicamente.

## 6. Qué aporta al proyecto

- **Primer flujo completo del motor:** perfil → comparación preregistrada. Incluye revisión previa, regla de embrión, puerta de escala sin genotipo, candado por SHA-256 y una sola ejecución. Funcionó tal como se diseñó.
- **Una hipótesis concreta para datos futuros.** Con **máscaras ciegas al genotipo** y unos 36 mutantes (con 6 controles por mutante), la AUC mínima detectable bajaría a ≈ 0,64 (`mde_auc`, aproximación normal). Esa sería una réplica real, preregistrada con estos mismos parámetros.

## 7. Límites

- Anotación no ciega.
- Un solo conjunto de datos.
- La camada se aproxima por la fecha.
- Posible doble recuento entre los volúmenes en útero y los exteriorizados (la sensibilidad sin exteriorizados va en la misma dirección).
- Las secundarias son descriptivas y sin corrección por comparaciones múltiples.
