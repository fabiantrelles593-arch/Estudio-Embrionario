# Perfiles multiórgano de MusMorph E15.5 (GEOVIDA-TRACE D) — resultados descriptivos

**Fecha:** 3 dic 2026 · **Estado:** descriptivo, sin hipótesis, sin comparación entre grupos.
**Código:** `scripts/build_musmorph_profiles.py`, `src/geovida/komp2.py`, `src/geovida/profile.py`.
**Salidas (fuera de git):** `results/profiles_musmorph/rows.jsonl`, `perfiles.json`, `resumen.json`.

## 1. Qué se midió

- **Datos:** 80 especímenes E15.5 de MusMorph (IMPC, FaceBase 3-JZA6, CC BY 4.0; Devine et al. 2022) que ya estaban
  descargados en `data/external/musmorph`. Ninguna descarga nueva.
- **Metadatos:** los 80 son *Wildtype*, grupo *Control*, cepa C57BL/6N; 40 machos y 40 hembras. **No hay mutantes en
  este lote**, así que no se puede hacer ninguna comparación de genotipo, y no se intentó.
- **Imagen:** microTC con contraste de yodo, vóxel isotrópico de 0,027 mm.
- **Etiquetas:** atlas KOMP2 **propagado por registro** a cada espécimen y remuestreado con interpolación trilineal.
  Se recuperaron con la regla del vecino más cercano fijada en la desviación D1 de P3. Entre el 28 % y el 34 % de los
  vóxeles etiquetados (mediana 30 %) tenían valores mezclados y se asignaron por esa regla.
- **Estructuras:** 12 grupos del catálogo anatómico (`komp2.GROUPS`). La etiqueta 23 («mesencephalic_vesicle») queda
  fuera de los ventrículos cerebrales por ambigua y se informa aparte como sensibilidad.
- **Medidas:** volumen, superficie y números de Betti (26/6), a resolución nativa y reducida a la mitad (×2). Una
  medida es **fiable** si su deriva al reducir la resolución es ≤ τ/2 (τ = 10 %). La topología de etiquetas propagadas
  por un atlas **nunca** es fiable: describe el atlas, no el espécimen.

## 2. Fiabilidad por medida (proporción de los 80 especímenes)

| Estructura | Volumen | Superficie | Topología | Deriva mediana del volumen a ×2 |
|---|---|---|---|---|
| Pulmones | 1,00 | 0,14 | 0 | 1,1 % |
| Riñones | 1,00 | 0,03 | 0 | 1,8 % |
| Estómago | 1,00 | 0,99 | 0 | 1,2 % |
| Hígado | 1,00 | 0,90 | 0 | 1,1 % |
| Glándulas suprarrenales | 1,00 | 0,00 | 0 | 1,0 % |
| Recto | **0,56** | 0,00 | 0 | 4,9 % |
| Vejiga | 1,00 | 0,89 | 0 | 2,2 % |
| Timo | 1,00 | 0,05 | 0 | 2,2 % |
| Ventrículos cerebrales | 0,93 | 0,00 | 0 | 4,4 % |
| Médula espinal | 1,00 | 0,89 | 0 | 2,8 % |
| Eje vertebral | **0,03** | 0,00 | 0 | 6,0 % |
| Ventrículos cardíacos | 0,99 | 0,00 | 0 | 2,8 % |

Lectura:

- El **volumen** resiste la reducción de resolución en 10 de las 12 estructuras.
- No lo hace en el **eje vertebral**: las vértebras son piezas pequeñas y separadas, y se deforman al bajar la
  resolución. Tampoco en el **recto** en casi la mitad de los casos, por ser una estructura fina.
- La **superficie** solo es fiable en órganos grandes y compactos: estómago, hígado, vejiga y médula espinal.
- La **topología** queda marcada como no fiable por regla, sea cual sea su estabilidad numérica. Además, ninguna
  estructura en ningún espécimen dio la misma topología con las dos adyacencias (26/6 y 6/26).

## 3. Fragmentos: el «polvo» del registro

Mediana por espécimen. «Diminuta» significa una pieza de menos de 27 vóxeles (0,0005 mm³).

| Estructura | Piezas (26) | Piezas sin diminutas | Piezas diminutas | Volumen en diminutas (máx.) | Fracción en la pieza mayor |
|---|---|---|---|---|---|
| Pulmones | 483 | 40 | 91 % | 1,8 % (3,5 %) | 0,975 |
| Riñones | 126 | 10 | 91 % | 2,0 % (4,5 %) | 0,518 |
| Estómago | 117 | 8 | 93 % | 1,0 % (2,4 %) | 0,987 |
| Hígado | 104 | 9 | 91 % | 0,1 % (0,2 %) | 0,999 |
| Glándulas suprarrenales | 48 | 7 | 86 % | 5,3 % (9,3 %) | 0,502 |
| Recto | 24 | 3 | 88 % | 2,2 % (4,4 %) | 0,974 |
| Vejiga | 23 | 3 | 89 % | 1,0 % (1,8 %) | 0,988 |
| Timo | 38 | 4 | 89 % | 2,6 % (10,2 %) | 0,967 |
| Ventrículos cerebrales | 106 | 15 | 85 % | 1,8 % (2,8 %) | 0,390 |
| Médula espinal | 14 | 2 | 83 % | 0,03 % (0,09 %) | 1,000 |
| Eje vertebral | 61 | 60 | 2 % | 0,01 % (0,6 %) | 0,247 |
| Ventrículos cardíacos | 39 | 4 | 87 % | 0,6 % (1,2 %) | 0,991 |

Lectura:

- Casi todas las piezas son islas diminutas que deja la deformación del atlas, pero suman poco volumen: por debajo del
  3 % en la mediana de todas las estructuras salvo las suprarrenales (5 %). **Por eso el número de piezas no sirve
  como medida en estos datos y el volumen sí.**
- Donde la anatomía tiene varias piezas, la fracción de la pieza mayor lo refleja:
  - riñones y suprarrenales: unas 0,5 (dos órganos pares);
  - eje vertebral: unas 60 piezas grandes y casi ninguna diminuta (vértebras separadas).
- Los pulmones salen casi como una sola pieza (0,975), aunque son cinco lóbulos: en el atlas los lóbulos se tocan.

## 4. Volúmenes de referencia (80 controles, volúmenes fiables)

| Estructura | n | Mediana (mm³) | CV | p10–p90 (todos, mm³) |
|---|---|---|---|---|
| Hígado | 80 | 21,85 | 0,21 | 15,04–26,42 |
| Médula espinal | 80 | 8,55 | 0,22 | 6,00–11,34 |
| Pulmones | 80 | 5,63 | 0,30 | 3,30–7,77 |
| Estómago | 80 | 2,25 | 0,32 | 1,25–3,20 |
| Ventrículos cardíacos | 79 | 1,29 | 0,22 | 0,81–1,55 |
| Riñones | 80 | 1,26 | 0,37 | 0,54–1,77 |
| Ventrículos cerebrales | 74 | 1,21 | 0,17 | 0,91–1,43 |
| Vejiga | 80 | 0,50 | 0,44 | 0,26–0,89 |
| Timo | 80 | 0,31 | 0,38 | 0,15–0,44 |
| Recto | 45 | 0,25 | 0,38 | 0,13–0,34 |
| Glándulas suprarrenales | 80 | 0,18 | 0,33 | 0,10–0,25 |
| Eje vertebral | 2 | — | — | 1,07–2,63 (no fiable) |

Lectura y límites:

- La variación entre controles de la misma etapa nominal es grande: CV de 0,17 a 0,44; en los riñones el mínimo y el
  máximo difieren unas 7 veces. No se sabe cuánto se debe a la biología, cuánto a la variación real de edad dentro de
  «E15.5» y cuánto al registro del atlas. Este estudio no puede separar esas fuentes.
- Estas cifras **no son valores normativos**. Son volúmenes de un atlas propagado, en una cepa y una modalidad, sin
  validación contra segmentación manual de los mismos especímenes.
- El volumen de los ventrículos cardíacos depende de una interpretación por el nombre de la etiqueta («left/right
  ventricle»; `komp2.AMBIGUOUS`). No se sabe si incluye la pared, la cámara o ambas.

## 5. Sensibilidad: ventrículos cerebrales con la etiqueta 23

| Variante | Volumen fiable | Mediana de volumen | Fracción en la pieza mayor |
|---|---|---|---|
| Sin 23 (definición principal) | 0,93 | 1,21 mm³ | 0,39 |
| Con 23 | 0,99 | 1,88 mm³ | 0,74 |

Lectura:

- Añadir la etiqueta 23 aumenta el volumen un 55 % y une el sistema ventricular. Sin ella, la pieza mayor tiene solo el
  39 % del volumen; con ella, el 74 %.
- Eso es **compatible** con que la 23 sea la cavidad mesencefálica que conecta el tercer ventrículo con el acueducto.
  Pero es una observación posterior y estructural, no una verificación de la identidad de la etiqueta. La definición
  principal no cambia: la 23 sigue en `AMBIGUOUS` hasta que una fuente del atlas o una anotación experta la aclare.

## 6. Lo que este resultado no permite

- **Comparar con Qiu 2021.** Aquellos datos son ecografía 3D con etiquetas manuales; estos, microTC con etiquetas
  propagadas. `profile.comparable` rechaza la comparación por modalidad y por origen de las etiquetas. Las cifras de
  ventrículos de los dos conjuntos no se ponen lado a lado como si midieran lo mismo.
- **Comparar genotipos.** No hay mutantes en este lote.
- **Comparar sexos.** No estaba planificado. Hacerlo ahora sería un análisis exploratorio que exigiría un protocolo
  previo, como en TRACE-D.
- **Afirmar nada sobre la topología de ningún órgano.**

## 7. Valor para el proyecto

- **Primera prueba del motor de perfiles en 12 estructuras de otra especie de imagen y otra modalidad.** Las reglas de
  fiabilidad separan solas lo medible (el volumen de órganos compactos) de lo que no lo es (la superficie de órganos
  finos, el volumen de piezas pequeñas, la topología heredada).
- **Una base descriptiva** para un futuro protocolo preregistrado con mutantes de MusMorph, si se decide descargarlos
  tras comprobar sus condiciones. Sirve para calcular tamaños de muestra con la variación real entre controles (los CV
  de la tabla 4), en lugar de suponerla.

## 8. Planificación: qué cambio de volumen se podría detectar con mutantes (añadido el 3 dic 2026)

`geovida.samplesize`, con el CV de controles de la tabla 4. Supuestos:
- volumen log-normal con el mismo CV en los dos grupos;
- prueba bilateral, α = 0,05, potencia 0,80;
- 80 controles.

Es una herramienta de diseño, no un resultado. Lleva el mismo límite que los CV: mezclan biología, edad y registro.

| Estructura | CV | Cambio detectable con 8 mutantes | con 16 | con 32 | con 16 y Bonferroni ×10 | Mutantes para un 20 % | ídem con Bonferroni ×10 |
|---|---|---|---|---|---|---|---|
| Ventrículos cerebrales | 0,17 | +19 % | +14 % | +10 % | +19 % | 8 | 14 |
| Hígado | 0,21 | +25 % | +18 % | +13 % | +24 % | 13 | 24 |
| Ventrículos cardíacos | 0,22 | +26 % | +19 % | +14 % | +25 % | 14 | 27 |
| Médula espinal | 0,22 | +26 % | +19 % | +14 % | +25 % | 14 | 27 |
| Pulmones | 0,30 | +36 % | +26 % | +19 % | +35 % | 29 | 65 |
| Estómago | 0,32 | +39 % | +27 % | +20 % | +37 % | 34 | 80 |
| Glándulas suprarrenales | 0,33 | +39 % | +28 % | +21 % | +38 % | 35 | 84 |
| Riñones | 0,37 | +46 % | +32 % | +24 % | +44 % | 51 | 153 |
| Recto (CV con 45 fiables) | 0,38 | +46 % | +33 % | +24 % | +44 % | 54 | 168 |
| Timo | 0,38 | +47 % | +33 % | +24 % | +45 % | 54 | 173 |
| Vejiga | 0,44 | +55 % | +38 % | +28 % | +52 % | 89 | 654 |

Lectura:

- Con unos 16 mutantes por línea solo se detectarían cambios grandes: de +14 % en los ventrículos cerebrales a +38 %
  en la vejiga.
- Si se prueban los 10 órganos a la vez, hace falta corregir por comparaciones múltiples (Bonferroni ×10), y el cambio
  detectable con 16 mutantes sube a entre +19 % y +52 %.
- Un estudio con mutantes de MusMorph debería fijar de antemano **un solo órgano primario**, elegido por la biología
  del gen y no por estos CV, y dejar el resto como secundario.
- Con volúmenes normalizados por el tamaño del embrión, el CV podría bajar. No se ha medido: el volumen de cuerpo
  entero no está entre las etiquetas KOMP2.
