# Control topológico de las máscaras manuales de Qiu 2021 (1 dic 2026)

> **Descriptivo, sin hipótesis.** Caracteriza las **referencias** (máscaras dibujadas por los autores) para decidir
> si su topología puede servir de verdad en un estudio. No evalúa ningún certificado.
> - Código: `geovida.maskqc` y `scripts/audit_qiu_masks.py`.
> - Filas por máscara en `results/maskqc/` (fuera de git).
> - Datos: Qiu et al. 2021, CC BY 4.0, ecografía 3D de embriones de ratón, vóxel de 50 µm (unidades declaradas según el artículo, como en H11).

## 1. Cobertura

- **451 máscaras**, cuerpo y ventrículos, en `nii_train` y `nii_test`.
- **48 rechazadas** por la comprobación de cabeceras, **todas de cuerpo**: E10 (12), E11 (8), E11.5 (4), E12 (2), E12.5 (10) y E13 (12). Es el defecto documentado en H11 (la máscara declara otro vóxel y el origen está desplazado).
- Ninguna máscara de ventrículos se rechazó.
- Analizadas: 183 de cuerpo y 220 de ventrículos.

## 2. Resultado

| | Cuerpo (n = 183) | Ventrículos (n = 220) |
|---|---|---|
| Una sola pieza (adyacencia 26) | 64 % | 35 % |
| Misma topología con 26/6 y con 6/26 | **10 %** | 28 % |
| Una sola pieza tras descartar piezas < 27 vóxeles (solo para el cálculo) | 81 % | 37 % |
| Mediana de componentes (26 / 6) | 1 / 2 | 3 / 3 |
| Mediana de la fracción del volumen en la pieza mayor | 100 % | 69 % |
| Mediana de β₁ / β₂ (26/6) | 7 / 2 | 1 / 0 |

**Por estadio** (resumen completo en `results/maskqc/qiu_resumen.json`):
- **Cuerpo:** la fracción de máscaras de una pieza baja con la edad (E11 83 %, E12 60 %, E13 57 %, E14 43 %) y la mediana de β₁ sube (E11 6,5, E13–E14 14).
- **Ventrículos:** casi siempre una pieza hasta E11.5 (89–100 %). Desde E12, la mediana es de 3 piezas, y la mayor tiene entre el 56 % y el 69 % del volumen (en E13, 4 % de máscaras de una pieza; en E14, 0 %).

## 3. Lectura

1. **La topología fina del cuerpo (β₁, β₂) no sirve como verdad** en estas máscaras: en el 90 % depende de la convención de adyacencia, y crece con el estadio. Puede deberse a detalle anatómico real o a la forma de dibujar a mano. Desde aquí no se puede separar.
2. **β₀ del cuerpo es casi utilizable** si se descartan las piezas diminutas: el 81 % queda en una pieza. Las islas pequeñas son ruido de anotación más probable que anatomía, pero eso tampoco se ha comprobado.
3. **En los ventrículos, desde E12, las máscaras tienen varias piezas grandes.** No son islas de ruido (descartar piezas diminutas no lo cambia). Puede que se dibujaran como cavidades separadas o que se separen por la resolución. No se interpreta anatómicamente.
   - Es coherente con lo que encontró H23 en su G0: la pieza mayor tenía una mediana del 77 % de la referencia, lo que llevó a la desviación D-1 de contar todas las piezas.
4. **Consecuencias para los estudios:**
   - un fallo definido por topología no debe usar estas máscaras como verdad;
   - las medidas de volumen sí pueden usarlas, como hasta ahora;
   - cualquier medida por pieza debe declarar antes cómo trata las piezas múltiples.

## 4. Límites

- Una sola fuente de máscaras y una sola modalidad.
- El umbral de pieza diminuta (27 vóxeles, un cubo de 3 × 3 × 3) es una convención, no un dato.
- Las 48 máscaras rechazadas no están analizadas; si se corrigieran sus cabeceras, el resumen podría cambiar.
