# ADR-007: qué significa «5D» en geovida

- **Estado:** **Propuesta** (30 nov 2026), pendiente de aprobación del autor. Mientras no se apruebe, rige el README
  (eje de escala de medición), que es la definición más antigua y la única con código.
- **Fecha:** 30 de noviembre de 2026
- **Decisor:** autor del proyecto
- **Depende de:** ADR-001 (base canónica), `docs/PREREGISTRO_H9_H10.md` (H10d), `src/geovida/scaleaxis.py`
- **Modifica, si se aprueba:** `docs/AUDITORIA_V3_2026-11-29.md` §5 (pasa a llamarse «modelo contextual») y la fila 7
  de `docs/INFORME_DE_PROGRESO.md`

## Contexto: tres documentos dicen tres cosas

| Documento | Qué llama «5D» | ¿Hay código? |
|---|---|---|
| `README.md` (§ «Lo que este proyecto NO afirma») y `docs/exposicion/GUION.md` | Un **eje de escala de medición**: la misma imagen, medida otra vez más gruesa | Sí: `src/geovida/scaleaxis.py` (v0.4) |
| `docs/AUDITORIA_V3_2026-11-29.md` §5 | 𝓜(x, y, z, t, **c**), con **c** un vector categórico de contexto (especie, estadio, estructura, modalidad, atlas, lote) | No: «Propuesto» |
| `docs/INFORME_DE_PROGRESO.md`, fila 7 | «Contexto 5D»: **no iniciada** | No |

La contradicción es real: un lector del README cree que 5D existe; uno del informe cree que no. Además, en bioimagen
«5D» ya significa x, y, z, canal y tiempo (OME-NGFF), así que cualquier uso propio tiene que decir que es otra cosa.

## Lo que se comprobó

- `scaleaxis.py` degrada cada imagen ×2 y ×4 por promedio de bloques, vuelve a segmentar y medir con el mismo
  segmentador, y usa la deriva entre niveles como señal de que la medida nativa no ha convergido. Transfiere ideas
  conocidas (Roache 1994; Coeurjolly, Lachaud y Roussillon 2012; SIMEX, Cook y Stefanski 1994), citadas en el módulo y
  en `docs/ANTECEDENTES_V04.md`.
- **Evidencia:** H10d («el eje de escala aporta») quedó **apoyada en 6 de 6 condiciones, solo en simulación**
  (`docs/RESULTADOS_V04.md`). Aporta poco con el segmentador `global` y bastante con Otsu y suavizado. No hay
  evaluación con datos reales ni con segmentaciones expertas.
- El vector **c** de la auditoría v3 no es una coordenada: sus componentes son categóricos, no tienen métrica ni orden
  entre especies, y la auditoría misma los trata como estratos o covariables.

## Decisión propuesta

1. **«5D» en geovida es 𝓜(x, y, z, t, s)**:
   - x, y, z: coordenadas físicas en mm cuando la calibración lo permite (`calibcheck`); si no, en vóxeles, sin
     mezclar;
   - t: el estadio o tiempo, con la distinción obligatoria entre **tiempo longitudinal real** (el mismo espécimen en
     varias adquisiciones; hoy no hay ningún dato así) y **pseudo-tiempo transversal** (especímenes distintos por
     estadio; todo lo que existe hoy);
   - **s: escala de medición**, definida como el factor de engrosamiento k ∈ {1, 2, 4} del tamaño de vóxel
     (h_k = k·h_0), obtenido por promedio de bloques de la imagen nativa. s = 1 es la adquisición; s > 1 son medidas
     derivadas de la misma adquisición.
2. **s es una dimensión de la medición, no del espécimen.** Una medida m(s) se informa con su nivel; la deriva
   |ln(m(s)/m(1))| es una señal de fiabilidad, no una magnitud biológica.
3. **El contexto biológico (especie, sistema de estadios, estructura, modalidad, atlas, lote, genotipo) es
   metadato o covariable, nunca una dimensión.** La tabla y las reglas de comparabilidad de la auditoría v3 §5 se
   conservan tal cual bajo el nombre **«modelo contextual»**.
4. **Límites que se declaran con la definición:**
   - solo se puede engrosar, no refinar: una deriva pequeña es necesaria pero no suficiente;
   - el promedio de bloques no reproduce la función de dispersión de una adquisición real a menor resolución;
   - un rasgo que la imagen nativa ya perdió es invisible en todos los niveles;
   - los números de Betti son discretos: se comprueba si coinciden entre niveles, no se extrapolan.

## Consecuencias

- La fase 5 del mandato («definición matemática acordada mediante ADR, prototipo funcional y pruebas de escala»)
  tiene ya el prototipo (`scaleaxis`) y pruebas en simulación. **Lo que falta es evidencia con datos reales**: medir
  la deriva entre escalas sobre segmentaciones expertas y comprobar si predice el error frente a esa referencia. Es
  la línea secundaria A de `docs/AUDITORIA_V4_FASE0_2026-11-30.md` §8 y necesita un conjunto con segmentación manual y
  licencia verificada (candidato: Matula et al. 2021, CC0, `docs/estado_del_arte/FICHAS_REFERENTES.md` §7; la
  descarga necesita autorización).
- El «modelo contextual» no se construye hasta que su criterio de entrada se cumpla: al menos dos contextos
  comparables con datos reales y el efecto del atlas evaluable (hoy no lo es, `docs/morpho_trace/RESULTADOS_ATLAS_v3.md`).
- Si en el futuro se quisiera añadir una adquisición real a varias resoluciones (no simulada), s pasaría a tener dos
  tipos (derivada y adquirida); eso requeriría un ADR nuevo.

## Alternativas descartadas

- **5D = contexto c** (auditoría v3 §5): sus componentes no son coordenadas, y llamarlo dimensión invita a
  interpolar entre especies o modalidades, que es justo lo que sus propias reglas prohíben.
- **5D = canal (OME-NGFF):** no responde a ninguna pregunta actual; geovida trabaja con un canal por volumen.
- **No usar «5D»:** sería lo más limpio, pero el término ya está en el README, la presentación y el mandato. Se
  conserva con su definición explícita.
