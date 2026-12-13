# Manual de instalación de la plataforma GEOVIDA

Fase 8 del prompt maestro de reingeniería (13 dic 2026). Cubre cómo instalar el motor, construir el sitio publicado
y comprobarlo antes de desplegar. Para usar solo el motor por la orden de línea basta `docs/MANUAL.md`.

Todo se ha ejecutado así en Windows 11 y, en la CI, en Ubuntu (`.github/workflows/ci.yml`). Las órdenes se escriben
desde la raíz del repositorio.

## 1. Requisitos

| Pieza | Versión | Para qué |
|---|---|---|
| Python | 3.11 o posterior; la CI usa 3.12 y 3.13 | motor `geovida`, constructores y pruebas |
| Node.js | 22 (el de la CI) | compilar el visor (`web/visor`, TypeScript 5.8.3 fijado en `package-lock.json`) |
| Git | cualquiera reciente | versiones y huella del código en cada registro |
| Navegador moderno | Chromium, Firefox o WebKit | ver el sitio; las pruebas de extremo a extremo usan Playwright |

No hace falta base de datos, servidor web ni cuenta en ningún servicio para construir y probar el sitio.

## 2. Motor y pruebas

```bash
python -m venv .venv
.venv/Scripts/activate            # en Linux o macOS: source .venv/bin/activate
pip install -e ".[dev]"           # motor y dependencias de prueba; requirements-lock.txt fija las versiones probadas
pytest                            # sin navegador; Playwright y Node hacen falta solo para las pruebas que lo dicen
```

Las pruebas que necesitan algo que no está (Playwright, Node, datos fuera de git) se omiten y lo dicen con su motivo
(`pytest -rs`). `docs/portal/FASE7_INFORME_VALIDACION.md` registra qué se omite y por qué.

## 3. Visor (módulo TypeScript)

```bash
cd web/visor
npm ci                            # instala solo el compilador fijado; el visor no usa bibliotecas en el navegador
npm run check                     # tipos estrictos
npm run build                     # genera web/visor/dist/*.js
npm test                          # pruebas de geometria.ts
cd ../..
```

`scripts/portal_multipage.py` se niega a construir el sitio si falta `web/visor/dist/visor.js`.

## 4. Imágenes derivadas (opcional, solo en local)

Las imágenes que muestra el visor y las máscaras de la comparación entre estadios se generan a partir de los
originales, que **no se versionan** (`data/external/` y `results/bioimagen/`, `results/estadios/` están en
`.gitignore`). Sin ellas el sitio se construye igual y el visor declara cada imagen como no generada en esa
construcción.

Para generarlas, los originales tienen que estar en `data/external/` con las huellas que registra cada estudio
(fuentes y licencias en `portal/bioimagen.json` y en `docs/REPRODUCCION.md`):

```bash
python scripts/build_bioimagen.py          # lee data/, escribe results/bioimagen y portal/bioimagen.json
python scripts/build_estadios.py           # lee data/external/matula2021/raw, escribe results/estadios
```

Solo se publican conjuntos con licencia abierta para animales. Las imágenes humanas nunca entran en el repositorio
ni en el sitio (`docs/plataforma/POLITICA_DE_DATOS.md`).

## 5. Construir el sitio

```bash
python scripts/portal_multipage.py --out portal/site_multi --base-url https://geovida.netlify.app/
```

Escribe una carpeta por página, `_headers` con la CSP de cada página, `robots.txt`, `sitemap.xml` (solo con
`--base-url`), el motor para el navegador en `engine/` y el visor en `assets/visor/`.

## 6. Ver el sitio en local con sus cabeceras

```bash
python scripts/serve_headers.py portal/site_multi --port 8795      # http://127.0.0.1:8795/
```

Aplica `_headers` como Netlify, así que la CSP es la misma que en el sitio publicado. Solo escucha en 127.0.0.1.

La API local, que no se publica, se arranca aparte:

```bash
python -m geovida_api.app --port 8792     # portal y /api/... en http://127.0.0.1:8792/
```

## 7. Comprobación previa al despliegue

```bash
python scripts/verificar_despliegue.py portal/site_multi --completo
```

Comprueba los archivos necesarios, la CSP de cada página y las cabeceras globales, que el visor publicado sea el
compilado, la huella de cada imagen derivada, la paridad del motor en el navegador y que no se publiquen rutas
locales ni correos personales. Sale con 1 y lista cada fallo si algo no está bien. `--completo` exige además todas
las imágenes declaradas; sin él, una construcción sin derivados (como la de la CI) también pasa.

## 8. Desplegar

El sitio es estático y se publica en Netlify (`https://geovida.netlify.app`) desde la cuenta del autor. **Cada
despliegue lo autoriza el autor antes de hacerse.** Con la comprobación del §7 en verde:

```bash
netlify deploy --dir portal/site_multi --prod --site <id del proyecto> --no-build
```

Después, abrir el sitio publicado y repetir en él lo que cambió (por ejemplo, el visor en `/visor/#<espécimen>`).
`docs/portal/SEGURIDAD_Y_DESPLIEGUE.md` describe la arquitectura de despliegue y sus controles.
