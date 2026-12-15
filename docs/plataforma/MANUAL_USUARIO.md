# Manual de usuario del sitio GEOVIDA

Fase 8 del prompt maestro de reingeniería (13 dic 2026). Explica qué hay en `https://geovida.netlify.app` y cómo leer
lo que muestra. El sitio es de **investigación y educación**: no hace diagnóstico, cribado, evaluación clínica ni
selección de embriones, y ninguna de sus cifras es una medida clínica.

## 1. Antes de empezar

- No hace falta cuenta. El sitio no usa cookies propias, analítica ni formularios que envíen datos.
- Los archivos que se cargan en el laboratorio se procesan en su navegador y no salen de su dispositivo. Aun así,
  **no cargue ecografías ni imágenes de personas**: el laboratorio no está pensado para eso.
- Cada página funciona en ordenador, tableta y teléfono. El motor del laboratorio y del visor tarda unos segundos en
  cargarse la primera vez (descarga Pyodide, el intérprete de Python para el navegador).

## 2. Páginas

| Página | Qué contiene |
|---|---|
| Inicio (`/`) | Qué estudia el proyecto, accesos a las investigaciones y al laboratorio |
| Evidencia experimental (`/evidencia/`) | Catálogo de estudios con su estado y su tipo de evidencia |
| Ficha de estudio (`/estudio/`) | Cada estudio: pregunta, método, resultado, límite y documentos de origen |
| Laboratorio científico (`/laboratorio/`) | Ejecuta el motor real en el navegador (§4) |
| Visor de bioimágenes (`/visor/`) | Cortes de imágenes reales de embriones de ratón con su procedencia (§3) |
| Visor volumétrico 3D (`/volumen/`) | El volumen entero de los mismos especímenes, para girarlo, recortarlo y leer un vóxel (§3a) |
| Comparación estadística entre estadios (`/comparacion/`) | Laboratorio 4: 139 embriones de ratón de control por estadio, con intervalos de confianza (§5a) |
| Validación multiescala (`/multiescala/`) | Laboratorio 6: especímenes reales medidos con vóxeles ×1, ×2 y ×4, con el certificado a cada escala (§5d) |
| Modelos sintéticos de morfogénesis (`/morfogenesis/`) | Laboratorio 5: tres modelos matemáticos con parámetros editables (§5c) |
| Inventario de imágenes (`/inventario/`) | Cada archivo del proyecto con su estado, su licencia y su motivo (§5b) |
| Comparación entre estadios (`/estadios/`) | Las máscaras de la cápsula nasal de ratón de E12.5 a E18.5, medidas con el motor (§5) |
| Motor X · Fiabilidad (`/semaforo/`) | El certificado de fiabilidad y cuándo se abstiene |
| Motores 2D a 5D, topología, MORPHO-TRACE, métodos | Qué mide cada parte del motor y con qué fórmula |
| Desarrollo humano (`/atlas/`) | Recorrido por el desarrollo con modelos 3D; cada modelo dice si es de terceros (con su licencia) o conceptual |
| Recursos de datos (`/datos/`) | Conjuntos de datos usados, con licencia y estado |
| Reproducibilidad, registro de algoritmos | Cómo repetir cada resultado y qué función del código lo produce |
| Publicaciones, ciencia e impacto, fronteras, hoja de ruta | Documentación, contexto y planes |
| GeoVida AI (`/geovida-ai/`) | Buscador de la documentación que devuelve pasajes con su fuente. No usa un modelo de lenguaje |
| Planificador de análisis (`/planificador/`) | Tres preguntas (qué medir, con qué datos, si conoce la escala) y le dice qué página y operación usar, qué comprobar y qué límites tiene, o qué falta si el portal no lo hace. Debajo, resúmenes técnicos de los estudios por motor y por grupo, con su fuente |
| Legal, privacidad y gobernanza (`/legal/`) | Los borradores de los textos legales, marcados como tales: ninguno está en vigor |
| Acerca y equipo (`/acerca/`) | Autoría del proyecto |

## 3. Visor de bioimágenes

1. Elija un espécimen en la lista. Está agrupada por conjunto (Qiu 2021, MusMorph, Matula 2021, LAMA), y cada
   grupo dice su fuente, su tipo de dato y cuántos volúmenes tiene.
2. Elija el eje y mueva el corte con el deslizador o con las flechas del teclado sobre la imagen. El rótulo dice qué
   corte es del original: «3 de 16 (índice 56 del original)». Los cortes no se interpolan.
3. Ajuste la opacidad de las etiquetas, el zoom y, si el conjunto declara su vóxel, use la regla.
4. «Medir con el motor» mide la etiqueta elegida en ese corte con el motor de Python. El resultado dice que es una
   medida del motor sobre una segmentación del conjunto, no una anotación experta.
5. «Comparar con un umbral automático» (laboratorio de segmentación) aplica al corte uno de los segmentadores
   preregistrados del motor, Otsu u Otsu tras suavizado gaussiano, y lo compara con la segmentación manual del
   conjunto: Dice, IoU, HD95, ASSD, las dos áreas y el recuento de píxeles. «Ver diferencias» colorea el corte:
   verde donde coinciden, naranja lo que solo marcó el umbral y azul lo que solo marcó la referencia manual.
6. «Perfil 3D del espécimen» mide cada estructura en el volumen completo (cuerpo y ventrículos en Qiu 2021):
   volumen, superficie y números de Betti (β₀ componentes, β₁ túneles, β₂ cavidades) a la resolución nativa y
   engrosada ×2 y ×4. Cada medida dice si es fiable según la regla del perfil (τ = 10 %): volumen y superficie si
   cambian menos del 5 % al engrosar ×2; la topología si no cambia con la adyacencia ni al engrosar. Una medida no
   fiable se muestra con su valor y su motivo. El volumen mayor tarda unos 20 s.
7. «Fiabilidad técnica (laboratorio 7)» resume, para el espécimen elegido, qué responde el certificado del motor
   sobre una segmentación automática de su imagen: la luz del volumen y de la topología con cada uno de los tres
   segmentadores de H11, la misma luz **sin** la guardia de dominio, los dos índices de dominio frente al rango de
   calibración, el acuerdo con la máscara manual (si la hay), el primer cambio topológico de esa máscara al
   erosionarla o dilatarla y si la guardia de cadena aplica. Se calcula de antemano en Python
   (`scripts/build_fiabilidad.py`); el navegador solo lo muestra. Detalle en `LABORATORIO_7_FIABILIDAD.md`.

Lo que conviene saber:

- La ficha de cada espécimen da su licencia, su DOI, el espaciado y de dónde sale, y la huella de cada archivo
  original.
- Cada imagen se comprueba con su huella SHA-256 antes de dibujarse. Si no coincide, o si el archivo no está, el
  visor lo dice con su código (`huella_no_coincide`, `derivado_no_disponible`) y la ficha sigue visible.
- Matula 2021 y LAMA son **solo etiquetas**: la imagen original no se descargó y no se dibuja nada en su lugar.
- El atlas LAMA es un promedio de población, no un embrión concreto, y su archivo no declara el vóxel: el visor no da
  distancias en mm ni lo mide.
- H36 (*Tribolium*) aparece como lista de embriones sin imágenes, porque el estudio no usó imágenes.
- La comparación con un umbral solo está en Qiu 2021, el único conjunto con imagen y segmentación manual. La
  referencia es el cuerpo con los ventrículos incluidos. Los ventrículos solos no se comparan: son líquido oscuro y
  un umbral de tejido claro no los busca. MusMorph no se compara porque sus etiquetas se propagaron desde un atlas,
  y Matula y LAMA porque no tienen imagen. El visor dice el motivo en cada caso.
- «Abstención» en la ficha de fiabilidad es un resultado, no un error: el certificado no sabe responder fuera del
  dominio en que se calibró y lo dice. La imagen se muestra igual con cualquier resultado, y también si la ficha no
  carga. La ficha evalúa una medida técnica; no dice nada del embrión.
- Un acuerdo bajo con la referencia no es un fallo que haya que ocultar: muestra lo que un umbral global hace en una
  ecografía, donde la pared del útero también es clara. El umbral se aplica a la imagen de 8 bits con ventana, no a
  las intensidades originales.

## 3a. Visor volumétrico 3D

1. Elija un espécimen en el desplegable (los mismos 21 del visor de cortes). El enlace «Ver los cortes en el visor 2D»
   abre ese espécimen en `/visor/`.
2. Elija el modo:
   - **Máxima intensidad**: cada píxel muestra el vóxel más claro que atraviesa su rayo.
   - **Composición**: el gris se acumula como si fuera algo translúcido; «Densidad» regula cuánto tapa.
   - **Superficie de etiquetas**: la primera etiqueta visible que encuentra el rayo, sombreada. Es el único modo en
     Matula 2021 y LAMA, que solo tienen etiquetas.
3. «Ventana» elige qué grises se ven en los dos primeros modos. «Superponer las etiquetas» dibuja la superficie de las
   segmentaciones encima de la imagen, con la opacidad elegida.
4. En «Recorte por ejes y etiquetas visibles» puede cortar la caja por cada eje del arreglo y ocultar etiquetas.
5. Arrastre para girar, use la rueda para acercar, y los botones «Eje 0/1/2» para mirar a lo largo de cada eje.
   Con el teclado, sobre el volumen: flechas para girar, + y − para acercar y 0 para volver a la vista inicial.
6. Pulse sin arrastrar para leer el vóxel que decide ese píxel: su índice en el volumen y en el original, su
   posición en mm desde el vóxel (0, 0, 0), su gris y su etiqueta.

Lo que conviene saber:

- El volumen no es una imagen nueva. Es el original submuestreado por un paso entero (2 en casi todos los de Qiu,
  4 en MusMorph, de 7 a 13 en Matula y 6 en LAMA), sin interpolar, con la misma ventana de gris y las mismas
  etiquetas que los cortes. Al generarlo, el script compara vóxel a vóxel cada corte de las tiras del visor que cae
  en su rejilla.
- La textura se lee sin suavizar: cada vóxel dibujado es un vóxel publicado. Por eso el volumen se ve escalonado.
- La vista inicial mira a lo largo del eje 0 con la misma orientación que los cortes del visor (filas = eje 1 hacia
  abajo, columnas = eje 2 hacia la derecha). Los ejes son los del arreglo; no se nombran planos anatómicos.
- La barra de escala es exacta porque la proyección es ortográfica, y solo aparece si el conjunto declara su vóxel.
  El atlas LAMA no lo declara: se dibuja con vóxeles cúbicos, sin mm.
- El gris que se lee es el de la ventana de visualización (0–255), no una unidad física.
- Aquí no se mide nada. Las medidas están en el visor de cortes y en los laboratorios.
- Hace falta WebGL2. Si el navegador no lo ofrece, la página lo dice y la ficha sigue visible.

## 4. Laboratorio

El laboratorio ejecuta en su navegador el mismo motor de Python del repositorio. El botón «Ejecutar la prueba de
paridad» repite los casos fijos y compara cada número con el resultado de CPython (tolerancia relativa 10⁻⁶). Ofrece operaciones en 2D, 3D, 4D y 5D, y el certificado
de fiabilidad sobre fantomas sintéticos o sobre un archivo propio.

- Los **fantomas** son material computacional sintético, con verdad conocida. No son imágenes de embriones.
- Si una entrada no declara su escala, el motor se niega a medirla y lo dice. No inventa un vóxel.
- «Sus dos máscaras 2D: acuerdo» (laboratorio 2D) compara dos máscaras del mismo campo y del mismo tamaño en
  píxeles: A, la que se evalúa, y B, la referencia. Da Dice, IoU, HD95 y ASSD con `agreement.compare_masks`. Usted
  declara la escala y el origen de cada máscara; el motor no los comprueba ni alinea las imágenes. Si B no es una
  anotación manual, el resultado es acuerdo entre dos segmentaciones, no exactitud. Para verificar el registro hay
  que dar los dos archivos, en el mismo orden.
- «Sus dos máscaras 3D: acuerdo» (laboratorio 3D) hace lo mismo con dos volúmenes `.npy`, `.nrrd` o `.mha` sobre la
  misma rejilla: misma forma y mismo vóxel. El vóxel lo declara usted (`.npy`) o lo lee la cabecera; si las dos
  rejillas no coinciden, el motor se niega: no registra ni remuestrea. Elija la misma etiqueta para los dos o deje
  vacío para todo lo mayor que 0. Las distancias salen en mm y los volúmenes en mm³.
- Cada ejecución produce un registro con la entrada (su huella), los parámetros, el código (su huella), el resultado
  y su estado. Con el mismo archivo y los mismos parámetros, el resultado se repite.
- El certificado puede **abstenerse**. La abstención dice que esa medida no es fiable en esas condiciones; la imagen
  y el resultado siguen visibles.
- «Informe de investigación (13 apartados)» descarga un Markdown con identificación, pregunta, datos, procedimiento,
  fórmulas, variables, parámetros, resultados, datos de las gráficas, incertidumbre, limitaciones, referencias e
  información de reproducción. Lo escribe `geovida.report` a partir del registro, sin recalcular. Lo que el registro
  no tiene aparece como «no consta en el registro». Una abstención, una entrada rechazada o un error también dan
  informe, con su estado. Fuera del navegador: `python scripts/informe.py registro.json`.

## 5. Comparación entre estadios

Muestra, para cada estadio de E12.5 a E18.5, la máscara manual de la cápsula nasal de un embrión distinto por
estadio, medida por el motor. Las advertencias de la página son parte del resultado: es un diseño transversal con un
embrión por estadio, así que no permite estimar la variabilidad entre individuos, y la categoría anotada cambia
(condensaciones mesenquimatosas en E12.5 y E13.5, cartílago desde E14.5), así que parte de la diferencia puede
venir de la anotación y no de la biología.

## 5b. Inventario de imágenes

Lista cada archivo de imagen, máscara, landmarks o metadatos del proyecto, con su conjunto, formato, dimensiones,
licencia, huella y estado. Los totales de arriba salen del inventario: público, restringido, solo en local, solo en la
fuente, solo metadatos, no descargado, ausente, formato sin lector y huella por verificar. Las miniaturas son el corte
central de cada espécimen del visor y solo se muestran si su huella coincide; pulse una para abrirla en el visor. La
lista se filtra por estado y por conjunto y se busca por nombre. Que un archivo no sea público no es un fallo: la
columna «Motivo» dice por qué (licencia, decisión del autor, cegado de una anotación o volumen solo en local).

## 5a. Comparación estadística entre estadios (laboratorio 4)

`/comparacion/` muestra, por estadio de E10 a E14, cuatro medidas de 139 embriones de ratón de control de Qiu 2021:
volumen y superficie del cuerpo, volumen de los ventrículos y su cociente. Elija la medida con las pestañas.

- Cada punto es un embrión. Si un embrión se exploró varias veces, cuenta una vez.
- La raya horizontal es la mediana. La línea continua es su intervalo de confianza del 95 % remuestreando embriones;
  la discontinua, remuestreando fechas de adquisición, que pueden ser camadas. Sin ≥ 5 fechas no se calcula.
- Debajo hay una tabla con todas las cifras, la topología y la lista de lo que no entra y por qué.

Es una comparación entre embriones distintos, no el crecimiento de uno. No es una tabla de referencia clínica.

## 5d. Validación multiescala (laboratorio 6)

`/multiescala/` toma los 13 especímenes del visor que tienen imagen (7 de Qiu 2021 y 6 de MusMorph) y los mide otra
vez con vóxeles 2 y 4 veces más grandes (promedio de bloques). Elija el espécimen en el desplegable.

- El gráfico muestra cuánto cambia el volumen respecto a la escala inicial: líneas continuas para las máscaras,
  discontinuas para la imagen resegmentada por cada segmentador.
- La tabla de cada máscara da volumen, superficie y β₀, β₁, β₂ a cada escala, y si la topología sigue igual. En
  MusMorph la máscara es el embrión entero propagado desde un atlas: su topología es la del atlas.
- La tabla del certificado da, a cada escala y con cada segmentador, el volumen, la diferencia con la máscara manual
  (si la hay), las luces y qué índices caen fuera del dominio de calibración.
- Abajo, la deriva ×2 de las máscaras manuales de los 231 perfiles de Qiu 2021, por estadio.

Todo se calcula de antemano en Python (`scripts/build_multiescala.py`). La escala es una propiedad de la medición: un
vóxel más grande no es otro embrión ni otro estadio. Detalle en `LABORATORIO_6_MULTIESCALA.md`.

## 5c. Modelos sintéticos de morfogénesis (laboratorio 5)

Elija un modelo, cambie sus parámetros y pulse «Ejecutar con el motor»:
- **Flujo por curvatura:** un contorno que avanza según su curvatura.
- **Gray-Scott:** patrones de reacción-difusión.
- **Deformación por un campo:** una forma transformada por un campo de desplazamiento.

El motor de Python corre en su navegador. La primera vez tarda unos segundos en cargarse. La página muestra:
- fotogramas, cada uno con la etiqueta «MODELO SINTÉTICO · SIMULACIÓN» grabada en la imagen;
- curvas de área y de topología;
- una tabla que compara el resultado con la verdad analítica del modelo;
- el registro completo de la ejecución.

Las cifras están en unidades de rejilla. No son embriones ni medidas biológicas. Si un parámetro está fuera del
dominio del modelo, por ejemplo un paso de tiempo inestable, el motor se niega y dice por qué.

## 6. Cómo leer los estados de un estudio

| Estado | Significado |
|---|---|
| Resultado apoyado | La hipótesis primaria cumplió el criterio preregistrado |
| Resultado no apoyado | La hipótesis primaria no cumplió el criterio preregistrado |
| Resultado contrario a la hipótesis | Los datos apuntan en sentido opuesto a lo que se esperaba |
| No concluyente | El intervalo de confianza no permite decidir en ningún sentido |
| No interpretable | Se obtuvo un número, pero la regla fijada no permite leerlo (por ejemplo, dos reglas válidas discrepan) |
| No evaluable | No se cumplieron las condiciones para medir la hipótesis. No es lo mismo que «no apoyada»: no se apoya ni se refuta |
| Cerrado con resultados mixtos o limitaciones | Unas hipótesis se apoyaron y otras no, o el resultado tiene una limitación declarada que restringe su lectura |
| En curso | Preregistrado y en ejecución |
| Pendiente de datos | Diseñado, pero sin los datos (o la aprobación) necesarios |
| Archivado por decisión metodológica | Cerrado por el autor antes de medir, con el motivo escrito |
| Desarrollo o verificación completados | Auditoría, herramienta o nota metodológica sin hipótesis que apoyar o refutar |

Los resultados negativos y no evaluables se publican igual que los positivos. Ninguno se ha cambiado después de
medirse; los errores corregidos están en la fe de erratas (`docs/ERRATA.md`).

## 7. Citar y contactar

- Cita: `CITATION.cff` del repositorio.
- Correo del proyecto: exilyungeovida@gmail.com. También se pueden abrir incidencias en el repositorio de GitHub.
