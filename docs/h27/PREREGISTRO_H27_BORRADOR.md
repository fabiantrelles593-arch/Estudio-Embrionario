# Preregistro H27 (borrador base): el protocolo de luz por caso en ecografía 2D humana (HC18)

> **Estado:** borrador base del 29 nov 2026, escrito **antes de descargar ninguna imagen**. No es el preregistro final.
> El final se fijará antes de entrenar la red, tras la puerta G0. Todo lo que cambie entre este borrador y el final se
> anotará en «Desviaciones» con su fecha.
> **Base de datos y ética:** `docs/adr/ADR-006-datos-humanos-publicos.md`. Las imágenes no entran en el repositorio.
> **Solo investigación metodológica; no es una herramienta clínica.**
>
> Etiquetas: [HV] verificado · [EI] evidencia indirecta · [HIP] hipótesis · [PROP] propuesta · [PV] pendiente.

## 1. Pregunta

¿Funciona el protocolo del manuscrito (tolerancia fijada, regla derivada, guardia, puertas, congelado con huella y
prueba única) cuando cambian a la vez la **especie** (humana en lugar de ratón), la **modalidad** (2D en lugar de 3D),
la **estructura** (cabeza fetal), el **equipo** (GE Voluson E8 y 730) y la **medida** (circunferencia cefálica en lugar
de volumen)?

Es la respuesta al límite principal del manuscrito: un solo conjunto, una sola especie y un solo equipo. No es una
replicación directa (esa es H26): es una **transferencia del protocolo**.

## 2. Datos [HV salvo donde se indica]

- **HC18**, entrenamiento: 999 imágenes de 800 × 540 px con la elipse de referencia dibujada por un ecografista
  experimentado, y un CSV con el tamaño de píxel (mm) y la circunferencia cefálica (HC, mm) de cada imagen. Zenodo
  10.5281/zenodo.1327317, CC BY 4.0. van den Heuvel et al., *PLoS One* 2018, DOI 10.1371/journal.pone.0200412.
- La prueba oficial de HC18 (335 imágenes) **no se usa**: no trae referencia pública.
- **Unidad de muestreo:** la exploración ecográfica. Los autores asignaron todas las imágenes de una exploración al
  mismo conjunto. Se supone que los archivos con el mismo número inicial (por ejemplo `010_HC.png` y `010_2HC.png`)
  son de la misma exploración **[PV: se comprueba en G0 con los nombres de archivo]**. Toda partición, todo bootstrap y
  todo recuento «por sujeto» se hacen por ese grupo.

## 3. Partición (antes de ver ninguna imagen)

Por grupo de exploración, con la semilla 20261130: **60 % ajuste, 20 % calibración y 20 % prueba sellada**. Se
estratifica por terciles de la HC de referencia del CSV, que sirve como aproximación al trimestre (el CSV no trae la
edad gestacional). La partición se escribe en `results/h27/reparto.json` con su SHA-256 antes de entrenar.

## 4. Instrumento

- **Red [PROP, se fija en el preregistro final]:** U-Net 2D pequeña, entrenada solo con el 60 % de ajuste para
  segmentar la cabeza: la máscara de referencia es la elipse de la anotación, rellenada. La imagen se reduce a 256 px
  de ancho, conservando la proporción, y se entrena con volteo horizontal como aumento de datos, como los autores de
  HC18. Arquitectura, épocas y semilla quedan escritas en el código antes de abrir la calibración. CPU (torch, ya en
  `dev`).
- **Medida:** se umbraliza la probabilidad a 0,5, se toma el componente mayor y se rellenan los huecos. Se ajusta una
  elipse por mínimos cuadrados al contorno, en coordenadas de la imagen original. La HC es el perímetro de la elipse
  (aproximación de Ramanujan) por el tamaño de píxel.
- **Referencia:** la HC del CSV (ecografista).
- **Tolerancia:** **τ = 5 %** del error relativo de la HC. Un caso **falla** si |HC medida − HC referencia| /
  HC referencia > 5 %.
  *Por qué 5 % [EI]:*
  - los límites de acuerdo interobservador de la HC rondan ±4,9 % según la búsqueda del 9 nov 2026
    (`DATOS_REALES_Y_ETICA.md` §6, sin verificar en la fuente primaria);
  - en HC18, un segundo observador difirió del ecografista 3,4 ± 2,8 mm en el segundo trimestre, con HC del orden de
    170 mm (artículo original, tabla 4), lo que da un 95 % del orden del 5 %.

  Exigir a la red más que el desacuerdo entre dos personas no tendría sentido.

## 5. Regla de la luz (derivada de τ, sin ajustar)

Dos señales que no necesitan la referencia:

- **s_flip:** amplitud relativa de la HC entre las 4 versiones volteadas de la imagen (original, horizontal, vertical
  y ambas), deshechos los volteos: (máx − mín) / mediana.
- **s_fit:** cuánto se aparta la máscara de una elipse: 1 − IoU entre la máscara y su elipse ajustada rellena. Una
  cabeza bien segmentada es casi elíptica; una máscara que se sale hacia la pared uterina o que cubre solo media cabeza
  no lo es.
  *Relación con τ [EI]:* si el borde se desplaza Δr de forma uniforme, 1 − IoU ≈ 2Δr/r, mientras que el perímetro
  cambia Δr/r. Así, s_fit ≤ τ corresponde a un efecto en la HC del orden de τ/2.

| Luz | Condición (con τ = 0,05) |
|---|---|
| Verde | dentro del dominio **y** s_flip ≤ 0,025 (τ/2) **y** s_fit ≤ 0,05 (τ) |
| Roja | s_flip > 0,10 (2τ) **o** s_fit > 0,15 (3τ) |
| Amarilla | el resto |

Son las mismas proporciones de τ que en H20, con la segunda señal adaptada a 2D (en H20 era el desacuerdo entre dos
etapas de la red).

## 6. Guardia de dominio

Índices calculables en cualquier imagen, sea cual sea el signo del contraste (lección de H24 y H25):

- tamaño de píxel;
- contraste absoluto entre el interior de la máscara y un anillo exterior de 5 mm, dividido por la desviación típica
  del anillo;
- intensidad media del abanico ecográfico.

La envolvente son los percentiles 1–99 % del conjunto de ajuste. Fuera de ella, nunca hay luz verde.

## 7. Puertas

- **G0 (viabilidad, en 20 imágenes de ajuste):**
  - se comprueba que los nombres permiten agrupar por exploración (§2);
  - la HC calculada con nuestra elipse sobre la **anotación de referencia** coincide con la del CSV, con diferencia
    relativa mediana ≤ 1 % y máxima ≤ 3 %. Esto comprueba que la medida reproduce la de los autores;
  - los índices de la guardia son calculables en ≥ 95 % de las imágenes;
  - el tiempo es ≤ 10 s por imagen en CPU.
- **Puerta C (calibración):** al menos 10 verdes, y como mucho el 10 % de ellas fallan. Si falla, **la prueba no se
  abre** y hace falta un preregistro nuevo.
- **Congelado:** umbrales, envolvente, partición y huellas SHA-256 de la red en un archivo cuya SHA-256 se anota en el
  preregistro final antes de abrir la prueba. El comando de prueba se niega a correr si algo no coincide.
- **Prueba única:** se abre una vez y queda **usada**.

## 8. Hipótesis y criterios

- **Primaria, H27b:** entre los casos de prueba con luz verde (con guardia), fracción con |error| > 5 %. IC 95 % por
  bootstrap de grupos de exploración (2000 réplicas, semilla 20261130).
  - *Apoyada* si la estimación es ≤ 10 %.
  - *No apoyada* si el límite inferior supera el 10 %.
  - *No concluyente* en otro caso.
  - **Evaluable** con ≥ 20 verdes en ≥ 15 grupos.
- **Secundarias (descriptivas):**
  - **H27a:** cobertura, es decir, fracción de casos en verde.
  - **H27c:** acuerdo de la red: |error| mediano, fracción de casos a ≤ 5 % y Dice con la elipse de referencia,
    también por tercil de HC.
  - **H27d (separación):** con las reglas S-1 a S-3 del manuscrito. Es evaluable solo con ≥ 5 verdes, ≥ 5 no
    verdes, ≥ 10 fallos en total y ≥ 1 en cada grupo. Bootstrap por grupo de exploración.

Un valor no calculable es «no evaluable», nunca «no apoyada».

## 9. Predicciones escritas de antemano

| Predicción | Probabilidad |
|---|---|
| Pasa G0 | 85 % |
| Pasa la puerta C | 55 % |
| H27b evaluable, dado que se abre la prueba | 75 % |
| H27b apoyada, dado que es evaluable | 60 % |
| H27c: ≥ 80 % de los casos de prueba a ≤ 5 % | 55 % |
| H27d evaluable (≥ 10 fallos en la prueba) | 50 % |

*Por qué estas cifras [HIP]:*

- La prueba tendrá unas 200 imágenes, muchas más que las 44 de H20, así que H27b y H27d tienen más opciones de ser
  evaluables.
- El primer trimestre, en el que el cráneo apenas se ve, es donde la red de los autores fallaba más. Ahí estarán la
  mayoría de los fallos.
- Los volteos no ven un error que la red repita igual en las cuatro entradas.

## 10. Qué significará cada resultado (antes de verlo)

- **H27b apoyada y H27d evaluable con separación:** el protocolo y la regla se transfieren a humano y 2D, y la luz
  aporta información. Es el resultado que más reforzaría el manuscrito; iría como trabajo aparte o como revisión, sin
  tocar el manuscrito enviado.
- **H27b apoyada y H27d no evaluable o no concluyente:** el mismo patrón que en ratón. La luz verde es segura, pero
  separar aciertos de fallos necesita más fallos.
- **Puerta C fallida:** el protocolo funcionó: paró una luz que no estaba lista sin gastar la prueba.
- **G0 fallida en la medida de referencia:** se revisa nuestra forma de medir la elipse antes de nada más; no es un
  resultado sobre la luz.

## 11. Lo que queda por fijar antes del preregistro final

1. Autorización del autor para descargar `training_set.zip` (126,8 MB) y `training_set_pixel_size_and_HC.csv` desde
   Zenodo.
2. Comprobar las sumas md5 de Zenodo y anotarlas.
3. G0: agrupamiento por exploración, medida de referencia e índices de la guardia.
4. Fijar en el código la arquitectura, las épocas y la semilla de la red, y escribir el preregistro final.

## Desviaciones

Ninguna todavía.
