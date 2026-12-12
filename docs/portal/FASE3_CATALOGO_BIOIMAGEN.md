# Fase 3: catálogo de bioimágenes con derivados reproducibles (11 dic 2026)

Continúa la auditoría `docs/portal/AUDITORIA_REINGENIERIA_BIOIMAGEN.md` y respeta las decisiones del autor del 11 dic:

- sitio estático;
- el visor, como módulo propio;
- sin imágenes fetales NC-SA.

Solo investigación metodológica con imágenes animales publicadas. Sin uso clínico.

## 1. Archivos

| Archivo | Cambio |
|---|---|
| `scripts/build_bioimagen.py` | **Nuevo.** Genera los derivados y la ficha |
| `portal/bioimagen.json` | **Nuevo.** Ficha versionada (290 KB, sin imágenes) |
| `tests/test_bioimagen.py` | **Nuevo.** 12 pruebas |
| `.gitignore` | Añade `results/bioimagen/`: las imágenes derivadas no entran en git |

## 2. Qué hace

**Fuentes.** El script lee los volúmenes originales del disco local, sin modificarlos ni convertirlos, con los
lectores que ya tiene el motor:

- `realdata.load_volume` para NIfTI;
- `minc.load_minc` para MINC2;
- `p3_data.load_labels` para recuperar las etiquetas de MusMorph con la regla preregistrada D1;
- `landmarks.read_tag` para los landmarks;
- `atlas_effect.distance_to_tissue` para el criterio G0-a′.

**Derivados por espécimen.** Para cada eje del arreglo escribe:

- una tira PNG de 16 cortes en escala de grises;
- una tira PNG de etiquetas, donde el valor del píxel es el número de etiqueta.

Los cortes:

- se reparten por igual dentro de la caja de la segmentación;
- no se interpolan;
- se submuestrean solo por paso entero: 2 en MusMorph, 1 en Qiu.

La ventana de intensidad (percentiles 0,5 y 99,5) se registra en la ficha.

**Ficha de cada espécimen.**

- Conjunto, especie, estadio y modalidad.
- Nombre, tamaño y SHA-256 de cada archivo original. No se publica ninguna ruta física.
- Forma del volumen.
- Espaciado en mm **y de dónde sale**.
- Ventana de intensidad.
- Etiquetas, con su origen: manual o propagada.
- Landmarks, con su origen y su comprobación de alineación.
- Licencia, atribución y DOI.
- Cada derivado, con su SHA-256 y el índice de corte en vóxeles del original.

## 3. Resultado de la ejecución

**Comando:** `python scripts/build_bioimagen.py`. Tardó unos 6 minutos y produjo 13 especímenes, 78 derivados y
14,8 MB.

| Conjunto | Especímenes | Segmentación | Landmarks |
|---|---|---|---|
| Qiu 2021 (CC BY), ecografía 3D | 7, uno por carpeta de estadio (E10 a E14), ninguno en la lista de mutantes del conjunto | Manual, del conjunto: cuerpo y ventrículos cerebrales | No tiene |
| MusMorph IMPC (CC BY 4.0), micro-TC | 6 de E15.5 | Propagada desde el atlas por registro: entre 52 y 56 estructuras. **No es una anotación experta** | 540 por espécimen, también propagados |

**Landmarks de MusMorph.** Se aplicó el criterio ya preregistrado G0-a′ de MT-A v1.1: al menos el 95 % de los puntos
a ≤ 0,23 mm del tejido.

| Espécimen | Fracción a ≤ 0,23 mm | ¿Se superponen en el visor? |
|---|---|---|
| IMPC_E15.5_0040 | 96,1 % | Sí |
| IMPC_E15.5_0071 | 98,0 % | Sí |
| IMPC_E15.5_0092 | 76,9 % | **No.** Queda registrado por qué |
| IMPC_E15.5_0120 | 78,0 % | **No.** Queda registrado por qué |
| IMPC_E15.5_0124 | 99,8 % | Sí |
| IMPC_E15.5_0218 | 98,0 % | Sí |

Un primer intento midió la fracción de landmarks «dentro» del tejido, sobre el umbral de Otsu, y dio entre el 22 y
el 51 %. El proyecto ya había descartado ese criterio (G0-a), porque los landmarks de MusMorph están en la
superficie. Se sustituyó por G0-a′ antes de dar por buena la ficha.

**Registros de H36.** La ficha incluye los 15 embriones de SLICE-2 (DS0002–DS0016):

- especie *Tribolium castaneum*;
- un registro por embrión, con su DOI de Zenodo;
- huella de la hoja de metadatos;
- sucesos con inicio válido;
- estado de imagen `no_descargada`.

**No se generó ninguna miniatura.**

**Estado de cada conjunto.** Los diez conjuntos del catálogo aparecen todos, con un estado explícito:

| Estado | Conjuntos |
|---|---|
| Publicado | Qiu, MusMorph IMPC |
| Restringido | Atlas FaceBase 6-2EPY, pesos de MEMOS, MCFB, ACOUSLIC |
| Pendiente | Matula, LAMA |
| Publicado antes, en otra página | HC18 |
| Solo metadatos | SLICE-2 |

## 4. Comprobación

- **Pruebas:** `pytest tests/test_bioimagen.py` → 12 passed. Comprueban:
  - que ningún conjunto desaparezca del catálogo;
  - que solo los conjuntos CC BY de ratón tengan derivados;
  - que no aparezcan rutas físicas;
  - las huellas de cada derivado y el espaciado con su origen;
  - el origen de cada etiqueta y de cada landmark;
  - que los landmarks se superpongan solo si cumplen G0-a′;
  - que H36 tenga 15 registros sin imágenes;
  - que la ficha corresponda a la versión actual del script;
  - las funciones de corte con arreglos sintéticos.
- **En la CI no hay datos**, así que la prueba que recalcula las huellas de las imágenes solo corre donde existe
  `results/bioimagen`.
- **Revisión visual** de un corte por eje en tres especímenes: el contorno del cuerpo y de los ventrículos coincide
  con la ecografía, y las etiquetas propagadas coinciden con la anatomía en micro-TC.

## 5. Limitaciones

- **Ejes sin nombre anatómico.** La postura del embrión en el escáner varía, así que los ejes se muestran como ejes
  del arreglo.
- **Estadio de Qiu.** Sale de la carpeta del conjunto. En dos casos el nombre del archivo dice otra cosa: la carpeta
  E11.5 contiene `…_E11_E10a` y la carpeta E12.5 contiene `…_E12_Ext_E10a_reg`. Se conserva la carpeta, y queda
  anotado aquí.
- **Nombres de las estructuras de MusMorph.** No están en los archivos descargados. Se muestran como «Estructura n
  del atlas IMPC E15.5».
- **Sin datos de E18.5.** MusMorph E18.5 no tiene imágenes descargadas; solo landmarks.
- **Muestra pequeña.** 13 especímenes son para visualizar, no para estadística.

## 6. Siguiente tarea técnica

**Fase 4: el visor en TypeScript.** Es un módulo propio, con paso de compilación, que lee `bioimagen.json` y las
tiras. Hará:

- cambio de corte y de eje;
- zoom;
- opacidad de las etiquetas;
- coordenadas físicas en mm;
- regla de distancia;
- landmarks solo donde `superponer` es verdadero.

Necesita el compilador de TypeScript, y su instalación se pedirá antes.
