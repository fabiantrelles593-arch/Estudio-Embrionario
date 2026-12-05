# Preregistro H32 (BORRADOR): ¿conserva la guardia de estructura las cabezas nuevas sin perder seguridad? (línea D)

> **Estado: APROBADO por el autor el 5 dic 2026, tal como estaba escrito, con el paso 1 de la descarga** («Aprobar y
> paso 1»). El paso 2 (imágenes) sigue pendiente de D-3.
> *(Texto original del estado: «BORRADOR, 5 dic 2026».)* No se ha descargado ni abierto ninguna imagen. Para pasar a definitivo hacen falta
> la aprobación del autor tal como esté escrito y las decisiones de §9. Después: G0 (solo el readme y los CSV) →
> código y pruebas → congelado con huella anotada aquí → subida a GitHub → descarga de imágenes y medida única.
> **Solo investigación metodológica.** No es cribado, diagnóstico ni ayuda clínica; el semáforo no es un diagnóstico.

## 1. De dónde viene

- **H31 (5 dic 2026):** la guardia de estructura (umbral t = 1,1278 de rim_ratio, fijado de antemano) dejó 6 verdes de
  425 en abdómenes nuevos frente a 17 de la guardia de H27. **H31a apoyada, H31b no apoyada** (cociente 0,35, IC hasta
  0,60). La guardia de H27 también cumplía H31a: la primaria no comparaba con la guardia anterior.
- **Hueco que dejó H31:** la retención de cabezas (H31c) solo se midió en datos ya usados (puerta D, 94,4 %). **Nunca
  se ha comprobado en cabezas nuevas** si la guardia nueva quita verdes buenas, ni si las verdes que quedan son tan
  seguras como antes.
- **Lección aplicada** (`docs/SINTESIS_CERTIFICADO.md` §8): las dos hipótesis primarias de H32 comparan la guardia
  nueva con la de H27 en las mismas imágenes; ninguna se puede cumplir con la guardia antigua por sí sola.

## 2. Pregunta e hipótesis

- **Pregunta:** en imágenes de cabeza fetal de otro conjunto, nunca usadas, ¿la guardia de H31, sin ningún cambio,
  conserva casi todas las verdes de la guardia de H27 y deja verdes igual de seguras?
- **H32a (primaria):** retención = verdes con la guardia de H31 / verdes con la guardia de H27, en todas las imágenes
  de cabeza. **Apoyada si el límite inferior del IC 95 % es ≥ 0,90.**
  - Una cabeza retirada es una pérdida: la guardia de estructura solo debería actuar fuera de propósito.
- **H32b (coprimaria, no inferioridad):** proporción de verdes que fallan (|error de HC| > 5 % frente a la referencia),
  solo en cortes transtalámicos. **Apoyada si el límite superior del IC 95 % de la diferencia (H31 − H27) es ≤ +1
  punto porcentual.**
  - La guardia nueva solo quita verdes. Si quitara sobre todo verdes buenas, la proporción de fallos subiría.
- **H32c (descriptiva):** fallo entre verdes con cada guardia, cobertura y retención por plano (transtalámico,
  transcerebeloso, transventricular). La HC se define en el corte transtalámico; los otros dos planos solo cuentan para
  la retención (H32a).
- **H32d (descriptiva):** por qué se retiran las verdes de cabeza (rim_ratio < t, axis_ratio fuera), como en H31 §5.

## 3. Qué se mide (todo congelado de antes)

- Red, s_flip, s_fit, guardia de dominio, τ = 5 % y regla de luz: los de H27 (congelado de H27).
- Guardia de estructura: la de H31 (congelado `29c6a9f8…`): rim_ratio ≥ 1,1278 y ≤ 9,7831, axis_ratio 0,6895–0,9146.
- **Nada se recalibra.** El único código nuevo es el lector del conjunto y el ejecutor; se prueban con datos sintéticos
  antes de abrir ninguna imagen.
- **Referencia de HC:** la elipse ajustada a la máscara del cráneo publicada con el conjunto (`h27.hc_from_mask`), con
  el tamaño de píxel del CSV del conjunto. Si G0 muestra que el conjunto no trae máscara del contorno craneal, H32b
  queda «no evaluable» y solo se informa H32a.

## 4. Datos

### 4.1. Candidatos revisados el 5 dic 2026 (solo las fichas públicas)

| Conjunto | Licencia | Tamaño de píxel | Para H32 |
|---|---|---|---|
| ACOUSLIC-AI (entrenamiento) | CC BY-NC-SA 4.0 | Sí | **Agotado**: H29 y H31 usaron todos los casos públicos |
| Multicentre Fetal Biometry | CC BY-NC-SA 4.0 | Sí | **Usado** (H28, H30, puerta D de H31) |
| FETAL_PLANES_DB (doi:10.5281/zenodo.3904280) | CC BY 4.0 | **No** | No sirve: la guardia necesita el píxel en mm |
| Planos de cinco países africanos (Sendra-Balcells et al. 2023, doi:10.5281/zenodo.7540448) | CC BY 4.0 | **No** según la ficha | No sirve, por lo mismo |
| **Large-Scale Annotation Dataset for Fetal Head Biometry** (Alzubaidi et al. 2023, Data in Brief, doi:10.1016/j.dib.2023.109708; datos doi:10.5281/zenodo.8265464 v2) | **CC BY 4.0** | **Sí**, CSV en mm según la ficha | **Candidato**: 3832 imágenes de cabeza en tres planos |

- **No hay ningún conjunto público sin usar con cortes de abdomen u otros planos y tamaño de píxel.** Por eso H32 no
  vuelve a la pregunta de H31b: esa pregunta queda cerrada con un resultado negativo.

### 4.2. Riesgos del candidato que G0 tiene que resolver antes de descargar imágenes

1. **Solapamiento con datos ya usados.** La ficha no dice de dónde salen las imágenes. Si vienen de FETAL_PLANES_DB
   (Barcelona), pueden coincidir con el subconjunto FP de Multicentre Fetal Biometry, usado en H28 y H30. Hay que
   excluirlas. Si el solapamiento no se puede identificar, H32 se cierra sin medir.
2. **Tamaño de píxel.** Hay que saber si es de los metadatos del equipo o una estimación de los autores (la ficha cita
   un método propio de conversión), y a qué versión de las imágenes corresponde (tamaño original o redimensionadas a
   959 × 661).
3. **Sin identificador de paciente** en la ficha. Si no lo hay, el IC se calcula por imagen y se declara que puede ser
   demasiado estrecho.
4. **Ética:** la ficha dice que las imágenes estaban anonimizadas. Hay que leer la declaración de ética del artículo.

### 4.3. Descarga [D-1, la autoriza el autor]

- **Paso 1, solo en G0:** el `Readme.txt` (3,9 kB) y el artículo de Data in Brief. Ninguna imagen.
- **Paso 2, después del congelado:** las imágenes de los tres planos en la versión a la que corresponda el CSV de
  píxel: unos 1,0 GB (tamaño original) o 1,4 GB (redimensionadas), según la ficha de Zenodo, contando también
  el archivo «Diverse Fetal Head Images». G0 dice si ese archivo entra en las 3832 imágenes y a qué plano pertenece.
- Las imágenes se quedan en `data/`, fuera del repositorio, como en ADR-006, aunque la licencia permitiría
  redistribuirlas. Al repositorio solo van números agregados.

## 5. Puertas

- **G0 (sin imágenes):** con el readme, los CSV y el artículo: origen de las imágenes, regla para excluir el
  solapamiento, fuente y versión del tamaño de píxel, existencia de máscara del cráneo, identificador de paciente,
  ética y recuento de imágenes por plano. Cualquier respuesta que impida medir cierra H32 «no evaluable por diseño».
- **Solapamiento:** si hace falta comparar imágenes para encontrarlo, se hace solo con una huella perceptiva de la
  imagen, sin pasar ninguna por la red, y antes del congelado. El número de excluidas se anota aquí.
- **Congelado:** lector, ejecutor, lista de imágenes y congelados de H27 y H31, con huella SHA-256 anotada en este
  documento antes de medir. El ejecutor se niega a medir si alguna huella no coincide.
- **Evaluabilidad:** H32a necesita ≥ 300 verdes con la guardia de H27; H32b, ≥ 150 verdes transtalámicas con la
  guardia de H27 y ≥ 10 fallos entre ellas. Si no, la hipótesis que corresponda es «no evaluable».
- **Medida única:** se mide una sola vez. El informe se escribe con un generador publicado antes de medir, como el de
  H31.

## 6. Lo que no se podrá concluir

- Nada sobre la guardia fuera de propósito (no hay datos nuevos de otros planos).
- Nada clínico, ni sobre otros equipos que no estén en el conjunto.
- Si las imágenes vienen de un solo centro, nada sobre otros centros.
- Una cabeza retirada no significa que la medida fuera mala; una cabeza conservada no significa que la medida sea buena.

## 7. Predicciones (antes de ver nada)

| Predicción | Probabilidad |
|---|---|
| G0 permite medir (origen, solapamiento y píxel resueltos) | 50 % |
| H32a apoyada, si se mide | 60 % |
| H32b apoyada, si se mide | 55 % |

## 8. Tamaño esperado (antes de ver nada)

- Con 3832 imágenes y una cobertura de verdes parecida a la de H27 (≈ 90 %), habría unas 3400 verdes con la guardia de
  H27. Si la retención real fuera del 94 %, el IC 95 % por imagen tendría una anchura de unos ±0,8 puntos; con
  agrupación por paciente desconocida, la anchura real será mayor. Son supuestos, no datos.

## 9. Decisiones abiertas

| Id | Decisión | Quién |
|---|---|---|
| D-1 | Autorizar el paso 1 de la descarga (readme y artículo, sin imágenes) | **Autor, 5 dic 2026: autorizado** |
| D-2 | Aprobar el borrador tal como está o pedir cambios (en particular los criterios 0,90 y +1 punto) | **Autor, 5 dic 2026: aprobado tal como está escrito** |
| D-3 | Autorizar el paso 2 (imágenes, ~1 GB), solo después de G0 y del congelado | Autor |

## 10. G0 (5 dic 2026, sin abrir ninguna imagen)

Fuentes: el artículo (Alzubaidi et al. 2023, doi:10.1016/j.dib.2023.109708, leído en PubMed Central), el `Readme.txt`
(3944 bytes) y, de cada zip de Zenodo, solo el directorio central y los CSV de tamaño de píxel, leídos por rangos HTTP.
Ninguna imagen se ha descargado ni abierto. Los archivos quedan en `data/h32_alzubaidi/`, fuera del repositorio.

| Pregunta de G0 | Respuesta |
|---|---|
| Origen | **Dos conjuntos ya conocidos.** Las 999 «Diverse Fetal Head Images» son el entrenamiento de HC18 (`000_HC.png`…), con el que se ajustó y probó H27. Las 2833 de los tres planos son de FETAL_PLANES_DB (BCNatal, Barcelona) y conservan su nombre original con el número de paciente |
| Solapamiento con lo ya usado (por nombre) | **Transtalámico: 1562 de 1565 imágenes ya se usaron** en H28, H30 y la puerta D de H31 (subconjunto FP de Multicentre Fetal Biometry). Transventricular (584) y transcerebeloso (684): ninguna imagen usada, pero 398 de 436 y 516 de 551 pacientes sí. Sin ningún paciente usado quedan 93 imágenes de 73 pacientes |
| Tamaño de píxel | Un valor por imagen en el CSV, para las imágenes redimensionadas a 959 × 661. FETAL_PLANES_DB no lo trae, así que es una estimación de los autores. En las 1562 imágenes transtalámicas que también tienen la calibración de Multicentre, el cociente Alzubaidi / Multicentre tiene mediana 1,035 (percentiles 5–95: 0,99–1,43; extremos 0,45 y 2,28) |
| Redimensionado | Las imágenes originales tenían proporciones de 1,4 a 1,65 y se llevaron todas a 959 × 661: en parte de ellas el píxel deja de ser cuadrado, y un solo valor por imagen no lo recoge |
| Referencia de HC | Elipse de la «región del cerebro, cráneo incluido», dibujada por un doctorando. La validación fue de localización correcta o incorrecta, no de precisión de la medida |
| Identificador de paciente | Sí, en el nombre del archivo (planos de FETAL_PLANES_DB) |
| Ética | Imágenes públicas ya anonimizadas (CC BY 4.0); exención del comité de HBKU (QBRI-IRB-2023-24). Las de FETAL_PLANES_DB tienen además la aprobación del comité de BCNatal citada en H28 |

**Consecuencias según §5:**

- **H32b no es evaluable por diseño.** Necesita cortes transtalámicos nuevos y no queda ninguno (3 imágenes).
- **H32a solo podría medirse en 1268 imágenes transventriculares y transcerebelosas** que nunca pasaron por la red,
  pero son del mismo centro, de casi los mismos pacientes que la puerta D de H31, y con un tamaño de píxel estimado que
  se aparta de la calibración de Multicentre (mediana +3,5 %, colas de más del 40 %). No sería el «otro conjunto» de la
  pregunta (§2).
- **No se descarga ninguna imagen (D-3 sin pedir).** Medir H32a en esas condiciones exigiría cambiar el preregistro;
  la decisión es del autor (D-4).

| Id | Decisión | Quién |
|---|---|---|
| D-4 | Cerrar H32 como «no evaluable por diseño» o enmendarlo para medir solo H32a en las 1268 imágenes, declarando sus límites antes de descargar | **Sin respuesta expresa del autor** (5 dic 2026: «continúa con el desarrollo»). Se aplica el texto aprobado (§11) |

## 11. Cierre (5 dic 2026)

**H32 queda cerrado como «no evaluable por diseño»**, sin descargar ni abrir ninguna imagen.

- El texto aprobado (§5) dice que cualquier respuesta de G0 que impida medir cierra H32. H32b no se puede medir (no
  quedan cortes transtalámicos nuevos), y H32a no puede responder la pregunta de §2 («imágenes de cabeza fetal de otro
  conjunto»): las únicas imágenes sin usar son del mismo centro y de casi los mismos pacientes que la puerta D de H31.
- No se cambió ningún criterio. Medir H32a en las 1268 imágenes exigiría una enmienda, que solo puede pedir el autor
  (D-4). Como no se ha descargado nada, esa opción sigue abierta.
- **Lo que deja G0, sin medir nada:**
  - el conjunto de Alzubaidi et al. 2023 no es independiente de HC18 ni de Multicentre Fetal Biometry (FP);
  - su tamaño de píxel, estimado por los autores, se aparta de la calibración de Multicentre (mediana +3,5 %), lo que
    importa con una tolerancia del 5 %.
- **Estado de la línea D:** no queda ningún conjunto público, sin usar y con tamaño de píxel, para seguir probando la
  guardia con datos humanos. El siguiente paso de la línea necesita datos nuevos (una colaboración o un conjunto que se
  publique), no otro análisis de los mismos.
