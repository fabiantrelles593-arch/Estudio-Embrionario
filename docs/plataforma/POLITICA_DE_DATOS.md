# Política de datos de la plataforma GEOVIDA

Fase 8 del prompt maestro de reingeniería (13 dic 2026).

> **Qué es este documento.** Describe lo que el software y el sitio hacen con los datos, tal como está programado y
> comprobado hoy. **No es un texto legal.** Los textos legales (términos, privacidad, cookies) siguen siendo los
> borradores de `docs/portal/LEGAL_BORRADORES.md`: ninguno está en vigor hasta que los revisen un adulto responsable
> y un asesor jurídico. Geometría de la Vida es un proyecto de investigación personal, no una entidad legal, y no
> tiene aprobación ética institucional propia.

## 1. Datos de las personas que visitan el sitio

- El sitio no tiene cuentas, formularios que envíen datos, cookies propias ni analítica.
- Lo que se carga en el laboratorio se procesa en el navegador y no se envía a ningún servidor: el sitio no tiene
  servidor propio.
- El sitio pide no cargar imágenes de personas ni datos identificables, aunque no salgan del dispositivo. No hay carga
  pública de ecografías.
- Los servicios de terceros que intervienen son Netlify, que aloja el sitio y registra las peticiones como cualquier
  servidor web, `cdn.jsdelivr.net`, que sirve Pyodide al laboratorio y al visor, y Google Fonts, que sirve las
  tipografías. Cada uno trata las peticiones según sus propias condiciones.

## 2. Datos científicos que usa el proyecto

Solo se usan conjuntos publicados por sus autores, con la licencia anotada **por registro de la fuente** (ERRATA E32).
El estado de cada uno en el visor está en `portal/bioimagen.json`:

| Conjunto | Licencia | En el sitio |
|---|---|---|
| Qiu et al. 2021, ecografía 3D de embriones de ratón | CC BY | Cortes derivados en el visor |
| MusMorph / IMPC, micro-TC de ratón | CC BY 4.0 | Cortes derivados en el visor |
| Matula et al. 2021, máscaras de la cápsula nasal de ratón | CC0 1.0 | Solo las máscaras, en el visor y en la comparación entre estadios |
| Atlas E14.5 de LAMA | CC BY 4.0 | Solo las etiquetas, en el visor |
| SLICE-2 (*Tribolium castaneum*) | CC BY 4.0 | Solo metadatos (H36); ninguna imagen |
| HC18, ecografía fetal 2D | CC BY 4.0 | Seis casos con su contorno en Motor 2D, publicados antes de esta reingeniería; no están en el visor |
| Atlas MusMorph de FaceBase | No declarada en la ficha | No se redistribuye |
| Pesos de la red MEMOS | No declarada para los pesos | No se redistribuyen |
| Multicentre Fetal Biometry, ACOUSLIC-AI | CC BY-NC-SA 4.0 | Ninguna imagen: el autor decidió no publicar imágenes fetales de estos conjuntos hasta una revisión adulta (11 dic 2026) |

Reglas que aplica el código:

- Un conjunto sin licencia de redistribución demostrada no tiene derivados en el sitio (`VIEWER_STATE` en
  `scripts/build_bioimagen.py`; `tests/test_bioimagen.py`).
- Los conjuntos fetales no se presentan como embriones humanos.
- Una imagen sintética, un fantoma o un modelo conceptual nunca se presenta como observación real; cada uno lo dice.
- Las segmentaciones dicen si son manuales, propagadas por registro o de un atlas, y los resultados del motor dicen
  que son del motor.

## 3. Almacenamiento

| Qué | Dónde | En git |
|---|---|---|
| Originales descargados | `data/external/` en el equipo del autor | No |
| Datos privados o pendientes de permiso | `data/private/`, `data/pending_permission/` | No |
| Derivados del visor y de los estadios | `results/bioimagen/`, `results/estadios/` | No (se regeneran con sus scripts) |
| Resultados de los estudios | `results/<estudio>/` | Sí, y no se modifican después de medirse |
| Sitio construido | `portal/site_multi/` | No |

- Lo publicado no contiene rutas de este equipo; `scripts/verificar_despliegue.py` lo comprueba antes de cada
  despliegue.
- No se guardan datos identificables de personas. Las imágenes humanas no entran en el repositorio.
- Cada original se identifica por su huella (SHA-256 o el md5 que publica el repositorio de origen), y cada derivado
  por la suya.

## 4. Retirada y correcciones

- Lo que ya hace el código: ninguna imagen se elimina en silencio del catálogo. Un conjunto que no se puede publicar
  sigue en él como «restringido», con su motivo.
- Procedimiento previsto, pendiente de que el autor lo confirme: si un titular de derechos pide retirar un material,
  se retira del sitio, el conjunto pasa a «restringido» y se anota en la fe de erratas.
- Contacto: exilyungeovida@gmail.com o una incidencia en el repositorio de GitHub.

## 5. Uso clínico

La plataforma no realiza diagnóstico, cribado, evaluación clínica ni selección de embriones, y no es un dispositivo
médico.
