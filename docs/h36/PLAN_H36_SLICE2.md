# Plan H36 (BORRADOR): ¿cubre el rango simulado de error de estadificación el caso real? (fase 6)

> **Estado: etapa 0 APROBADA por el autor el 8 dic 2026, tal como estaba escrita, con la descarga de 13 KB
> autorizada** («Approve both»). Se sube a GitHub antes de descargar. *(Texto original: «BORRADOR, 8 dic 2026. Sin
> aprobar.»)* No se ha descargado nada ni se ha calculado nada. Este documento
> todavía **no es un preregistro**: propone una etapa 0 de diseño con un solo embrión, que se excluye después de la
> prueba, y fija desde ya lo que se podrá mirar en esa etapa. El preregistro se escribirá al acabar la etapa 0 y
> necesitará otra aprobación.
> **Solo investigación metodológica.** Sin uso clínico.

## 1. De dónde viene

- **La fase 6 (4D) solo tiene pseudotiempo y simulación** (`docs/QUE_FALTA_PARA_CULMINAR.md` §2).
- **H2** (`docs/PREREGISTRO_H2.md`) simuló cohortes en las que cada espécimen se mide una vez y se le asigna una etapa
  nominal. Su tiempo verdadero se desvía de esa etapa con un error σ_s, en unidades del intervalo entre etapas. H2
  probó σ_s ∈ {0; 0,1; 0,25; 0,5}. El propio preregistro avisa de que, en la práctica, conocer σ_s exige un estudio de
  estadificación, y ese estudio nunca se hizo.
- **La búsqueda R5** (`docs/estado_del_arte/BUSQUEDA_R5_LONGITUDINAL_2026-12-08.md`) encontró **SLICE-2**: 16 embriones
  de *Tribolium castaneum* filmados durante la gastrulación (Krämer et al. 2026, *Sci Data*,
  [10.1038/s41597-026-08047-9](https://doi.org/10.1038/s41597-026-08047-9)), con licencia CC BY 4.0 verificada en la
  API de Zenodo.

## 2. La pregunta

**¿Cae el error de estadificación de embriones reales dentro del rango que simuló H2 (σ_s ≤ 0,5)?**

En SLICE-2 cada embrión tiene su propio reloj y pasa por sucesos morfológicos reconocibles, como el cierre de la
ventana de la serosa (tabla 1 del artículo). Si los embriones están datados por su edad nominal (por ejemplo, horas
desde la puesta) y cada suceso tiene su hora, se puede medir directamente cuánto se desvía el estadio real del
nominal. Ese es el σ_s que H2 tuvo que suponer.

Sería la **primera cifra real** de la fase 6. Sirve para la maquinaria 4D de geovida, no para la biología de
mamíferos: es un insecto (R5 §3).

## 3. Etapa 0: diseño con un embrión (requiere autorización)

**Qué se baja:** solo `Kraemer2026A-DS0001-Metadata.xlsx` (13 475 bytes, md5 `609d60216097aaefc3bde467a73318b9`) del
registro Zenodo 16099864, CC BY 4.0. No se bajan imágenes.

**Qué se mira, y nada más:**

1. Si el archivo da la **edad nominal** del embrión al empezar la filmación (horas desde la puesta u otra escala
   declarada) y el **intervalo entre tiempos**.
2. Qué **sucesos morfológicos** registra y en qué unidades.
3. Con esto se escribe el preregistro: la definición exacta de σ_s, las puertas y el umbral.

**Qué no se hace en la etapa 0:**

- No se abre la tabla 1 del artículo ni los metadatos de los otros 15 embriones: contienen los tiempos de los sucesos
  de los embriones de prueba.
- DS0001 no entra en la prueba.

**Si DS0001 no da una edad nominal**, H36 no es viable con estos datos y se informa así. No se busca otra escala
para que salga.

## 4. Lo que tendría el preregistro (borrador, se cerrará tras la etapa 0)

| Elemento | Propuesta |
|---|---|
| Datos de prueba | Metadatos de DS0002–DS0016 (15 embriones; unos 13,5 KB cada uno). Si hiciera falta medir sucesos en imagen, `F-Movie-FQ.TIF` (69–95 MB por embrión) |
| σ_s | Desviación típica, entre embriones, del momento de cada suceso a igual edad nominal, dividida por el intervalo medio entre sucesos consecutivos |
| IC | Bootstrap por embrión, 2000 réplicas |
| Lectura | **Dentro del rango de H2** si el límite superior del IC es ≤ 0,5. **Fuera** si el límite inferior es > 0,5. Si no, no concluyente |
| Puertas | G0-r (md5 de Zenodo); G0-n: al menos 10 embriones con edad nominal y con al menos 2 sucesos fechados |

## 5. Lo que no se podrá concluir

- **Nada sobre mamíferos ni sobre humanos.** Es un insecto con desarrollo rápido y en laboratorio controlado.
- **Nada sobre la estadificación clínica.**
- Si los embriones se eligieron por estadio y no por edad, σ_s estará infraestimado. Se declarará en el
  preregistro según lo que diga DS0001.

## 6. Decisiones abiertas

| Id | Decisión | Quién |
|---|---|---|
| T-1 | Aprobar esta etapa 0, tal como está o con cambios | Autor: **aprobada tal como está (8 dic)** |
| T-2 | Autorizar la descarga de `Kraemer2026A-DS0001-Metadata.xlsx` (13 475 bytes) desde Zenodo | Autor: **autorizada (8 dic)** |

## 7. Etapa 0 ejecutada (8 dic 2026)

- **Descarga:** `Kraemer2026A-DS0001-Metadata.xlsx`, 13 475 bytes. El md5 `609d6021…a4d8` coincide con Zenodo;
  SHA-256 `117384dc…7df1`. Está en `data/manifests/slice2.csv`.
- **Lectura:** con la biblioteca estándar de Python (un .xlsx es un zip de XML). No se instaló nada.
- **Lo que da DS0001:**
  - incubación total de ~16:00 h a 23 ± 1 °C;
  - ventana de puesta de 01:00 h;
  - 49 tiempos cada 30 min;
  - seis campos de inicio de suceso (I–VI), cada uno con un TP o un «-». En DS0001 solo está el III, en TP0028.
- **Viabilidad:** hay edad nominal, así que H36 es viable (§3).
- **Lo que no se miró:** el contenido de los metadatos de DS0002–DS0016 y la tabla 1 del artículo. De esos 15 se
  leyeron en la API de Zenodo solo el nombre, el tamaño y el md5 de cada archivo, para G0-r.
- **Siguiente paso:** `docs/h36/PREREGISTRO_H36_BORRADOR.md`, pendiente de aprobación.
