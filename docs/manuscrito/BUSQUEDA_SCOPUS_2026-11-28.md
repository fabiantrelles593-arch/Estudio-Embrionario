# Búsqueda de trabajos relacionados en Scopus (28 nov 2026)

> **Qué es:** la búsqueda en Scopus que pide `docs/SINTESIS_CERTIFICADO.md` §6, para el manuscrito
> `docs/manuscrito/MANUSCRIPT_MC_EN.md` y su versión LaTeX. Completa la de PubMed y OpenAlex
> (`docs/manuscrito/BUSQUEDA_PUBMED_2026-11-27.md`).
> **Estado:** consultas y regla de cribado **fijadas antes de ejecutar ninguna consulta** (§1–§2). Resultados en §3,
> pendientes: el acceso a Scopus necesita que el autor inicie sesión con su cuenta institucional.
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
