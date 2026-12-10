# Preregistro H33 (BORRADOR): ¿anticipa la deriva entre escalas el error de una máscara experta engrosada? (línea A)

> **Estado: APROBADO por el autor el 7 dic 2026, tal como estaba escrito, con la descarga de A-2** («Apruebo y
> descarga»). Este estado se sube a GitHub antes de descargar nada.
> *(Texto original del estado: «BORRADOR, 7 dic 2026. Sin aprobar.»)* No se ha descargado nada: los datos de §4 se leyeron en la página
> pública de GigaDB y en el registro de DataCite. Para pasar a definitivo hacen falta la aprobación del autor, tal como
> esté escrito o con cambios, y las decisiones de §10. Orden después de aprobar: descarga de las máscaras (30,5 MB, sin
> las imágenes) → G0 → código y pruebas con G1 → huella del código anotada aquí → subida a GitHub → medida única.
> **Solo investigación metodológica** sobre la medición. No es biología del desarrollo ni tiene uso clínico.

## 1. De dónde viene

- **ADR-007 (aceptada el 30 nov):** 5D = 𝓜(x, y, z, t, s), con s la escala de medición. El prototipo existe
  (`src/geovida/scaleaxis.py`), pero la única evidencia es simulada (H10d, `docs/RESULTADOS_V04.md`).
- **Auditoría v4 §8 (aprobada el 30 nov):** la línea A es la secundaria 1. Su vacío es que nunca se ha comprobado,
  frente a una segmentación experta real, que la deriva entre escalas prediga el error. La falsación propuesta es que la
  deriva no separe medidas con error alto y bajo mejor que el azar, con el tamaño relativo al vóxel como comparador.
- **H32 (5 dic):** cerrado como no evaluable por diseño; no queda ningún conjunto humano público sin usar para la
  línea D. La línea A no depende de esa falta de datos.
- **El dato:** Matula et al. 2021 publican máscaras manuales de la cápsula nasal cartilaginosa de 7 cabezas de ratón
  (E12.5–E18.5) en μCT, con licencia CC0 (§4). Es la única segmentación experta 3D con licencia libre que el proyecto
  tiene identificada (`docs/estado_del_arte/FICHAS_REFERENTES.md` §7).

## 2. Pregunta e hipótesis

**Pregunta.** Si la cápsula nasal se hubiera medido con un vóxel k₀ veces mayor, ¿la deriva que se puede observar a esa
resolución (de k₀ a 2k₀) anticipa el error que esa máscara tiene frente a la máscara experta nativa, que en la práctica
no se tendría?

Es la lógica del Grid Convergence Index (Roache 1994): solo se puede engrosar, así que la deriva hacia más grueso es la
única señal disponible.

- **H33a (primaria):** en ventanas de la cápsula nasal, la deriva de volumen D = |ln(V_2k₀ / V_k₀)| separa las ventanas
  con error alto de las de error bajo. Medida: AUC. **Apoyada** si el límite inferior del IC 95 % es > 0,5.
- **H33b (comparador):** la deriva aporta algo sobre el tamaño relativo al vóxel. Medida: AUC(D) − AUC(T), con
  T = d_mean / h a la escala k₀ (la variable del semáforo de volumen, `d_over_hgeo`, con signo invertido: menos
  profundidad, más riesgo). **Apoyada** si el límite inferior del IC 95 % de la diferencia es > 0.
- **H33c (topología):** que el triple de Betti coincida entre k₀ y 2k₀ anticipa que coincida con el nativo. Medida:
  valor predictivo de «coincide» frente a la tasa base. **Apoyada** si el límite inferior del IC 95 % de
  P(coincide con el nativo | coincide entre k₀ y 2k₀) − P(coincide con el nativo) es > 0.

## 3. Qué se mide

Todo queda fijado antes de descargar.

| Elemento | Definición |
|---|---|
| Máscara de referencia | Máscara manual de la cápsula nasal a su vóxel nativo (k = 1), binarizada como > 0 |
| Engrosamiento | `scaleaxis.block_mean` repetido y umbral 0,5, como en `mask_scale_profile` (ADR-007). k₀ = 2 (primaria) y k₀ = 4 (secundaria) |
| Ventana | Cubo de 64 vóxeles nativos de lado, en rejilla fija y sin solapamiento, alineada con los bloques de 8 (k = 8 es la escala más gruesa usada). Entra si la máscara nativa ocupa entre el 1 % y el 99 % de la ventana, es decir, si contiene frontera |
| Error de volumen | E = \|ln(V_k₀ / V_1)\| dentro de la ventana. **Error alto:** E > ln(1,10), la tolerancia del 10 % usada en H11–H25 |
| Deriva (señal) | D = \|ln(V_2k₀ / V_k₀)\| dentro de la ventana; D = 2,0 (el tope de `scaleaxis.DRIFT_CAP`) si V_2k₀ = 0 |
| Comparador | T = −d_mean / h_k₀: profundidad media interior de la máscara a escala k₀, calculada sobre la máscara entera y promediada en los vóxeles de la ventana, en vóxeles de esa escala |
| Topología | Triple de Betti (26, 6) de la máscara dentro de la ventana a k = 1, k₀ y 2k₀ |
| IC | Bootstrap por espécimen: se remuestrean las 7 cabezas con reposición; 2000 réplicas; percentiles 2,5 y 97,5; semilla 20261207 |

## 4. Datos (leídos el 7 dic 2026, sin descargar)

| Campo | Valor |
|---|---|
| Conjunto | Matula J, Tesarova M, Zikmund T, Kaucka M, Adameyko I, Kaiser J (2021). Supporting data for «X-ray microtomography-based atlas of mouse cranial development». GigaScience Database, doi 10.5524/100862. Artículo: *GigaScience* 10(3), giab012, PMID 33677535 |
| Licencia | **CC0 1.0** (DataCite: «Creative Commons Zero v1.0 Universal», identificador SPDX cc0-1.0) |
| Ética (declarada por los autores) | Comité de ética de experimentación animal de Estocolmo Norte, según la página del conjunto |
| Especímenes | 7 cabezas C57BL/6NCrl, una por día de E12.5 a E18.5; tinción con ácido fosfotúngstico; GE Phoenix v\|tome\|x L 240 |
| Vóxel (isótropo) | E12.5 2,6 µm · E13.5 3 µm · E14.5 5 µm · E15.5 6 µm · E16.5 6 µm · E17.5 5,8 µm · E18.5 5,5 µm |
| Archivos que se piden | `E1x5_Masks.tar.gz` (pilas TIFF de 8 bits; máscaras de cartílago de la cápsula nasal y, en E12.5–E13.5, de condensaciones mesenquimales), `E1x5_info.txt` (vóxel) y `readme_100862.txt` |
| Tamaños | Máscaras: 5,83 + 6,44 + 1,87 + 2,1 + 2,54 + 4,28 + 7,48 = **30,54 MB**; info: 7 × ≤ 42 B; readme: 6,67 KB |
| Que no se piden | Imágenes μCT (`E1x5_Images.tar.gz`, 6,65 GB en total) y superficies STL: H33 no las necesita |
| Sumas de comprobación | La página no publica MD5. Se anotará el SHA-256 de cada archivo al descargarlo, antes de abrirlo |
| Unidad de análisis | Ventanas (§3), agrupadas por espécimen. Con 7 especímenes, el IC por espécimen es ancho: es el precio de no tratar las ventanas como independientes |

## 5. Puertas

| Puerta | Qué se comprueba | Si falla |
|---|---|---|
| G0-l | Licencia CC0 en el readme o DataCite al descargar; SHA-256 anotado | No se usa el conjunto |
| G0-f | Cada pila es binaria (0 y 1, o 0 y 255) y su vóxel coincide con el de `info.txt`. Se identifica qué pila es cartílago de la cápsula nasal; las de condensaciones mesenquimales no entran | Si no se puede identificar la cápsula en una cabeza, esa cabeza queda fuera; con menos de 5 cabezas, no evaluable |
| G0-i | Interpolación entre cortes: la fracción de cortes idénticos a su vecino en el eje de dibujo es < 20 % | La cabeza queda fuera (una máscara interpolada no es «experta» en ese eje); con menos de 5, no evaluable |
| G0-m | Pico de memoria ≤ 2,5 GB, con lectura corte a corte y recorte a la caja de la máscara | Se reduce la caja por bloques, sin cambiar ninguna definición |
| G0-n | Con k₀ = 2: al menos 30 ventanas de error alto y 30 de error bajo, en al menos 4 cabezas | Se usa k₀ = 4 como primaria; si tampoco llega, no evaluable |
| G1 | Control sintético con verdad conocida (en las pruebas, antes de abrir los datos): en un fantoma con láminas de grosores conocidos, de 1 a 12 vóxeles, la AUC de D para el error alto es ≥ 0,8 | Se revisa el código; no se abre ningún dato hasta superarla |

G0-n se mira antes de calcular ninguna AUC: cuenta ventanas por categoría de error, sin mirar D ni T.

## 6. Lo que no se podrá concluir

- **Que la deriva prediga el error de una adquisición real.** Engrosar una máscara con promedio de bloques no imita la
  PSF ni el ruido de un escáner de vóxel mayor, ni la segmentación que una persona haría a esa resolución. H33 mide la
  parte puramente geométrica (discretización) del error.
- **Nada sobre la cápsula nasal ni sobre el desarrollo.** La anatomía solo aporta formas reales con espesores reales.
  Con n = 1 por edad no hay variación biológica que estimar.
- **Que la máscara experta sea la verdad.** Es la referencia disponible; su propio error de anotación no se conoce.
- **Validez en otros tejidos u otras modalidades.**

## 7. Significado de cada resultado

| H33a | H33b | Lectura |
|---|---|---|
| Apoyada | Apoyada | La deriva anticipa el error de discretización mejor que el tamaño relativo al vóxel: tiene sentido sumarla como señal en la línea D |
| Apoyada | No apoyada | La deriva anticipa el error, pero no añade nada a la profundidad que ya usa el semáforo: no se añade |
| No apoyada | — | La deriva no anticipa el error geométrico en formas reales: H10d no sale de la simulación y el eje s queda como descriptor, no como señal |
| No evaluable | — | Se informa la puerta que falló; no se cambia nada para que pase |

H33c se informa aparte y no cambia la lectura de H33a y H33b.

## 8. Predicciones (antes de ver nada)

| Suceso | Probabilidad |
|---|---|
| Pasan todas las puertas con k₀ = 2 | 60 % |
| H33a apoyada | 75 % |
| H33b apoyada | 35 % |
| H33c apoyada | 55 % |

Razón de H33b baja: en láminas finas, la profundidad y la deriva miden casi lo mismo (H6 eligió la profundidad por eso).

## 9. Ejecución prevista

- Módulo `src/geovida/h33.py` y orden `scripts/run_h33.py` con los pasos `gates`, `freeze` y `measure`.
- Las pruebas, G1 incluida, pasan en la CI antes de abrir ninguna máscara.
- `measure` se ejecuta una vez; su resultado se publica tal cual en `docs/h33/RESULTADOS_H33.md`, sea cual sea.
- Las máscaras quedan en `data/` (fuera de git). CC0 permitiría redistribuirlas, pero no hace falta: se citan por DOI.

## 10. Decisiones abiertas

| Id | Decisión | Quién |
|---|---|---|
| A-1 | Aprobar este preregistro, tal como está o con cambios | Autor: **aprobado tal como está (7 dic)** |
| A-2 | Autorizar la descarga de las 7 máscaras, los 7 `info.txt` y el readme (30,5 MB en total) desde GigaDB. Las imágenes (6,65 GB) **no** se piden | Autor: **autorizada (7 dic)** |

## 11. Notas de ejecución (fechadas)

**7 dic 2026, descarga (después de subir la aprobación, `7c34684`).** Las 7 máscaras, los 7 `info.txt` y el readme
están en `data/external/matula2021/raw` (fuera de git). Suman 32,0 MB. El SHA-256 de cada archivo está en
`results/h33/scan.json`; los de las máscaras son:

| Archivo | Bytes | SHA-256 |
|---|---|---|
| E125_Masks.tar.gz | 6116468 | 44f2e923111ff3dd92982bf235154903cb9493bb5af507545a573f483a847e22 |
| E135_Masks.tar.gz | 6749548 | ccdda1a6efdf445ab16158f65e2bf8d0cf107cd39f0e6ca39ff0d690d16ef148 |
| E145_Masks.tar.gz | 1964013 | 4141be262d58da7eddf87a594b748c25e752ceaa9fee106a53f91c65692bbf89 |
| E155_Masks.tar.gz | 2203108 | 0052cc4a9894faccd44331450aa063a3b978da38a4831708884e62a6cc4a4854 |
| E165_Masks.tar.gz | 2661465 | 8ebf316634245ab11decf63951a2e95fa3114e3cdc00f1fa47697b684e862429 |
| E175_Masks.tar.gz | 4491613 | 701fa6fd7622d26ee2d2bbf131af5fc646bcab169594009694cc34bf0c8f5c64 |
| E185_Masks.tar.gz | 7842164 | 0bb625d358f456ed1843f4ad9810fd76fcdc0f8286a81c2b2d6ce5b222416fe6 |

**7 dic, G0-l superada.** El readme dice «CC0 1.0 Universal» para todos los archivos.

**7 dic, G0-f (`run_h33.py scan`).**
- Cada tar contiene una pila TIFF de 8 bits por cabeza, con cortes contiguos y sin rutas ni enlaces inseguros.
- E18.5 trae además un `Thumbs.db`, una caché de miniaturas de Windows que se ignora.
- El vóxel de `info.txt` coincide con la página en las 7 cabezas.
- **Todas las pilas tienen un solo valor no nulo (1).**
- El readme dice que en E12.5 y E13.5 las máscaras incluyen condensaciones mesenquimales; con una sola etiqueta no se
  pueden separar del cartílago. Por la regla de G0-f, **E12.5 y E13.5 quedan fuera**.
- **Quedan 5 cabezas (E14.5–E18.5)**, justo el mínimo. En ellas la etiqueta es el cartílago de la cápsula nasal.

**7 dic, precisiones de implementación** (fijadas en el código antes de medir; no cambian ninguna definición del §3):
1. **E y D cuando no queda máscara.** Si V_k₀ = 0, E = 2,0, el mismo tope que D. Si V_k₀ = V_2k₀ = 0, D = 0: a esa
   escala ya no queda nada que observar. Es el «fallo silencioso» de `scaleaxis`, y cuenta en contra de D.
2. **T sin máscara.** T = 0 (el riesgo más alto) si la ventana no tiene máscara a k₀.
3. **G0-i.** Se evalúa en los tres ejes y vale el peor, porque el eje de dibujo no está documentado.
4. **G0-n.** «En al menos 4 cabezas» se lee así: hay ventanas de error alto en ≥ 4 cabezas y de error bajo en
   ≥ 4 cabezas.
5. **Memoria.** La distancia interior para d_mean se calcula por bloques con margen. Es exacta: se repite con más
   margen si hace falta, y una prueba la compara con la transformada completa.
6. **Engrosamiento.** Se hace por lonchas. Una prueba comprueba que da lo mismo que aplicar `block_mean` y umbral 0,5.
7. **G1.** Fantoma de 64 láminas inclinadas de grosor 1–12 vóxeles, semilla 0: AUC de D = 0,84, superada.

**7 dic, puertas (`run_h33.py gates`).**
- G0-i superada: 0 cortes idénticos en los tres ejes de las 5 cabezas.
- G0-m superada: pico de 2,05 GB.
- **G0-n no superada** con k₀ = 2 (18 ventanas de error alto) ni con k₀ = 4 (21 ventanas); hacían falta 30.
- Según el §5, **H33 no es evaluable**. No se congeló el código ni se ejecutó `measure`.
- Resultados en `docs/h33/RESULTADOS_H33.md`.
