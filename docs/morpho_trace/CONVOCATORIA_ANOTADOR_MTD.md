# MT-D — cómo buscar a la persona que anota (borrador, 5 dic 2026)

> Borrador para el autor. Sirve para cumplir la decisión D1 del preregistro (`PREREGISTRO_ANOTACION_MANUAL.md`):
> «una persona con formación en anatomía craneofacial de ratón, que el autor designa». Claude no puede hacer ese papel
> (no es ciego a MT-B/MT-C y D1 lo excluye). Este documento no cambia ningún criterio del preregistro.
> El autor decide si lo usa, a quién lo envía y desde qué contacto. **No se ha enviado nada.**

## 1. Antes de enviarlo

* **Contacto.** El autor es menor de edad. Conviene que el primer contacto lo haga o lo acompañe un adulto responsable
  (madre, padre o tutor, o un docente del colegio), y desde el correo del proyecto cuando exista. Nunca el gmail
  personal, ni teléfono, domicilio o documento en el mensaje (decisiones del 29 nov y 1 dic).
* **A quién.** Docentes o estudiantes avanzados con anatomía de vertebrados o de animales de laboratorio. En Cusco,
  por ejemplo, las facultades de Ciencias Biológicas o de Medicina Veterinaria de la UNSAAC. Basta una persona.
* **Qué no se le cuenta.** Ni qué landmarks interesan más, ni en qué dirección van MT-B o MT-C, ni ninguna figura de
  resultados. Si pregunta qué esperamos encontrar, la respuesta es: «no te lo podemos decir, por eso eres ciego».
* **Compensación.** No se promete pago. Si el autor puede ofrecer algo (constancia, mención en agradecimientos), lo
  decide él y lo pone por escrito antes de empezar.

## 2. Mensaje corto (primer contacto)

> Asunto: Ayuda con un estudio de anatomía de embrión de ratón (6–10 h, desde casa)
>
> Hola, [nombre]:
>
> Escribo en nombre de un proyecto escolar de investigación de Cusco sobre la forma del cráneo y la cara en embriones
> de ratón. Usamos imágenes públicas de microtomografía de un consorcio internacional (licencia CC BY 4.0). No hay
> animales nuevos ni datos de personas.
>
> Buscamos a una persona con formación en anatomía de ratón o anatomía comparada que coloque a mano unos puntos
> anatómicos (landmarks) en esas imágenes con 3D Slicer, un programa gratuito. Son seis sesiones cortas en días
> distintos, en total unas 6–10 horas, desde su propio ordenador. Las definiciones de los puntos son las de un
> artículo publicado.
>
> Su nombre no aparecería en los datos ni en el repositorio del proyecto: solo su formación. Si le interesa, le
> enviamos una hoja con todos los detalles.
>
> Gracias,
> [quién firma — adulto responsable o correo del proyecto]

## 3. Hoja informativa (si responde que sí)

**Qué es.** Una comprobación independiente. Un programa de análisis de forma encontró una diferencia entre dos atlas
de embrión de ratón (estadios E15.5 y E18.5). Queremos saber si una persona que coloca los puntos a mano, sin ver los
puntos originales ni nuestros resultados, encuentra lo mismo. Cualquier respuesta (sí, no o no concluyente) se publica
tal como salga: el criterio está fijado por escrito antes de empezar.

**Qué hace usted.**

| | |
|---|---|
| Sesión 0 | Unos minutos: coloca 3 puntos en el centro de 3 esferas de prueba. Comprueba que el programa lee bien sus coordenadas |
| Sesiones 1–5 | 6 tareas por sesión, al menos 24 h entre sesiones: en cada volumen coloca hasta 10 puntos de una lista |
| Registro | Una línea por sesión: fecha, duración y dudas (plantilla incluida) |

Si no encuentra un punto con seguridad, lo deja sin colocar: un punto ausente es un dato válido.

**Qué recibe.**

* La carpeta `mtd/` (unos 1 GB): volúmenes con un código que no dice qué embrión es, plantillas de puntos ya
  etiquetadas, la lista de sesiones y la guía paso a paso de 3D Slicer (`GUIA_ANOTADOR_MTD.md`).
* La referencia de las definiciones: Tabla S2 de Devine et al. 2022, *Scientific Data* 9:230,
  doi:10.1038/s41597-022-01338-x (acceso abierto, CC BY 4.0). La descarga usted desde la revista.

**Qué necesita.** Un ordenador donde funcione 3D Slicer (download.slicer.org) y espacio para la carpeta.

**Reglas.** Trabaja sola o solo, sin ayuda de nadie (tampoco del autor ni de la inteligencia artificial que asiste al
proyecto). No abre resultados del proyecto. Cada tarea empieza desde cero.

**Privacidad.** Se registran su función y su formación (por ejemplo, «docente de anatomía veterinaria»), nunca su
nombre. Sus archivos de puntos quedan fuera del repositorio público; solo se publica su huella SHA-256 y los resultados
agregados.

**Puede retirarse** en cualquier momento, sin dar explicaciones. La retirada queda registrada; lo que haya anotado
hasta entonces solo se analiza si usted lo autoriza, y en ese caso se informa como estudio incompleto.

**Lo que no es.** No es un trabajo clínico ni tiene relación con personas o pacientes. No es un examen de su
habilidad: el estudio mide la diferencia entre atlas, no a usted.

## 4. Lista para el autor cuando alguien acepte

1. Confirmar su formación en anatomía craneofacial de ratón (o comparada) y anotarla, sin nombre, en el registro.
2. Comprobar que no ha visto MT-B, MT-C ni el repositorio de resultados.
3. Entregar la carpeta `data/manual/mtd/` (sin `results/`) y la guía.
4. Antes de la sesión 1: si quiere sustituir una referencia (L10, L15, L9, L8), que lo escriba en `registro.md`.
5. Tras la sesión 0, ejecutar `python scripts/mtd_anotacion.py check` y la puerta G0-c (`gates-pre`). Si G0-c falla,
   se corrige la cadena y no se empieza la sesión 1.
