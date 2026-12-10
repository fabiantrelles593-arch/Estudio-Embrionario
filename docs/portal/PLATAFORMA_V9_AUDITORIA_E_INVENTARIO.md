# Plataforma web, mandato V9.0: auditoría, inventario y primera entrega (9 dic 2026)

> Continúa `docs/portal/PLATAFORMA_V8_AUDITORIA_Y_ARQUITECTURA.md`. Etiquetas: **[HV]** hecho y verificado en el
> navegador o en el repositorio · **[DA]** decisión del autor pendiente · **[PV]** pendiente de verificar con la fuente.
> Rama `geovida/v0.1-desde-cero`. No se tocaron `main`, la etiqueta `v1.0.0`, las PR ni el motor científico.

## 1. Decisiones del autor tomadas al recibir V9 (9 dic, en el chat)

| Pregunta | Decisión |
|---|---|
| ¿Qué es el «motor X»? | La capa transversal de fiabilidad: guardia de dominio, semáforo y certificado. Ningún archivo del repositorio definía un motor X; el nombre es solo de presentación |
| Nombres del equipo | Fundador: «Benjamín F. Ugarte Trelles». Colaboradores, con su permiso según el autor: «Fran Eduardo Guanacuni» y «Darío Alata Quispe», como «Colaboradores del proyecto GEOVIDA», sin atribuirles tareas |
| Modelos 3D humanos | Por ahora, esquemas rotulados como ilustración conceptual. Investigar atlas con licencia abierta y pedir permiso antes de descargar |

## 2. Inventario (mandato V9 §4.1)

Clases de V9 §4.2: Operativo · Experimental · En desarrollo · En investigación · Planificado · No evaluado.

| ID | Nombre | Categoría | Dim. | Entrada → salida | Clase | Evidencia | Limitaciones | Web |
|---|---|---|---|---|---|---|---|---|
| M2D | Morfometría plana | Motor | 2D | Máscara o imagen + píxel → área, perímetro, forma, Hu | Experimental | H5, H27, H28; `geovida.twod` | Solo cabeza fetal con datos humanos; REAL2D n = 1 | `motor-2d` |
| M3D | Morfometría volumétrica | Motor | 3D | Volumen + máscara → V, S, β, χ, malla, cortes | Experimental | H1, REF (P1), CAL-C; `geovida.measure`, `demo_runs` | Referencia independiente = otras implementaciones, no anatomía | `motor-3d` |
| M4D | Trayectorias | Motor | 4D | Serie de especímenes o tiempos → curva, error de estadificación | Experimental | H2, H8, H36; `geovida.series` | Tiempo real solo en *Tribolium*; ratón transversal | `motor-4d` |
| M5D | Eje de escala | Motor | 5D (s) | Máscara a varias escalas → deriva de la medida | Experimental | ADR-007; `geovida.scaleaxis` | Solo datos sintéticos como estudio | `motor-5d` |
| MX | Fiabilidad (guardia, semáforo, certificado) | Motor transversal | X | Imagen + máscara + píxel → verde/amarillo/rojo y motivo | Experimental | H27–H30; `geovida.h27` | Calibrado en HC18; no es certificación sanitaria | `semaforo` |
| TOPO | Topología digital y margen | Herramienta | transversal | Máscara → β₀ β₁ β₂, χ, margen | Operativo | Contraste con GUDHI; pruebas | Depende del par de adyacencias | `topologia` |
| MT | MORPHO-TRACE | Método original | transversal | Diseños con réplicas → varianza técnica y biológica | En investigación | MT-A…MT-D, ADR-007 | MT-D en curso | `morpho-trace` |
| ATL | Atlas de Carnegie | Datos tabulados | — | Tabla pública → edades, longitudes, rasgos | Operativo (datos tabulados) | `geovida.atlas`, `docs/ATLAS_ESTADIOS.md` | Sin imágenes humanas | `atlas` |
| AI1 | GEOVIDA AI, capa 1 | Asistente | — | Pregunta → pasajes citados o abstención | Experimental | `RESULTADOS_EVALUACION_V2.md` | Léxico; abstiene 1 de 5 en V2 | `geovida-ai` |
| AI2 | Capa con modelo de lenguaje | Asistente | — | — | Planificado [DA] | — | Necesita cuenta, clave y presupuesto | `geovida-ai` |
| SOL | Solicitudes de acceso y colaboración con revisión | Gobernanza | — | — | Planificado | — | Necesita backend, autenticación y revisión registrada | `acerca` (por correo) |
| LAB | Research Lab | Laboratorio | 2D–3D | Muestra pública → ejecución real del motor | Experimental | API local; Pyodide 108/108 idénticos | Público solo con ejecuciones precalculadas | `laboratorio` |

## 3. Entrega de este día [HV]

- **Portada:** la versión 1.0.0 desaparece del héroe. Titular y texto nuevos.
  - **Figura principal:** la reconstrucción real de embriones de ratón (Qiu 2021, CC BY 4.0), estadios E11–E14 a escala común, rotulada «Reconstrucción 3D basada en datos». Sustituye a la nube de puntos procedural.
  - **Secciones nuevas:**
    - «Un ecosistema de investigación»: diagrama de 2D–5D con la capa X y la clase de cada motor.
    - «Investigaciones destacadas»: H27/H28, Qiu 2021, H36 y H29, cada una con organismo, modalidad, datos, alcance y documento.
    - Banda de fiabilidad del motor X.
    - Cierre con el lema.
- **Acerca y equipo:**
  - Origen y motivación.
  - Seis hitos con fecha, tomados de los ADR y los resultados.
  - El fundador y los dos colaboradores.
  - Contacto con el correo del proyecto.
- **Desarrollo humano:**
  - Tres convenciones de edad explicadas.
  - Seis fases (A–F), cada una con su esquema rotulado como ilustración conceptual. En la fase E, la curva de longitud sale de la tabla de Carnegie.
  - Comparador de dos estadios.
  - Los 23 estadios, conservados.
  - Los intervalos fetales son paráfrasis de Moore, Persaud y Torchia [PV].
- **Motor X:** página con qué es, entradas, salidas y pruebas, y una tabla de qué evalúa y qué no.
- **Motores:** etiqueta de clase en cada motor y leyenda de las seis clases.
- **Navegación:** en español, ordenada por áreas.
- **Comprobado:**
  - Sin errores en la consola.
  - Sin desplazamiento horizontal a 375 px.
  - Pruebas de `tests/test_portal_v2.py` al día: versión fuera del héroe, nombres del equipo, motor X y convenciones de edad.

## 4. Modelos 3D humanos con licencia abierta (investigado, sin descargar)

| Fuente | Estadios | Licencia | Estado |
|---|---|---|---|
| NIH 3D, entradas 3DPX-016950 a 016955 («Carnegie Human Embryo Stage …») | 12, 14, 16, 18, 20, 23 | CC BY 4.0 según la ficha de cada entrada | Candidata. Segmentaciones de embriones de la Carnegie Collection (National Museum of Health and Medicine); formato y tamaño sin confirmar. **Descarga pendiente de permiso** |
| 3D Atlas of Human Embryology (de Bakker et al. 2016, *Science*) | 7–23 (14 estadios) | Sin licencia en la fuente oficial; un tercero indica CC BY-NC-ND | No usar sin confirmar la licencia |

## 5. Lo que sigue siendo básico o no existe

- **Visor 3D humano:** no hay modelos humanos todavía. Las fases A–D usan esquemas, no reconstrucciones.
- **Fichas de estudio:** se generan desde la matriz y no tienen aún galería ni modelo 3D propio en la ficha, ni filtros por especie o modalidad.
- **Laboratorios:** no hay laboratorios 4D, 5D ni X interactivos con datos reales en el sitio público.
- **Asistente:** sin modelo de lenguaje [DA].
- **Solicitudes:** no hay sistema con revisión y panel administrativo. Necesita backend y una decisión sobre datos humanos [DA].
- **Presentación audiovisual:** el narrador 3D del §11.2 no se hizo; ver nota en el §6.
- **Accesibilidad:** sin auditoría WCAG completa con lector de pantalla.

## 6. Lo que no se hará sin una decisión

- **Publicar:** volver a publicar en https://geovida.netlify.app o en el artefacto requiere permiso explícito.
- **Avatar o narrador:** no se añadirá solo para cumplir un requisito visual (V9 §11.2). Necesita un guion y una función concreta.
