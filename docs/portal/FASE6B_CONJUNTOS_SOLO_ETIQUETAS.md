# Fase 6b — Conjuntos «solo etiquetas» en el visor: Matula 2021 y LAMA E14.5

Fecha: 13 dic 2026 · Rama `geovida/bioimagen`.

## Qué cambia

El visor de bioimágenes pasa de 13 a 21 elementos. Matula 2021 y LAMA E14.5 estaban «pendientes»; ahora están
«publicados», como conjuntos de solo etiquetas.

| Conjunto | Qué se muestra | Escala | Medida del motor |
| --- | --- | --- | --- |
| Matula 2021 (CC0 1.0) | Las 7 máscaras manuales de la cápsula nasal, una por estadio (E12.5–E18.5), cada una de un embrión distinto | Vóxel del archivo `*_info.txt` (2,6–6 µm), submuestreado por paso entero k a 33–36 µm | Sí, con `2d.corte` (origen «manual») |
| LAMA E14.5 (CC BY 4.0) | El atlas de etiquetas: 183 etiquetas con sus nombres de la tabla del conjunto | **Ninguna**: la cabecera NRRD no declara el vóxel | No: sin mm, sin regla y sin medida |

### Reglas que se cumplen

- **Ninguna imagen sustituta.** Las imágenes de micro-TC de Matula y la imagen promedio de LAMA no se descargaron.
  El visor pinta un fondo neutro bajo las etiquetas y dice en el estado: «Solo etiquetas: la imagen original no se
  descargó y no se dibuja nada en su lugar».
- **Sin medidas inventadas.** Los 14 µm de LAMA están en la descripción de Zenodo, no en el archivo. Por la regla D-1
  (H35), sin vóxel declarado no hay escala física. El visor:
  - quita los mm de la lectura del puntero;
  - desactiva la regla;
  - desactiva «Medir con el motor» y dice por qué.
- **Un atlas no es un espécimen.** La ficha de LAMA lleva «Tipo: atlas promedio de población: no es un espécimen ni un
  embrión concreto». Sus etiquetas tienen el origen nuevo «atlas», distinto de «manual» y de «propagada».
- **Mismos archivos que los estudios.** Cada archivo de Matula se comprueba contra el SHA-256 de H33. Además, el
  recuento de vóxeles de máscara a resolución completa debe coincidir con el de H33 antes de submuestrear. El atlas
  de LAMA debe ser el que analizó H35: sin unidad declarada y con etiquetas enteras de 0 a 255.
- **Sin interpolación:** solo submuestreo por paso entero (`[::k]`). La comparación entre estadios usa en cambio el
  engrosado por mayoría de `h33.coarsen`. Son derivados distintos, cada uno con su regla escrita en su ficha.

## Arreglo de robustez del motor en el navegador

En una prueba se cortó la descarga del paquete pandas desde jsDelivr. `pyodide.loadPackage` no lanza error en ese
caso, y el motor siguió hasta fallar con un traceback de Python. Ahora el worker comprueba `loadedPackages`, sin
distinguir mayúsculas («Pillow» frente a «pillow»). Si falta un paquete, se detiene con
`paquete_no_cargado: no se pudo descargar …`.

## Verificación

- **Derivados existentes:** reconstruido el catálogo completo, los 78 derivados de Qiu y MusMorph son idénticos byte
  a byte. Ningún campo de esos 13 especímenes cambió.
- **Derivados nuevos:** 24 (21 tiras de Matula y 3 de LAMA), unos 167 KB.

**Navegador** (vista previa local del sitio construido):

| Espécimen | Comprobación | Resultado |
| --- | --- | --- |
| Matula E18.5, eje 0, índice 594 | Motor | 592 píxeles, 0,6447 mm² (592 × 0,033² mm²) |
| Matula E12.5 | Motor | 59 píxeles, 0,0674 mm² (59 × 0,0338² mm²) |
| LAMA | Controles | Regla y medida desactivadas; lectura «sin escala física declarada»; 63 etiquetas en el corte central del eje 0 |

**Pruebas:**

- `tests/test_bioimagen.py`: licencias por conjunto; tiras solo de etiquetas; LAMA sin escala y con mención de D-1;
  orígenes «manual», «propagada» y «atlas»; huellas iguales a las de H33.
- `tests/test_visor.py`: sin imagen sustituta; sin mm, regla ni medida sin vóxel; comprobación de paquetes en el
  worker.
- `tests/test_portal_e2e.py`: 21 elementos, y la ficha de LAMA dice «Atlas promedio de población», «No declarado» y
  «No descargada».

## Archivos

- **Modificados:**
  - `scripts/build_bioimagen.py`: `label_derivatives`, `matula_specimens`, `lama_specimen` y los estados del visor;
  - `portal/bioimagen.json`: regenerado;
  - `web/visor/src/{tipos,visor,motor.worker}.ts`;
  - `portal/v2/template.html`: la entradilla del visor;
  - las pruebas citadas;
  - los registros y el inventario, regenerados.
- **Nuevo:** este informe.

## Limitaciones

- No hay tejido de fondo en Matula ni en LAMA. La segmentación no se puede contrastar con la imagen.
- LAMA no se mide. Si el autor del atlas publicara el vóxel en la cabecera, o un archivo oficial lo declarara, haría
  falta una decisión nueva; no basta la descripción del registro.
- Los colores de las etiquetas de LAMA son los de la paleta del visor, no los del atlas original.
- Los 21 elementos van en una sola lista. Con más conjuntos convendrá agruparla por conjunto.

## Siguiente tarea técnica

Agrupar la lista de especímenes por conjunto. Después, fase 7 del prompt maestro.
