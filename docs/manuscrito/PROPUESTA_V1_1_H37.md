# Propuesta para el manuscrito: incluir H37 (9 dic 2026)

> **Aplicada el 9 dic 2026 por decisión del autor** («Yes, add H37»): el texto de §2 está en
> `docs/manuscrito/tuson/manuscript_tuson.tex` v1.1-draft (sección III-H) y en `MANUSCRIPT_MC_EN.md` v1.1-en, con la
> frase de la conclusión de §3. La versión entera sigue pendiente de tu lectura y aprobación. No cambia ningún
> veredicto. Si el texto y `docs/h37/RESULTADOS_H37.md` no coinciden, manda el documento de resultados.

## 1. Qué estudios entran y cuáles no

| Estudio | ¿Al manuscrito? | Motivo |
|---|---|---|
| **H37** (`real2d` en HC18, rechazada) | **Sí, recomendado** | Es ecografía fetal humana, la misma base de datos (HC18) que la sección III-F. Además es un **resultado negativo preregistrado** en una revista de ultrasonidos: muestra que el protocolo publica también lo que falla, que es una de las tesis del artículo |
| H36 (σ_s en *Tribolium*) | No | No es ecografía. Cabe en un trabajo futuro sobre modelado 4D |
| H32–H35 | No | H32 y H35 no fueron evaluables y H33–H34 son micro-TC de ratón. Ya están en el repositorio |

**Coste en páginas:** unas 10 líneas a doble columna. La v1.0 ocupa 7 de las 14 páginas gratuitas, así que hay
espacio de sobra.

## 2. Texto propuesto (inglés, listo para pegar)

Va al final de la sección III-G (`\label{sec:exG}`), antes de la sección `Conclusion`. No añade figuras, tablas
ni referencias nuevas: HC18 ya se cita como `\cite{heuvel2018}`.

```latex
\subsection{A Preregistered Negative Result on the Classical Pipeline}\label{sec:exH}
The same protocol was applied to the project's classical 2-D measurement chain (smoothed Otsu thresholding and
maximum Feret length, without learning), which had been tested only in simulation and on a single real image. On
999 HC18 images, with the declared pixel size and a region of interest centred on the reference ellipse with a
15\% margin, the hypothesis was a median absolute error of at most 5\% of the reference length
\repo{docs/h37/RESULTADOS_H37.md}. The median error was 11.2\% (CI 10.6--12.3\%), so the hypothesis was rejected.
In the preregistered sensitivity analyses the mean signed error moved from $-7.0\%$ to $+16.5\%$ as the margin
went from 5\% to 30\%: the segmentation absorbs bright tissue that is not skull. Removing the blur resampling
step left the median error almost unchanged (11.0\%).

\emph{Lesson (step 10):} the negative result is reported with the same weight as the positive ones, and it changes
what the software may claim: the classical chain never returns a green flag on real images.
```

> «Step 10» es el paso «Report three states» de la sección II (comprobado el 9 dic en la v1.0-draft). La segmentación
> (`smoothed_otsu`) y la medida (Feret máximo) son las de `src/geovida/real2d.py`.

## 3. Si lo apruebas, qué haría yo

1. Pegar el texto en `manuscript_tuson.tex` y en `MANUSCRIPT_MC_EN.md`, y pasar la cabecera a **v1.1-draft**.
2. Añadir una frase a la conclusión: «The protocol also reports a negative result on the classical pipeline.»
3. Cambiar el resumen solo si tú quieres; hoy no hace falta.
4. Compilar en local con la plantilla (la carpeta `data/private/envio_T-USON/` compila sola), revisar el PDF página
   a página y apuntarlo en `docs/manuscrito/LISTA_ENVIO_T-USON.md`.
5. Contrastar cada cifra con `results/h37/results.json` y con la guía para revisores
   (`docs/REVIEWERS_GUIDE_EN.md`, añadir la fila de H37).

Nada de esto envía el manuscrito: el envío sigue siendo tuyo.
