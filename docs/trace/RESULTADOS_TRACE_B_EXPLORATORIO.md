# Resultados TRACE-B exploratorio (1 dic 2026)

> **Exploratorio.** Datos ya usados en H19–H25: este resultado **no apoya ni refuta H-B1**. Protocolo:
> `docs/trace/PROTOCOLO_TRACE_B_EXPLORATORIO.md`, escrito antes del análisis. Su huella SHA-256 está en
> `results/trace_b/resultado.json` (fuera de git, como el resto de `results/`). Código: `scripts/run_trace_b.py` y
> `geovida.trace_b`. Embriones de ratón (Qiu 2021, ecografía 3D, CC BY 4.0).

## 1. Datos

- **145 medidas de 92 embriones:**
  - 71 de cuerpo, con la red de H19 (filas de H20);
  - 74 de ventrículos, con la red de H23 (filas de H25).
- **Exclusiones:** ninguna.
- **Fallo:** |error de volumen| > 10 %.
- **Fallo base:** 8,5 % en cuerpo y **41,9 % en ventrículos**.

## 2. Resultado principal (semilla 20261201, 5 pliegues por embrión, bootstrap emparejado por embrión)

| | Global | Por estructura | Diferencia (global − por estructura) |
|---|---|---|---|
| Verdes | 56 | 64 | +8 verdes para la calibración por estructura; IC de la diferencia de cobertura: 0 a 11,2 puntos |
| Fallo entre verdes | 8,9 % | 6,3 % | **2,7 puntos, IC 95 % 0,2 a 6,2** |

Según la lectura fijada en el protocolo (§4), es un **«indicio a favor; merece datos nuevos»**.

## 3. Por qué el indicio es débil

| Estructura | Verdes global | Fallo entre verdes global | Verdes por estructura | Fallo entre verdes por estructura | AURC de s_flip / s_stage (azar ≈ fallo base) |
|---|---|---|---|---|---|
| Cuerpo | 53 | 7,5 % | 57 | 7,0 % | 0,033 / 0,071 (azar 0,085) |
| Ventrículos | 3 | 33 % (1 de 3) | 7 | 0 % (0 de 7) | 0,340 / 0,297 (azar 0,419) |

1. **Casi todo el efecto viene de los ventrículos y de muy pocos casos:** 3 frente a 7 verdes. En el cuerpo la diferencia es pequeña (7,5 % frente a 7,0 %).
2. **Depende del reparto en pliegues.** Con las semillas de sensibilidad, el IC de la diferencia excluye 0 con la semilla 1 (0,1 a 8,4 puntos) y lo incluye con la 2 (−3,0 a 7,3) y la 3 (−3,8 a 9,0). La dirección es la misma en las cuatro semillas: la calibración por estructura tiene siempre menos fallos entre verdes y más verdes.
3. **Ninguna de las dos calibraciones cumple fuera de pliegue el objetivo del 5 %** con el que se ajustó (6,3–10,2 % según la semilla). Es optimismo del ajuste con muestras pequeñas.
4. **Las señales informan mucho más en el cuerpo que en los ventrículos:** la AURC de s_flip es 0,033 frente a un azar de 0,085 en el cuerpo, y 0,34 frente a 0,42 en los ventrículos. En los ventrículos, la red de H23 falla en el 42 % de los casos y las señales apenas lo anticipan.

## 4. Conclusión

- **Dirección estable** a favor de calibrar por estructura y **significación inestable**. Encaja con la simulación (`tests/test_trace_b.py`): calibrar por estructura gana cuando las estructuras difieren y aquí difieren mucho (fallo base del 8 % frente al 42 %), pero con pocos casos la varianza del ajuste pesa.
- **Siguiente paso justificado:** la opción A. Pedir datos nuevos al grupo de NYU (la ecografía longitudinal de Aristizábal et al. 2023), con un tamaño fijado por una simulación de potencia (D-6) que parta de este efecto: unos 3 puntos de diferencia en el fallo entre verdes y un fallo base de 8 % y 42 %.
- **Qué no se concluye:** nada sobre H-B1, nada fuera de la ecografía 3D de ratón y nada sobre la calidad anatómica de las máscaras manuales.
