# Arquitectura de despliegue y seguridad del sitio público

Estado al 10 de diciembre de 2026. Responde a los apartados de despliegue y seguridad del mandato V11. Marcas:
[HV] hecho y verificado; [DA] decisión del autor; [PV] pendiente de verificar.

No es una certificación de seguridad ni una declaración de conformidad con ninguna norma. Una revisión de seguridad
independiente sigue pendiente.

## 1. Arquitectura actual [DA]

GEOVIDA se publica como un sitio estático en Netlify (geovida.netlify.app). No hay servidor propio, base de datos,
cuentas de usuario, formularios ni modelo de lenguaje en línea. Es una decisión del autor del 9 de diciembre.

| Pieza | Dónde corre | Qué hace |
|---|---|---|
| Páginas (24) y `assets/geodata.js` | Netlify, archivos estáticos | Texto, fichas de estudios, figuras, modelos 3D, búsqueda documental de GeoVida AI |
| Motor del laboratorio | Navegador del visitante, en un worker con Pyodide | Ejecuta el código de `src/geovida` publicado en `/engine/`, con su huella de git |
| Pyodide y paquetes científicos | Descargados de cdn.jsdelivr.net | Python en WebAssembly. Solo los carga el laboratorio, cuando el visitante pulsa «Cargar el motor» |
| Tipografías | fonts.googleapis.com y fonts.gstatic.com | Hay fuentes del sistema como respaldo |
| API local `/api/v1` | Solo en el equipo de quien la ejecuta (127.0.0.1) | Trabajos asíncronos sobre el mismo motor. No está publicada |

Construcción y publicación:
1. `python scripts/portal_multipage.py --out portal/site_multi --base-url https://geovida.netlify.app/` genera las
   páginas, copia el motor y las figuras, escribe `_headers` y comprueba el registro de activos. Se detiene si algo
   está roto.
2. `netlify deploy --dir portal/site_multi --prod`, solo con permiso expreso del autor para cada publicación.
3. El código está en la rama `geovida/web-v10`. La integración continua ejecuta las pruebas en Python 3.12 y 3.13 y
   las pruebas de navegador con Playwright.

## 2. Controles de seguridad

### 2.1 Cabeceras HTTP [HV]

`_headers` (formato de Netlify) se genera en cada construcción:

| Cabecera | Valor | Para qué |
|---|---|---|
| Content-Security-Policy | Una por página (ver 2.2) | Limita qué scripts, estilos, imágenes y conexiones admite el navegador |
| X-Content-Type-Options | nosniff | El navegador no reinterpreta el tipo de un archivo |
| Referrer-Policy | strict-origin-when-cross-origin | A otros sitios solo llega el dominio, no la ruta |
| X-Frame-Options y `frame-ancestors 'none'` | DENY | Ningún sitio puede incrustar GEOVIDA en un marco |
| Permissions-Policy | cámara, micrófono, geolocalización, pagos y USB desactivados | El sitio no los usa |
| Cross-Origin-Opener-Policy | same-origin | Aísla la ventana de las que abre |

### 2.2 Política de contenido (CSP) [HV]

- **Scripts:** solo los del propio sitio, Pyodide desde cdn.jsdelivr.net, y los dos scripts en línea de cada página
  por su huella SHA-256. No se admite `'unsafe-inline'` ni `'unsafe-eval'` en `script-src`. Un script inyectado
  en la página no se ejecuta.
- **WebAssembly:** `'wasm-unsafe-eval'` permite compilar el WebAssembly de Pyodide. No permite `eval()` de JavaScript.
- **Workers:** `worker-src 'self' blob:`, porque el laboratorio crea su worker desde un blob.
- **Conexiones:** el propio sitio y cdn.jsdelivr.net, de donde salen los paquetes de Pyodide.
- **Estilos:** se admite `'unsafe-inline'` porque la plantilla usa atributos `style`. Es un riesgo menor que en los
  scripts, y queda como mejora pendiente.
- **Objetos, base y formularios:** `object-src 'none'`, `base-uri 'self'` y `form-action 'self'`.

### 2.3 Datos de los visitantes [HV]

- Los archivos que el visitante carga en el laboratorio se procesan en su navegador y no se envían a ningún servidor.
- El sitio no guarda nada en el navegador. El laboratorio no usa el almacenamiento local del navegador; el preajuste de laboratorio viaja
  en la dirección (`?lab=`).
- No hay analítica, cookies propias, formularios ni cuentas.
- No hay claves de API en el código del sitio ni en el repositorio.
- El sitio pide no cargar imágenes de pacientes ni datos identificables, aunque no salgan del dispositivo.

### 2.4 API local [HV]

- Escucha solo en 127.0.0.1.
- Acepta únicamente las operaciones de `weblab.OPS`: no hay ejecución de código arbitrario ni acceso a rutas del
  sistema.
- Solo acepta JSON, con un límite de tamaño del cuerpo.
- Los archivos se procesan en memoria, sin escribirse en disco.
- Los identificadores de trabajo son aleatorios y no hay listado de trabajos, así que un trabajo no es visible para
  quien no tiene su identificador.

### 2.5 Integridad [HV]

- Cada archivo del motor publicado lleva su huella de blob de git. El laboratorio la recalcula y no ejecuta un
  archivo que no coincida.
- El registro de activos (`docs/software/REGISTRO_ACTIVOS.md`) da la huella SHA-256 de cada figura y archivo de
  código. La construcción falla si no coinciden.
- La prueba de paridad compara en el navegador los casos de `weblab.PARITY_CASES` (al menos uno por operación) con el
  resultado de CPython.

## 3. Verificación (10 dic 2026) [HV]

Servidor local que aplica `_headers` como Netlify: `python scripts/serve_headers.py portal/site_multi --port 8795`.

| Comprobación | Resultado |
|---|---|
| Las 24 páginas abiertas con la CSP | Sin violaciones de la política, salvo la sonda de Pyodide (abajo) |
| Laboratorio: carga del motor con la CSP | En segundo plano (worker), con 22 de 22 archivos iguales a su huella de git |
| Prueba de paridad con la CSP | 11 de 11 casos iguales, 297 números |
| Script en línea inyectado en la página | Bloqueado (`script-src-elem`) |
| Incrustar el sitio en un marco | Bloqueado (`frame-ancestors 'none'`) |
| Pruebas automáticas | Cada página tiene una sola CSP, con exactamente las huellas de sus scripts en línea, sin `'unsafe-inline'` ni `'unsafe-eval'` en `script-src` |

**Sonda de Pyodide:** Pyodide 314.0.8 llama a `importScripts("data:text/javascript,")` dentro de un `try` para saber
si corre en un worker clásico. La CSP lo bloquea y la consola muestra un error. Pyodide captura la excepción y sigue
funcionando, como muestra la prueba de paridad. No se admite `data:` en `script-src`, porque abriría una vía de
inyección.

**Pendiente [PV]:**
- (hecho el 11 dic 2026, publicación 6b1bd21f: cada página del sitio publicado envía su CSP y las cabeceras comunes; el motor carga en segundo plano con 22 de 22 huellas y la paridad da 11 de 11 casos iguales);
- comprobar el laboratorio con la CSP en Chrome, Firefox y Safari reales y en un teléfono.

Las pruebas de este documento se hicieron en el navegador integrado de la aplicación de escritorio, basado en
Chromium.

## 4. Riesgos conocidos

| Riesgo | Situación |
|---|---|
| Terceros (jsdelivr, Google Fonts) | Ven la IP del visitante al servir sus archivos. Se podrían alojar las tipografías y Pyodide en el propio sitio; queda pendiente |
| Integridad de Pyodide | Se carga por versión fija, sin atributo de integridad (SRI), porque el worker usa `importScripts`. El código de GEOVIDA sí se verifica por huella |
| `style-src 'unsafe-inline'` | Permitiría estilos inyectados, no scripts. Mejora pendiente |
| Revisión independiente | No se ha hecho |

## 5. Si algún día hay servidor [DA, planificado]

Lo que haría falta antes de publicar la API o un asistente con modelo de lenguaje:
- claves solo en el servidor;
- límite de peticiones por cliente;
- autenticación para trabajos con archivos;
- borrado de archivos al terminar cada trabajo;
- registro de accesos sin datos personales;
- revisión jurídica de privacidad y del tratamiento de imágenes, con un adulto responsable;
- no aceptar imágenes clínicas identificables.

Nada de esto está implementado en un servidor público.
