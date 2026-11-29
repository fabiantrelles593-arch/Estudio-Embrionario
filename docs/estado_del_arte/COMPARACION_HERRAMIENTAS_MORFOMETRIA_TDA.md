# Comparación de herramientas de morfometría geométrica y de análisis topológico de datos (29 nov 2026)

> **Qué es:** la parte pendiente de la fase 1 (estado del arte): una ficha por herramienta con versión, licencia y
> caso de uso, y una decisión documentada de **integrar**, **reimplementar**, **usar como herramienta externa** o
> **descartar**. Completa la tabla de licencias de `FICHAS_REFERENTES.md` §15 (14 nov 2026), que no comparaba métodos
> (`MATRIZ_CAPACIDADES.md` §4).
> **Qué no es:** una evaluación de rendimiento. No se instaló ninguna herramienta nueva: instalar es descargar y
> requiere la autorización del autor. El único contraste numérico (§4) usa dependencias que ya estaban instaladas.
>
> Etiquetas: **[HV]** hecho verificado hoy en la fuente indicada; **[EI]** estimación o interpretación; **[PV]**
> pendiente de verificar.

## 1. Fuentes y fecha

Consultadas el 29 nov 2026 **[HV]**:

- **PyPI** (API JSON `pypi.org/pypi/<paquete>/json`): versión vigente, fecha de subida, licencia declarada.
- **CRAN** (`cran.r-project.org/web/packages/<paquete>`): versión, fecha de publicación, licencia, estado.
- **GitHub** (API `repos/<dueño>/<repo>` y `/license`): identificador SPDX, texto del archivo de licencia, última
  actividad. Cuando GitHub da `NOASSERTION` se leyó el texto del archivo.
- **Páginas oficiales:** licencias de GUDHI (`gudhi.inria.fr/licensing/`) y página de MorphoJ del laboratorio
  Klingenberg (`morphometrics.uk/MorphoJ_page.html`).

## 2. Reglas de decisión

Fijadas antes de rellenar las fichas. geovida se distribuye con licencia MIT.

| Decisión | Cuándo |
|---|---|
| **Integrar** (dependencia) | Licencia permisiva compatible con MIT (MIT, BSD, Apache-2.0), mantenida, **y** resuelve una necesidad actual que geovida no cubre o sirve para verificar lo que geovida ya hace |
| **Reimplementar** | El método es necesario, está publicado con detalle suficiente y conviene controlar cada paso (adyacencias, reflexiones, unidades). Se escribe desde la publicación, sin copiar código |
| **Herramienta externa** | Licencia copyleft (GPL, AGPL) o programa de escritorio: se puede usar por separado para comprobar resultados, pero no se enlaza ni se copia su código |
| **Descartar (por ahora)** | No responde a ninguna pregunta actual del proyecto, es redundante con otra herramienta elegida o no está mantenida. Se revisa si cambia la pregunta |

Sección 7 del mandato: la complejidad tiene que estar justificada. Que una herramienta exista y sea buena no basta.

## 3. Fichas

### 3.1 Morfometría geométrica

| Herramienta | Versión (fecha) | Licencia | Qué hace | Caso de uso en geovida | Decisión |
|---|---|---|---|---|---|
| **`geovida.landmarks`** (propia) | rama `geovida/v0.1-desde-cero` | MIT | Procrustes generalizado sin reflexiones, distancias ρ, d_P y d_F, coordenadas tangentes, alometría, comprobación de correspondencia | Núcleo de ONTO-MAP y de MT-A (`atlas_effect.py`, `atlas_anchor.py`) | **Reimplementada** desde Dryden y Mardia (2016); contrastada con SciPy en §4 |
| SciPy `spatial.procrustes` | 1.18.1 (21 ago 2026) **[HV]** | BSD-3-Clause **[HV]** | Procrustes ordinario de dos configuraciones, **con** reflexiones | Contraste numérico de `procrustes_distances` (§4) | **Integrada** (ya era dependencia). No sustituye a la propia: admite reflexiones y no hace GPA |
| geomorph (R) | 4.1.2 (10 nov 2026) **[HV]** | GPL (≥ 3) **[HV]** | GPA, semilandmarks, modelos lineales de forma por permutación (procD.lm) | Referencia de facto en morfometría; útil para comprobar GPA y pruebas de permutación con otra implementación | **Externa**. No copiar código. R no está instalado en este equipo **[HV]** |
| RRPP (R) | 2.2.6 (20 nov 2026) **[HV]** | GPL (≥ 3) **[HV]** | Permutación de residuos en modelos lineales (motor estadístico de geomorph) | Ninguno ahora: geovida hace sus permutaciones donde las necesita | **Descartar por ahora** |
| Morpho (R) | 2.13 (4 sep 2025) **[HV]** | GPL-2 **[HV]** | Semilandmarks deslizantes, registro de superficies, mallas | Solo si se pasa a semilandmarks sobre superficies; hoy los landmarks vienen de MusMorph | **Descartar por ahora** |
| shapes (R) | 1.2.8 (24 oct 2025) **[HV]** | GPL-2 **[HV]** | Implementación del libro de Dryden y Mardia | Comprobar definiciones de distancias con los autores de la referencia que cita `landmarks.py` | **Externa** (opcional, con R) |
| Momocs (R) | Retirado de CRAN el 18 mar 2026 **[HV]** | GPL-3.0 (GitHub) **[HV]** | Contornos 2D (Fourier elíptico) | Ninguno: el proyecto mide en 3D | **Descartar** (fuera de CRAN y fuera de la pregunta) |
| MorphoJ | Versión **[PV]** | Apache-2.0 según la página del laboratorio **[HV]** | Programa de escritorio (Java): Procrustes 2D y 3D, PCA, regresión, CVA | Comprobación manual de un análisis concreto si un revisor lo pide | **Externa** |
| SlicerMorph | Activo (última actividad 29 nov 2026) **[HV]** | BSD-2-Clause **[HV]** | Extensión de 3D Slicer: colocación y gestión de landmarks, GPA | **Colocación humana de landmarks** (la regla del proyecto: solo personas los colocan; FI-1 sigue bloqueado) | **Externa recomendada** para el protocolo manual |
| ShapeWorks | Activo (29 nov 2026) **[HV]** | MIT (GitHub da `NOASSERTION`; el texto es MIT) **[HV]** | Modelos estadísticos de forma por correspondencia densa de partículas | Candidata si una pregunta futura necesita forma densa sin landmarks | **Descartar por ahora**; anotada como candidata |
| trimesh / PyVista | 5.2.2 (22 nov 2026) / 0.49.3 (24 nov 2026) **[HV]** | MIT / MIT **[HV]** | Mallas, visualización 3D | scikit-image (marching cubes) cubre lo que se mide hoy | **Descartar por ahora** |

### 3.2 Análisis topológico de datos

| Herramienta | Versión (fecha) | Licencia | Qué hace | Caso de uso en geovida | Decisión |
|---|---|---|---|---|---|
| **`geovida.topology`** y **`topomargin`** (propios) | rama de trabajo | MIT | Betti b0, b1 y b2 de máscaras 3D con par de adyacencias explícito (6/26 o 26/6); margen de persistencia: cuánta erosión o dilatación aguanta la topología medida | Topología de segmentaciones (fase 5) | **Reimplementados**; χ contrastado con un recuento independiente en §4 |
| scikit-image `measure.euler_number` | 0.26.0 (20 dic 2025) **[HV]** | BSD-3-Clause **[HV]** | Característica de Euler de imágenes binarias | La usa `betti_numbers` para χ | **Integrada** (ya era dependencia) |
| GUDHI | 3.13.0 (2 jul 2026) **[HV]** | MIT; los módulos que dependen de CGAL, Miniball o PyKeOps son en la práctica GPLv3 o LGPL, según su página de licencias **[HV]** | Homología persistente (complejos cúbicos, Rips, alfa), distancias entre diagramas | **Verificación independiente de `topomargin`**: la persistencia de un complejo cúbico filtrado por la distancia con signo debería dar el mismo margen **[EI]** | **Integrar como dependencia opcional de verificación**, solo módulos sin dependencias GPL. **Pendiente**: no está instalada y descargarla requiere tu autorización |
| ripser.py | 0.6.15 (27 may 2026) **[HV]** | MIT (GitHub da `NOASSERTION`; el texto es MIT) **[HV]** | Persistencia de Vietoris-Rips en nubes de puntos | Ninguno: geovida trabaja con volúmenes, no con nubes de puntos | **Descartar por ahora** |
| persim | 0.4.1 (18 oct 2026) **[HV]** | MIT **[HV]** | Distancias e imágenes de persistencia | Solo tendría sentido junto a ripser; GUDHI trae sus propias distancias | **Descartar** (redundante) |
| giotto-tda | 0.6.2 (30 may 2024) **[HV]** | **AGPLv3** (texto del archivo de licencia de L2F) **[HV]** | Aprendizaje automático topológico | Ninguno | **Descartar**: la AGPL no es compatible con distribuirla como dependencia de un paquete MIT, y no hay versiones desde 2024. Resuelve el «evitar hasta revisar» de `FICHAS_REFERENTES.md` §15 |
| CubicalRipser (`cripser`) | 0.0.38 (1 nov 2026) **[HV]** | GPL-3.0 **[HV]** | Persistencia cúbica rápida en imágenes 2D y 3D | Lo mismo que GUDHI para complejos cúbicos | **Externa**; no se enlaza (GPL). GUDHI cubre el caso |
| Dionysus 2 | 2.2.3 (20 jun 2026) **[HV]** | BSD-3-Clause-LBNL (PyPI; GitHub da `NOASSERTION`) **[HV]** | Homología persistente, filtraciones | Lo cubre GUDHI | **Descartar** (redundante) |
| Topology ToolKit (TTK) | Activo (21 nov 2026) **[HV]** | BSD-3-Clause **[HV]** | Topología de campos escalares (árboles de contorno, complejos de Morse-Smale) en C++ y ParaView | Ninguno ahora; demasiado pesado para lo que se mide | **Descartar por ahora** |
| TDA / TDAstats (R) | 1.9.4 (2 feb 2025) / 0.4.2 (23 feb 2026) **[HV]** | GPL-3 / GPL-3 **[HV]** | Persistencia y estadística de diagramas en R | Ninguno | **Descartar** |

### 3.3 Cambios respecto a la tabla del 14 nov

- **giotto-tda:** pasa de «NOASSERTION; evitar hasta revisar» a **AGPLv3, descartada** (texto de la licencia leído hoy).
- **ripser.py:** GitHub sigue dando `NOASSERTION`, pero el archivo `LICENSE.txt` es MIT; se mantiene MIT.
- **GUDHI:** se precisa que el código es MIT pero algunos módulos dependen de bibliotecas GPLv3 o LGPL; solo se
  usarían los que no dependen de ellas.

## 4. Contraste numérico con implementaciones independientes

**Para qué:** las decisiones de §3 dicen «reimplementada»; aquí se comprueba que las reimplementaciones dan lo mismo
que una implementación independiente, con herramientas ya instaladas (NumPy 2.5.4, SciPy 1.18.1).

**Criterios fijados antes de ejecutar**, escritos en el encabezado de `scripts/contraste_herramientas.py`:

- **C1 (Procrustes):** en pares sin reflexión óptima, d_F² de geovida igual a la «disparity» de
  `scipy.spatial.procrustes` con |diferencia| < 1e-10. En pares cuya mejor superposición es una reflexión, SciPy
  (que la admite) debe dar una disparidad menor o igual; se cuentan, no son fallos.
- **C2 (característica de Euler):** χ de `betti_numbers` idéntico al obtenido contando celdas de un complejo cúbico
  construido sin scikit-image (conectividad 26: unión de cubos cerrados; conectividad 6: vóxeles como vértices),
  con cero discrepancias, y correcto en dos casos de χ conocido (toro sólido, χ = 0; esfera hueca, χ = 2).

**Resultado** (semilla 20261129; `python scripts/contraste_herramientas.py`, salida 0) **[HV]**:

| Contraste | Casos | Resultado | Cumple |
|---|---|---|---|
| C1, sin reflexión óptima | 1487 pares 2D y 3D, de 4 a 29 landmarks | Diferencia máxima 1,2 × 10⁻¹⁵ | Sí |
| C1, con reflexión óptima | 513 pares | SciPy da siempre una disparidad menor o igual (excluir reflexiones es la decisión correcta para landmarks anatómicos con lateralidad) | Sí |
| C2, conectividad 26 | 600 máscaras aleatorias de 3 a 13 vóxeles por lado | 0 discrepancias | Sí |
| C2, conectividad 6 | Las mismas 600 | 0 discrepancias | Sí |
| C2, casos conocidos | Toro sólido y esfera hueca | χ = 0 y χ = 2 por los tres caminos | Sí |

Una versión corta corre en las pruebas automáticas (`tests/test_contraste_herramientas.py`, 200 pares y 60 máscaras).

**Límites:**

- C2 comprueba χ, no b1 por separado. b1 sale de χ, b0 y b2, y b0 y b2 se cuentan por etiquetado (comprobado con casos
  construidos a mano en `tests/test_topology.py`).
- El margen de `topomargin` **no** se ha contrastado con otra implementación. Eso es lo que haría GUDHI (§5).
- GPA (más de dos configuraciones) no se contrastó: SciPy no la implementa y geomorph necesita R.

## 5. Qué queda y quién lo decide

| Tarea | Necesita | Decide |
|---|---|---|
| Contrastar `topomargin` con la persistencia cúbica de GUDHI (instalarla como extra opcional `geovida[tda]`, solo para pruebas) | Descargar GUDHI 3.13.0 de PyPI | El autor (autorizar la descarga) |
| Contrastar GPA con geomorph o shapes | Instalar R y el paquete | El autor |
| Protocolo de colocación humana de landmarks con SlicerMorph | Que FI-1 deje de estar bloqueado | El autor |

Nada de esto bloquea el manuscrito. Su texto no menciona GPA ni topología, y C1 y C2 cumplen. El certificado de
volumen y topología que el manuscrito cita como ejemplo (`certificate.py`) sí usa `topomargin`, cuyo contraste con
GUDHI sigue pendiente. Si ese contraste encontrara una discrepancia, habría que revisar el ejemplo y registrarlo en
`docs/ERRATA.md`.

## 6. Conclusión

- **Se integra** lo que ya estaba (SciPy, scikit-image) y, si el autor lo autoriza, **GUDHI** como dependencia
  opcional solo para verificar `topomargin`.
- **Se mantienen reimplementados** Procrustes y la topología digital: dan lo mismo que implementaciones independientes
  (§4) y controlan explícitamente reflexiones y adyacencias.
- **Herramientas externas:** geomorph, shapes, MorphoJ, SlicerMorph (recomendada para colocar landmarks a mano) y
  CubicalRipser. No se copia su código.
- **Se descartan por ahora** las demás. Las que tienen licencia AGPL (giotto-tda) o están fuera de CRAN (Momocs) se
  descartan del todo.
