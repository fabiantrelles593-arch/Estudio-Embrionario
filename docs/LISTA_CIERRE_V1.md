# Lista de cierre de la versión 1.0 de investigación (9 dic 2026)

> Documento de gestión. Aplica la definición de «culminar» de `docs/QUE_FALTA_PARA_CULMINAR.md` §1 y la decisión
> ADR-008. No contiene resultados nuevos.
> **9 dic 2026:** el autor aprobó por escrito el manuscrito v1.1-draft y la biografía, confirmó el correo del
> proyecto con el visto bueno de un adulto responsable y autorizó la etiqueta `v1.0.0` sin fusionar la PR #3.
> El envío a la revista lo sigue haciendo el autor.

## 1. Los tres criterios de la v1.0

| # | Criterio | Estado el 9 dic | Evidencia | Falta |
|---|---|---|---|---|
| 1 | Cada fase está cerrada o cerrada con su límite declarado | **Cumplido para las fases 0–9** | `docs/INFORME_DE_PROGRESO.md` §2, tabla «estado tras ADR-008» | La fase 10 se cierra con los criterios 2 y 3 |
| 2 | Manuscrito enviado a T-USON | **Aprobado (9 dic); falta el envío** | v1.1-draft aprobada en `docs/manuscrito/tuson/manuscript_tuson.tex` (sección III-H con H37; 7 de 14 páginas), con el correo del proyecto | La foto o «sin foto» y el envío por el IEEE Author Portal (fecha fijada: 9 dic 2026) |
| 3 | Versión etiquetada, CI en verde y reproducción comprobada | **Autorizada el 9 dic: etiqueta `v1.0.0`** | Notas en `docs/NOTAS_VERSION_1_0.md`; suite local y CI en verde antes de etiquetar | La comprobación en un segundo equipo queda como límite escrito (§3) |

## 2. Lo que solo puede hacer el autor

- [x] Leer el manuscrito v1.1-draft y la biografía, y decir «apruebo» por escrito (9 dic).
- [x] Decidir si entra H37: sí (9 dic); aplicado en la v1.1-draft.
- [x] Crear el correo del proyecto, con el visto bueno de un adulto responsable (9 dic): exilyungeovida@gmail.com.
- [x] Elegir la fecha de envío: 9 dic 2026.
- [ ] Elegir la foto, o enviar sin foto si la revista lo permite.
- [ ] Enviar por el IEEE Author Portal, con la tutora legal si la revista pide firmar formularios.
- [x] Autorizar la etiqueta `v1.0.0` (9 dic, sin fusionar la PR #3).

## 3. Lo que preparo yo cuando el autor autorice la etiqueta

1. Subir la versión a `1.0.0` en `pyproject.toml`, `CITATION.cff` (con `date-released`) y la cabecera del
   `README.md`. Hoy esos tres archivos dicen 0.11, aunque el trabajo ha seguido después; no se cambia antes de la
   autorización para que el número no anuncie una versión que no existe.
2. Correr la suite completa y esperar la CI en verde en la rama `geovida/v0.1-desde-cero`.
3. Crear la etiqueta anotada `v1.0.0` **sobre la rama de trabajo**, no sobre `main`, y subirla. La PR #3 sigue sin
   fusionar: fusionarla es otra decisión del autor.
4. Escribir las notas de la versión (§5) en `docs/NOTAS_VERSION_1_0.md`.
5. Citar la etiqueta en el manuscrito solo si el autor lo pide. Hoy el manuscrito cita la rama de trabajo, por
   decisión del 29 nov.

**Comprobación en un segundo equipo.** Recomendable: la suite corre en el equipo de trabajo y en la CI (Ubuntu, Python 3.12
y 3.13), pero los estudios con datos reales solo se han ejecutado en el equipo de trabajo, nunca en otro equipo con
las descargas hechas desde cero (`docs/REPRODUCCION.md`). Si nadie puede hacerla antes de la etiqueta, queda como límite escrito en las notas de la versión.

## 4. Texto de la autorización (para copiar)

> Autorizo crear la etiqueta `v1.0.0` sobre la rama `geovida/v0.1-desde-cero`, con los cambios de versión de §3.
> No autorizo fusionar la PR #3.

## 5. Borrador de las notas de la versión

**Geometría de la Vida 1.0 (investigación).** Plataforma abierta, con licencia MIT, para medir la forma de embriones
en imagen sabiendo cuánto error mete cada paso:

- **Motor de medida 2D y 3D** con fantomas de verdad conocida (volumen, área, topología), certificado por medida
  (verde, amarillo o rojo) y guardia de dominio que se abstiene fuera de la calibración.
- **Protocolo de luz por caso**, preregistrado y probado en ecografía 3D de ratón y en ecografía fetal 2D humana
  pública (HC18 y una réplica externa en Multicentre Fetal Biometry).
- **Estudios numerados H1–H37 y proyectos asociados** (P3, ONTO-MAP, MORPHO-TRACE, E3), cada uno con criterios en
  git antes de medir. Los resultados negativos, no evaluables o archivados se publican igual (índice en
  `docs/clinico/TRAZABILIDAD.md`).
- **Límites declarados** (ADR-008): sin anotación manual independiente (MT-D), eje de escala con una sola fuente,
  σ_s real solo en insecto, `real2d` sin validar en imagen real (H37 rechazada), sin revisión científica externa ni
  validación clínica.

> **Solo investigación y educación.** No es un dispositivo médico ni sirve para diagnóstico, cribado o selección
> de embriones.
