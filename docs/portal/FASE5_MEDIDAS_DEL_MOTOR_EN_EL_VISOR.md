# Fase 5 — Medidas del motor sobre cortes reales en el visor

Fecha: 12 dic 2026 · Rama `geovida/bioimagen`.

## Qué hace

En `/visor/`, la sección «Medir con el motor» mide una etiqueta del corte que se está viendo. Las medidas las calcula el
código Python de `geovida`, ejecutado en el navegador con Pyodide. El visor (TypeScript) no hace ningún cálculo.

Flujo:

1. La tira PNG de etiquetas ya está descargada y su SHA-256 se ha comprobado contra la ficha (fase 4).
2. El visor envía al worker del motor:
   - los bytes de esa tira, tal como se descargaron;
   - el corte (`fila0`, `alto`, `ancho`);
   - la etiqueta;
   - el espaciado de la ficha en los dos ejes del plano;
   - el origen de la etiqueta (`manual` o `propagada`).
3. El worker carga Pyodide 314.0.8 y los archivos de `/engine/`. Comprueba la huella de blob de git de cada archivo
   frente a `manifest.json` y **no ejecuta nada si una sola no coincide**.
4. Python (`weblab.execute("2d.corte", …)`) vuelve a comprobar el SHA-256 de la tira, recorta el corte y llama a:
   - `twod.measure_mask_2d` sobre la máscara completa: área, perímetro de Crofton, β₀ y β₁ con conectividad 8 y 4, y χ = β₀ − β₁;
   - `demo_runs.morphometry_2d` sobre la componente mayor: área, circularidad, solidez y ejes de la elipse.
5. El registro de `demo_runs.run` se muestra completo. Incluye:
   - el identificador;
   - la huella de la entrada y del corte;
   - la huella de git de cada módulo usado;
   - los parámetros;
   - el resultado;
   - el entorno (Python, numpy, scipy y scikit-image de Pyodide).

## Qué dice cada resultado

- **Qiu et al. 2021:** «segmentación manual del conjunto».
- **MusMorph:** «etiqueta propagada por registro, no una anotación experta».
- **Siempre:**
  - «Medida de un corte 2D de la máscara; no es un volumen ni una medida anatómica validada»;
  - el aviso `NOT_CLINICAL`.
- Si β₀ o β₁ cambian entre conectividad 8 y 4, se avisa de que la topología del corte depende de la convención.

## Entradas que el motor rechaza, con el motivo (`entrada_rechazada`)

- La huella SHA-256 de la tira no coincide.
- El píxel no es cuadrado: las medidas 2D del motor suponen un mismo espaciado en los dos ejes. Hoy todos los
  derivados lo son; la comprobación queda por si cambia.
- Falta el origen de la etiqueta, o no es `manual` ni `propagada`.
- La etiqueta no aparece en el corte, o no está entre 1 y 255.
- El corte cae fuera de la tira o no está alineado con ella.
- El PNG no es de un canal de 8 bits.

## Archivos

**Nuevos**

| Archivo | Qué es |
| --- | --- |
| `web/visor/src/motor.worker.ts` | Worker: carga Pyodide, verifica huellas de git, ejecuta `weblab.execute` |
| `web/visor/src/motor.ts` | Cliente del worker (carga a petición, una sola vez) |
| `tests/test_weblab_corte.py` | 15 pruebas de la operación |
| `docs/portal/FASE5_MEDIDAS_DEL_MOTOR_EN_EL_VISOR.md` | Este informe |

**Modificados**

- `src/geovida/weblab.py`:
  - `ORIGINS`, `op_2d_slice` y `VIEWER_OPS`;
  - `"2d.corte"` en `OPS`;
  - la tira sintética `png_tira_etiquetas`;
  - dos casos de paridad nuevos, añadidos al final para no mover los índices de los anteriores.
- `web/visor/src/visor.ts`: la sección «Medir con el motor».
- `web/visor/visor.css`: estilos de esa sección.
- `tests/test_weblab.py`: el laboratorio publica las operaciones de `OPS` salvo `VIEWER_OPS`.
- `tests/test_visor.py`: dos pruebas nuevas.
- `docs/software/REGISTRO_ALGORITMOS.*` y el inventario, regenerados.

## Verificación

**Navegador** (vista previa local, sitio construido con `scripts/portal_multipage.py`):

- **Qiu E12** (`qiu2021-20170206_En1_E12_E1b`), eje 0, índice 100 del original, etiqueta BV:
  - 340 píxeles; área 0,8500 mm²; Crofton 6,950 mm; β₀ = 5, β₁ = 0, χ = 5 con las dos conectividades;
  - componente mayor: 0,6175 mm².
  - 8,4 s con el motor recién cargado. Registro `weblab.2d.corte-c3461f6ca03eb630`, en Python 3.14.2 (Pyodide).
- **CPython 3.13.17** (numpy 2.5.4), con los mismos bytes y parámetros:
  - los 28 números son iguales con tolerancia relativa 10⁻⁶;
  - el identificador del registro es el mismo, `c3461f6ca03eb630`.
- **MusMorph IMPC_E155_0071**, eje 0, índice 388, estructura 20:
  - 107 ms con el motor ya cargado;
  - el resultado aparece rotulado como etiqueta propagada.
- **Primer intento fallido:** el worker se creó directamente desde `motor.worker.js` y no pudo importar Pyodide desde
  jsDelivr (`importScripts … failed to load`). Un worker `blob:` sí lo importa; es el mismo camino que usa el
  laboratorio y que la CI prueba en Chromium, Firefox y WebKit. `motor.ts` crea el worker así.

**Pruebas**

- `npm run check`, `npm run build` y `npm test`: 7 de 7.
- `pytest` de `tests/test_weblab_corte.py`, `tests/test_visor.py` y `tests/test_weblab.py`: sin fallos.
- La suite completa y la CI se anotan en el mensaje del commit.

## Limitaciones

- Solo se miden los 16 cortes publicados por eje, no todo el volumen.
- La medida es 2D: no sustituye a una medida 3D del volumen original, que el portal no publica.
- En MusMorph las etiquetas son propagadas desde un atlas y se muestran con nombres genéricos («Estructura N»), porque
  el conjunto no trae los nombres.
- La primera medida descarga unos 47 MiB (Pyodide y los paquetes científicos) desde cdn.jsdelivr.net.
- No hay certificado (motor X) por corte: el certificado de `geovida` está calibrado para volúmenes 3D con un perfil de
  imagen declarado, no para cortes de etiquetas ya segmentadas. Por eso no se muestra.

## Siguiente tarea técnica

Fase 6 del mandato: derivados de Matula y LAMA y el laboratorio de comparación entre estadios. Las diferencias entre
atlas se rotularán como posibles efectos de adquisición o anotación, no de la biología.
