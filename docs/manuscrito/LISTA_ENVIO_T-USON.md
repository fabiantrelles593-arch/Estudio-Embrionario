# Lista para el envío a IEEE Transactions on Ultrasonics (29 nov 2026)

> **Objetivo del autor:** dejar el manuscrito listo para enviar el **martes 1 de diciembre de 2026**.
> **Quién envía:** el autor, desde el IEEE Author Portal (`https://ieee.atyponrex.com/journal/tuson-ieee`) con su
> cuenta del IEEE. Desde el 29 nov 2026 consta que ScholarOne ya no recibe manuscritos nuevos de esta revista. Claude no envía nada ni rellena formularios en nombre del
> autor.
> **Qué es este documento:** lo que ya está hecho, lo que solo puede aportar el autor y los pasos del envío. Las normas
> de la revista se leyeron el 26 nov 2026 (`docs/manuscrito/NOTAS_ENVIO_T-USON.md`) y conviene volver a mirarlas el día
> del envío.

> **9 dic 2026 — aprobada por el autor.** El autor aprobó por escrito la v1.1-draft y la biografía y confirmó el
> correo del proyecto (exilyungeovida@gmail.com) con el visto bueno de un adulto responsable. El correo ya está en el
> `.tex` y en la carta. Fecha de envío fijada por el autor el mismo día: **December 9, 2026**, en el `.tex` y en la
> carta; ya no queda ningún campo **[TO BE COMPLETED]** en el `.tex`. Falta foto o «sin foto» y el envío por el IEEE
> Author Portal, que hace el autor. Si el envío se retrasa, hay que cambiar la fecha y recompilar.
>
> **Actualización del 9 dic 2026 — versión v1.1-draft.** Por decisión del autor del 9 dic se añade la sección III-H
> (H37: resultado negativo preregistrado de la cadena clásica 2D en HC18) y una frase en la conclusión
> (`docs/manuscrito/PROPUESTA_V1_1_H37.md`). No cambian el resumen, los Highlights, las figuras ni las referencias.
> Compila sin errores con Tectonic y sigue en **7 de 14 páginas**. Comprobado por extracción de texto que la sección
> y la frase salen en el PDF (págs. 5–6); la revisión visual página a página queda para el autor. Fila III-H
> añadida en `docs/REVIEWERS_GUIDE_EN.md`; `MANUSCRIPT_MC_EN.md` sincronizado (v1.1-en). PDF solo en local:
> `data/private/envio_T-USON/manuscript_tuson_v1.1-draft.pdf` (también `manuscript_tuson.pdf`), con las fuentes y
> el zip de la carpeta actualizados.
>
> **Actualización del 5 dic 2026 — versión v1.0-draft del `.tex`.** El envío no se hizo el 1 dic (falta el correo del
> proyecto). La v1.0 añade los estudios con ecografía humana pública: H27 y H28 en una sección III-F nueva (traslado y
> réplica externa, donde la luz por fin separa aciertos de fallos) y H29–H31 en III-G (pruebas fuera de propósito y la
> lección del comparador, ítem P de la lista). También cambian el título, el resumen (248 palabras), el segundo
> Highlight, la discusión y las declaraciones de datos y de ética. Cada cifra está comprobada contra su documento de
> resultados y figura en `docs/REVIEWERS_GUIDE_EN.md`. **El autor debe revisar esta versión** y, si prefiere la v0.9
> (solo ratón), recuperarla del historial de git. Pendientes que cambian: la fecha de envío vuelve a
> **[TO BE COMPLETED]**. **Compilado el 5 dic 2026** con Tectonic 0.17.0 (el mismo del 29 nov): sin errores, sin
> referencias ni citas sin resolver, **7 páginas** de 14 gratuitas. Los avisos de cajas desbordadas en el bloque del
> título salen igual al compilar la v0.9, así que vienen de la plantilla y no de la v1.0. El PDF está solo en local
> (`data/private/envio_T-USON/manuscript_tuson_v1.0-draft.pdf`); Claude no pudo mirarlo página a página, así que la
> revisión visual queda para el autor. `MANUSCRIPT_MC_EN.md` quedó sincronizado con la v1.0 el mismo 5 dic (v1.0-en).

> **Revisión página a página del 6 dic 2026 (Claude, con pypdfium2 instalado fuera del proyecto con permiso del
> autor).** Se miraron las 7 páginas como imagen. Dos correcciones:
> 1. El **resumen gráfico** seguía siendo el de la v0.9 y decía «mouse embryos… No human or clinical data», en
>    contra del título y del resumen de la v1.0. `scripts/figure_manuscript.py` lo dibuja ahora con el resultado
>    humano de H28 (36 de 824 verdes fallaron; con 50 fallos, la luz separa) y el pie «Public datasets only… No new
>    data collected; not a diagnostic tool». Se regeneraron las dos versiones (660 × 295 y 1980 × 885 px).
> 2. En la **biografía** faltaba la coma tras el nombre («Ugarte Trelles, known as…»).
>
> Recompilado: sigue sin errores ni referencias sin resolver, 7 páginas. El PDF nuevo sustituye al del 5 dic en
> `data/private/envio_T-USON/manuscript_tuson_v1.0-draft.pdf` (el anterior queda como `…_2026-12-05.pdf`). Lo demás
> (tablas, figuras, referencias, cifras de la Tabla III: 824 + 80 + 11 = 915) se vio correcto. **Esto no sustituye a la
> lectura del autor**, que debe aprobar el texto y la biografía.

## 1. Lo que ya está hecho

| Elemento | Dónde | Estado |
|---|---|---|
| Manuscrito en la plantilla de T-USON | `docs/manuscrito/tuson/manuscript_tuson.tex` | v1.0-draft: compila sin errores; 7 páginas de 14 gratuitas (5 dic 2026; la v0.9 tenía 6) |
| Versión de trabajo en Markdown | `docs/manuscrito/MANUSCRIPT_MC_EN.md` | Sincronizada con el `.tex` v1.0-draft el 5 dic 2026 (v1.0-en) |
| Resumen (150–250 palabras) y 3 Highlights (≤ 200 caracteres) | En el `.tex` | v1.0: 248 palabras; 165, 161 y 166 caracteres (recontados el 6 dic 2026) |
| Figuras y resumen gráfico | `docs/figures/` (generados por `scripts/figure_manuscript.py`; no están en el repositorio) | Hechos: 660 × 295 px para la web y 1980 × 885 px para la plantilla |
| Referencias | En el `.tex` | v1.0: 27 más el repositorio (28 entradas), estilo IEEE, cada una comprobada en PubMed, Crossref o PMLR; las 4 nuevas de la v1.0 ([25]–[28], ecografía humana) el 5 dic 2026 |
| Cifras de los ejemplos | Secciones III y IV | Comprobadas el 29 nov 2026 contra los documentos de resultados H11, H12R, H19, H20, H23, H24, H25 y el estudio de tamaño muestral; las de III-F y III-G, contra H27–H31, el 5 dic 2026 |
| Búsqueda bibliográfica | `BUSQUEDA_PUBMED_2026-11-27.md`, `BUSQUEDA_SCOPUS_2026-11-28.md` | PubMed, OpenAlex y Europe PMC. Scopus y Web of Science no se pudieron usar |
| Declaraciones de ética, datos y uso de IA | En el `.tex` | Hechas |
| Carta de presentación | `docs/manuscrito/COVER_LETTER_T-USON.md` | Borrador con campos por completar |
| Pruebas automáticas del código | GitHub Actions | En verde hasta el 1 dic 2026; en rojo del 4 al 6 dic por dos fallos ajenos al manuscrito (un archivo del portal sin subir y una prueba que solo fallaba en Linux); otra vez en verde desde f622349 (6 dic 2026) |

## 2. Lo que solo puede aportar el autor (antes del martes)

Cada campo aparece en el `.tex` como **[TO BE COMPLETED by the author: …]**. Ninguno se ha inventado.

1. ~~**Autores**~~: **hecho (29 nov 2026).** El artículo tiene un solo autor, Benjamín F. Ugarte Trelles (conocido
   como Fabián Trelles). Las normas de autoría del IEEE exigen una contribución sustancial al
   trabajo. Por decisión del autor, Frank Huanacuni y Darío Alata no figuran como autores y se les agradece el apoyo en
   el apartado Acknowledgment. Los dos están de acuerdo en aparecer ahí (lo confirmó el autor el 29 nov 2026).
2. **Afiliación, dirección y correo**: afiliación **hecha (29 nov 2026)**: Independent Researcher, Cusco, Perú.
   **Correo pendiente (4 dic 2026):** el 1 dic el autor decidió no publicar su correo personal. Se quitó del `.tex`,
   de la carta y de esta lista. Falta el correo propio del proyecto, con visto bueno de un adulto responsable.
3. ~~**Financiación**~~: **hecho (29 nov 2026).** No hace falta tener financiación; la revista solo pide declararla.
   El autor no ha indicado ninguna fuente, así que el `.tex` y la carta dicen «This work received no external funding.». Si alguna
   institución o beca pagó parte del trabajo (aunque sea con equipos o tiempo), hay que nombrarla en su lugar.
4. ~~**Conflictos de interés**~~: **hecho (29 nov 2026).** El autor indicó que no tiene; el `.tex` y la carta dicen
   «The author declares no competing interests.». Si al final hay más de un autor, pasar la frase a plural («The
   authors declare…») y confirmar que ninguno tiene conflictos.
5. **Biografía y foto:** la biografía está **hecha (29 nov 2026)**: la redactó Claude con la información que dio el
   autor, y el autor debe revisarla. Falta la foto, que la revista permite entregar al final.
5b. **Formularios legales:** al enviar, el portal pide aceptar sus condiciones, y si el artículo se acepta, el IEEE
   pide firmar un acuerdo de derechos de autor. Ver la nota de `data/private/envio_T-USON/LEEME.md`.
6. ~~**Dirección del repositorio**~~: **hecho (29 nov 2026).** Por decisión del autor se cita el enlace a la rama de
   trabajo (`https://github.com/fabiantrelles593-arch/Estudio-Embrionario/tree/geovida/v0.1-desde-cero`), en la
   referencia [24] y en la carta. Hay que tener en cuenta que la rama puede cambiar después del envío. Si la revista
   pide una versión fija, se puede crear una versión etiquetada más adelante, siempre con autorización del autor.
7. **Fecha de envío: pendiente otra vez (5 dic 2026).** El 29 nov se puso «December 1, 2026», pero el envío no se hizo;
   en la v1.0 el `.tex` y la carta vuelven a decir **[TO BE COMPLETED]**. Cuando el autor la fije, se escribe y se
   vuelve a compilar.
7b. **Modalidad de publicación:** **tradicional, sin cargo** (decisión del autor, 29 nov 2026). No elegir el acceso
   abierto, que cuesta 2195 USD.
8. **Revisores sugeridos u opuestos**, si el portal los pide. Se pueden dejar en blanco.
9. **Confirmar** que el trabajo no está enviado a otra revista y que el autor asume la responsabilidad del texto
   escrito con ayuda de IA (carta, apartado «Declarations»).

## 3. Recomendado, pero no imprescindible para el martes

- **Revisión del inglés** por un hablante nativo o un servicio profesional. La revista puede devolver sin revisar un
  texto mal escrito. El 29 nov 2026 se hizo una revisión de estilo (párrafos de trabajos relacionados), pero no
  sustituye a una revisión humana.
- **Un revisor externo** que lea el manuscrito antes del envío (`docs/SINTESIS_CERTIFICADO.md` §6). Si no da tiempo,
  conviene saber que el texto no ha tenido revisión científica humana; el apartado de agradecimientos lo dice.
- **Búsqueda en Scopus o Web of Science**, si se consigue acceso institucional. Las consultas ya están escritas
  (`BUSQUEDA_SCOPUS_2026-11-28.md` §2).

## 4. Riesgo que conviene tener presente

La revista rechaza sin revisión los trabajos que considera de «alcance modesto», y entonces no admite reenviar una
versión revisada (`NOTAS_ENVIO_T-USON.md` §2). El manuscrito se presenta como Methods and Concepts para reducir ese
riesgo, pero no lo elimina: un conjunto de datos, un equipo, 44 casos de prueba y la separación sin demostrar. Enviar
el martes es decisión del autor.

## 5. Pasos del envío (los hace el autor)

1. Rellenar los campos de §2 en el `.tex` (o pasárselos a Claude para que los escriba).
2. Generar las figuras: `python scripts/figure_manuscript.py` desde la raíz del repositorio.
3. Compilar: copiar `IEEEtran.cls` y `TUSON.sty` de la plantilla junto al `.tex` y ejecutar
   `tectonic manuscript_tuson.tex` en `docs/manuscrito/tuson/`.
4. Revisar el PDF entero, página a página.
5. Entrar en el IEEE Author Portal (`https://ieee.atyponrex.com/journal/tuson-ieee`) con una cuenta del IEEE y elegir
   el tipo **Methods and Concepts**.
6. Subir el PDF, las fuentes LaTeX y las figuras, el resumen gráfico de 660 × 295 px y la carta.
7. Rellenar en el formulario la financiación, los conflictos de interés y los autores. Elegir la publicación
   tradicional, sin acceso abierto de pago.
8. Revisar la prueba (proof) que genera el portal antes de confirmar el envío.

La guía detallada, con los textos para copiar y pegar, está solo en local:
`data/private/envio_T-USON/GUIA_ENVIO_PASO_A_PASO.md`.

## 6. Qué no hacer

- No subir datos de pacientes (no hay) ni redistribuir el conjunto de datos de IEEE DataPort.
- No subir `TUSON.sty` al repositorio público: la plantilla no declara licencia.
- No cambiar cifras del manuscrito sin cambiar antes el documento de resultados del que salen.
