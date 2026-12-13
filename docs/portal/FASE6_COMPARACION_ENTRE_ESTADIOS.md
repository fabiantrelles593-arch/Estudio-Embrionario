# Fase 6 — Comparación entre estadios

Fecha: 13 dic 2026 · Rama `geovida/bioimagen`.

## Qué hace

La página `/estadios/` compara la cápsula nasal del ratón de E12.5 a E18.5. Usa las siete máscaras manuales de
Matula et al. 2021 (GigaDB 10.5524/100862, CC0 1.0), una por estadio.

1. **Al construir el catálogo** (`scripts/build_estadios.py`, en local), para cada cabeza:
   - comprueba que el archivo de máscaras es el mismo que analizó H33 (SHA-256 de `results/h33/scan.json`);
   - recorta la caja de la máscara que registró H33, sin extraer nada a disco (`h33.iter_slices`);
   - comprueba que el recorte conserva todos los vóxeles de la máscara (el recuento debe coincidir con el de H33);
   - la engrosa por un factor entero con `h33.coarsen` (regla de mayoría del bloque k³) hasta unos 33–36 µm;
   - la guarda como NRRD comprimido, con el vóxel en mm en la cabecera, y anota su SHA-256;
   - ejecuta en CPython `weblab.execute("3d.mascara")`, la misma operación que usará el navegador, y guarda su
     registro como referencia.
2. **En el navegador**, el botón «Medir los siete estadios con el motor»:
   - descarga cada máscara y comprueba su SHA-256;
   - la mide con el motor de GEOVIDA en Pyodide (`measure.measure_mask`: volumen, superficie, β₀, β₁ y β₂ con
     conectividad 26 y 6);
   - compara cada número con la referencia de CPython (tolerancia relativa 10⁻⁶) y muestra el registro completo.

La página no calcula ninguna medida en JavaScript. El «volumen nativo» es el recuento de vóxeles de la máscara a
resolución completa multiplicado por el vóxel³ del conjunto.

## Avisos que la página muestra antes de la tabla

- **Diseño transversal:** cada estadio es un embrión distinto, uno por estadio. No es un seguimiento longitudinal y,
  con n = 1, no se puede estimar la variabilidad entre individuos. No se dibuja ninguna curva entre estadios.
- **La categoría anotada cambia:** en E12.5 y E13.5 la máscara incluye condensaciones mesenquimatosas; desde E14.5,
  solo cartílago (según el readme del conjunto). Parte de la diferencia puede venir de la anotación, no de la biología.
- **Escala:** con el engrosado se pierden las estructuras de menos de unos dos vóxeles, y β depende de la escala
  (véase H33).
- **Edad:** días embrionarios (E); no son estadios de Carnegie ni de Theiler.
- **Alcance:** descriptivo, sin hipótesis preregistrada. Investigación y educación; no es una medida clínica.

## Resultado (el mismo en CPython y en el navegador)

| Estadio | Vóxel (µm) | Volumen nativo (mm³) | Volumen engrosado (mm³) | Superficie (mm²) | β₀ (26 · 6) | β₁ (26 · 6) | β₂ (26 · 6) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| E12.5 | 33,8 | 0,1077 | 0,1012 | 1,591 | 3 · 47 | 20 · 62 | 0 · 0 |
| E13.5 | 33,0 | 0,3175 | 0,3040 | 6,420 | 2 · 16 | 33 · 128 | 0 · 0 |
| E14.5 | 35,0 | 0,5093 | 0,5016 | 10,271 | 2 · 22 | 32 · 363 | 3 · 0 |
| E15.5 | 36,0 | 0,8093 | 0,8036 | 16,643 | 2 · 26 | 17 · 308 | 0 · 0 |
| E16.5 | 36,0 | 1,7865 | 1,7799 | 35,190 | 5 · 34 | 86 · 657 | 3 · 1 |
| E17.5 | 34,8 | 2,3361 | 2,3177 | 46,598 | 5 · 18 | 109 · 390 | 1 · 0 |
| E18.5 | 33,0 | 2,3159 | 2,3097 | 49,177 | 4 · 14 | 124 · 691 | 0 · 0 |

**Lectura:**

- El volumen engrosado se queda entre un 0,3 % y un 6 % por debajo del nativo; la mayor pérdida es la de E12.5, la
  cabeza más pequeña.
- β₀ y β₁ cambian mucho entre conectividad 26 y 6. A 33–36 µm, el número de componentes y de túneles de este
  cartílago depende de la convención de vecindad tanto como de la forma. Por eso la página muestra las dos.
- Volumen y superficie crecen de E12.5 a E17.5, y E18.5 tiene un volumen parecido al de E17.5. Con un embrión por
  estadio y un cambio de categoría anotada en E14.5, eso no permite afirmar una tendencia biológica.

## Verificación

**Navegador** (vista previa local del sitio construido):

- 7 de 7 estadios con los mismos números que CPython.
- Los siete identificadores de registro del navegador coinciden con los de CPython (p. ej. E12.5:
  `weblab.3d.mascara-820a29639ca5f359`).
- De 0,4 a 5,6 s por estadio con el motor ya cargado.
- A 375 px de ancho la página no se desplaza en horizontal; la tabla se desplaza dentro de su caja.
- El visor sigue midiendo igual (Qiu E12, BV: 0,8500 mm²) tras extraer el ayudante `el` a `dom.ts`.

**Dos fallos encontrados por el camino:**

- *E18.5 superaba el límite de vóxeles del navegador* con un margen de un vóxel engrosado alrededor de la caja.
  El motor ya rodea la máscara de ceros antes de medir (`np.pad` en `measure` y `topology`), así que el margen sobraba
  y se quitó.
- *El motor rechazaba la máscara* porque el worker no le pasaba el nombre del archivo, y `3d.mascara` elige el lector
  por la extensión. El worker ahora lo pasa (`motor.ts`, `motor.worker.ts`).

La primera prueba en la vista previa falló además por la vista previa: el servidor local había leído `_headers` al
arrancar, antes de que existiera `/estadios/`, y servía la página sin su CSP. Se reinició; no es un fallo del sitio.

## Archivos

**Nuevos**

| Archivo | Qué es |
| --- | --- |
| `scripts/build_estadios.py` | Construye las máscaras engrosadas y el catálogo |
| `portal/estadios.json` | Catálogo publicado, sin rutas locales |
| `web/visor/src/estadios.ts` | Página de comparación |
| `web/visor/src/dom.ts` | Ayudante del DOM compartido |
| `tests/test_estadios.py` | Pruebas de la comparación |
| `docs/portal/FASE6_COMPARACION_ENTRE_ESTADIOS.md` | Este informe |

**Modificados**

- `portal/v2/template.html`: la sección `estadios` y el enlace de navegación.
- `scripts/portal_v2_build.py`: la página nueva.
- `scripts/portal_multipage.py`: `export_stages` y la carga del módulo.
- `web/visor/src/{visor,motor,motor.worker}.ts`, `web/visor/visor.css`.
- `.gitignore`: `results/estadios/`.
- Pruebas: `test_portal_e2e.py` (prueba nueva de la página), `test_portal_accesibilidad.py` (26 páginas),
  `test_portal_v2.py` y `test_visor.py`.
- Registros de algoritmos y de activos, e inventario: regenerados.

## Limitaciones

- Solo hay máscaras: las imágenes de micro-TC de Matula no están descargadas, así que la página no puede mostrar el
  tejido original ni comprobar la segmentación.
- n = 1 por estadio y escala única de unos 33–36 µm (límite del navegador). Una comparación a resolución completa
  exige la versión local.
- LAMA E14.5 (atlas de etiquetas, CC BY 4.0) no entra en esta comparación. Es un atlas promedio de población, no un
  espécimen, y mezclarlo con las máscaras de Matula atribuiría a la biología diferencias de método. Queda para el visor.

## Siguiente tarea técnica

Fase 6b: mostrar las máscaras de Matula y el atlas LAMA E14.5 en el visor como conjuntos «solo etiquetas», con el
estado de imagen «no descargada» en Matula y el rótulo «atlas de población» en LAMA.
