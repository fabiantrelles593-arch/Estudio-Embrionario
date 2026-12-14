# Laboratorio 7: fiabilidad y certificación (GEOVIDA 2.0, bloque IV)

> **Integración, no método nuevo.** Junta cinco módulos que ya existían y muestra, por espécimen del visor, qué
> respondió cada uno. No decide ninguna hipótesis. Solo investigación: no evalúa embriones ni tiene uso clínico.
> - Código: `src/geovida/reliability.py` y `scripts/build_fiabilidad.py`.
> - Cifras publicadas: `portal/fiabilidad.json` (versionado, unos 126 KB), con la huella SHA-256 de la ficha del
>   visor (`portal/bioimagen.json`) y la de cada imagen analizada.
> - Página: dentro del visor (`/visor/`), panel «Fiabilidad técnica (laboratorio 7)» (`web/visor/src/fiabilidad.ts`).
>   El panel no calcula nada: solo muestra el archivo.
> - Pruebas: `tests/test_reliability.py` y dos pruebas de extremo a extremo en `tests/test_portal_e2e.py`.

## 1. Qué hace cada módulo aquí

| Módulo | Qué aporta | Cuándo se abstiene |
|---|---|---|
| `certificate` | Luz del volumen y de la topología de una segmentación automática de la imagen, con los modelos congelados de H9 y el perfil declarado `realistic`, el mismo de H11. Tres segmentadores: umbral global, Otsu y Otsu tras suavizado | Sin imagen de intensidades |
| `domain` | Los dos índices de la imagen (`snr_hat`, `edge_width`) frente al rango de calibración de cada segmentador, para el volumen y para la topología. Fuera de rango no hay luz verde | Siempre se calcula si hay imagen; un índice no medible cuenta como fuera |
| `agreement` | Dice, IoU, diferencia relativa de volumen, HD95 y ASSD de cada segmentación automática frente a la máscara manual (la máscara es la referencia) | Si la máscara no es una anotación del propio espécimen (MusMorph: propagada desde un atlas) o si su cabecera no coincide con la de la imagen |
| `topomargin` | Topología de la máscara manual y su primer cambio al erosionarla o dilatarla, con el lugar en vóxeles del original cuando se puede localizar | Mismas condiciones que `agreement` |
| `chainguard` | Evaluado: **no aplica**. Se calibró con imágenes 2D de biometría que pasaron por pantalla, impresión y foto (H16); estos son volúmenes 3D leídos del archivo | Siempre |

Se registra también la luz **sin** la guardia de dominio. No es para usarla: sirve para ver qué evita la guardia.

**Decisiones declaradas.**
- Mismo perfil y mismos segmentadores que H11, sin mirar resultados.
- MusMorph se analiza con paso 2 (54 µm), la resolución que muestra el visor. Un volumen de 723 × 567 × 486 a
  resolución completa no cabe en la memoria del equipo de trabajo (4 GB) junto con las transformadas de distancia.
- La referencia de Qiu es la del laboratorio 3 del visor: la unión de BODY y BV. Solo se usa si las dos cabeceras
  coinciden con la de la imagen (4 de 7 especímenes).
- Una luz verde se publica tal como sale. Si es de topología en la ecografía de Qiu, lleva al lado el resultado ya
  publicado de H11e (abajo). El aviso no cambia la luz.

## 2. Resultados (21 especímenes, 14 dic 2026)

**Estado de las fichas.** 18 abstenciones y 3 «evaluado».
- 8 especímenes no tienen imagen de intensidades: los 7 de Matula 2021 y el atlas LaMA.
- 10 tienen imagen, pero caen fuera del dominio con los tres segmentadores: 4 de Qiu y los 6 de MusMorph.
- 3 de Qiu tienen 1 luz de 6 dentro del dominio. En los tres es la topología del umbral global.

**Volumen.**
- Las 39 luces de volumen (13 especímenes con imagen × 3 segmentadores) caen fuera del dominio y ninguna es verde.
- Sin la guardia, **las 39 habrían sido verdes**.
- En los 4 especímenes de Qiu con referencia válida, esas segmentaciones daban entre +113 % y +848 % de volumen
  frente a la máscara manual, con Dice de 0,15 a 0,59:

| Espécimen | Umbral global | Otsu | Otsu tras suavizado |
|---|---|---|---|
| 20170314_En1_E11_E1a | Dice 0,16; +528 % | 0,15; +449 % | 0,15; +459 % |
| 20170206_En1_E12_E1b | 0,19; +848 % | 0,29; +272 % | 0,31; +286 % |
| 20170207_En1_E13_E2a | 0,24; +622 % | 0,59; +113 % | 0,59; +118 % |
| 20170317_En1_E14_E1a | 0,24; +624 % | 0,39; +210 % | 0,41; +215 % |

Es lo mismo que H11c mostró en 540 verdes sin guardia, todos con error > 10 %. La guardia de dominio evita aquí 39
verdes falsos.

**Topología.**
- 3 de 39 luces de topología caen dentro del dominio, todas del umbral global en Qiu. Dos son verdes:
  `20171212_En1_E11_E10a` y `20171122_En1_E12_Ext_E10a_reg`.
- Esas dos segmentaciones tienen unos 5000 componentes, 21 000 túneles y 20 000 cavidades: no son un cuerpo.
- Pasan la guardia porque la envolvente de topología del umbral global admite un `edge_width` de 0,53 a 6,51, frente
  a 0,52–1,09 en la de volumen.
- Las dos fichas tienen una cabecera rechazada, así que no hay acuerdo que medir. Llevan el aviso de H11e: en la
  sensibilidad de vóxel de H11, las 49 verdes de topología del cuerpo tuvieron todas un triple β distinto del de la
  referencia (`docs/h11/RESULTADOS_H12R.md` §5).

**Lectura.** La guardia de dominio hace su trabajo con el volumen. Con la topología, en esta modalidad, no basta. Ya
se sabía por H11 y ahora se ve espécimen a espécimen. No se ha cambiado ninguna envolvente: hacerlo después de ver
estos casos sería ajustar el certificado a la vista de los resultados.

**MusMorph.** Las 6 imágenes dan `snr_hat` = 1000, el tope que usa `domain` cuando no hay ruido medible en el fondo.
Las micro-TC con contraste tienen el fondo casi constante. Ese valor queda fuera de los rangos calibrados (8,5–9,7),
así que hay abstención.

## 3. Lo que este laboratorio no hace

- No oculta ni retrasa ninguna imagen. El visor dibuja el corte con independencia de la ficha, y si la ficha no carga
  lo dice y sigue funcionando (prueba `test_viewer_keeps_the_image_when_the_reliability_card_cannot_load`).
- No recalibra el certificado ni cambia sus umbrales o envolventes.
- No usa la máscara manual como verdad: mide acuerdo.
- No dice nada de los embriones: evalúa una medida automática.
- No calcula nada en el navegador: todo sale de `geovida.reliability` en Python.

## 4. Reproducir

```
python scripts/build_fiabilidad.py --data data          # unos 45 min en un equipo de 4 GB; escribe portal/fiabilidad.json
python scripts/build_fiabilidad.py --reanotar portal/fiabilidad.json   # solo los avisos, sin repetir el cálculo
```

Necesita los originales locales que declara `portal/bioimagen.json` y comprueba sus huellas antes de medir.
