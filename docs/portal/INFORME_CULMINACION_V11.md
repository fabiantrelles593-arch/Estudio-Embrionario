# Informe de culminación del mandato V11.0 (11 dic 2026)

Responde al §30 del mandato V11 («Entrega final») y revisa, criterio por criterio, la tabla de aceptación del §29.
Marcas: **[HV]** hecho y verificado (con la prueba indicada); **[PV]** pendiente de verificar; **[DA]** depende de
una decisión del autor; **[NO]** no se hará sin datos o permisos que hoy no existen.

**Conclusión breve.** La plataforma publicada en https://geovida.netlify.app ejecuta el código real de GEOVIDA en el
navegador, y se puede comprobar. Funcionan los laboratorios 2D, 3D, 4D, 5D y de fiabilidad, el registro de algoritmos,
la reproducibilidad, el registro de activos y las pruebas de navegador en CI. **La plataforma no está culminada en todos
los puntos del §29.** Quedan pendientes, con su motivo (§6):

- el servidor público y el asistente con modelo de lenguaje: decisión del autor de no tener servidor;
- los modelos 3D de los estadios 4 a 11 y del periodo fetal: no hay modelos con licencia abierta, y no se inventa anatomía;
- las pruebas en el Safari de Apple y en teléfonos físicos (Chromium, Firefox y WebKit, el motor de Safari, ya pasan en CI).

Las entregas parciales están en `PLATAFORMA_V11_LABORATORIO.md` (§1–§5 quinquies). Este documento las resume y cierra.

## 1. Arquitectura implementada [HV]

| Capa | Lo que hay | Dónde |
|---|---|---|
| Presentación | Sitio estático de 24 páginas, una por sección, con un mismo diseño, tema claro y oscuro, y textos en español | `portal/v2/template.html`, `scripts/portal_multipage.py` |
| Cómputo | Python 3.14 compilado a WebAssembly (Pyodide 314) en un *web worker*. Carga los 22 archivos de `src/geovida` sin cambios y comprueba la huella de blob de git de cada uno antes de ejecutar | `/engine/`, `src/geovida/weblab.py` |
| API | Publicada: un contrato de operaciones en el navegador (`weblab.run`), sin servidor. En local, `/api/v1` con trabajos asíncronos sobre el mismo motor, solo en 127.0.0.1 | `src/geovida_api/v1.py` |
| Datos | Resultados preregistrados del repositorio, fichas de los 60 estudios, registro de algoritmos (97 módulos, 64 pipelines) y registro de activos (66) | `portal/estudios.json`, `docs/software/REGISTRO_*.json` |
| Visualización | Visor 3D propio en WebGL con colores por cara, figuras del repositorio y paneles del laboratorio dibujados con los datos de cada ejecución | plantilla, `portal/models/` |
| Seguridad | Política de contenido (CSP) por página con hashes de los scripts en línea, cabeceras comunes y ningún dato que salga del dispositivo | `_headers`, `docs/portal/SEGURIDAD_Y_DESPLIEGUE.md` |

## 2. Cambios realizados durante V11 (rama `geovida/web-v10`)

| Entrega | Commits | Contenido |
|---|---|---|
| 1 | véase §1–§4 del informe del laboratorio | El motor en el navegador: laboratorio, paridad y verificación de registros |
| 2 | §5 bis | Galerías por estudio, registro de algoritmos y centro de reproducibilidad |
| 3 | a7d2dde, cb05359 | API v1 en local; primera semana en 3D (cigoto a blastocisto) |
| 4 | 94a95bd, 0456f32 | Registro de activos con comprobación al construir; tabla en Reproducibilidad |
| 5 | 4772862, c7842d1, 3f06071 | CSP por página y cabeceras de seguridad; servidor local que las aplica |
| 6 | 787d160, 7129c32 | Pruebas de extremo a extremo en Chromium en CI; corrección del diseño en teléfono |
| 8 | 1bd1a24 | Las mismas pruebas en Firefox y WebKit en CI |
| 7 | este informe | Recorrido de usuario en el sitio publicado, capturas y cierre |

## 3. Algoritmos integrados y pendientes

**Integrados en la web [HV].**
- Nueve operaciones del laboratorio: `2d.fantoma`, `2d.mascara`, `3d.fantoma`, `3d.mascara`, `4d.serie`,
  `4d.estadificacion`, `5d.escala`, `cert.fantoma` y `cert.volumen`.
- Estas operaciones llaman a 40 elementos públicos de 20 módulos de `src/geovida`.
- No hay copias en JavaScript: el navegador ejecuta los mismos archivos que CPython y lo demuestra con sus huellas.

**Inventariados y no expuestos.** Los otros 77 módulos del registro tienen destino y motivo en
`docs/software/REGISTRO_ALGORITMOS.md`.

| Grupo | Motivo |
|---|---|
| Segmentación con red neuronal (H27) | PyTorch no existe en Pyodide. Se ejecuta en la versión local |
| Lectura de NIfTI y MINC | nibabel no existe en Pyodide. Se ejecuta en la versión local |
| Pipelines históricos H1–H37 | Su configuración está congelada y varios usan datos que no se redistribuyen. Se reproducen con sus scripts, como explica el centro de reproducibilidad |

Ningún módulo queda sin pruebas que lo importen: `modulos_sin_pruebas_que_los_importen` está vacío.

## 4. Motores, laboratorios, estudios, imágenes y modelos 3D

| Elemento | Estado | Prueba |
|---|---|---|
| Motores 2D, 3D, 4D y 5D, y motor X (guardia y certificado) | Documentados con su estado real, tomado de los resultados (página «Motores») [HV] | `tests/test_portal_v11.py` |
| GEOVIDA 2D, 3D, 4D y 5D Lab, y Reliability Lab | Ejecutan las operaciones reales. Paridad con CPython: 11 de 11 casos y 297 números iguales con tolerancia relativa de 10⁻⁶ [HV] | Captura 2; CI, job «navegador» |
| Estudios | 60 fichas consultables, con su estado sin redondear. Hay 6 verificados, 11 apoyados, 15 con limitaciones, 16 no evaluables y otros 12 en estados menores, incluidos resultados contrarios y no concluyentes [HV] | `portal/estudios.json` |
| Imágenes | 30 figuras del repositorio con huella y licencia; ninguna rota (el sitio no se construye si falta o cambia una). No hay galería de casos reales porque las imágenes de los conjuntos no se redistribuyen, y así consta en cada ficha [HV] | `scripts/activos_registro.py --check` |
| Modelos 3D | Del cigoto al blastocisto (estadios 1–3): 6 modelos conceptuales procedimentales propios, rotulados como tales. Estadios 12–23: 6 modelos de NIH 3D con su licencia. Estadios 4–11 y periodo fetal: sin modelo [NO] | Captura 3 |

## 5. Asistente, flujo de archivos e informes

- **GeoVida AI [HV, parcial].** Busca en la documentación del proyecto y responde con citas a los documentos. No
  inventa: si no encuentra la respuesta, lo dice. No usa un modelo de lenguaje. Un modelo con clave en servidor queda
  **planificado [DA]**, porque requiere el servidor que el autor decidió no tener por ahora.
- **Flujo de archivos [HV].** El usuario sube una máscara 2D o 3D, que se valida antes de ejecutarse (tipo, tamaño,
  dimensiones y valores). Se procesa en su propio dispositivo, sin servidor que la reciba, y la web pide no subir
  imágenes de pacientes. No hay almacenamiento, formularios ni seguimiento.
- **Informes [HV].** Cada ejecución produce un registro JSON, un CSV y un informe en Markdown. El registro lleva un
  identificador derivado del resultado, la huella de la entrada y las huellas de git del código. «Verificar» repite la
  solicitud y compara (captura 2: misma entrada, mismo código, resultado idéntico).

## 6. Revisión del §29, criterio por criterio

| Área | Estado | Nota |
|---|---|---|
| Software | Cumplido [HV] | El código original corre sin cambios, con huellas comprobadas |
| Algoritmos | Cumplido [HV] | 97 módulos inventariados, cada uno con su destino |
| Motores | Cumplido [HV] | Documentados según su estado |
| Laboratorios | Cumplido [HV] | Ejecutan lo que anuncian; la paridad lo prueba |
| API | Cumplido en el navegador; en local para la API HTTP [DA] | La API HTTP no está publicada |
| Datos | Cumplido [HV] | Validación antes de ejecutar |
| Imágenes | Cumplido [HV] | Todas las disponibles y autorizadas cargan; las ausencias están explicadas |
| Estudios | Cumplido [HV] | 60 fichas |
| Segmentaciones | Parcial | Se muestran las segmentaciones del motor sobre fantomas y sobre las máscaras del usuario. Las de datos reales de los estudios no se redistribuyen |
| Resultados | Cumplido [HV] | Enlazados con su estudio, algoritmo y fuente |
| 3D | Cumplido [HV] | Visor propio en funcionamiento |
| Embriología | **Parcial [NO]** | Faltan los estadios 4–11 y el periodo fetal: no hay modelos abiertos y no se inventa anatomía |
| Fiabilidad | Cumplido [HV] | El certificado se ejecuta con el motor X real |
| IA | **Parcial [DA]** | Consulta documentación y cita, pero sin modelo de lenguaje |
| Archivos | Cumplido [HV] | Local y sin servidor |
| Informes | Cumplido [HV] | Se generan y se verifican |
| Diseño | Cumplido [HV] | Un único sistema de diseño en las 24 páginas |
| Seguridad | Cumplido para un sitio estático [HV] | CSP por página; véase `SEGURIDAD_Y_DESPLIEGUE.md` |
| Móvil | Cumplido en emulación [HV]; **teléfono físico [PV]** | 24 páginas sin desplazamiento lateral a 320 y 375 px, en Chromium, Firefox y WebKit |
| Pruebas | Cumplido [HV] | Unitarias, de integración y de navegador (§7) |
| Despliegue | Cumplido [HV] | Versión publicada 6b1be7c5, comprobada el 11 dic |

## 7. Pruebas ejecutadas y resultados

| Prueba | Resultado | Fecha |
|---|---|---|
| Suite completa en Windows, Python 3.13 (1551 pruebas recogidas; las de navegador se saltan porque Playwright no está instalado) | Sin fallos | 11 dic |
| CI en Ubuntu, job «pytest» | Aprobado (#1574) | 11 dic |
| CI, job «navegador» (Chromium sin interfaz): `test_prototype_ui.py` y `test_portal_e2e.py` | 12 aprobadas, 0 fallos, 0 saltadas (#1574 y #1576) | 11 dic |
| CI, jobs «navegador (firefox)» y «navegador (webkit)»: `test_portal_e2e.py`, con el laboratorio y la paridad | 6 aprobadas, 0 fallos, 0 saltadas en cada motor (#1576) | 11 dic |
| Paridad en el sitio publicado (navegador integrado) | 11 de 11 casos, 297 números | 11 dic |
| Recorrido de usuario del §25.3 en el sitio publicado | Completo (§8) | 11 dic |
| Desplazamiento lateral, 24 páginas × 320 / 375 / 1280 px, con tipografía de respaldo ancha | Ninguno | 11 dic |

Las pruebas de navegador de CI cubren:
- carga de cada página bajo su CSP, sin errores, en escritorio y en teléfono;
- bloqueo de un script inyectado;
- modelos de la primera semana que se dibujan y cambian de paso;
- tabla de activos y sus filtros;
- arranque del motor (22 de 22 huellas) y paridad de 11 de 11.

**Problemas resueltos al ejecutarlas:**
- coordenadas 3D que difieren en el último decimal entre Windows y Linux (tolerancia de 2e-4 en los vértices; caras y colores exactos);
- dos PNG del resumen gráfico que nunca se habían subido;
- una palabra prohibida por otra prueba que aparecía en un documento indexado;
- rejillas que desbordaban 5 px en teléfono con tipografías de respaldo.

Ninguna tolerancia se relajó para que una prueba pasara.

## 8. Recorrido de usuario del §25.3, en el sitio publicado [HV]

Realizado el 11 dic de 2026 en https://geovida.netlify.app/laboratorio/ con el navegador integrado:

1. Entrar al laboratorio.
2. Elegir «GEOVIDA 2D Lab».
3. Elegir la operación «Fantoma 2D».
4. Usar los datos de demostración: un fantoma sintético con verdad analítica, generado en la propia ejecución.
5. Configurar: elipse, t/h = 20, ecografía compuesta, Otsu suavizado, semilla 1.
6. Ejecutar con el motor. La ejecución J1 terminó con estado «ok».
7. Ver los resultados: los paneles A–D y la tabla de medida frente a la verdad.
8. Consultar las advertencias:
   - el aviso de uso solo para investigación;
   - la topología marcada como incorrecta (β₀ = 2 frente a 1), un resultado real del motor con moteado de ecografía que el portal no oculta.
9. Obtener el informe: JSON, CSV y Markdown.
10. Volver a consultar el resultado con «Verificar este registro»: misma huella de entrada, mismo código y resultado
    idéntico al repetir.

## 9. Evidencias visuales

Capturas del sitio publicado, 11 dic 2026. Solo contienen fantomas y modelos conceptuales; ninguna imagen humana.

| | |
|---|---|
| ![Resultado del laboratorio 2D](capturas/v11/01_laboratorio_2d_resultado.jpg) | ![Paridad y verificación](capturas/v11/02_paridad_y_verificacion.jpg) |
| 1 · Resultado de la ejecución J1: imagen, referencia, segmentación, diferencias y medida | 2 · Paridad 11 de 11 con CPython y verificación del registro |
| ![Blastocisto conceptual](capturas/v11/03_atlas_blastocisto.jpg) | ![Inicio en teléfono](capturas/v11/04_inicio_telefono.jpg) |
| 3 · Blastocisto, modelo conceptual procedimental rotulado como tal | 4 · Inicio a 375 px |

## 10. Servicios externos, despliegue y mantenimiento

- **Servicios externos.**
  - Netlify aloja el sitio estático.
  - cdn.jsdelivr.net sirve Pyodide (MPL-2.0, según el proveedor).
  - Google Fonts sirve las tipografías (OFL, según el proveedor).
  - GitHub Actions ejecuta la CI.
  - Ninguno recibe datos del usuario.
- **Requisitos de despliegue.** `python scripts/portal_multipage.py --out portal/site_multi --base-url https://geovida.netlify.app/`
  genera las 24 páginas y `_headers`, y falla si un activo está roto. Después,
  `netlify deploy --dir portal/site_multi --prod` publica el sitio. Cada despliegue requiere el permiso del autor.
- **Mantenimiento.**
  - Si cambia un archivo de `src/geovida`, se reconstruye el sitio: las huellas y la paridad se regeneran, y la CI comprueba ambas.
  - Una figura o un modelo nuevo se añade al registro de activos con su licencia.
  - Un script en línea nuevo obtiene su hash en la CSP automáticamente.
  - La lista de comprobación de seguridad está en `SEGURIDAD_Y_DESPLIEGUE.md`.

## 11. Limitaciones y trabajo pendiente

| Pendiente | Motivo | Qué lo desbloquearía |
|---|---|---|
| API HTTP y servidor público | Decisión del autor (9 dic): sin servidor | Una decisión del autor y una revisión de seguridad del servidor |
| Asistente con modelo de lenguaje | Requiere clave en servidor | Lo mismo |
| Modelos 3D de los estadios 4–11 y del periodo fetal | No hay modelos con licencia abierta, y no se inventa anatomía | Modelos abiertos verificados, o datos con permiso para reconstruirlos |
| Safari de Apple y teléfonos físicos | Chromium, Firefox y WebKit (el motor de Safari, en Linux) pasan el recorrido completo en CI desde #1576; WebKit en Linux no es el Safari de macOS o iOS | Abrir el sitio en un iPhone y en un Android reales y repetir el recorrido del §8 |
| Segmentación neuronal y NIfTI/MINC en la web | Sin PyTorch ni nibabel en Pyodide | Versión local, o un servidor [DA] |
| Galería de casos reales | Las imágenes de los conjuntos no se redistribuyen | Permisos de los titulares |

El software es de investigación y educación. No es un dispositivo médico ni ofrece interpretación diagnóstica. No se
declara conformidad con IEC 62304 ni con ISO 14971.

## 12. Discrepancia registrada

V11 §22 da el nombre del fundador con el segundo nombre completo. La web mantiene «Benjamín F. Ugarte Trelles», como
eligió el autor el 9 dic.
