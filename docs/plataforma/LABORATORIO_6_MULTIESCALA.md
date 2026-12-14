# Laboratorio 6: validación multiescala (GEOVIDA 2.0, bloque IV)

> **Una dimensión de la medición, no del espécimen.** Medir con vóxeles más grandes no crea otro embrión, ni otro
> estadio, ni una dimensión biológica. El laboratorio no decide ninguna hipótesis. Solo investigación: no evalúa
> embriones ni tiene uso clínico.
> - Código: `src/geovida/multiscale.py` (sobre `scaleaxis` y `certificate`) y `scripts/build_multiescala.py`.
> - Cifras publicadas: `portal/multiescala.json` (versionado, unos 130 KB), con la huella de la ficha del visor y de
>   los perfiles de Qiu, y la de cada imagen analizada.
> - Página: `/multiescala/` (`web/visor/src/multiescala.ts`). La página no calcula nada: solo muestra el archivo.
> - Pruebas: `tests/test_multiscale.py` y una prueba de extremo a extremo en `tests/test_portal_e2e.py`. Una prueba
>   comprueba que la escala ×1 coincide con lo que certificó el laboratorio 7.

## 1. Qué se mide

| Pieza | Qué hace | Qué responde |
|---|---|---|
| Escala inicial | Qiu: el volumen original, vóxel de 50 µm. MusMorph: paso 2 (54 µm), la resolución del visor y del laboratorio 7 | — |
| Escalas de medición | ×2 y ×4 por promedio de bloques 2×2×2 (`scaleaxis.block_mean`); en las máscaras, umbral 0,5 tras promediar | — |
| Máscaras (`mask_axis`) | Volumen, superficie y β₀, β₁, β₂ de cada máscara a ×1, ×2 y ×4 (`scaleaxis.mask_scale_profile`) | Error geométrico y estabilidad topológica que añade la discretización |
| Imagen (`image_axis`) | La imagen promediada, resegmentada con los tres segmentadores de H11 y certificada (perfil `realistic`) a cada escala | Cómo cambian la medida automática, su diferencia con la máscara manual y las luces del certificado |
| Conjunto (`dataset_drift`) | La deriva ×2 ya guardada en los 231 perfiles de Qiu 2021, por estadio y estructura | Lo mismo, en todo el conjunto, solo para ×2 |

**Decisiones declaradas.**
- En Qiu solo se miden las máscaras cuya cabecera coincide con la imagen (11 de 14). Las otras 3 se listan con su
  motivo.
- En MusMorph la máscara es el embrión entero (unión de las etiquetas propagadas). Su topología es la del atlas y se
  marca como no evidencia.
- La comparación con la máscara manual usa su volumen a la escala inicial (BODY ∪ BV, como el laboratorio 3), solo en
  los 4 especímenes con las dos cabeceras correctas.
- La unidad del resumen del conjunto es la exploración, no el embrión: la pregunta es sobre la medición. Entran todos
  los genotipos y quedan fuera las 31 exploraciones de `nii_hard`, que mezcla estadios.

## 2. Resultados (13 especímenes con imagen, 14 dic 2026)

**Máscaras manuales de Qiu.**
- El volumen apenas cambia al engrosar. El cuerpo se mueve ≤ 1,8 % a ×2 y ≤ 0,5 % a ×4; los ventrículos, de +3,6 a
  +6,1 % a ×2 y de −10,6 a −2,5 % a ×4.
- La superficie sí cambia. El cuerpo pierde de 3 a 6 % a ×2 y de 8 a 17 % a ×4; los ventrículos, de 7 a 22 % a ×2 y
  de 44 a 88 % a ×4.
- La topología cambia en 9 de las 11 máscaras a ×2, y en 10 de 11 a ×4. Solo los ventrículos de
  `20171212_En1_E11_E10a` mantienen β = (1, 0, 0) en las tres escalas.

**MusMorph (embrión entero, etiquetas propagadas).** Volumen +2,4 a +2,7 % a ×2 y −1,4 a −0,3 % a ×4. Superficie
−13 a −15 % a ×2 y −31 a −35 % a ×4. β₀ baja de unas 30 piezas a entre 1 y 6 a ×4.

**Imagen resegmentada.**
- En Qiu, el volumen de la segmentación automática cambia poco al engrosar: de −2,0 a +2,6 % a ×2 y de −13,4 a +9,9 %
  a ×4. Pero sigue entre +113 % y +848 % por encima de la máscara manual **a todas las escalas**.
- Es lo que advierte `scaleaxis`: una deriva pequeña es necesaria, no suficiente. La medida es estable y está mal,
  porque el umbral recoge también la pared del útero y el fondo claro.
- En MusMorph el umbral global pierde de 8 a 18 % del volumen a ×2 y de 24 a 46 % a ×4. Los dos Otsu ganan de 2 a 9 %
  a ×2 y de 7 a 15 % a ×4.

**Certificado.**
- No aparece ninguna luz verde nueva al engrosar.
- Las dos únicas verdes, de topología con umbral global en Qiu a ×1 (las del aviso de H11e en el laboratorio 7),
  desaparecen a ×2: la imagen promediada sale de la envolvente de dominio.
- El certificado no se vuelve más seguro al bajar la resolución, que es lo que debe pasar.

**Todo Qiu (deriva ×2 de las máscaras manuales, mediana por estadio).**

| Estructura | Volumen | Superficie | β estable al engrosar ×2 |
|---|---|---|---|
| Cuerpo (152 exploraciones) | 0,9 a 1,5 % | 3,1 a 4,5 % | 5 de 152 |
| Ventrículos (196 exploraciones) | 3,9 a 5,1 % | 9,3 a 26,2 %; 22 y 26 % en E13 y E14 | 65 de 196 |

- Con la regla de fiabilidad de los perfiles (deriva ×2 ≤ 5 %), el volumen del cuerpo suele ser fiable y el de los
  ventrículos queda en el límite.
- La superficie de los ventrículos casi nunca es fiable, y menos en estadios tardíos. Una explicación posible, que
  aquí no se comprueba: los ventrículos son más finos en relación con el vóxel de 50 µm.

## 3. Lo que este laboratorio no hace

- No trata la escala como una dimensión biológica, ni ×2 y ×4 como otros especímenes.
- No simula una adquisición real a menor resolución: el promedio de bloques no reproduce la PSF del escáner.
- No refina: solo engrosa. No puede mostrar un rasgo que la imagen inicial ya perdió.
- No recalibra el certificado ni cambia sus umbrales.
- No calcula nada en el navegador.

## 4. Reproducir

```
python scripts/build_multiescala.py --data data --perfiles results/profiles/qiu_profiles.json   # ~55 min con 4 GB
```

Necesita los originales locales que declara `portal/bioimagen.json` (comprueba sus huellas) y los perfiles de Qiu.
