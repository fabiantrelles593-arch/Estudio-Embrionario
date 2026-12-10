# Plataforma web, mandato V10.0: diagnóstico y primera entrega (9 dic 2026)

> Continúa `docs/portal/PLATAFORMA_V9_AUDITORIA_E_INVENTARIO.md`. Rama nueva `geovida/web-v10`, creada desde
> `geovida/v0.1-desde-cero` como pide V10 §70. No se tocaron `main`, la etiqueta `v1.0.0`, la PR #3, los preregistros
> ni los resultados.
>
> Etiquetas: **[HV]** hecho y verificado (navegador, pruebas o fuente) · **[DA]** depende de una decisión del autor ·
> **[PV]** pendiente de verificar.

## 1. Decisiones del autor al recibir V10 (9 dic, en el chat)

| Pregunta | Decisión |
|---|---|
| Nombre del fundador en la web | Mantener «Benjamín F. Ugarte Trelles». V10 escribe el nombre completo, pero el autor confirmó la forma abreviada |
| Modelos 3D humanos de NIH 3D (CC BY 4.0) | Descarga autorizada, con atribución y rotulados como modelos de referencia |
| Servidor (procesamiento remoto, solicitudes con panel, IA con modelo de lenguaje) | **Ninguno por ahora.** El sitio sigue siendo estático |

Motor X: V10 §26 pide no inventar su función. Ningún archivo del código define un «motor X». El 9 dic el autor
decidió que en el portal «motor X» es la capa de fiabilidad (guardia de dominio, semáforo y certificado). Esa decisión
es la fuente, y la página del motor X lo dice.

## 2. Arquitectura actual [HV]

- **Qué se publica:** el sitio de https://geovida.netlify.app es el portal estático generado por
  `scripts/portal_v2_build.py`, a partir de `portal/v2/template.html` y de los archivos del repositorio, y exportado
  en páginas por `scripts/portal_multipage.py`. Despliegue manual con Netlify CLI, sin compilación en Netlify.
- **Qué no existe:** no hay otra aplicación desplegada ni funciones de servidor.
- **API local:** `geovida-api` existe en local, pero no está publicada.
- **Research Lab público:** usa ejecuciones precalculadas por el motor real (`results/demo`), además de las demos de
  navegador.
- **Pyodide** (el motor real ejecutado en el navegador): comprobado idéntico al Python, 108 de 108, pero no está
  integrado en el sitio público.
- **`scripts/portal_build.py` y `portal/catalogo.json`:** son el lector de metadatos del que parte el portal v2. No
  son la plataforma.

## 3. Lo construido en esta entrega [HV]

| Área de V10 | Qué hay ahora | Archivos |
|---|---|---|
| §3–4, §14, §19 Registro y centro de investigaciones | 60 estudios con estado, tipo de evidencia, especie, modalidad, datos, muestra, motor, veredictos, limitaciones y documento. Detalle más abajo | `portal/estudios.json`, `scripts/estudios_registro.py`, `scripts/portal_v2_build.py`, `portal/v2/template.html` |
| §20 Desarrollo humano en 3D | Dos visores 3D comparables con seis embriones humanos reales (estadios de Carnegie 12, 14, 16, 18, 20 y 23), con la ficha de la tabla de Carnegie de cada estadio. Rotar, ampliar, vista frontal y lateral, malla | `scripts/build_embryo_models.py`, `portal/models/carnegie_nih3d.json` |
| §8–13 Ciencia e impacto | Página nueva. Detalle más abajo | `portal/v2/template.html` |
| §7.5, §7.8 Portada | Avance del desarrollo humano con el modelo 3D del estadio 16 y enlace a Ciencia e impacto | idem |
| §36–38 Recursos visuales | La página no carga imágenes de otros sitios: todas van incrustadas desde el repositorio. Una prueba lo comprueba, y otra comprueba que los 432 enlaces a GitHub de la página apuntan a archivos que existen | `tests/test_portal_v10.py` |
| Móvil | Sin desplazamiento horizontal a 375 px en inicio, estudios, ficha, impacto, desarrollo, acerca, motor X y motores. Se corrigió una tabla de datos que desbordaba en la página de desarrollo | `portal/v2/template.html` |

**Registro y centro de investigaciones:**
- Los estados de V10 §3: apoyado, no apoyado, contrario, no concluyente, no interpretable, no evaluable, cerrado con
  limitaciones, en curso, pendiente de datos y archivado. Se añade «desarrollo o verificación completados» para
  auditorías y herramientas.
- Cada estado se redactó a mano desde el documento de resultados. El portal no lo deduce.
- Gráfico de estudios por estado (sirve de filtro) y filtros por grupo, evidencia y motor.
- Una página por estudio (`#e-h11`, `#e-p3`…) con la trazabilidad de la matriz: preregistro, código, pruebas y
  documento.

**Modelos 3D:**
- Fuente: NIH 3D, CC BY 4.0; segmentaciones de la Carnegie Collection.
- Rotulados como «modelo de referencia anatómica», «no son datos ni medidas de GEOVIDA» y «sin escala».
- Los STL originales no entran en git; solo se guardan las mallas simplificadas, con la huella SHA-256 de cada
  original.

**Ciencia e impacto:**
- Cadena problema → necesidad → propuesta → evidencia → futuro.
- Cifras de la OMS verificadas en la nota «Congenital disorders» del 27 feb 2023:
  - 240 000 muertes neonatales al año;
  - 170 000 muertes de 1 mes a 5 años;
  - ≈ 94 % de los trastornos **graves** en países de ingresos bajos y medianos.
- Causas según la OMS, incluido que la mayoría no tiene causa conocida.
- Factores que alteran una medida.
- Doce capacidades con su estado real.
- Tabla «qué es nuevo y qué no», tomada de `docs/estado_del_arte/MATRIZ_CAPACIDADES.md`, sin afirmar ser el primero.

**Pruebas:**
- **`tests/test_portal_v10.py`** (8 pruebas) comprueba:
  - cada fila de la matriz tiene ficha o una exclusión razonada;
  - cada ficha cita un documento que existe;
  - los veredictos clave no se alteran: H11 no es simulación y es no evaluable; H37 no apoyado; ONTO-MAP contrario;
    MT-D en curso; P3 con H-P3b no interpretable; H35 no evaluable;
  - no hay enlaces rotos ni imágenes externas;
  - los modelos 3D conservan su atribución;
  - la cifra de la OMS aparece con su alcance;
  - el nombre del fundador es el que eligió el autor.
- **`tests/test_portal_v2.py`:** actualizada con las vistas nuevas.

## 4. Discrepancias encontradas (registradas, no resueltas inventando) [HV]

| Discrepancia | Dónde | Tratamiento |
|---|---|---|
| MT-E y MT-F tienen preregistro y resultados, pero no fila en la matriz de trazabilidad | `docs/clinico/TRAZABILIDAD.md` frente a `docs/morpho_trace/RESULTADOS_TRANSFERENCIA_ATLAS*.md` | Ficha propia desde sus resultados, con la nota de la ausencia. Añadir las filas a la matriz es tarea pendiente |
| La matriz tiene dos filas REAL2D: «pendiente de la imagen» y «resultado» | `TRAZABILIDAD.md` | Una sola ficha con el resultado n = 1; la fila antigua está desactualizada |
| V10 dice «915 imágenes, 446 sujetos» para H28 | `docs/h28/RESULTADOS_H28.md` confirma 915 imágenes; no se encontró «446» | Se muestra solo «915 imágenes» [PV] |
| V10 pide un motor X «solo si existe especificación» | Código | El motor X es una decisión de presentación del autor (§1) |
| «Informe por medida» figura como fila de la matriz | `TRAZABILIDAD.md` | No es un estudio: se excluye del registro con el motivo visible en la página |
| La OMS da en la misma nota «≈ 94 % de los graves» y «nueve de cada diez niños con un trastorno grave» | Nota de la OMS | Se muestran las dos, cada una con su redacción |

## 5. Lo que V10 pide y no está hecho (con el motivo)

| Pedido | Estado | Motivo o siguiente paso |
|---|---|---|
| Procesamiento remoto (FastAPI, trabajos, límites) | Planificado [DA] | Sin servidor por decisión del autor. La API local existe; desplegarla requiere un alojamiento con cuenta |
| Motor real en el navegador en el Research Lab público | En desarrollo | Pyodide ya es idéntico al Python (108/108); falta integrarlo en el portal público con datos de demostración. **Siguiente entrega recomendada** |
| Laboratorios 4D, 5D y X interactivos | En desarrollo | Necesitan la integración anterior |
| Informe exportable por medida (JSON/CSV) en la web | En desarrollo | `geovida.provenance` ya lo genera en Python; falta exponerlo en el laboratorio |
| Solicitudes con panel administrativo | Planificado [DA] | Requiere servidor, autenticación y revisión registrada. Hoy, por correo del proyecto |
| GEOVIDA AI con modelo de lenguaje (RAG) | Planificado [DA] | Requiere clave y presupuesto. Hoy, búsqueda documental con citas y abstención |
| Modelos 3D de fases preimplantatorias y fetales | No disponible | No se encontraron modelos 3D con licencia abierta para estadios 1–11 ni para el periodo fetal; siguen los esquemas rotulados |
| Narrador 3D humano | No hecho | Solo con guion y función didáctica concretos (V10 §6) |
| Galerías por estudio (imagen, máscara, superposición) | Parcial | Hay figuras de HC18 y Qiu 2021 en la portada; faltan por estudio |
| Auditoría de accesibilidad con lector de pantalla | No hecha | — |

## 6. Publicación

- El sitio público sigue en la versión V9.
- Esta entrega está en la rama `geovida/web-v10` y en la vista previa local.
- Volver a desplegar en Netlify requiere permiso explícito.
