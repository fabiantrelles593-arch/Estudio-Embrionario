# Búsqueda de trabajos relacionados en Scopus (28 nov 2026)

> **Qué es:** la búsqueda en Scopus que pide `docs/SINTESIS_CERTIFICADO.md` §6, para el manuscrito
> `docs/manuscrito/MANUSCRIPT_MC_EN.md` y su versión LaTeX. Completa la de PubMed y OpenAlex
> (`docs/manuscrito/BUSQUEDA_PUBMED_2026-11-27.md`).
> **Estado:** consultas y regla de cribado **fijadas antes de ejecutar ninguna consulta** (§1–§2). **Scopus sigue sin
> ejecutarse**: no hubo acceso (§3). Las mismas consultas se ejecutaron en Europe PMC (desviación D1, §4; resultados en
> §3b) y añadieron 4 referencias al manuscrito.
>
> **Etiquetas:** [HV] verificado en la fuente · [HIP] hipótesis · [PROP] propuesta.

## 1. Regla fijada de antemano

- **Pregunta:** la misma que en la búsqueda de PubMed: (a) control de calidad por caso de segmentaciones
  automáticas, (b) incertidumbre como indicador de fiabilidad, en particular en ecografía, (c) prácticas de
  validación y preregistro en imagen médica con aprendizaje automático. Se añade (d): trabajos sobre segmentación en
  ecografía de alta frecuencia de embriones de ratón, el dominio de los datos.
- **Cribado:** resultados ordenados por relevancia. Se revisan por título los 50 primeros de cada consulta (todos si
  hay menos). Se lee el resumen de los que pueden servir de antecedente directo.
- **Inclusión:** un trabajo entra en el manuscrito solo si sirve de antecedente directo a una afirmación o la matiza,
  y si no repite lo que ya dice una referencia citada. Si un trabajo contradice una afirmación del manuscrito, se
  anota y se corrige el texto; no se omite.
- **Lo que no se hará:** cambiar las consultas tras ver los resultados. Si una consulta resulta mal formulada, se
  anota como desviación en §4 y se añade una consulta nueva, sin borrar la original.
- **Privacidad:** las consultas no contienen datos personales. No se descargan textos completos.

## 2. Consultas (sintaxis de búsqueda avanzada de Scopus)

| # | Consulta | Para la pregunta |
|---|---|---|
| S1 | `TITLE-ABS-KEY ( segmentation AND ( "quality control" OR "failure detection" OR "quality assessment" OR "quality estimation" ) AND ( uncertainty OR "without ground truth" ) ) AND PUBYEAR > 2017` | (a), (b) |
| S2 | `TITLE-ABS-KEY ( segmentation AND ultrasound AND ( "quality control" OR "quality assessment" OR "failure detection" OR uncertainty ) AND ( fetal OR fetus OR embryo* ) )` | (b) en ecografía prenatal |
| S3 | `TITLE-ABS-KEY ( segmentation AND ( reject* OR "selective prediction" OR "risk-coverage" OR conformal ) AND ( uncertainty OR quality ) ) AND PUBYEAR > 2017` | (a): reglas de decisión |
| S4 | `TITLE-ABS-KEY ( ( preregistration OR pre-registration OR "registered report" ) AND ( "machine learning" OR "deep learning" ) AND ( imaging OR "medical image" ) )` | (c) |
| S5 | `TITLE-ABS-KEY ( ( "high-frequency ultrasound" OR "micro-ultrasound" OR "ultrasound biomicroscopy" ) AND ( mouse OR murine ) AND embryo* AND segmentation )` | (d) |

## 3. Resultados

Pendiente. **Comprobación de acceso (28 nov 2026):** no se ha ejecutado ninguna consulta.

- **Scopus:** la búsqueda avanzada redirige a la página de inicio de sesión de Elsevier. La sesión disponible es la de
  la vista previa gratuita de Scopus, que muestra fichas de revistas pero no permite buscar documentos.
- **Web of Science:** la cuenta disponible da acceso al perfil de investigador. Las páginas de búsqueda de la Core
  Collection devuelven «This page doesn't exist» y la página de inicio redirige a la búsqueda de autores, lo que
  indica que la cuenta no tiene suscripción a la Core Collection [HIP].
- **Qué hace falta:** acceso institucional (inicio de sesión a través de la institución, red o VPN de una
  universidad suscrita, o la biblioteca). Las consultas de §2 se ejecutarán tal como están.
- **Segunda comprobación, tras iniciar sesión a través de la institución (28 nov 2026):** Scopus sigue mostrando la
  vista previa (solo búsqueda de autores y el enlace «Check access»), y la búsqueda avanzada vuelve a la portada. La
  cuenta institucional no da acceso a la búsqueda de documentos de Scopus desde este navegador [HIP: la institución
  no está suscrita, o el acceso solo funciona desde su red]. Web of Science tampoco cambió.

### 3b. Resultados en Europe PMC (desviación D1; 28 nov 2026)

Consultas ejecutadas con la API REST de Europe PMC, orden por relevancia (el predeterminado), 50 registros por página.
Las respuestas completas se guardaron fuera del repositorio; las consultas permiten repetirlas.

| # | Resultados | Títulos revisados | Resúmenes leídos | Incluidos |
|---|---|---|---|---|
| E1 | 46 | 46 | 8 | 1 |
| E2 | 16 | 16 | 1 | 0 |
| E3 | 66 | 50 | 5 | 3 |
| E4 | 124 | 50 | 0 | 0 (consulta mal formulada; ver D2) |
| E4b | 14 | 14 | 0 | 0 |
| E5 | 4 | 4 | 0 | 0 |

- **Cribado por título:** 166 títulos de E1–E5 y 14 de E4b; 14 resúmenes leídos. Muchos registros de E3 eran de radioterapia conformacional
  o de otros campos, recuperados por las palabras «conformal» y «rejection».
- **Incluidos (4) [HV: metadatos comprobados en PubMed el 28 nov 2026]:**

| Ref. | Trabajo | PMID | DOI | Para qué se cita |
|---|---|---|---|---|
| [8] | Bricout et al., Front Med Technol 2026;8:1918432 | 42846455 | 10.3389/fmedt.2026.1918432 | En un maniquí de ecografía, la incertidumbre de dropout se asoció débilmente con el rendimiento, y los indicadores sin referencia no detectaron máscaras erróneas pero no vacías. Refuerza el aviso de [6] |
| [16] | Green et al., J Imaging Inform Med 2026 (publicación anticipada) | 42625024 | 10.1007/s10278-026-02156-y | Clasificador que acepta, rechaza o manda rehacer segmentaciones antes de medir el volumen renal, entrenado con unas 9 500 exploraciones |
| [17] | Kabra et al., JACC Adv 2026;5(11 Pt 2):103333 | 42868969 | 10.1016/j.jacadv.2026.103333 | Estimación selectiva de la fracción de eyección: se retiran las estimaciones de entradas de riesgo, evaluado con riesgo-cobertura en 4 010 vídeos |
| [20] | Cosarinsky et al., IEEE Trans Med Imaging 2026;45(7):3545–3557 | 41915520 | 10.1109/TMI.2026.3679618 | Intervalos conformales para la estimación de calidad por clasificación inversa (amplía [3] y se relaciona con [19]) |

- **Leídos y no incluidos (10):** Lin et al. 2026 (PMID 41941100), Yan et al. 2026 (41561791), Zaman et al. 2023
  (37591161), Ng et al. 2023 (37015623), Kofler et al. 2021 (35035351), Jungo et al. 2020 (32322186), Roy et al.
  2019 (30926511), Elyassirad et al. 2025 (40610235), Gade et al. 2024 (39613981) y el preprint ATLAS de Tjondronegoro
  et al. 2026 (doi:10.21203/rs.3.rs-10833481/v1). Son pertinentes, pero repiten lo que ya dicen [3]–[5], [14], [18] y
  [19]. ATLAS fija de antemano una tolerancia biométrica en ecografía fetal, como nuestra regla; no se cita porque es
  un preprint sin revisión por pares, y conviene volver a buscarlo antes de enviar.
- **E5:** los 4 registros son del mismo grupo que [21] y [23] (uno es [21]). No añaden nada a la sección de datos.
- **¿Contradice algo al manuscrito?** No. Los incluidos amplían la sección de trabajos relacionados. La afirmación de
  que no encontramos reglas de evaluabilidad para la pregunta de separación sigue limitada a las fuentes revisadas.
- **Consecuencia en el texto:** [16] y [17] muestran que los clasificadores que deciden por caso se entrenan o validan
  con miles de casos revisados. Eso apoya el argumento del manuscrito: con pocos fallos, los umbrales no se pueden
  ajustar a los datos.
- **Renumeración:** antiguo → actual: [1]–[7] sin cambio; [8]–[14] → [9]–[15]; [15], [16] → [18], [19];
  [17]–[19] → [21]–[23].

## 4. Desviaciones

**D1 (28 nov 2026): las consultas se ejecutan en Europe PMC mientras no haya acceso a Scopus.** Registrada antes de
ejecutar ninguna consulta.

- **Motivo:** sin acceso a la búsqueda de documentos de Scopus ni a la Core Collection de Web of Science (§3).
- **Por qué Europe PMC:** es gratuita y tiene una API pública que hace la búsqueda reproducible. Indexa PubMed,
  PubMed Central y preprints (bioRxiv, medRxiv, arXiv, entre otros). **No sustituye a Scopus:** recoge peor las actas
  de congresos de ingeniería (IEEE, Springer LNCS). Ese hueco lo cubre solo en parte la búsqueda en OpenAlex
  (`BUSQUEDA_PUBMED_2026-11-27.md` §3c).
- **Traducción de las consultas** (misma lógica; `ABSTRACT:` en lugar de `TITLE-ABS-KEY`, porque Europe PMC no tiene
  un campo conjunto de título, resumen y palabras clave):

| # | Consulta en Europe PMC |
|---|---|
| E1 | `ABSTRACT:(segmentation AND ("quality control" OR "failure detection" OR "quality assessment" OR "quality estimation") AND (uncertainty OR "without ground truth")) AND PUB_YEAR:[2018 TO 2026]` |
| E2 | `ABSTRACT:(segmentation AND ultrasound AND ("quality control" OR "quality assessment" OR "failure detection" OR uncertainty) AND (fetal OR fetus OR embryo*))` |
| E3 | `ABSTRACT:(segmentation AND (reject* OR "selective prediction" OR "risk-coverage" OR conformal) AND (uncertainty OR quality)) AND PUB_YEAR:[2018 TO 2026]` |
| E4 | `ABSTRACT:((preregistration OR pre-registration OR "registered report") AND ("machine learning" OR "deep learning") AND (imaging OR "medical image"))` |
| E5 | `ABSTRACT:(("high-frequency ultrasound" OR "micro-ultrasound" OR "ultrasound biomicroscopy") AND (mouse OR murine) AND embryo* AND segmentation)` |

- **Cribado:** la misma regla de §1 (relevancia, 50 primeros títulos por consulta, resumen de los candidatos).
- **Lo que sigue pendiente:** las consultas S1–S5 en Scopus, si se consigue acceso.

**D2 (28 nov 2026): E4 estaba mal formulada; se añade E4b.** Registrada después de ver los resultados de E4 y antes de
ejecutar E4b.

- **Qué pasó:** Europe PMC separa `pre-registration` en dos palabras y busca «registration». Los 50 primeros resultados
  de E4 (124 en total) tratan de registro de imágenes, no de preregistro. Se conserva E4 tal como se ejecutó.
- **E4b:** `ABSTRACT:((preregistration OR preregistered OR "registered report") AND ("machine learning" OR "deep learning") AND (imaging OR "medical image"))`.
  Misma regla de cribado.
