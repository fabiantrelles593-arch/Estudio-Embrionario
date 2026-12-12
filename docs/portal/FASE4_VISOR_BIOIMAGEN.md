# Fase 4: visor de bioimágenes como módulo TypeScript (12 dic 2026)

Continúa `docs/portal/FASE3_CATALOGO_BIOIMAGEN.md`. Respeta las decisiones del autor del 11 dic:

- sitio estático;
- el visor, como módulo TypeScript propio con paso de compilación;
- las demás páginas, sin cambios.

Solo investigación con imágenes animales publicadas. Sin uso clínico.

## 1. Archivos

| Archivo | Cambio |
|---|---|
| `web/visor/src/visor.ts` | **Nuevo.** Interfaz del visor |
| `web/visor/src/geometria.ts` | **Nuevo.** Funciones puras: ejes del plano, vóxel, mm, distancia, landmarks del corte, color |
| `web/visor/src/tipos.ts` | **Nuevo.** Tipos de `portal/bioimagen.json` |
| `web/visor/visor.css` | **Nuevo.** Estilos con los tokens del sitio |
| `web/visor/package.json`, `package-lock.json`, `tsconfig.json` | **Nuevos.** TypeScript 5.8.3 fijado como única dependencia de desarrollo; `strict` activado |
| `web/visor/test/geometria.test.mjs` | **Nuevo.** 7 pruebas en Node sobre el módulo compilado |
| `tests/test_visor.py` | **Nuevo.** 6 pruebas de integración |
| `tests/test_portal_e2e.py` | Prueba nueva del visor en los tres motores de navegador |
| `tests/test_portal_accesibilidad.py` | El sitio pasa de 24 a 25 páginas |
| `portal/v2/template.html` | Vista `visor`, enlace en el menú y aclaración en Datos: el portal publica derivados, no los conjuntos |
| `scripts/portal_v2_build.py` | Página `visor` en `PAGES` |
| `scripts/portal_multipage.py` | `export_viewer` |
| `.github/workflows/ci.yml` | Node 22 y compilación del visor en los tres trabajos que construyen el sitio, más un trabajo nuevo, `visor (TypeScript)` |
| `.gitignore` | `web/visor/node_modules/` y `web/visor/dist/` |

`export_viewer` hace cuatro cosas:

- copia el módulo compilado y su hoja de estilo;
- copia solo los derivados que declara la ficha, con la huella comprobada;
- añade a la ficha publicada cuántos derivados lleva esa construcción;
- se niega a construir el sitio si falta el módulo compilado.

**Herramientas instaladas, con permiso del autor.**

- Node.js 22.24.0 portátil, en `codigo/herramientas/`, fuera del repositorio. Su SHA-256 coincide con `SHASUMS256.txt`
  de nodejs.org.
- TypeScript 5.8.3, con `npm`, dentro de `web/visor`. `npm` informó de 0 vulnerabilidades.

## 2. Qué hace el visor

**Carga de imágenes.**

- Lee la ficha y descarga las tiras del espécimen y el eje elegidos.
- **Comprueba el SHA-256 de cada tira** con `crypto.subtle` antes de dibujarla.
- Dibuja el corte sin suavizar los píxeles, con la relación de aspecto del espaciado físico.
- Superpone las etiquetas con opacidad regulable.

**Navegación.**

- Tres ejes y 16 cortes por eje. Se muestra el índice del corte en el vóxel original.
- Zoom con botones, rueda o teclado; arrastre para desplazarse.
- Teclado: flechas y AvPág para cambiar de corte; + y − para el zoom.
- Enlace directo a cada espécimen (`/visor/#id`).

**Lectura bajo el puntero.**

- Vóxel del original.
- Posición en mm desde el vóxel (0, 0, 0) del arreglo. No son coordenadas del escáner, y así se dice.
- Etiqueta, con su origen: «segmentación manual» o «propagada por registro».

**Regla.**

- Distancia en el plano, en mm, con el espaciado de la ficha.
- Se muestra con el aviso «no es una medida anatómica validada».
- El visor no calcula ninguna medida biológica en JavaScript; una prueba lo comprueba.

**Landmarks.**

- Solo se dibujan donde la ficha dice `superponer: true` (criterio G0-a′).
- Se dibujan los puntos a ±1 vóxel del corte.
- En los dos especímenes que no cumplen el criterio, la casilla queda desactivada y dice por qué, por ejemplo: «No se
  superponen: 76,8 % a ≤ 0,23 mm del tejido; el criterio pide ≥ 95 %».

**Ficha del espécimen.** Se ve siempre, aunque la imagen falle:

- conjunto, especie, estadio, genotipo y modalidad;
- licencia, atribución y DOI;
- forma del volumen y espaciado con su origen;
- paso y ventana de la vista;
- segmentación y landmarks, con su comprobación;
- huellas de los originales;
- versión del generador.

**Panel lateral.**

- Los 13 especímenes.
- El estado de los 10 conjuntos: publicado, restringido, pendiente, solo metadatos.
- Los **15 embriones de H36**, con su DOI y «imagen: no descargada», sin miniaturas.

**Errores explícitos.** Cada fallo tiene su propio mensaje; ninguno se oculta tras un aviso genérico.

| Código | Cuándo |
|---|---|
| `catalogo_no_disponible` | No se pudo cargar la ficha |
| `derivado_no_disponible` | El servidor devolvió un error HTTP, que se muestra |
| `huella_no_coincide` | La tira no coincide con la huella de la ficha; no se dibuja |
| `derivado_no_generado` | La construcción no lleva imágenes. Ocurre en la CI: las imágenes no se versionan |
| `derivado_ausente` | La ficha no declara esa tira |
| `red` | No se pudo hacer la petición |
| `lienzo` | El navegador no ofrece un lienzo 2D |

## 3. Comandos ejecutados y resultados

| Comando | Resultado |
|---|---|
| `npm run check`, en `web/visor` | Sin errores de tipos con `strict` |
| `npm test`, en `web/visor` | 7 passed, 0 failed |
| `pytest tests/test_visor.py tests/test_portal_accesibilidad.py tests/test_bioimagen.py` | 26 passed |
| `python scripts/portal_multipage.py` | 25 páginas y 78 derivados copiados, que son exactamente los declarados |

**Primeros fallos, ya corregidos.**

- **Restos de una ejecución anterior.** La primera exportación copió 90 PNG en vez de 78, porque arrastraba restos de
  la primera ejecución del generador. Ahora solo se copian los declarados en la ficha, comprobando cada huella.
- **Prueba de distancia en Node.** Fallaba por redondeo de coma flotante. Ahora compara con tolerancia 1e-12.

**Revisión en el navegador** (panel integrado, servidor local con las cabeceras de `_headers`):

- Qiu E10 y E14: se ven el cuerpo y los ventrículos.
- MusMorph 0124, eje 2: 17 de 540 landmarks en el corte, sobre la superficie de la cabeza. La regla da 9,664 mm.
- MusMorph 0092: los landmarks están desactivados y se explica por qué.
- A 375 px de ancho no hay desplazamiento horizontal.
- La consola no muestra errores.

**No ejecutado en local.** Las pruebas de Playwright no corren en este equipo, porque Playwright no está instalado. La
prueba nueva del visor corre en la CI en Chromium, Firefox y WebKit. Allí no hay imágenes, así que comprueba el estado
`derivado_no_generado`.

## 4. Limitaciones

- **El sitio publicado aún no tiene el visor.** El despliegue en Netlify necesita el permiso del autor. Ese despliegue
  sí incluirá las 78 imágenes, que se generan en local.
- **Pocos cortes.** Son 16 por eje, no el volumen completo. Para navegar el volumen entero haría falta servirlo por
  bloques (por ejemplo, OME-Zarr), y eso queda fuera del alcance «estático primero».
- **Coordenadas del arreglo, no del escáner.** Las coordenadas en mm parten del vóxel (0, 0, 0) del arreglo. La afín
  del escáner de MusMorph no se publica en la ficha.
- **Ejes sin nombre anatómico.** Los planos no tienen nombre anatómico, porque la postura del embrión varía.
- **Sin lector de pantalla real.** Los controles tienen nombre y el lienzo tiene descripción, pero no se ha probado
  con un lector de pantalla.

## 5. Siguiente tarea técnica

**Fase 5: laboratorios sobre estas imágenes reales.** El motor en Pyodide mediría las máscaras del corte elegido:

- área física;
- perímetro;
- β₀ y β₁;
- certificado.

Sería la misma implementación de Python, sin duplicarla en JavaScript, y cada resultado se rotularía como medida
del motor sobre una segmentación manual o propagada.
