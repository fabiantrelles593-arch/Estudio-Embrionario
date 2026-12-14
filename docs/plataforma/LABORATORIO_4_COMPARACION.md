# Laboratorio 4: comparación estadística entre estadios (GEOVIDA 2.0, bloque IV)

> **Descriptivo y transversal.** No decide ninguna hipótesis. Cada estadio son embriones distintos.
> - Código: `src/geovida/stagecomp.py` y `scripts/build_comparacion.py`.
> - Cifras publicadas: `portal/comparacion_qiu.json` (versionado), con la huella SHA-256 de los perfiles de los que salen.
> - Página: `/comparacion/` (`web/visor/src/comparacion.ts`). La página no calcula nada: solo dibuja el archivo.
> - Pruebas: `tests/test_stagecomp.py` y una prueba de extremo a extremo en `tests/test_portal_e2e.py`.

## 1. Datos

Los 231 perfiles de Qiu et al. 2021 (`results/profiles/qiu_profiles.json`, fuera de git), construidos por
`scripts/build_qiu_profiles.py` con las reglas de fiabilidad de `geovida.profile` (τ = 10 %). Ratón, ecografía 3D de
alta frecuencia, máscaras manuales de los autores, CC BY 4.0. Ver `docs/trace/RESULTADOS_PERFILES_QIU.md`.

## 2. Reglas (fijadas en `geovida.stagecomp`)

| Regla | Decisión | Motivo |
|---|---|---|
| Unidad | El embrión. Las exploraciones repetidas (misma fecha, mismo estadio del nombre, mismo número `E<n>`) se unen por su mediana | Contar dos veces el mismo embrión estrecha los intervalos sin información nueva |
| Conglomerado | La fecha de adquisición, como posible camada | Los embriones de una camada no son independientes. El conjunto no declara las camadas: es una suposición |
| Estadio | El de la carpeta del conjunto. Si el nombre del archivo dice otro (`E13p5` en la carpeta E13), fuera | No se puede saber cuál de los dos es correcto |
| Genotipo | Solo controles | Mutantes frente a controles ya se decidió con su propio preregistro (TRACE-D) |
| `nii_hard` | Fuera | Mezcla estadios |
| Medidas | Solo las fiables | Una medida no fiable describe sobre todo el instrumento |
| Intervalos | Bootstrap de percentiles, 2000 réplicas, semilla 20261213. Por embrión, y por fecha solo con ≥ 5 fechas | |

**Cambio a la vista de un resultado (declarado).** El mínimo de fechas para el intervalo por conglomerados empezó en 3.
Con 3 fechas solo hay 10 remuestreos distintos, y en los ventrículos de E10 ese intervalo salió **más estrecho** que
el de embriones, lo contrario de lo que debe pasar. Se subió a 5 el 13 dic 2026, antes de publicar nada. Como el
laboratorio no decide ninguna hipótesis, el cambio no altera ninguna conclusión, pero queda registrado.

## 3. Qué entra

139 embriones de control de 231 perfiles. Fuera, por motivo: 36 mutantes, 3 de genotipo desconocido, 25 de
`nii_hard`, 23 con el estadio de la carpeta distinto del nombre del archivo, y 5 exploraciones repetidas que se unen
a su embrión. E11.5 se queda sin embriones (sus 4 nombres dicen E11p5 en la carpeta E11, y los de la carpeta E11.5
dicen E11), y E12.5 tiene 3 embriones pero ninguna medida de cuerpo fiable.

## 4. Cifras (mediana; IC 95 % por embrión; por fecha cuando hay ≥ 5 fechas)

| Estadio | Volumen del cuerpo (mm³) | Volumen de los ventrículos (mm³) | Cociente ventrículos/cuerpo |
|---|---|---|---|
| E10 | 41,9 (25,5–55,4), n = 5, 2 fechas | 2,38 (2,22–3,74), n = 9, 3 fechas | 0,0675 (0,0602–0,0807), n = 5 |
| E11 | 55,1 (50,5–62,2), n = 15, 4 fechas | 3,43 (3,14–3,69), n = 21; por fecha 3,14–3,62 | 0,0691 (0,0628–0,0776), n = 14 |
| E12 | 103 (96,5–114), n = 59; por fecha 89,4–122 | 3,52 (3,25–3,92), n = 45; por fecha 3,25–3,97 | 0,0383 (0,0350–0,0420), n = 45; por fecha 0,0259–0,0436 |
| E13 | 162 (148–183), n = 25; por fecha 130–203 | 2,98 (2,69–3,18), n = 16; por fecha 2,69–3,26 | 0,0164 (0,0158–0,0201), n = 13; por fecha 0,0129–0,0235 |
| E14 | 247 (216–252), n = 10, 2 fechas | 2,24 (1,99–2,57), n = 6, 2 fechas | 0,0099 (0,0083–0,0104), n = 6 |

Los cuartiles y los valores de cada embrión están en `portal/comparacion_qiu.json`. Las medianas son cercanas a las
de `RESULTADOS_PERFILES_QIU.md` §4, que contaban perfiles y no excluían los nombres con otro estadio: en E11, 19
perfiles y 54 mm³ allí, 15 embriones y 55,1 mm³ aquí.

## 5. Lectura

1. **En el cuerpo, el intervalo por fechas es más ancho que el de embriones** donde hay fechas suficientes: E12,
   89,4–122 frente a 96,5–114 mm³; E13, 130–203 frente a 148–183. La fecha, como posible camada, importa: tratar los
   embriones como independientes subestima la incertidumbre. No pasa en todas las medidas: en los ventrículos de E11
   (5 fechas) el extremo superior por fechas es menor. Con 5–11 conglomerados el bootstrap de percentiles es poco
   estable, así que ninguno de los dos intervalos es exacto.
2. **El volumen del cuerpo crece en cada paso** de estadio. Los IC por embrión del cociente entre estadios
   consecutivos quedan por encima de 1 (E11→E12 1,68–2,27; E12→E13 1,36–1,80; E13→E14 1,29–1,67), salvo de E10 a E11
   (0,94–2,18), donde E10 tiene 5 embriones de 2 fechas.
3. **El volumen de los ventrículos y su cociente** repiten la pregunta abierta de `RESULTADOS_PERFILES_QIU.md` §5. Este
   laboratorio no la resuelve: anotación, selección y biología siguen sin poder separarse con estos datos.
4. **E10 y E14 tienen 2–3 fechas.** Sus intervalos por embrión son optimistas, y el por fecha no se calcula.

## 6. Límites

- Una fuente, una especie, una modalidad, solo controles.
- La fecha como camada es una suposición.
- La fiabilidad depende de τ y cambia con el estadio, así que las medianas pueden estar sesgadas por selección.
- Transversal: no hay trayectorias individuales.
- Investigación metodológica. No es una medida clínica ni una referencia de crecimiento.
