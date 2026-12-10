# Motor de GEOVIDA en el navegador con Pyodide: prueba local (9 dic 2026)

> Entrega E de la plataforma (`PLATAFORMA_V8_AUDITORIA_Y_ARQUITECTURA.md` §4.3, opción B). **Prueba técnica en
> local, no publicada.** El autor autorizó el 9 dic la descarga de Pyodide desde `cdn.jsdelivr.net/pyodide`, que
> queda en la caché del navegador integrado. No se instaló nada ni se añadió nada al repositorio.

## 1. Pregunta

¿El código real de `src/geovida`, sin cambios, da en el navegador los mismos números que en CPython?

## 2. Montaje

- **Pyodide 314.0.8** (Python 3.14.2 compilado a WebAssembly), con sus paquetes `numpy` 2.4.6, `scipy` 1.18.0,
  `scikit-image` 0.26.0, `pandas` y `pillow`, todos de la lista oficial de Pyodide.
- **`portal/pyodide_lab/index.html`.** Copia en el sistema de archivos de Pyodide diez módulos de `src/geovida` y
  `scripts/pyodide_probe.py`, servidos en local con `python -m http.server`.
- **`scripts/pyodide_probe.py`.** Llama a funciones del motor sin cambiarlas:
  - 2D: `demo_runs.morphometry_2d` sobre un disco sintético y sobre la anotación de HC18 `004_HC`, rellenada con
    `h27.filled_from_outline`, a 0,0612398400539 mm/píxel según la tabla de HC18;
  - 3D: `measure.measure_mask` sobre una esfera, una esfera hueca y un toro voxelizados;
  - 5D: `demo_runs.run_scale` sobre la esfera.
- **Referencia:** la misma sonda en CPython 3.13.17 (numpy 2.5.4, scipy 1.18.1, scikit-image 0.26.0, Windows).

## 3. Resultado

| | |
|---|---|
| Números comparados | 108 |
| Iguales a 10 cifras significativas | **108** |
| Textos y estados (estimador, `status` del 5D) | iguales |
| Topología | esfera (1, 0, 0), esfera hueca (1, 0, 1), toro (1, 1, 0): la esperada, en los dos entornos |
| Descarga de jsdelivr en la primera carga | 47,4 MiB (medida con la API Resource Timing) |
| Tiempo hasta el resultado, primera carga | 32,5 s (6 s Pyodide, 16 s paquetes, 10 s la sonda) |

Las versiones de numpy y scipy no son las mismas en los dos entornos, y aun así los resultados coinciden.

## 4. Límites

- **La medida desde la ecografía no corre en el navegador.** La red de H27 usa PyTorch, que no está en Pyodide.
  Corren la morfometría de máscaras, la topología, el 3D y el eje de escala, pero no la segmentación aprendida.
- **Prueba en local con un caso real.** La anotación de HC18 se leyó de la copia local, por ADR-006. Un laboratorio
  público tendría que usar máscaras sintéticas o datos cuya licencia permita servirlos.
- **Coste para el visitante:** unos 47 MiB y medio minuto en la primera visita, en un ordenador de escritorio. No se
  ha medido en un teléfono.
- **Un solo navegador y un solo equipo.** Es el navegador integrado de la aplicación, en Windows.
- **Resultados por imagen fuera de git.** La salida en CPython y el extracto de Pyodide se guardan solo en local,
  en `results/pyodide/`, excluida de git como los resultados por imagen de las demostraciones.

## 5. Qué permite y qué falta para publicarlo

- **Permite** un laboratorio en el que el visitante ejecute el motor real en su propio dispositivo, sin enviar
  ningún archivo a ningún servidor, con resultados que coinciden con los de CPython en estas pruebas.
- **Falta para publicarlo:**
  - decidir dónde corre. **Dentro del artefacto de claude.ai no se ha probado**: su política admite el script de
    Pyodide desde `cdn.jsdelivr.net/pyodide/`, pero bloquea las peticiones `fetch` a otros sitios, y Pyodide descarga
    así sus paquetes. Habría que probarlo (y llevar el código del motor dentro de la página). La alternativa segura
    es un alojamiento propio (decisión del autor);
  - una interfaz de laboratorio con entradas sintéticas;
  - la misma comprobación en otros navegadores y en teléfono.
- **Reproducir:** servir la raíz del repositorio con
  `python -m http.server 8794 --bind 127.0.0.1`, abrir `/portal/pyodide_lab/` y pulsar el botón. Antes, generar la
  referencia con `python scripts/pyodide_probe.py --hc18 data/hc18/training_set/004_HC_Annotation.png --json results/pyodide/probe_cpython.json`.
