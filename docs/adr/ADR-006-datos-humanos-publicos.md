# ADR-006: uso de conjuntos públicos de imágenes humanas ya anonimizados

- **Estado:** **Aceptada** (29 nov 2026). Ese mismo día se suspendió por precaución al recibir el mandato v3, cuyo
  §11 pide que una institución y su comité de ética determinen si un estudio con datos existentes está exento. El
  autor la **reactivó** también el 29 nov («en la prueba en humanos continúa con su desarrollo; no era necesario
  parar las actividades»): es la opción B de `docs/AUDITORIA_V3_2026-11-29.md` §6. Consecuencia que se declara en
  todo documento de H27: el uso de HC18 se apoya en la aprobación ética y la anonimización del centro original, **sin
  evaluación institucional propia** de este proyecto
- **Fecha:** 29 de noviembre de 2026
- **Decisor:** autor del proyecto (aprobado en el chat el 29 nov 2026)
- **Depende de:** ADR-004 (licencia MIT), `docs/DATOS_REALES_Y_ETICA.md`
- **Modifica:** `docs/DATOS_REALES_Y_ETICA.md` §6, que exigía además una confirmación escrita de la institución
  responsable antes de abrir un conjunto público

## Contexto

Hasta ahora el proyecto solo ha usado datos animales (ecografía 3D de embrión de ratón, IEEE DataPort, CC BY) y datos
sintéticos. El manuscrito para T-USON declara como límite principal un solo conjunto de datos, un solo equipo y una
sola especie.

`DATOS_REALES_Y_ETICA.md` §3 fija condiciones para procesar una ecografía humana: consentimiento, anonimización, comité
de ética, almacenamiento privado y preregistro. Están pensadas para imágenes **nuevas**, tomadas o cedidas para este
proyecto, como las de FI-1. El §6 añadía una condición más estricta que la práctica habitual: incluso con un conjunto
público y licencia abierta, «confirmar por escrito la base legal y ética de nuestro uso con la institución
responsable».

El 29 nov 2026 el autor pidió desarrollar la línea humana con conjuntos ya publicados por laboratorios que permiten
reutilizarlos, sin pedir permiso caso por caso.

## Decisión

Se pueden usar conjuntos **públicos** de imágenes humanas sin la confirmación institucional del §6 solo si se cumplen
**todas** estas condiciones. Cada una se comprueba y se anota antes de descargar.

1. **Licencia abierta verificada en la fuente** (Zenodo, revista o repositorio oficial) que permita reutilizar los
   datos para investigación, por ejemplo CC BY 4.0. Las licencias «no comercial» (NC) se admiten solo para
   investigación y sin redistribución. Las licencias desconocidas no se admiten.
2. **Aprobación ética y anonimización declaradas por los autores** en la publicación original, con el comité citado.
3. **Ningún intento de reidentificación**, ni cruce con otras fuentes para identificar a una persona.
4. **Las imágenes no entran en el repositorio público.** Se guardan en `data/` (fuera de git), aunque la licencia
   permita redistribuirlas. Al repositorio solo van código, preregistros, resultados agregados y las sumas de
   comprobación de los archivos descargados.
5. **Preregistro antes de abrir las imágenes**, con el mismo protocolo que en los estudios con ratón: tolerancia
   fijada, regla derivada, guardia de dominio, puertas, congelado con huella y prueba única.
6. **Solo investigación metodológica.** Ningún resultado se presenta como diagnóstico, cribado ni ayuda clínica
   (`DATOS_REALES_Y_ETICA.md` §5).
7. **Cita y atribución** de los autores y del DOI del conjunto en cada documento que lo use.
8. **Cada descarga necesita la autorización del autor en el chat**, indicando archivo, fuente y tamaño, como
   cualquier descarga del proyecto.

El §3 sigue vigente sin cambios para cualquier imagen humana que **no** sea pública, como las de FI-1, que siguen
bloqueadas por G0-ética.

## Primer conjunto: HC18 (verificado el 29 nov 2026)

| Condición | Comprobación |
|---|---|
| Fuente y licencia | Zenodo 10.5281/zenodo.1327317, **CC BY 4.0**, publicado el 27 jul 2018 (API de Zenodo) |
| Archivos | `training_set.zip` 126,8 MB (md5 00eb8198b9a505b2b3a6dfc740382497); `training_set_pixel_size_and_HC.csv` (md5 c0761518fece2bd2d2ad4218f2cd9777); `test_set.zip` 41,5 MB y `test_set_pixel_size.csv` (la prueba **no** trae referencia pública) |
| Ética y anonimización | Según el artículo original (van den Heuvel et al., *PLoS One* 2018, DOI 10.1371/journal.pone.0200412; PMC6107118, leído en PubMed Central el 29 nov 2026): el comité de ética local (CMO Arnhem-Nijmegen) aprobó la recogida y el uso; se eximió del consentimiento por la recogida retrospectiva; los datos se anonimizaron según la Declaración de Helsinki |
| Contenido | 1334 imágenes 2D de 800 × 540 px de 551 gestantes (Radboudumc, 2014–2015), con píxel de 0,052 a 0,326 mm; elipse de referencia dibujada por un ecografista experimentado |

## Lo que esta decisión no cambia

- No se piden ni se procesan ecografías de personas concretas (FI-1 sigue bloqueado).
- No hay uso clínico, y el software no es un dispositivo médico.
- Sobre la ley peruana de protección de datos (Ley 29733), no se ha comprobado en detalle cómo trata los datos
  anonimizados por terceros. Se anota como **[PV]**. Las condiciones 3 y 4 reducen el riesgo, porque no se crea ningún
  tratamiento que permita identificar a nadie.

## Consecuencias

- La línea prenatal puede pasar del sintético y de una sola imagen (REAL2D, n = 1) a cientos de imágenes reales con
  referencia experta.
- El protocolo del manuscrito se puede replicar en otra especie, otro equipo y otra estructura: H27, preregistro en
  `docs/h27/PREREGISTRO_H27_BORRADOR.md`.
