# Búsquedas R2 y R3 (7 dic 2026)

> **Origen:** `docs/AUDITORIA_V4_FASE0_2026-11-30.md` §5.3. Allí se fijaron las cadenas y los criterios **antes** de
> ejecutarlas, el 30 nov. R1 y R4 se ejecutaron ese mismo día (`BUSQUEDAS_R1_R4_2026-11-30.md`). R2 y R3 quedaron sin
> ejecutar hasta hoy.
> **Bases:**
> - PubMed, consultado el 7 dic 2026 con el servidor de consulta de PubMed. Se leyeron metadatos y resúmenes.
> - Para licencias: la API de Zenodo, el sitio del reto FeTA y su foro en grand-challenge.org.
>
> **No se descargó ningún dato** ni se creó ninguna cuenta.
> **Límites de cobertura:** sin Scopus, Web of Science ni IEEE Xplore, y una sola base bibliográfica. El cribado lo
> hizo una sola persona (este asistente), sin segundo revisor.

## 1. Para qué sirven estas búsquedas ahora

- **H34 (7 dic, `docs/h34/RESULTADOS_H34.md`) apoyó H34a con una sola fuente de máscaras expertas** (Matula 2021,
  cápsula nasal, 5 cabezas). Su §6 pide, para cualquier paso hacia el certificado, un estudio confirmatorio en otro
  conjunto. R2 busca ese otro conjunto.
- **R3 (pez cebra)** cubre uno de los huecos del §5.2 de la auditoría v4, que no tenía ninguna búsqueda registrada.

Los criterios de inclusión son los del §5.3, sin cambios:

| Búsqueda | Criterio de inclusión |
|---|---|
| R2 | Segmentación manual, vóxel declarado y licencia verificable |
| R3 | Estadio según Kimmel et al. 1995 u otra escala declarada, y licencia verificable |

## 2. R2: conjuntos con segmentación manual para el eje de escala

**Cadena (literal, la del §5.3):**
`embryo AND ("micro-CT" OR microCT OR "light-sheet" OR MRI) AND (segmentation) AND (dataset OR atlas) AND (manual OR expert)`

| Paso | Registros |
|---|---|
| Encontrados | 31 |
| Con metadatos recuperados | 31 |
| Fuera de tema: métodos de segmentación sin conjunto propio, tractografía, placenta, cérvix, parto | 21 |
| Con un conjunto o atlas segmentado a mano, por título y resumen | 10 |

PubMed amplía «embryo» con «embryonic structures» [MeSH]. Por eso entran muchos trabajos de resonancia fetal humana.
No se cambió la cadena después de verlo.

### 2.1 Candidatos

| Conjunto | Contenido según el resumen | Licencia | ¿Cumple el criterio? |
|---|---|---|---|
| **Matula et al. 2021** (*GigaScience*, [10.1093/gigascience/giab012](https://doi.org/10.1093/gigascience/giab012)) | μCT de cabezas de ratón E12.5–E18.5 con cartílago segmentado a mano | CC0 1.0 (H33 §11) | Sí. **Ya se usó en H33 y H34**: no sirve como conjunto independiente |
| **FeTA 2021** (Payette et al. 2021, *Sci Data*, [10.1038/s41597-021-00946-3](https://doi.org/10.1038/s41597-021-00946-3)) | 50 reconstrucciones de resonancia de cerebro fetal humano (semanas 20–33), segmentadas a mano en 7 tejidos | **Licencia propia**, «muy próxima a CC-NC» según los organizadores. Solo para investigación y educación. Acceso solo por Synapse, con cuenta y aceptación de sus términos. El texto de los términos **no se pudo leer** [PV] | Segmentación manual: sí. Vóxel: [PV]. Licencia: **no verificada**. Además exige crear una cuenta y aceptar términos, cosa que decide el autor con un adulto responsable. Son datos humanos: se aplica ADR-006 |
| FeTA 2022 (Payette et al. 2025, *IEEE Trans Med Imaging*, [10.1109/TMI.2024.3485554](https://doi.org/10.1109/TMI.2024.3485554)) y resultados de FeTA 2021 (Payette et al. 2023, *Med Image Anal*, [10.1016/j.media.2023.102833](https://doi.org/10.1016/j.media.2023.102833)) | Ampliación multicéntrica del mismo conjunto | La de FeTA [PV] | Igual que FeTA 2021 |
| Atlas μCT E15.5 (Wong et al. 2012, *Development*, [10.1242/dev.082016](https://doi.org/10.1242/dev.082016)) | Promedio de 35 embriones C57BL/6J con 48 estructuras segmentadas a mano | **No comprobada** [PV] | Segmentación manual: sí. Licencia: sin verificar |
| Atlas de LAMA E12.5, E15.5 y E17.5 (Differentiation 2026, [10.1016/j.diff.2026.100936](https://doi.org/10.1016/j.diff.2026.100936)) | Promedios de población teñidos con ácido fosfotúngstico, con atlas segmentados a mano | **No comprobada** [PV] | Licencia: sin verificar |
| Propagación de segmentación en resonancia de embrión (*Magn Reson Med* 2013, [10.1002/mrm.24306](https://doi.org/10.1002/mrm.24306)) | Comparación con segmentación manual | [PV] | No se sabe si publica los datos |
| Atlas del cuerpo fetal (*Sci Rep* 2024, [10.1038/s41598-024-57087-x](https://doi.org/10.1038/s41598-024-57087-x)), cerebro fetal 2010 ([10.1016/j.neuroimage.2010.06.054](https://doi.org/10.1016/j.neuroimage.2010.06.054)), corazón fetal ([10.1186/s12968-022-00902-z](https://doi.org/10.1186/s12968-022-00902-z)) | Atlas humanos con protocolo de parcelación manual | [PV] | No se comprobó la disponibilidad |
| MEMOS (*Biol Open* 2023, [10.1242/bio.059698](https://doi.org/10.1242/bio.059698)) | Segmentador aprendido de 50 estructuras | BSD-2 (código) | **No:** sus máscaras son estimadas, no manuales |

### 2.2 Fuente adicional fuera de la cadena

Al comprobar la licencia de LAMA apareció un registro que la cadena no recoge:

- **Registro:** Zenodo [10.5281/zenodo.4559800](https://doi.org/10.5281/zenodo.4559800), de Horner et al., asociado a
  [10.1242/dev.192955](https://doi.org/10.1242/dev.192955).
- **Contenido:**
  - promedio de población E14.5 de 14 µm (`301015_pop_avg.nrrd`, 69 683 969 bytes, md5 `a9278d9ce5297d2f76c630bdd01db8c3`);
  - atlas de 184 etiquetas (`E14_5_atlas_v24_40.nrrd`, 1 792 973 bytes, md5 `0522877bd4fadf8648f934f3b81cfe72`);
  - tabla de etiquetas.
- **Licencia:** **CC BY 4.0**, comprobada en la API de Zenodo el 7 dic.
- **Cómo se hicieron las etiquetas:** comprobado el 7 dic en el texto completo del artículo (PMC8015254). Los órganos
  visibles del promedio se segmentaron «using a mixture of manual and semi-automatic segmentation», con métodos
  distintos según el tamaño de cada estructura. **No es segmentación manual pura**, y el artículo no dice qué
  estructuras se hicieron de cada forma.
- **Limitación de fondo:** es **un solo volumen promedio**. Su anatomía es más lisa que la de un espécimen, y las
  ventanas no serían independientes entre especímenes como en H34: el bootstrap por cabeza no existiría. Un estudio
  sobre él tendría que remuestrear por estructura anatómica y declarar esa dependencia.

### 2.3 Conclusión de R2

- **Ningún conjunto cumple hoy los tres criterios y además es independiente de Matula 2021.**
- **El más cercano es el atlas E14.5 de LAMA.** Tiene CC BY 4.0 verificada y pesa 71 MB, pero su segmentación es
  mixta (manual y semiautomática) y es un único volumen promedio.
- **FeTA** tiene segmentación manual de 50 sujetos, pero su licencia es propia y no se ha leído. Además pide cuenta y
  aceptación de términos, y son datos humanos.

Cualquiera de los dos exige una decisión del autor antes de descargar nada:

| Opción | Qué decide el autor | Qué hago yo antes |
|---|---|---|
| A · Atlas LAMA E14.5 | Autorizar la descarga de 71 MB y un preregistro H35 que replique H34a con remuestreo por estructura, declarando que la referencia es en parte semiautomática | Redactar el borrador del preregistro sin descargar nada |
| B · FeTA | Crear la cuenta de Synapse y aceptar los términos (decisión del autor con un adulto responsable; yo no creo cuentas) | Leer los términos de uso y comprobar ADR-006 |
| C · Ninguno | Dejar H34 como evidencia de una sola fuente, declarada así | Nada |

**8 dic: el autor eligió la opción A.** El borrador está en `docs/h35/PREREGISTRO_H35_BORRADOR.md`. Al leer la
lista de archivos del registro se vio que H35 solo necesita el atlas de etiquetas y su tabla (1,8 MB en total), no el
promedio de población de 70 MB.

**8 dic, resultado:** H35 se aprobó y se ejecutó, y quedó **no evaluable**. La cabecera del atlas no declara el
vóxel; los 14 µm solo figuran en la descripción del registro (`docs/h35/RESULTADOS_H35.md`).

## 3. R3: recursos de pez cebra con volúmenes, estadio y segmentación

**Cadena (literal, la del §5.3):**
`zebrafish AND (embryo OR larva) AND (atlas OR dataset) AND (3D OR volumetric) AND (segmentation OR annotation)`

| Paso | Registros |
|---|---|
| Encontrados | 13 |
| Con metadatos recuperados | 13 |
| Fuera de tema: transcriptómica, postura, células, microscopía electrónica de neuronas | 8 |
| Atlas o volúmenes anatómicos segmentados | 5 |

### 3.1 Candidatos

| Recurso | Contenido según el resumen | ¿Cumple el criterio? |
|---|---|---|
| AZBA (Kenney et al. 2021, *eLife*, [10.7554/eLife.69988](https://doi.org/10.7554/eLife.69988)) | Atlas de cerebro de pez cebra **adulto** por hoja de luz, más de 200 regiones | No: es adulto, y la licencia de los datos no se comprobó [PV] |
| DAMAKER (Blanc et al. 2022, *eLife*, [10.7554/eLife.78300](https://doi.org/10.7554/eLife.78300)) | Atlas 3D del rombencéfalo en el tiempo | No: la segmentación es con una herramienta entrenable, no manual |
| FishNet (Bryson-Richardson et al. 2007, *BMC Biol*, [10.1186/1741-7007-5-34](https://doi.org/10.1186/1741-7007-5-34)) | Tomografía óptica de proyección de 24 h a adulto, con 1500 imágenes anotadas | No consta que los volúmenes sean descargables ni bajo qué licencia [PV] |
| Match-IT (Castro-González et al. 2014, *PLoS Comput Biol*, [10.1371/journal.pcbi.1003670](https://doi.org/10.1371/journal.pcbi.1003670)) | Atlas 4D de expresión génica de 4 a 6,3 hpf, 53 especímenes | No: segmenta núcleos y expresión, no morfología de órganos |
| Bulbo olfativo por SBEM (Wanner et al. 2016, *Sci Data*, [10.1038/sdata.2016.100](https://doi.org/10.1038/sdata.2016.100)) | Reconstrucción manual de 1022 neuronas de una larva | No: escala celular; otra pregunta |

### 3.2 Conclusión de R3

- **Ningún recurso de pez cebra encontrado sirve hoy a una pregunta abierta de geovida.** Ninguno ofrece a la vez
  volúmenes de embrión descargables, segmentación manual de estructuras y una licencia verificada.
- **El hueco del §5.2 queda registrado como buscado y sin candidato.** No se propone ninguna descarga.

## 4. Lo que estas búsquedas no permiten afirmar

- **Que no exista otro conjunto.** Solo hay una base, y la cadena de R2 no recoge registros de datos que no estén
  ligados a un artículo indexado (el atlas E14.5 de LAMA se encontró fuera de ella).
- **Nada sobre la calidad de las segmentaciones candidatas.** Solo se leyeron resúmenes.
