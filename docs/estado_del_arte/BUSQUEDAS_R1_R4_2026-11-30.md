# Búsquedas R1 y R4 (30 nov 2026)

> **Origen:** `docs/AUDITORIA_V4_FASE0_2026-11-30.md` §5.3, donde se fijaron las cadenas y los criterios **antes** de
> ejecutarlas. La auditoría y la línea principal D se aprobaron el 30 nov.
> **Base:** PubMed (servidor de consulta de PubMed; textos completos de PubMed Central cuando existen) y, para
> licencias, las API de Figshare (UCL Research Data Repository) y Zenodo, consultadas el 30 nov 2026.
> **No se descargó ningún dato.** Solo se leyeron metadatos, resúmenes y dos textos completos de acceso abierto.
> **Límites de cobertura:** sin Scopus, Web of Science ni IEEE Xplore; una sola base bibliográfica; cribado por una
> sola persona (este asistente), sin segundo revisor.

## 1. R4: ¿está publicada la combinación de la línea D?

**Pregunta:** ¿se ha publicado la abstención por medida, calibrada contra una verdad conocida y con guardia de
dominio, aplicada a morfometría?

**Cadena (literal):**
`(segmentation OR morphometr*) AND (abstention OR "selective prediction" OR "failure detection" OR "quality control") AND (calibration OR uncertainty)`

| Paso | Registros |
|---|---|
| Encontrados | 125 |
| Con metadatos recuperados | 120 (5 sin respuesta del servidor) |
| Duplicados evidentes (mismo trabajo en dos registros) | 2 pares: 38204763/37664410 y 42144397/41256111 |
| Fuera de tema por título (dosimetría, química, industria, etc.) | ≈ 100 |
| Relevantes por título (fallos o control de calidad por incertidumbre en segmentación o medida) | 18 |
| Resumen leído en detalle | 9 |

### 1.1 Trabajos más cercanos a la línea D

Todos según sus resúmenes en PubMed; ninguno se leyó completo.

| Trabajo | Qué hace | Qué comparte con D | Qué no comparte |
|---|---|---|---|
| Zenk et al. 2025, *Med Image Anal*, [10.1016/j.media.2024.103392](https://doi.org/10.1016/j.media.2024.103392) | Banco de comparación de métodos de detección de fallos en segmentación 3D, con cinco colecciones públicas y desplazamientos de distribución reales | **Evalúa con análisis riesgo-cobertura**, que es la forma de la pregunta de D (fallos entre las aceptadas frente a fracción aceptada), y bajo cambio de dominio | Las señales vienen de la confianza de redes (agregación de píxeles; mejor: Dice entre miembros de un conjunto); evalúa la segmentación, no una medida física concreta con su tolerancia |
| Roy et al. 2019, *NeuroImage*, [10.1016/j.neuroimage.2019.03.042](https://doi.org/10.1016/j.neuroimage.2019.03.042) | Bayesian QuickNAT: control de calidad por estructura cerebral con incertidumbre por Monte Carlo dropout | Decisión por estructura, contrastada con anotación manual y en conjuntos fuera de muestra | Señal del modelo, no de la física de la medida; no hay guardia de dominio explícita |
| Arega et al. 2023, *Med Image Anal*, [10.1016/j.media.2023.102773](https://doi.org/10.1016/j.media.2023.102773) | Control de calidad basado en incertidumbre para mapas T1 cardiacos, antes del análisis aguas abajo | Detecta segmentaciones fallidas antes de medir | Clasificador aprendido sobre rasgos de incertidumbre; un solo dominio |
| Zhang et al. 2022, *Int J Cardiovasc Imaging*, [10.1007/s10554-022-02554-7](https://doi.org/10.1007/s10554-022-02554-7) | Generalización de cinco segmentadores de ecocardiografía en 47 431 estudios y control de calidad por incertidumbre | Ecografía; medidas (volúmenes, masa) frente a valores clínicos | Sin abstención calibrada contra una verdad conocida |
| Ibrahim et al. 2026, *Cancers*, [10.3390/cancers18152438](https://doi.org/10.3390/cancers18152438) | Predice la variabilidad entre lectores de **una medida concreta** (diámetro mayor de una lesión) y alerta por encima de un umbral | Incertidumbre **por medida**, no por imagen | La referencia es la dispersión entre lectores, no el error frente a una verdad |
| Li et al. 2026, *Med Image Anal*, [10.1016/j.media.2026.104364](https://doi.org/10.1016/j.media.2026.104364) | MOVAL: estima el rendimiento sin etiquetas bajo desplazamiento de adquisición, con calibración de confianza por clase | Desplazamiento de dominio y calibración | Estima rendimiento agregado, no decide medida a medida |
| Xing et al. 2026, *Med Image Anal*, [10.1016/j.media.2026.104291](https://doi.org/10.1016/j.media.2026.104291) | Cabeza evidencial con calibración de la incertidumbre guiada por el error | Calibración orientada al error | Incertidumbre por píxel en redes |

### 1.2 Consecuencias para la línea D

1. **La evaluación riesgo-cobertura bajo desplazamiento de dominio no es nueva** (Zenk et al. 2025). geovida no puede
   presentarla como aportación. El preregistro de D debe **adoptarla** como forma de informe: tasa de fallo entre las
   verdes en función de la cobertura, con su intervalo.
2. **Comparador obligatorio nuevo:** una señal de confianza estándar. Para un segmentador clásico como los de geovida,
   el equivalente más cercano a «Dice entre miembros de un conjunto» es el acuerdo entre segmentadores o entre
   perturbaciones de la misma imagen. Se fijará en el preregistro.
3. **Lo que sigue sin aparecer en esta búsqueda:** que las señales de abstención salgan de la **física de la medida**
   (tamaño del objeto frente al vóxel, deriva entre escalas, margen topológico), se calibren contra **verdad
   analítica** en fantomas y se transfieran a datos reales con una guardia que **se niega** fuera del soporte. Es una
   ausencia en una búsqueda limitada, no una prueba de originalidad. La afirmación de originalidad se acota a eso.

## 2. R1: ¿hay un segundo conjunto humano para replicar D?

**Pregunta:** ¿qué conjuntos públicos de ecografía fetal humana tienen referencia experta y licencia de reutilización?

**Cadena (literal):**
`(fetal OR fetus) AND (ultrasound OR ultrasonography) AND (dataset OR "open data" OR benchmark) AND (segmentation OR annotation)`

| Paso | Registros |
|---|---|
| Encontrados | 180 |
| Con metadatos recuperados | 180 (en dos pasadas: el servidor devuelve como máximo 20 por consulta) |
| Con indicio de datos abiertos en título o resumen (filtro de palabras fijado antes de mirar) | 89 |
| Relevantes para D (ecografía fetal 2D o 3D, medida biométrica, referencia experta, descargable) | 7 |

### 2.1 Candidatos

| Conjunto | Contenido | Licencia (comprobada en la fuente) | Ética declarada | ¿Sirve para D? |
|---|---|---|---|---|
| **Multicentre Fetal Biometry** (Di Vece et al. 2026, *Sci Rep*, [10.1038/s41598-026-47854-3](https://doi.org/10.1038/s41598-026-47854-3); datos [10.5522/04/30819911.v2](https://doi.org/10.5522/04/30819911.v2)) | 4513 imágenes 2D de 1904 sujetos, 4 centros, 7 equipos. Puntos de referencia expertos de diámetro biparietal (BPD) y occipitofrontal (OFD), abdomen y fémur. Combina **FP** (Barcelona), **HC18** y **UCL** (Londres). Particiones por sujeto | **CC BY-NC-SA 4.0** (API de Figshare, versión 2, 29 jun 2026). Un archivo de **1,59 GB** (md5 `246e61808dacc92efa54a1380288ef71`) | **FP:** comité HCB 2018/0031 y consentimiento escrito (Burgos-Artizzu et al. 2020, [10.1038/s41598-020-67076-5](https://doi.org/10.1038/s41598-020-67076-5), texto completo). **UCL:** IRAS 230125 y consentimiento escrito (Di Vece et al., texto completo). HC18: ADR-006 | **Mejor candidato.** Ver §2.2 |
| ACOUSLIC-AI (Sappia et al. 2025, *Med Image Anal*, [10.1016/j.media.2025.103640](https://doi.org/10.1016/j.media.2025.103640); Zenodo [10.5281/zenodo.12697994](https://doi.org/10.5281/zenodo.12697994)) | Barridos a ciegas de abdomen en Sierra Leona, operadores novatos, equipos de bajo coste; máscaras de lectores expertos | CC BY-NC-SA 4.0 (API de Zenodo) | [PV] | Muy buen cambio de dominio, pero el archivo pesa **38 GB**: no viable en el equipo de referencia (3,9 GB de RAM) |
| PSFHS (Chen et al. 2024, *Sci Data*, [10.1038/s41597-024-03266-4](https://doi.org/10.1038/s41597-024-03266-4)) | 1358 imágenes transperineales intraparto con máscaras de sínfisis y cabeza | [PV] | [PV] | Otra pregunta (descenso en el parto); no replica la biometría de H27 |
| Vídeos intraparto (Niu et al. 2026, *Sci Data*, [10.1038/s41597-026-06900-5](https://doi.org/10.1038/s41597-026-06900-5)) | 774 vídeos y 68 106 imágenes, multicéntrico | [PV] | [PV] | Ídem |
| Cerebro fetal 2D (Cabezas et al. 2024, *Sci Data*, [10.1038/s41597-024-03774-3](https://doi.org/10.1038/s41597-024-03774-3)) | 104 imágenes de la semana 20 con puntos de referencia | [PV] | [PV] | Muestra pequeña |
| JNU-IFM, IUGC, FUGC | Intraparto o cérvix | [PV] | [PV] | Otra pregunta |

### 2.2 Qué haría falta para usar Multicentre Fetal Biometry en D

- **Excluir el subconjunto HC18:** ya se usó en H27. La réplica solo tendría sentido sobre **FP y UCL**, que son
  otros centros, otros equipos (incluido Aloka) y otros operadores.
- **La referencia cambia de tipo:** son pares de puntos de calibre (BPD, OFD), no una máscara con su perímetro. El
  certificado de H27 mide la circunferencia por ajuste de elipse. El preregistro tendría que fijar, antes de abrir
  las imágenes:
  - qué medida se compara (ejes de la elipse frente a BPD y OFD, o una circunferencia derivada de ellos);
  - cómo se trata la convención de calibre (exterior-exterior frente a exterior-interior), que los propios autores
    señalan como fuente de sesgo con HC18.
- **Escala:** en FP y UCL los milímetros salen de la regla dibujada en pantalla, recuperada por los autores, no de la
  cabecera DICOM. Los autores lo declaran como límite.
- **Licencia NC-SA:** ADR-006 admite licencias no comerciales solo para investigación y sin redistribución. Las
  imágenes no entrarían en el repositorio; solo resultados agregados y sumas de comprobación.
- **Discrepancia por aclarar [PV]:** Di Vece et al. sitúan FP en «Vall d'Hebron y Sant Joan de Déu»; el artículo
  original de FP dice «Hospital Clínic y Hospital Sant Joan de Déu» (BCNatal). No cambia la licencia ni la ética
  declarada, pero se anota.

## 3. Decisión que corresponde al autor

La descarga de Multicentre Fetal Biometry v2 (un archivo de 1,59 GB, CC BY-NC-SA 4.0, UCL Research Data Repository)
**no está autorizada**. Cumple las condiciones 1, 2, 4 y 7 de ADR-006 según lo comprobado hoy; la 5 (preregistro antes
de abrir) se cumpliría escribiendo el preregistro antes de descargar.

## 4. R2 y R3

No se ejecutaron hoy. Quedan fijadas en la auditoría v4 §5.3.
