# Plataforma web GEOVIDA: auditoría y arquitectura (mandatos V7.0 y V8.0, 9 dic 2026)

> Etapas 1 y 2 de los mandatos V7.0/V8.0 del autor: qué existe, qué falta y cómo se construye lo que falta.
> **No cambia ningún resultado científico** ni la etiqueta `v1.0.0`. Etiquetas: [HV] verificado hoy en el
> repositorio o en el navegador · [PROP] propuesta · [DA] decisión del autor pendiente.

## 1. Qué se revisó

- Repositorio en la rama `geovida/v0.1-desde-cero`, etiqueta `v1.0.0` (`3b19ebd`), y documentación de cierre.
- Portal v2: `portal/v2/template.html`, `scripts/portal_v2_build.py`, `docs/portal/*.md`, `tests/test_portal_v2.py`.
- API local del motor: `src/geovida_api/app.py`. Se arrancó el 9 dic y respondió `GET /api/health` (geovida 1.0.0,
  sin carga de archivos), `/api/capabilities` (motor 2D, 3D y 5D) y `/api/demos` (muestras de HC18 y Qiu 2021) [HV].
- Artefacto público «GEOVIDA» en claude.ai: es el portal v2 generado el **1 dic**, anterior a H32–H37 y a la v1.0.0 [HV].
- **El video de referencia no está disponible en esta sesión**: los mandatos lo citan como adjunto, pero no llegó
  ningún archivo. La dirección de arte se basa en los principios escritos en los mandatos (§4 de V7, §13.1 de V8).

## 2. Matriz: mandato frente a lo que existe

| Requisito (V7 / V8) | Estado | Dónde | Lo que falta |
|---|---|---|---|
| Portada con GEOVIDA, lema y dos accesos | **Hecho el 9 dic** [HV] | `portal/v2/template.html`, vista `inicio` | Secuencia cinematográfica completa (§5, fase B) |
| Qué es, problema, alcance | Existe | vista `inicio` (`#que-es`, `#alcance`), `acerca` | — |
| Motores 2D, 3D, 4D y 5D | Existe, con ejecuciones reales precalculadas y laboratorios sintéticos rotulados. **Cortes 3D navegables hechos el 9 dic** [HV] | vistas `motor-2d` … `motor-5d`, `geovida.demo_runs` (`slice_stack`) | — |
| Distinción longitudinal / pseudotiempo | Existe en 4D | vista `motor-4d` | Añadir H36 (SLICE-2) como única serie con tiempo real |
| 5D = escala de medición (ADR-007) | Existe | vista `motor-5d` | — |
| Atlas del desarrollo (23 estadios de Carnegie) | Existe | vista `atlas`, `geovida.atlas` | Fichas por especie (ratón, *Tribolium*) |
| Estudios H1–H37 con veredicto | Existe (desde `TRAZABILIDAD.md`, al día) | vista `evidencia` | Ficha completa por estudio (22 campos de V8 §5) |
| Catálogo de datos con licencia por registro | **Actualizado el 9 dic** [HV]: añadidos Matula 2021, LAMA E14.5 y SLICE-2 | `portal/catalogo.json`, vista `datos` | — |
| Metodología y fórmulas | Parcial | vistas `morpho-trace`, `topologia`, `semaforo` | Biblioteca de métodos con supuestos, errores y fuentes |
| Research Lab que ejecuta el motor real | **Local sí** [HV]: API WSGI en 127.0.0.1. **Público no** | `src/geovida_api/app.py` | Ejecución pública (§4.3) [DA] |
| Geovida AI con fuentes | Parcial: búsqueda documental con citas, sin modelo de lenguaje, rechaza consultas diagnósticas | vista `geovida-ai`, 800 pasajes | Evaluación automática contra `EVALUACION_V1.json`; capa con modelo de lenguaje [DA] |
| Publicaciones con estado | Parcial | vista `biblioteca` | Estado del manuscrito (aprobado, no enviado) |
| Hoja de ruta, colaboración, ruta clínica futura | **Hecho el 9 dic** [HV] | vista `hoja-de-ruta` | — |
| Textos legales | Borradores | vista `legal`, `docs/portal/LEGAL_BORRADORES.md` | Revisión adulta y jurídica [DA] |
| Trazabilidad web → motor | Existe y se prueba | `docs/portal/TRAZABILIDAD_PORTAL.md`, `tests/test_trazabilidad_portal.py` | Filas de las vistas nuevas |
| Multipágina, SEO, sitemap, dominio | **Exportación y publicación en https://geovida.netlify.app hechas el 9 dic** [HV] | `scripts/portal_multipage.py`, `docs/portal/PUBLICACION_PUBLICA.md` §2 bis y §2 ter | Dominio propio [DA]; imágenes como archivos |
| Accesibilidad WCAG 2.2 AA | Parcial: foco, teclado en el visor, `prefers-reduced-motion`, temas | plantilla | Auditoría completa con lector de pantalla |

## 3. Principios que no cambian

- **El repositorio es la única fuente.** Toda cifra del portal sale de un archivo del repositorio, y las pruebas
  comprueban que cada ruta citada existe.
- **Sin carga de imágenes de pacientes** en ningún entorno público. El laboratorio usa datos sintéticos y muestras
  públicas con licencia que permite mostrarlas (HC18 y Qiu 2021, CC BY 4.0).
- **Cada elemento dice qué es:** ejecución real del motor, laboratorio sintético o ilustración conceptual. El modelo
  3D de la portada está rotulado como procedural.
- **Ninguna clave ni secreto en el navegador.**
- **Uso actual: investigación y educación.** El uso clínico es una línea futura con su ruta escrita (vista
  `hoja-de-ruta`).

## 4. Arquitectura

### 4.1. Capas

| Capa | Tecnología actual | Decisión |
|---|---|---|
| Contenido | Markdown, JSON y CSV del repositorio | Se mantiene |
| Generador | Python (`portal_v2_build.py`), sin dependencias nuevas | Se mantiene; se añade una exportación multipágina (§4.2) |
| Frontend | HTML, CSS y JS sin compilación; visor de mallas en canvas propio | Se mantiene. React o Next.js añadirían Node y un paso de compilación sin una necesidad que hoy lo justifique |
| Motor | `geovida` (Python) | Intacto; el portal nunca lo modifica |
| Servicio de ejecución | WSGI con la biblioteca estándar, mismo contrato que tendría FastAPI | Local hoy; público según §4.3 |
| Asistente | Búsqueda en el navegador con citas | Capa 1 hecha; capa 2 según §4.4 |

### 4.2. Publicación [DA]

El artefacto de claude.ai es una sola URL: sirve para enseñar, no para buscadores. Para un portal oficial hace falta:

1. **Exportación multipágina** desde el mismo generador: una carpeta por vista con `index.html`, título, descripción
   y canonical propios, `sitemap.xml` y `robots.txt`. La puedo construir sin decisiones previas.
2. **Alojamiento estático gratuito** (GitHub Pages, Cloudflare Pages o Netlify) y, si se quiere, un dominio. Lo
   decide y lo crea el autor con un adulto responsable; yo no creo cuentas.
3. Con GitHub Pages las imágenes de HC18 y Qiu 2021 quedarían en el repositorio, lo que contradice la regla de
   ADR-006 (imágenes fuera de git). Alternativa: Cloudflare Pages o Netlify con subida directa del sitio.

### 4.3. Research Lab público [DA]

| Opción | Qué ejecuta | Coste | Riesgo | Estado |
|---|---|---|---|---|
| A. Ejecuciones precalculadas | Motor real, ya ejecutado; el registro de cada ejecución se publica | Cero | Ninguno nuevo | **Hecho** |
| B. Motor en el navegador (Pyodide) | El mismo código Python, en el dispositivo del visitante | Cero | Descarga de 47 MiB la primera vez (medida el 9 dic); en el artefacto de claude.ai no probado (admite el script de Pyodide, pero bloquea `fetch` a otros sitios); seguro en alojamiento propio | **Probado en local el 9 dic** (`docs/portal/PRUEBA_PYODIDE.md`): morfometría 2D, 3D, topología y escala dan lo mismo que en CPython; la red de H27 (PyTorch) no corre |
| C. API pública | El servidor ejecuta el motor | Servidor de pago o con límites | Abuso, costes, seguridad (OWASP API Top 10) | No recomendado todavía |

**Recomendación:** A ya existe; B es la siguiente, porque ejecuta el motor real sin enviar ningún archivo a ningún
servidor, y esa afirmación se puede comprobar en el navegador. C solo si B no basta.

### 4.4. GEOVIDA AI [DA]

- **Capa 1 (hecha):** búsqueda sobre 800 pasajes del repositorio, con fuente en cada respuesta, sin modelo de
  lenguaje. Rechaza consultas diagnósticas.
- **Evaluación de la capa 1 (hecha el 9 dic):** `docs/asistente/RESULTADOS_EVALUACION_V1.md`.
- **Mejora evaluada con un conjunto nuevo (hecha el 9 dic):** `docs/asistente/RESULTADOS_EVALUACION_V2.md`.
  - Índice ampliado: de 832 a 2280 pasajes, con las 16 fuentes de V2 indexadas.
  - Regla de abstención c = 0,3, elegida con V1.
  - En V2 el resultado es mixto: fuente@3 se queda en 11 de 16, 1 de 5 abstenciones correctas, 1 abstención
    falsa y evidencia@8 baja de 11 a 8.
  - La próxima mejora necesita un V3 escrito antes del cambio.
- **Capa 2 (decisión del autor):** un modelo de lenguaje que redacte la respuesta solo a partir de los pasajes
  recuperados y cite cada uno. Necesita un servidor propio, porque la clave del proveedor no puede ir en el
  navegador, una cuenta con un proveedor de modelos, un presupuesto, límites de uso y la aprobación de un adulto
  responsable. Mientras tanto, la capa 1 sigue siendo la respuesta pública.

## 5. Plan de entregas

| Entrega | Contenido | Necesita decisión |
|---|---|---|
| **A (hecha el 9 dic)** | Portada con lema, vista de hoja de ruta, catálogo con 10 conjuntos, este documento | — |
| **B (hecha el 9 dic)** | Fichas por estudio desde la matriz, vista de métodos desde `docs/METODOS.md`, estado de publicaciones, H36 en 4D. Cortes 3D navegables (axial, coronal y sagital, hasta 16 posiciones por eje, sin interpolar) | — |
| **C (hecha el 9 dic)** | Evaluación de la capa 1: fuente en los 8 primeros pasajes en 5 de 11 preguntas (6 fuentes sin indexar), abstención 0 de 2 (`docs/asistente/RESULTADOS_EVALUACION_V1.md`) | — |
| **D (hecha el 9 dic)** | Exportación multipágina con SEO (`scripts/portal_multipage.py`); canónicos y sitemap a la espera del dominio | Publicarla, sí |
| **E (hecha el 9 dic)** | Pyodide en local: 108 de 108 números iguales a CPython; 47 MiB y 33 s en la primera carga; sin la red de H27 (`PRUEBA_PYODIDE.md`) | Publicarlo, sí |
| F | Asistente con modelo de lenguaje | Sí |
| **G (alojamiento hecho el 9 dic)** | Publicado en https://geovida.netlify.app (gratuito). Dominio propio: pendiente | Sí, para el dominio |

## 6. Lo que no se afirma

- Que el portal esté publicado como sitio oficial: hoy solo existe el artefacto de claude.ai, sin actualizar.
- Que el laboratorio público ejecute el motor a petición: lo hace solo la API local.
- Que el asistente use inteligencia artificial generativa: es búsqueda documental con citas.
- Conformidad con WCAG, IEC 62304, ISO 14971 o cualquier norma: nada de eso se ha evaluado formalmente.
