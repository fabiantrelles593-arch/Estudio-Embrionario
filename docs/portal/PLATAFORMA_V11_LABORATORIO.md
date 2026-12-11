# Plataforma web, mandato V11.0: el motor real en el navegador (10 dic 2026)

> Continúa `PLATAFORMA_V10_INFORME.md`, en la rama `geovida/web-v10`. No se tocaron `main`, la etiqueta `v1.0.0`, la
> PR #3, los preregistros ni los resultados.
>
> Etiquetas: **[HV]** hecho y verificado (pruebas o navegador) · **[DA]** depende de una decisión del autor ·
> **[PV]** pendiente de verificar.

## 1. Requisito principal de V11 y cómo se cumple

V11 §1 pide que el software de GEOVIDA se ejecute desde la web, sin copias de los algoritmos en JavaScript ni
resultados estáticos que aparenten procesamiento.

El autor decidió el 9 dic **no tener servidor por ahora**. Por eso la ruta elegida es **Pyodide**: Python compilado
a WebAssembly que corre en el navegador del visitante.

| Pieza | Qué es | Archivo |
|---|---|---|
| Despachador del motor | Valida la entrada, llama a funciones existentes de `geovida` y empaqueta su salida para dibujarla. No contiene matemáticas propias. Cada ejecución devuelve el registro de `demo_runs.run`, más la solicitud original y el entorno | `src/geovida/weblab.py` |
| Publicación del código | El sitio copia a `/engine/geovida/` los 20 módulos que usa el laboratorio, más la calibración congelada `frozen/h9_frozen.json`, con un manifiesto | `scripts/portal_v2_build.py` (`export_engine`) |
| Interfaz | Laboratorio → operación → parámetros o archivo → ejecutar → imágenes, malla 3D, medidas, certificado, registro, informe, verificación | `portal/v2/template.html` (sección «Motor real en su navegador» del Research Lab) |
| Prueba de paridad | Once casos fijos ejecutados en el navegador y comparados con el resultado de CPython guardado al construir el sitio | `weblab.parity_run` / `parity_check`; `engine/paridad.json` |

**Huella del código en el manifiesto.** Cada archivo lleva su huella de blob de git, la misma que da
`git hash-object`. El navegador la recalcula al cargar los archivos y muestra cuántos coinciden.

**Si el navegador no deja cargar Pyodide en un worker.** El motor corre en un worker en segundo plano. Si el
navegador no permite cargar scripts de otro dominio dentro de un worker, el laboratorio pasa a ejecutar el motor en
la página. Es lo que ocurre en el navegador integrado de la aplicación donde se probó.

## 2. Operaciones del laboratorio [HV]

| Laboratorio | Operación | Código que se ejecuta | Entrada |
|---|---|---|---|
| 2D | `2d.fantoma` | `twod.make_phantom2d`, `render2d`, `segment2d`, `measure_mask_2d`, `relative_errors_2d` | Fantoma con verdad exacta |
| 2D | `2d.mascara` | `demo_runs.morphometry_2d` (con `twod.measure_mask_2d`) | PNG o JPEG del usuario y su escala en mm/px, obligatoria |
| 3D | `3d.fantoma` | `phantoms.make_phantom`, `imaging.render`, `segment.segment`, `measure.measure_mask`, `relative_errors` | 16 formas con verdad analítica, 6 perfiles de imagen |
| 3D | `3d.mascara` | `numpy.load` o `formats.load`, `measure.measure_mask` | `.npy` con vóxel declarado, `.nrrd`, `.mha` |
| 4D | `4d.serie` | `series.validate`, `series.growth_rates` | CSV (especimen, tiempo, valor). Ejemplo: volúmenes que el motor midió sobre Qiu 2021 |
| 4D | `4d.estadificacion` | `traj4d.evaluate_cell` (banco de H2) | Simulación etiquetada |
| 5D | `5d.escala` | `demo_runs.run_scale` (`scaleaxis.block_mean`, `measure`) | Fantoma o volumen del usuario |
| Fiabilidad | `cert.fantoma` | `certificate.certify` (calibración H9/H10) | Fantoma; la verdad queda en el registro, pero el certificado no la usa |
| Fiabilidad | `cert.volumen` | `certificate.certify` | Volumen de intensidades del usuario |

**Lo que muestra cada resultado:**
- imagen generada o subida, referencia, segmentación superpuesta y diferencias píxel a píxel (2D);
- malla por marching cubes de la máscara del motor y tres cortes por el centroide (3D);
- medida frente a la verdad analítica;
- luces de volumen y topología con su probabilidad, dominio y observables (certificado);
- tabla de los tres niveles (5D) y gráficos SVG (4D).

**Exportación:** el registro en JSON, los resultados en CSV y un informe en Markdown. El informe incluye la huella
SHA-256 de la entrada, la huella de git de cada módulo, los parámetros, el entorno y el alcance.

**Verificación de un registro o certificado:**
- el identificador `GV-CERT-…` es el SHA-256 del resultado en forma canónica;
- `weblab.verify` comprueba que el identificador corresponde al resultado y repite la solicitud original con el
  motor para ver si sale lo mismo;
- las entradas subidas solo se repiten si se vuelve a dar el mismo archivo, cuya huella se comprueba.

**Entradas que el motor rechaza y no adivina:**
- una máscara 2D sin escala;
- un `.npy` sin vóxel;
- un NRRD o MHA sin unidades si no se declaran;
- un formato no admitido;
- más de 160³ vóxeles;
- una serie que no es lo que declara (por ejemplo, «longitudinal» sin especímenes repetidos).

## 3. Verificación

**Pruebas automáticas** (`tests/test_weblab.py`, 11 pruebas; pasan en local). Comprueban que:
- todas las operaciones corren;
- la paridad detecta un cambio del 1 %;
- las huellas de git del registro son las del repositorio;
- se rechazan las entradas sin escala;
- se rechaza una serie mal declarada;
- un certificado auténtico se verifica y uno alterado no;
- un archivo subido solo se repite con el mismo archivo;
- la lista de módulos del navegador cubre todas las importaciones;
- los archivos publicados son idénticos a los del repositorio;
- la interfaz ofrece exactamente las operaciones del motor;
- el registro de algoritmos está al día.

Se actualizó `tests/test_portal_v2.py`. Ahora admite dos selectores de archivo, solo en el laboratorio, y sigue
prohibiendo que la página guarde datos en el navegador o envíe nada a otro servidor.

**En el navegador** (servidor local del sitio multipágina; navegador integrado de la aplicación en Windows):

| Comprobación | Resultado |
|---|---|
| Carga del motor | 22 s la primera vez; 22 de 22 archivos coinciden con su huella de git |
| Entorno | Pyodide 314.0.8, Python 3.14.2, numpy 2.4.6, scipy 1.18.0 |
| Prueba de paridad | **11 de 11 casos iguales, 297 números**, frente a CPython 3.13 en Windows (tolerancia relativa 10⁻⁶) |
| Toro (`3d.fantoma`) | β = (1, 1, 0), error de volumen 3,12 %. Igual en los dos entornos |
| Máscara 2D subida (elipse de 100 × 60 px a 0,1 mm/px) | Ejes 20,00 y 12,00 mm, área 188,6 mm² (la verdad es π·10·6 = 188,5) |
| La misma máscara sin escala | Rechazada: «falta la escala en mm por píxel (el motor no la inventa)» |
| Certificado de una bola a t/h = 12 | Volumen y topología en verde, dentro del dominio |
| Verificar ese certificado | Identificador y resultado coinciden |
| Verificar el mismo registro con el volumen cambiado | Detectado |
| Ancho de 375 px | Sin desplazamiento horizontal |

**Fallos encontrados y corregidos durante la prueba:**
- PNG y Pillow: Pillow codifica el mismo PNG con bytes distintos según su versión. La paridad compara ahora la huella
  de los píxeles.
- JSON en JavaScript: escribe `1.0` como `1`, lo que rompía la verificación. El identificador se calcula ahora sobre
  una forma canónica.
- Archivos subidos: la verificación no repetía las entradas de archivo. Ahora se guarda la extensión, no el nombre.

## 4. Registro de algoritmos (V11 §3) [HV]

`scripts/algoritmos_registro.py` genera `docs/software/REGISTRO_ALGORITMOS.json` y su `.md` leyendo el código con
`ast`; no se redacta a mano. Resultado:
- 97 módulos y 808 funciones o clases públicas;
- 20 módulos en el navegador;
- 40 elementos que el laboratorio web llama directamente;
- 63 pipelines de investigación;
- ningún módulo sin una prueba que lo importe.

Una prueba falla si el registro no corresponde al código actual.

## 5. Lo que V11 pide y sigue pendiente

| Pedido | Estado | Motivo |
|---|---|---|
| API versionada con trabajos asíncronos | Hecho en local [HV] (ver §5 ter) | `/api/v1` sobre el motor real, en 127.0.0.1. Publicarla en un servidor sigue pendiente [DA] |
| Segmentación con red neuronal (H27) y lectura de NIfTI y MINC en la web | No disponible en el navegador | PyTorch y nibabel no están en Pyodide. Siguen en la versión local |
| Pipelines históricos (H1–H37) desde la web | No se exponen | Su configuración está congelada y varios usan datos que no se redistribuyen. Se reproducen en local con sus scripts |
| GEOVIDA AI con modelo de lenguaje | Planificado [DA] | Requiere clave y servidor. Hoy, búsqueda documental con citas |
| Modelo 3D propio del cigoto al periodo fetal | Parcial [HV] (ver §5 ter) | Estadios 1–3: modelos conceptuales propios, rotulados como tales. Estadios 12–23: NIH 3D. Estadios 4–11 y periodo fetal: sin modelo, porque una anatomía inventada no es aceptable |
| Galerías por estudio con imagen, máscara y superposición | Parcial (ver §5 bis) | Cada ficha tiene ahora su evidencia visual y un enlace al laboratorio. No hay galería de casos reales: las imágenes de los conjuntos no se redistribuyen |
| Comprobar el worker en Chrome, Firefox y Safari y en teléfono | Bloqueado [PV] | Solo se probó en el navegador integrado, donde corre en la página. La extensión Claude in Chrome no estaba conectada el 10 dic |

## 5 bis. Segunda entrega (10 dic 2026): galerías, registro de algoritmos y reproducibilidad [HV]

**Evidencia visual en cada ficha de estudio.** Cada ficha tiene una sección «Evidencia visual» que dice qué hay para
cada categoría que pide V11:
- imagen original;
- referencia, resultado y diferencias;
- métricas y fiabilidad;
- interpretación.

Cuando algo no se publica, la ficha dice por qué. Por ejemplo: los conjuntos se descargan de su fuente; el portal no
aloja imágenes humanas.

Si el motor del estudio tiene una operación en el navegador, la ficha enlaza al laboratorio con ese laboratorio
elegido. Allí la referencia, el resultado y las diferencias se generan en vivo con el código real.

**Figuras de las fichas.** Las figuras salen de `docs/figures`:
- 26 figuras se asignan a 12 fichas, y 4 más van al centro de reproducibilidad;
- la copia de imprenta a 300 ppp no se usa.

Cada figura lleva:
- el script que la genera;
- el documento y la línea donde se cita;
- su SHA-256, su tamaño y su licencia (MIT, la del repositorio).

El título de cada figura es el que su propio script escribe en ella; no se redactó ninguno. Las figuras se copian al
sitio en `/figuras/` y la página solo carga imágenes de ese directorio.

**Página «Registro de algoritmos»** (`/algoritmos/`). Es el registro generado leyendo el código: 97 módulos,
808 funciones y clases, y 63 pipelines. Se puede buscar y filtrar por grupo o por «corre en el navegador», y cada
módulo enlaza a su archivo en GitHub.

**Página «Reproducibilidad»** (`/reproducibilidad/`). Tiene cinco partes:
1. El manifiesto del motor publicado: 22 archivos con su huella de git, leída en vivo de `/engine/manifest.json`.
2. Los 11 casos de paridad con el entorno CPython de referencia.
3. Cómo se verifica un certificado.
4. Las figuras del manuscrito y de la herramienta de trayectorias.
5. El manual `docs/REPRODUCCION.md`.

**Comprobación:**
- `tests/test_portal_v11.py` tiene 6 pruebas y pasa. Comprueba que las huellas y los scripts de cada figura son
  correctos, que la línea citada contiene la figura, que el título está en el script, que cada estudio existe en el
  registro, que la copia al sitio está completa, que el registro del sitio es el generado y que la página solo carga
  imágenes propias.
- En el navegador (servidor local):
  - las tres figuras de H6 cargan;
  - la página de reproducibilidad lee 22 archivos y 11 casos;
  - los filtros del registro dan 97, 20 y 1 resultados;
  - el enlace desde la ficha de H1 abre el laboratorio 3D;
  - a 375 px no hay desplazamiento horizontal.

Además se corrigió en el laboratorio la cifra de paridad antigua («108 de 108»). Ahora remite a la prueba en vivo.

## 5 ter. Tercera entrega (10 dic 2026): API v1 y primera semana en 3D [HV]

**API v1** (`src/geovida_api/v1.py`, montada en `python -m geovida_api.app`). Rutas:
- `GET /api/v1/engines`, `/labs`, `/algorithms` y `/studies`;
- `POST /api/v1/jobs` crea un trabajo; `GET /api/v1/jobs/<id>` da su estado; `POST …/cancel` lo cancela;
  `GET …/results` y `GET …/report` dan resultados e informe;
- `GET /api/v1/certificates/<GV-CERT-…>` y `POST /api/v1/certificates/verify`.

Cómo funciona:
- cada trabajo corre en un hilo de trabajo y llama a `weblab.execute`, el mismo código que usa el navegador, con
  CPython;
- estados: en cola, ejecutando, completado, cancelado y error;
- un cálculo ya empezado no se interrumpe, y la respuesta lo dice.

Seguridad:
- solo se aceptan las operaciones de `weblab.OPS`;
- solo se acepta JSON, con el archivo en base64; se procesa en memoria y no se escribe en disco;
- los identificadores son aleatorios y no hay listado de trabajos;
- el cuerpo tiene un límite de tamaño.

Comprobación:
- `tests/test_api_v1.py` tiene 6 pruebas y pasa. Comprueba que el trabajo da el mismo resultado que el motor
  directo, que rechaza un archivo sin escala, que rechaza operaciones ajenas, rutas raras y cuerpos que no son JSON,
  que la verificación de certificados funciona y que se puede cancelar un trabajo en cola.
- Sobre HTTP real (servidor local en el puerto 8792): un trabajo `5d.escala` pasó de enviado a completado en
  0,9 s, con resultados e informe.

**Primera semana en 3D** (página Desarrollo humano). Hay seis modelos:
- cigoto con pronúcleos y cuerpos polares;
- 2, 4 y 8 blastómeros;
- mórula;
- blastocisto libre con masa celular interna.

Los genera `scripts/build_early_models.py` con primitivas geométricas, y la zona pelúcida y el trofoblasto llevan
un corte para ver el interior. El rasgo, los días y el tamaño de cada paso salen de la tabla de Carnegie de
`geovida.atlas`. La posición de las células y los grosores son esquemáticos, y la página lo dice. Se rotula
«Modelo conceptual procedimental · No es una reconstrucción de datos ni una medida».

Una prueba regenera los modelos y los compara con el archivo publicado. Se probó en el navegador: el cigoto y el
blastocisto se ven con su interior.

## 5 quater. Cuarta entrega (10 dic 2026): registro de activos [HV]

`scripts/activos_registro.py` escribe `docs/software/REGISTRO_ACTIVOS.json` y `.md`. Hay 66 activos:
- 30 figuras;
- 22 archivos del código del motor;
- 6 modelos 3D de NIH 3D;
- 6 modelos conceptuales;
- Pyodide y las tipografías, como recursos externos.

Cada activo tiene su naturaleza, su origen, su licencia y su huella SHA-256 (y la de git en el código). Las
licencias de Pyodide y de las tipografías son las que declara el proveedor, con su enlace; no son una revisión
jurídica.

La construcción del sitio multipágina ejecuta `check()` y se detiene si encuentra algo roto:
- un enlace o una imagen local que apunta a un archivo inexistente;
- una figura o un archivo del motor cuya huella no coincide;
- un recurso externo de un servidor no registrado;
- un activo sin licencia o sin naturaleza.

La página Reproducibilidad muestra el registro con filtros por clase.

Comprobación:
- el sitio real da «sin activos rotos»;
- en una copia con una imagen inexistente y una figura alterada, `check()` encontró las dos;
- dos pruebas nuevas, una de registro al día y otra de detección.

De paso se corrigió un desbordamiento horizontal: las órdenes largas del manual de reproducción ensanchaban la
página. Ahora se desplazan dentro de su bloque.

## 5 quinquies. Quinta entrega (10 dic 2026): seguridad y despliegue [HV]

Detalle en `docs/portal/SEGURIDAD_Y_DESPLIEGUE.md`. La construcción escribe `_headers` con cabeceras de seguridad y
una política de contenido (CSP) por página. Cada política admite los scripts en línea de su página por su huella
SHA-256, sin `'unsafe-inline'` ni `'unsafe-eval'`.

`scripts/serve_headers.py` sirve el sitio en local aplicando `_headers` como Netlify. Con la CSP activa:
- las 24 páginas no dan violaciones de la política, salvo una sonda interna de Pyodide que la propia biblioteca
  captura;
- el motor carga en segundo plano (worker), con 22 de 22 archivos iguales a su huella;
- la prueba de paridad da 11 de 11 casos iguales;
- un script inyectado y la incrustación en un marco quedan bloqueados.

Dos pruebas nuevas en `tests/test_portal_multipage.py`.

## 6. Discrepancia con el mandato

V11 §22 escribe el segundo nombre del fundador completo. El 9 dic el autor eligió «Benjamín F. Ugarte Trelles» para la web,
y se mantiene así.

## 7. Publicación

Esta entrega está en la rama `geovida/web-v10`. Volver a desplegar en Netlify requiere permiso explícito.
