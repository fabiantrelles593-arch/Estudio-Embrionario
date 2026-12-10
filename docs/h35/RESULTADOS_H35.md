# Resultados H35 (línea A): no evaluable, porque el atlas no declara su vóxel en la cabecera

> 8 dic 2026. Preregistro: `docs/h35/PREREGISTRO_H35_BORRADOR.md`, aprobado el mismo día con la descarga autorizada
> (`6347324`). Puertas con `run_h35.py gates`; datos en `results/h35/gates.json`. **No se midió nada:** `measure` se
> niega porque las puertas dicen «no evaluable». **Solo investigación metodológica; sin uso clínico.**

## 1. Veredicto

**H35 no es evaluable. Falló la puerta G0-v.** H35a, H35b y H35c no tienen resultado. No se calculó ningún ΔR, AUC,
sensibilidad ni especificidad.

Según el §7 del preregistro: se informa la puerta que falló, sin cambiar nada para que pase. **No habrá un H36 sobre
este mismo atlas.** H34 queda como evidencia de una sola fuente (Matula 2021), declarada así.

## 2. Qué falló

La cabecera de `E14_5_atlas_v24_40.nrrd` dice:

```
type: uint16
dimension: 3
space: right-anterior-superior
sizes: 421 550 932
space directions: (1,0,0) (0,1,0) (0,0,1)
endian: little
encoding: gzip
```

- **No declara unidades** (`space units` no aparece) y las direcciones son la identidad: un vóxel de 1 sin unidad.
- Con la regla fijada antes de descargar (§11 del preregistro), un valor crudo sin unidades que no está cerca de 14
  se lee en mm. `gates.json` da por eso 1000 µm. Leído de cualquier otra forma, tampoco son 14 µm.
- **Los 14 µm solo aparecen en la descripción del registro de Zenodo, no en el archivo.** La puerta G0-v exigía que
  la cabecera los declarase, y no lo hace.

**Por qué no se rescata.** El cálculo de H35 trabaja en vóxeles, así que el tamaño del vóxel no cambiaría ninguna
cifra. Además, 421 × 550 × 932 vóxeles de 14 µm darían unos 5,9 × 7,7 × 13 mm, compatible con un embrión E14.5.
Aun así, la puerta se fijó antes de ver los datos y dice que, si falla, el estudio no es evaluable. Darla por buena
ahora, con el resultado de las demás puertas a la vista, sería cambiar un criterio después de ver datos. No se hace.

## 3. Las demás puertas

Se ejecutaron igualmente porque `gates` las calcula todas antes de decidir. Solo se miraron recuentos.

| Puerta | Resultado |
|---|---|
| G1 | Superada: fantoma de H34 con ΔR = 0,236; lectura del NRRD idéntica vóxel a vóxel; recorte por etiqueta igual al volumen entero |
| G0-r | Superada: los dos archivos tienen el md5 de Zenodo (SHA-256 en `data/manifests/lama_e145.csv`) |
| **G0-v** | **No superada:** vóxel no declarado (identidad, sin unidades). Isótropo y de tipo entero (`uint16`) |
| G0-m | Superada: pico de 1,30 GB |
| G0-n, k₀ = 2 | Superada: 334 ventanas con error topológico y 271 sin él, en 88 y 69 etiquetas |
| G0-n, k₀ = 4 | Superada: 366 y 239, en 89 y 64 etiquetas |
| G0-s, k₀ = 2 | Superada: 205 ventanas con S y 400 sin S |

El atlas tiene 183 etiquetas distintas de 0, de las que 104 tienen al menos una ventana con entre el 1 % y el 99 % de
máscara. Las filas por ventana (`results/raw/h35/rows.json`, 274 KB, fuera de git) **se borraron sin abrirlas** el
8 dic. El preregistro prohíbe otro estudio sobre este atlas, así que no tienen uso, y borrarlas evita la tentación de
mirarlas.

## 4. Predicciones (§8 del preregistro)

| Predicción | Probabilidad dada | Resultado |
|---|---|---|
| Pasan G0-n y G0-s con k₀ = 2 | 75 % | Sí |
| H35a apoyada | 75 % | Sin resultado |
| IC de H35b entero por debajo de 0 | 50 % | Sin resultado |

No se predijo el fallo de G0-v. Al redactar el preregistro se dio por hecho que la cabecera repetiría lo que dice el
registro, sin comprobarlo.

## 5. Lo que se aprende

- **Leer la cabecera antes de preregistrar.** Los metadatos de un repositorio no garantizan lo que dice el archivo.
  En adelante, cuando un preregistro ponga una condición sobre la cabecera, se leerán antes los primeros bytes del
  archivo si el servidor lo permite, o se escribirá la puerta sabiendo que ese dato no se ha visto.
- **La línea A sigue con una sola fuente.** Para cualquier paso de H34 hacia el certificado haría falta otro
  conjunto con segmentación manual, vóxel declarado y licencia verificada. La búsqueda R2 no encontró ninguno además
  de FeTA (opción B), que exige crear una cuenta, aceptar unos términos que no se han leído, y son datos humanos
  (ADR-006).

## 6. Reproducción

```
python scripts/run_h35.py gates
python scripts/run_h35.py freeze
python scripts/run_h35.py measure    # se niega: no evaluable
```

Requiere los dos archivos de Zenodo 10.5281/zenodo.4559800 (CC BY 4.0, atribución a Horner et al. 2021) en
`data/external/lama_e145`. Huella del código usado en las puertas: §11 del preregistro.
