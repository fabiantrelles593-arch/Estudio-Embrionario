# Portal GEOVIDA v2: auditoría, dirección artística y arquitectura (1 dic 2026)

> Primera orden del mandato «Futuristic Scientific Research Portal» (§28): auditoría del prototipo, mapa de
> navegación, dirección artística, identidad, diseño de la Home, arquitectura de páginas, inventario de imágenes y de
> módulos, diseño de GeoVida AI y borradores legales (estos en `docs/portal/LEGAL_BORRADORES.md`).
> **Regla de contenido:** todo lo que muestra el portal sale de documentos del repositorio o de fuentes externas
> citadas. Lo sintético, lo ilustrativo y lo futuro se etiqueta como tal.

## 1. Auditoría del prototipo existente (portal v1)

`scripts/portal_build.py` (292 líneas) genera `portal/site/index.html`, una página con cinco vistas (inicio, datos,
estudios, software, acerca) publicada como artefacto privado.

| Aspecto | Estado en v1 | Problema |
|---|---|---|
| Contenido | Correcto y trazable: catálogo, matriz de estudios, módulos, erratas | Se conserva y se reutiliza en v2 (mismos lectores) |
| Identidad visual | Neutra, de tabla administrativa | No transmite un laboratorio de investigación |
| Home | Un párrafo y enlaces | No explica qué es el proyecto ni cómo funciona |
| Interactividad | Filtro de estudios | No hay laboratorios, atlas, 3D ni demostraciones |
| Motores 2D–5D | Solo como filas de una tabla | Sin teoría, estado ni ejemplos |
| Asistente | No existe | — |
| Legal y privacidad | Un aviso | Faltan términos, privacidad, cookies, PI, datos, IA |
| Accesibilidad | Básica | Sin modo de movimiento reducido ni índice por página |

El otro prototipo, `prototype/calibre_geovida.html`, es una herramienta de medida que **acepta imágenes del usuario**.
**No se incorpora al portal público**: el §17.4 del mandato prohíbe que un visitante cargue imágenes médicas.

## 2. Mapa de navegación

Rutas por hash (`#nombre`, el único formato que admite el visor de artefactos):

```
inicio ─┬─ acerca
        ├─ atlas                     (atlas del desarrollo, Carnegie)
        ├─ motores ─┬─ motor-2d      (+ laboratorio 2D)
        │           ├─ motor-3d      (+ fantoma 3D)
        │           ├─ motor-4d      (+ simulación etiquetada)
        │           └─ motor-5d      (+ laboratorio de escala)
        ├─ morpho-trace
        ├─ topologia                 (+ laboratorio de topología)
        ├─ semaforo                  (+ laboratorio de fiabilidad)
        ├─ fronteras                 (líneas de investigación)
        ├─ evidencia                 (matriz de estudios con filtros)
        ├─ datos                     (catálogo con filtros)
        ├─ biblioteca                (referencias y documentación)
        ├─ geovida-ai                (Geo-Help y Geo-Research)
        └─ legal                     (borradores legales)
```

Cabecera fija con menú; pie con enlaces legales; buscador global (el mismo índice de Geo-Research); migas de pan en
cada página interior.

## 3. Dirección artística: «The Geometry of Development»

- **Concepto:** un instrumento de laboratorio en un cuarto oscuro. El fondo es el negro azulado de una sala de
  microscopía; la información aparece como lecturas de instrumento (cifras en monoespaciada, unidades siempre
  visibles), y la estructura central es un objeto que se transforma.
- **Paleta (tokens):** fondo `--void` (negro azulado), superficie `--deep` (azul espacial), texto `--paper` (blanco
  científico), secundario `--mineral` (gris mineral con sesgo azul), acento `--signal` (turquesa), dato `--lumen`
  (azul luminoso), contraste `--violet` para topología. Los colores de semáforo (verde, ámbar, rojo) son semánticos y
  no se usan como decoración.
- **Tipografía:** Bricolage Grotesque para los titulares (carácter, sin ser corporativa), Source Serif 4 para la lectura
  larga, JetBrains Mono para métricas, unidades, fórmulas y metadatos.
- **Movimiento:** una sola pieza orquestada (la estructura central, que pasa por cuatro formas) y microinteracciones en
  los controles. Con `prefers-reduced-motion`, la estructura queda quieta y nada se anima.
- **Tema:** oscuro por defecto y tema claro equivalente (tokens redefinidos), para leer documentos largos.

## 4. Diseño de la Home

1. **Apertura:** nombre, subtítulo científico y frase principal; a la derecha, la estructura procedural (nube de
   puntos en 3D proyectada en un canvas) con cuatro estados: segmentación, blastocisto, gastrulación y eje embrionario.
   Rotación con el puntero o el teclado y zoom con la rueda o los botones. Etiqueta permanente: **«Modelo procedural
   conceptual. No es una reconstrucción de un embrión real.»**
2. **Qué es Geometría de la Vida:** diez preguntas en dos columnas (problema, por qué la forma, herramientas, imagen,
   representación, comparación, estabilidad, contribución, límites, futuro).
3. **Diagrama del proceso:** seis etapas seleccionables (desarrollo biológico, adquisición, procesamiento,
   representación geométrica, análisis morfológico, interpretación); cada una muestra qué hace y qué módulo del código
   la implementa.
4. **Impacto científico:** panel de cifras de la OMS con fuente, fecha, población y definición. Al lado, qué puede y
   qué no puede aportar la plataforma (la escalera investigación → caracterización → detección → cribado → diagnóstico
   → pronóstico → prevención, con el punto en que está el proyecto).
5. **Accesos:** a los motores, al atlas, a la evidencia y a los laboratorios, con su estado real.

## 5. Arquitectura de páginas

Cada página interior tiene: miga de pan, título, una línea de estado tomada de los resultados (no de una
declaración), cuerpo, «qué no dice esto» y fuentes. Plantillas:

| Plantilla | Páginas | Contenido fijo |
|---|---|---|
| Motor | motor-2d, motor-3d, motor-4d, motor-5d | Objetivo, teoría, variables, demostración, estado por escalones, evidencia, límites |
| Línea de investigación | fronteras | Pregunta, objetivo, hipótesis, método, datos, resultado, estado, límites, documentos |
| Laboratorio | topologia, semaforo (+ los laboratorios de los motores) | Controles, lectura en vivo, explicación de la regla, etiqueta «sintético» |
| Catálogo | evidencia, datos, biblioteca | Filtros, búsqueda, fichas |
| Documento | acerca, legal | Índice lateral, texto largo |

**Escalones de estado** (§8.5 del mandato): Propuesto → En desarrollo → Implementado → Probado → Evaluado con datos
sintéticos → Evaluado con datos biológicos → Contrastado con referencia independiente. «Experimental» se añade como
marca cuando la evidencia es de un caso o de una sola fuente.

## 6. Inventario de imágenes autorizadas

| Fuente | ¿Se puede mostrar en el portal? | Decisión |
|---|---|---|
| HC18, Multicentre Fetal Biometry, ACOUSLIC-AI (humanas) | Licencias CC BY / CC BY-NC-SA; regla del proyecto: ninguna imagen humana en el repositorio ni en el portal | **No** |
| Qiu 2021 (ecografía 3D de ratón, CC BY) | Permitido con atribución | No en v2: el portal no lleva imágenes de terceros hasta que se prepare una ficha con atribución por imagen |
| MusMorph IMPC (micro-TC de ratón, CC BY 4.0) | Permitido con atribución | Igual que la anterior |
| Atlas 6-2EPY de MusMorph | Sin licencia declarada (E32) | **No** |
| Gráficos y tablas propios a partir de resultados | Sí (MIT / propios) | Sí |
| Ilustraciones procedurales y fantomas sintéticos | Sí | Sí, siempre etiquetados |

**Conclusión (primera versión):** v2 no contenía ninguna imagen real.

**Revisión del 1 dic 2026 (orden V5.0, §14.3: evaluar cada conjunto, no excluir por regla general):**

| Fuente | Decisión revisada | Motivo |
|---|---|---|
| HC18 | **Sí, 6 imágenes** en las ejecuciones de demostración del motor 2D | CC BY 4.0, anonimizadas por los autores (rótulos tapados en la imagen), ética declarada por los autores; atribución por imagen |
| Qiu 2021 | **Sí, 3 cortes y una malla** de un volumen en el motor 3D | CC BY 4.0; atribución por ejecución |
| Multicentre Fetal Biometry, ACOUSLIC-AI | No | CC BY-NC-SA: uso de investigación sin redistribución en este proyecto |
| Imágenes aportadas en el chat el 1 dic (ilustraciones de feto poligonal, atlas 3D de colores, micro-TC de ratón, capturas de software clínico de riñón y aorta) | **No** | Procedencia y licencia desconocidas; las dos capturas clínicas son de adultos y de productos comerciales. Se usan solo como referencia de composición (paneles, tablas, superposición de segmentación) |

Las imágenes se generan en local desde `results/demo/` y **no se suben al repositorio** (ADR-006).

## 7. Inventario de módulos funcionales (estado real)

| Motor o línea | Código | Evidencia | Escalón |
|---|---|---|---|
| 2D | `twod`, `biometry`, `real2d`, `h27` | Fantomas (H5, H7, H13–H16); ecografía fetal 2D real (H27, H28) | Evaluado con datos biológicos (cabeza fetal); `real2d` experimental (n = 1) |
| 3D | `measure`, `reference`, `phantoms`, `agreement` | Contraste con estimadores independientes; micro-TC de ratón (P3, E3) | Contrastado con referencia independiente (implementaciones, no anatomía) |
| 4D | `traj4d`, `growth`, `trajectory` | H8 en simulación | Evaluado con datos sintéticos; solo pseudo-tiempo |
| 5D (eje de escala, ADR-007) | `scaleaxis` | H10d en simulación | Evaluado con datos sintéticos |
| Topología | `topology`, `topomargin` | χ con recuento independiente; margen frente a GUDHI | Contrastado con referencia independiente |
| Certificado y semáforo | `certificate`, `domain`, `chainguard`, `h27`–`h30` | H11/H12R (abstiene), H27 (1,6 %), H28 (4,4 %), H29 (abstiene), H30 | Evaluado con datos biológicos |
| MORPHO-TRACE | `p3`, `atlas_effect`, `atlas_anchor`, `manual_landmarks` | P3 apoyado en parte; MT-A no evaluable; MT-D bloqueado | Evaluado con datos biológicos, parcial |
| ONTO-MAP | `onto_map` | P4 negativo; método no original | Cerrado con resultado negativo |

## 8. Diseño de GeoVida AI

- **Lo que hay en v2:** dos modos de **búsqueda documental en el navegador**, sin modelo de lenguaje. Un índice de
  pasajes (títulos y párrafos de los documentos del repositorio, la matriz de estudios, el catálogo y las páginas del
  portal) se genera al construir el portal y viaja dentro de la página. La búsqueda es léxica (BM25 con
  normalización de acentos). Cada respuesta es una lista de pasajes con su documento, su tipo (resultado del proyecto,
  documentación, catálogo, página) y su enlace a GitHub.
  - **Geo-Help:** pasajes de las páginas del portal y del glosario, más atajos a la sección.
  - **Geo-Research:** pasajes de resultados, preregistros, catálogo y estado del arte.
- **Barreras:** consultas sobre diagnóstico, salud de un feto o interpretación de imágenes propias reciben una
  respuesta fija que explica que el portal no hace eso. No hay carga de archivos ni se envía nada a ningún servidor.
- **Lo que vendría después (no hecho):** generación con un modelo de lenguaje sobre los mismos pasajes (RAG), con
  citas obligatorias, etiquetas de tipo de respuesta y un juego de evaluación (`docs/asistente/EVALUACION_V1.json`).
  Requiere decidir modelo, alojamiento y política de datos.
- **Por qué no se presenta como IA generativa:** porque no lo es. El mandato pide no presentar una caja de chat
  decorativa como IA funcional.

## 9. Tecnología

- **Sin servidor en v2:** una página estática generada por `scripts/portal_v2_build.py` a partir de los mismos lectores
  de v1 (`portal_build.load_catalog`, `load_studies`, `load_errata`), del módulo `geovida.atlas` y de los documentos.
  Sin frameworks ni dependencias externas: JavaScript propio y un canvas 2D para la estructura 3D. Es lo que el
  contenido actual necesita.
- **Sin cookies, sin almacenamiento local y sin analítica.** La única petición a terceros es la de Google Fonts
  (declarada en la política de cookies y privacidad).
- **Cuándo pasar a React, FastAPI y PostgreSQL:** cuando haya cuentas, datos restringidos o un asistente generativo.
  Hoy no hay ninguno de los tres.

## 10. Lo que v2 no hace todavía

- Imágenes reales con ficha de atribución.
- Reconstrucciones 3D de especímenes reales (requiere publicar mallas derivadas de datos CC BY con su atribución).
- Atlas de ratón (Theiler) y de pez cebra: no hay datos del proyecto; se citan las escalas, sin contenido inventado.
- Asistente generativo.
- Revisión legal de los borradores.
