# Qué falta para culminar Geometría de la Vida (8 dic 2026)

> Documento de gestión. No aporta resultados nuevos: reúne lo que dicen `docs/INFORME_DE_PROGRESO.md`,
> `docs/AUDITORIA_V4_FASE0_2026-11-30.md` §9 y los documentos de resultados de cada estudio. Si alguno de ellos se
> contradice con este, manda el documento de origen.

## 1. Qué significa «culminar»

El mandato no fija un final. Una plataforma de investigación nunca se termina del todo, así que aquí se propone una
meta concreta y comprobable: la **versión 1.0 de investigación**. Se alcanza cuando:

1. cada fase del roadmap está **cerrada**, o **cerrada con su límite declarado** (lo que no se pudo hacer, escrito
   y con su motivo);
2. el manuscrito está **enviado** a T-USON;
3. existe una **versión etiquetada** del código, con la CI en verde y la reproducción comprobada.

**Queda fuera de esta meta** el uso clínico. La fase 9 (validación externa y traslación) necesita especialistas,
comité de ética, validación independiente y, si hubiera uso clínico, registro en DIGEMID. Con los medios de este
proyecto solo se puede cerrar su parte documental. Llevarla más lejos sería otro proyecto, con una institución
detrás.

Esta definición es una propuesta: el autor puede cambiarla. **8 dic:** `docs/adr/ADR-008-cierre-v1-con-limites.md`
propone cómo cerrar cada fase que hoy depende de terceros, con su límite escrito.

> **8 dic, al final del día:** ADR-008 está aceptada. H36 cerró la fase 6 (σ_s real = 0,20) y H37 cerró la fase 3
> con un resultado negativo (`real2d` falla en ecografía real). Ya solo queda abierta la fase 10, que depende del
> autor: manuscrito, correo del proyecto, envío y versión etiquetada. Las tablas de abajo son anteriores a esta nota;
> el estado al día está en `docs/INFORME_DE_PROGRESO.md` §2.
>
> **9 dic:** la lista de comprobación de la v1.0, con lo que hace el autor y lo que hago yo tras su autorización,
> está en `docs/LISTA_CIERRE_V1.md`. La propuesta de añadir H37 al manuscrito está en
> `docs/manuscrito/PROPUESTA_V1_1_H37.md`. README, CITATION.cff y la trazabilidad (H35–H37) están al día.
>
> **9 dic, más tarde:** el autor aprobó el manuscrito v1.1-draft, confirmó el correo del proyecto y autorizó la
> etiqueta `v1.0.0` (`docs/NOTAS_VERSION_1_0.md`). Para la meta 1.0 solo falta **el envío** a T-USON, con su fecha.

## 2. Estado por fase

| Fase | Estado | Lo que falta | Quién lo desbloquea |
|---|---|---|---|
| 0 · Auditoría | Cerrada | — | — |
| 1 · Estado del arte | Parcial | Scopus y Web of Science; un segundo revisor del cribado | Acceso institucional; una persona |
| 2 · Pregunta y protocolo | Cerrada | Revisión por un asesor externo (recomendada, no bloquea) | Un asesor |
| 3 · Motor 2D | Parcial | Validar `real2d` con más de una imagen real (hoy n = 1) | Claude puede proponer un preregistro; aprueba el autor |
| 4 · Motor 3D | Cerrada | — | — |
| 5 · MORPHO-TRACE | Parcial | **MT-D**: anotación manual independiente de los landmarks 17–22. Después, publicar MT-K (decisión K2) | Un anotador con formación; lo busca el autor |
| 6 · Modelado 4D | Parcial | Datos longitudinales reales del mismo espécimen; hoy solo hay pseudotiempo y simulación. **R5 (8 dic)** encontró un candidato: SLICE-2, embriones de *Tribolium* con licencia CC BY 4.0 (`docs/estado_del_arte/BUSQUEDA_R5_LONGITUDINAL_2026-12-08.md`) | El autor: decidir si se preregistra un estudio sobre SLICE-2 |
| 7 · Eje de escala (5D) | Parcial | H34 apoyó el eje como descriptor con **una sola fuente**. H35 no fue evaluable. La única réplica posible es FeTA | El autor, con un adulto responsable: cuenta en Synapse y términos (datos humanos, ADR-006) |
| 7 · Modelo contextual | No iniciado | Por diseño espera a que se cierre la fase 5 | MT-D |
| 8 · Investigación prenatal | Parcial | FI-1 (fotos de impresión) bloqueado por G0-ética; H26 (réplica en NYU) espera respuesta | El autor: ética y consentimiento; enviar la solicitud a NYU |
| 9 · Validación externa | Parcial (solo documental) | Especialistas, ética, validación independiente | Fuera de la meta 1.0 (§1) |
| 10 · Publicación | Parcial | Aprobar el manuscrito v1.0 y la biografía, correo del proyecto, fecha, foto y envío | El autor |

**Fase 1 de estabilización (auditoría v3):** solo queda **E4**, los fallos de órdenes en el equipo del autor. Para
arreglarlos hacen falta los mensajes de error.

## 3. Lo que solo puedes hacer tú

En el orden en que más desbloquean:

1. **Manuscrito T-USON:**
   - leer y aprobar la v1.0 y la biografía (la frase «t-uson es perfecto» no se anotó como aprobación);
   - crear el correo del proyecto, con el visto bueno de un adulto responsable (nunca el gmail personal);
   - decidir la fecha y la foto;
   - hacer el envío.
2. **Buscar un anotador para MT-D.** La convocatoria está redactada (`docs/morpho_trace/CONVOCATORIA_ANOTADOR_MTD.md`).
   Sin anotador quedan paradas la fase 5, la publicación de MT-K y el modelo contextual.
3. **Enviar la solicitud de H26 a NYU.**
4. **Pasarme los mensajes de error de E4** cuando una orden falle en tu equipo.
5. **Decidir sobre FeTA**, con un adulto responsable. Es lo único que puede replicar H34.
6. **Autorizar la versión etiquetada** (v1.0) cuando se cumpla lo demás.
7. **FI-1** sigue bloqueado hasta que G0-ética esté completo (`docs/DATOS_REALES_Y_ETICA.md` §3).

## 4. Lo que depende de terceros

- Acceso a Scopus y Web of Science (institucional).
- Un segundo revisor para la revisión sistemática.
- Un asesor externo que revise protocolos.
- Confirmación escrita de licencia del BioImage Archive (S-BIAD441) y de Penn State (UniCoN). Hoy no hacen falta.
- Revisión del inglés del manuscrito (recomendada).
- Comprobar la reproducción en un segundo equipo.

## 5. Lo que puedo seguir haciendo sin ti

| Tarea | Fase | Qué sale |
|---|---|---|
| ~~Búsqueda registrada de datos longitudinales reales~~ hecha el 8 dic (R5): un candidato, SLICE-2 | 6 | Si el autor quiere, borrador de preregistro sobre SLICE-2 |
| Estudiar si HC18, ya descargado y permitido por ADR-006, sirve para validar `real2d` con muchas imágenes | 3 | Borrador de preregistro para que lo apruebes |
| Mantener al día el informe, la trazabilidad y las erratas | todas | Documentos coherentes con el código |
| Mantener la CI en verde y revisar el código ante cada cambio | todas | — |

## 6. Lo que ya no se va a hacer, y por qué

- **Más intentos de registro con SimpleITK:** decisión F4 del autor, tras MT-F.
- **Un estudio nuevo sobre las máscaras de Matula** o sobre el atlas E14.5 de LAMA: lo prohíben los §6 de H34 y §7
  de H35.
- **El subpaquete `geovida.studies`:** rompería las huellas SHA-256 de los preregistros cerrados.
- **Un lector OME-TIFF:** solo se hará si un conjunto aprobado lo necesita.
