# Preregistro H36 (BORRADOR): error de estadificación real en SLICE-2 (fase 6)

> **Estado: APROBADO por el autor el 8 dic 2026, tal como estaba escrito, con la descarga autorizada**
> («Approve both»). Se sube a GitHub antes de descargar. *(Texto original: «BORRADOR, 8 dic 2026. Sin aprobar.»)* Escrito al terminar la etapa 0 aprobada
> (`docs/h36/PLAN_H36_SLICE2.md` §7). Solo se ha mirado el embrión de diseño, DS0001. De los 15 embriones de prueba
> no se ha descargado nada: solo se han leído en la API de Zenodo el nombre, el tamaño y el md5 de sus archivos de
> metadatos, para la puerta G0-r.
> **Solo investigación metodológica.** Sin uso clínico.

## 1. Pregunta

¿Cae el error de estadificación de embriones reales dentro del rango que simuló H2 (σ_s ≤ 0,5)?

## 2. Datos

- **Fuente:** SLICE-2, Krämer, Münster y Strobl (2026), *Sci Data*,
  [10.1038/s41597-026-08047-9](https://doi.org/10.1038/s41597-026-08047-9). Licencia CC BY 4.0, comprobada en la API
  de Zenodo para cada registro.
- **Embriones de prueba:** DS0002–DS0016 (15). DS0001 queda fuera: se usó para el diseño.
- **Archivos:** solo `Kraemer2026A-DS00NN-Metadata.xlsx`, uno por embrión. Pesan entre 13 470 y 13 562 bytes, unos
  202 KB en total. Los md5 están en `src/geovida/h36.py` (`ZENODO_MD5`) y los registros en `ZENODO_RECORD`.
- **No se usan imágenes.** Los inicios de los sucesos los anotaron los autores del conjunto de datos: geovida no
  segmenta nada. Por eso H36 mide el diseño temporal, no el motor de forma.
- Los archivos van a `data/external/slice2`, que está fuera de git, como los demás datos externos.

## 3. Variables (fijadas con DS0001)

DS0001 tiene todos los campos y el lector los interpreta como se esperaba (`tests/test_h36.py`).

| Variable | Campo del archivo | Regla |
|---|---|---|
| Incubación total | «Pre-Imaging Incubation» | `total of ~HH:MM h`. Si falta, el embrión no tiene edad |
| Ventana de puesta | «Embryo Collection» | `given HH:MM h`. Si falta, el embrión no tiene edad |
| Intervalo entre tiempos, Δt | «TP Interval» | `N min` o `N h` |
| Inicio del suceso k | «Onset (I)» a «Onset (VI)» | `TPnnnn`. Un «-» no cuenta. **TP0001 no cuenta**: el suceso pudo empezar antes de filmar |
| Edad al empezar la filmación | — | T0 = incubación + ventana / 2 |
| Edad al empezar k | — | a_ik = T0_i + (TP_ik − 1) · Δt_i |

Valores de DS0001, solo como comprobación: incubación de 16:00 h, ventana de 01:00 h, Δt de 30 min, 49 tiempos y un
único inicio, el III (alargamiento de la banda germinal), en TP0028. Su edad a_III es de 30,0 h.

## 4. Estadístico

- **σ_pool:** desviación típica agrupada, entre embriones, de a_ik. Solo entran los sucesos registrados en al menos
  3 embriones.
- **d̄:** media de a_i,k+1 − a_ik dentro de cada embrión, para pares de sucesos consecutivos registrados.
- **σ_s = σ_pool / d̄**, en unidades del intervalo entre estadios, como en H2.
- **IC del 95 %:** bootstrap por embrión, con 2000 réplicas y semilla 20261210, por percentiles.

## 5. Lectura (fijada antes de mirar los datos de prueba)

| Resultado | Condición |
|---|---|
| **Dentro del rango de H2** | Límite superior del IC ≤ 0,5 |
| **Fuera del rango de H2** | Límite inferior del IC > 0,5 |
| **No concluyente** | Cualquier otro caso |
| **No evaluable** | Falla una puerta o más del 5 % de las réplicas bootstrap no tienen σ_s definido |

También se darán, como descripción: σ_pool y d̄ en horas, y el número de embriones y la desviación típica de cada
suceso.

## 6. Puertas

| Puerta | Condición | Si falla |
|---|---|---|
| G1 | 15 embriones fantasma con σ_s = 0,3: la estimación cae a menos de 0,15 y el IC contiene 0,3 | No evaluable |
| G0-r | md5 del archivo igual al de Zenodo | Ese embrión se excluye y se informa |
| G0-n1 | Al menos 10 embriones con edad y al menos 1 inicio válido | No evaluable |
| G0-n2 | Al menos 5 embriones con 2 sucesos consecutivos registrados | No evaluable |

G1 ya pasa con el código actual: estimación 0,29, IC [0,21; 0,33].

## 7. Procedimiento

1. El autor aprueba este preregistro y la descarga de los 15 archivos (unos 202 KB).
2. Se sube la aprobación a GitHub, se descarga y se ejecuta `python scripts/run_h36.py gates`.
3. Se ejecuta `python scripts/run_h36.py freeze`, se anotan las huellas aquí y se sube con la CI en verde.
4. Se ejecuta `python scripts/run_h36.py measure` una sola vez y se escribe `docs/h36/RESULTADOS_H36.md`.

## 8. Lo que puede sesgar el resultado (declarado antes de medir)

- **Censura por la ventana de filmación.** Cada embrión se filmó unas 24 h y solo se anotan los sucesos que empiezan
  dentro. Los embriones más adelantados o más atrasados pierden el suceso, así que **σ_pool tiende a
  infraestimarse** y el sesgo favorece «dentro del rango». Un resultado «dentro» se leerá con esta reserva. Uno
  «fuera» es más sólido.
- **La edad nominal es aproximada.** Los metadatos dicen «~16:00 h» a 23 ± 1 °C. La ventana de puesta de 1 h añade
  por sí sola una desviación típica de unos 0,29 h, que se cuenta como parte del error real.
- **Equivalencia de escalas.** H2 mide σ_s en intervalos entre «etapas»; aquí, en intervalos entre sucesos
  embriogénicos principales. Son las unidades más cercanas disponibles, no las mismas.
- **Especie.** *Tribolium castaneum* (insecto). Nada de esto se traslada a mamíferos ni a humanos.

## 9. Qué no se hará

- No se cambiarán la definición, el umbral ni las puertas después de ver los datos.
- No se sustituirán embriones ni se buscarán otros sucesos si las puertas fallan.
- No se anotará ningún suceso a mano.

## 10. Decisiones abiertas

| Id | Decisión | Quién |
|---|---|---|
| H36-1 | Aprobar este preregistro, tal como está o con cambios | Autor: **aprobado tal como está (8 dic)** |
| H36-2 | Autorizar la descarga de los 15 archivos de metadatos (unos 202 KB, Zenodo, CC BY 4.0) | Autor: **autorizada (8 dic)** |

## 11. Notas fechadas

**8 dic 2026: descarga y puertas.**
- Se bajaron los 15 archivos, de 13 470 a 13 562 bytes. Las huellas SHA-256 están en `results/h36/gates.json`.
- G1 pasa. G0-r pasa en los 15 y no se excluye ninguno.
- G0-n1: 15 embriones con edad e inicio válido (pasa).
- G0-n2: 14 embriones con un par de sucesos consecutivos (pasa).
- **Evaluable.** La salida de las puertas no se miró más allá de estos recuentos antes de congelar.

**Congelado del código** (`results/h36/freeze.json`):

| Archivo | SHA-256 |
|---|---|
| `src/geovida/h36.py` | `c9d100b6925c57da119265522c07391d0970fb803d6db0b97b79a4a26102919d` |
| `scripts/run_h36.py` | `cf5ea20ec770e70329ef7f34d71b3cc31ebddf6da3765377bbb4ea065358b9d7` |
