# MT-D — guía para la persona que anota (5 dic 2026)

> Para quien designe el autor según la decisión D1 del preregistro (`PREREGISTRO_ANOTACION_MANUAL.md`): una persona con
> formación en anatomía craneofacial de ratón. Se registra solo su función y su formación, nunca su nombre.
> Esta guía explica **cómo** trabajar con 3D Slicer. No dice **dónde** está ningún landmark: eso lo decides tú con las
> definiciones de la Tabla S2 de Devine et al. 2022 (doi:10.1038/s41597-022-01338-x), que obtienes por tu cuenta.
> Los pasos de Slicer se comprobaron el 5 dic 2026 en su documentación oficial (módulo Markups y carga y guardado de
> datos, `slicer.readthedocs.io`). Si tu versión muestra otros nombres, avisa antes de seguir.

## 1. Reglas que no se pueden saltar

1. **Ciego.** No abras la carpeta `results/`, ni los documentos de MT-B o MT-C, ni ningún archivo `.tag`. No sabemos
   (ni queremos saber) qué esperas encontrar.
2. **Cada tarea empieza desde cero.** No abras una anotación anterior, aunque sea del mismo volumen. El programa de
   revisión detecta las copias exactas.
3. **Al menos 24 h entre sesiones.** Dentro de una sesión, sigue el orden de la tabla de `SESIONES.md`.
4. **Si no puedes localizar un landmark, no lo coloques.** No lo estimes. Un punto ausente es un dato válido.
5. **Nadie te ayuda a colocar puntos**, tampoco Claude ni el autor. Las dudas sobre las definiciones las resuelves con
   la Tabla S2 y quedan escritas en el registro.

## 2. Lo que recibes (carpeta `mtd/`)

| Elemento | Qué es |
|---|---|
| `SESIONES.md` | Las tareas de cada sesión (0 a 5) y su volumen |
| `volumes/*.nii.gz` | Los volúmenes, con un código que no dice qué embrión es |
| `plantillas/plantilla_landmarks.mrk.json` | 10 puntos ya etiquetados y **sin colocar**: L17–L22 y L10, L15, L9, L8 |
| `plantillas/plantilla_fantoma.mrk.json` | 3 puntos sin colocar (L1, L2, L3) para la sesión 0 |
| `annotations/` | Donde guardas tus archivos y tu registro |

## 3. Una tarea, paso a paso

1. **Abre 3D Slicer** (gratuito, `download.slicer.org`) y empieza con una escena vacía.
2. **Carga el volumen** de la tarea: arrástralo a la ventana o usa *File → Add Data*.
3. **Carga una copia nueva de la plantilla**: *File → Add Data* con `plantillas/plantilla_landmarks.mrk.json` (en la
   sesión 0, `plantilla_fantoma.mrk.json`).
4. Abre el módulo **Markups** y selecciona la lista de puntos que acabas de cargar. En la tabla *Control points*
   verás una fila por landmark, con su etiqueta en la columna *Name* y el estado sin colocar.
5. **Coloca un landmark:** en la fila del landmark, pulsa la columna *State* hasta que quede en *Edit*, y haz clic en
   el lugar correspondiente de una vista de corte o de la vista 3D. Comprueba que la posición quedó en la fila
   correcta antes de pasar a la siguiente.
6. **Corregir:** selecciona la fila y usa *Clear highlighted control points* para borrar su posición; después vuelve a
   colocarlo como en el paso 5.
7. **Landmark que no puedes localizar:** déjalo sin colocar, o márcalo con *Skip highlighted control points*. No
   cambies su etiqueta ni lo borres de la lista.
8. **Evita moverlos sin querer:** al terminar, activa *Locked* (sección *Interaction*) o el candado de cada fila.
   Puedes activar también *Fixed list of points* para no añadir puntos por error.
9. **No cambies las etiquetas** (L17, L18…). Si se cambian, el programa no reconoce el punto.
10. **Guarda solo la lista de puntos:** módulo **Data** → clic derecho sobre la lista → *Export to file…*, formato
    *Markups JSON*, con el nombre de la tarea: `annotations/<tarea>.mrk.json` (por ejemplo `annotations/T1426.mrk.json`;
    en la sesión 0, `annotations/P0000.mrk.json`). No cambies el sistema de coordenadas que Slicer propone.
11. **Cierra la escena sin guardarla** (*File → Close Scene*) antes de la siguiente tarea.

Para moverte entre cortes usa el deslizador de cada vista. Al hacer clic sobre un punto ya colocado, todas las vistas
saltan a él.

## 4. Sesión 0 (antes de todo lo demás)

Abre `volumes/P0000.nii.gz`. Verás tres esferas de tamaño distinto. Coloca **L1 en el centro de la pequeña, L2 en el
de la mediana y L3 en el de la grande**, y guarda `annotations/P0000.mrk.json`. Es la puerta G0-c: comprueba que la
cadena Slicer → archivo → programa conserva las coordenadas. Si no la pasa, se corrige la cadena y las sesiones 1–5
no empiezan.

## 5. El registro

En `annotations/registro.md`, una línea por sesión:

| Sesión | Fecha | Hora de inicio | Duración | Tareas | Landmarks que no pudiste colocar | Notas |
|---|---|---|---|---|---|---|

En las notas, cualquier duda sobre una definición, un volumen difícil o una interrupción. Si antes de empezar quieres
sustituir una referencia (L10, L15, L9 o L8) que no sabes localizar, escríbelo aquí: se usa la siguiente suplente
(L7, luego L16, luego L1), y debe hacerse **antes** de la sesión 1 (§3.1 del preregistro).

## 6. Después de cada sesión

Quien coordina ejecuta, desde la raíz del repositorio:

```
python scripts/mtd_anotacion.py check
```

Escribe `annotations/CHEQUEO.md`, que puedes leer: dice por tarea cuántos puntos colocaste y si hay un problema
**de formato** (archivo ilegible, etiqueta que no se pidió, punto fuera del volumen, copia exacta de otra tarea,
archivo vacío). **No compara con ningún punto de referencia ni dice si un landmark está bien colocado.** Un problema
de formato se corrige rehaciendo esa tarea desde cero, sin abrir la anterior.

## 7. Tiempo estimado

Seis sesiones: la 0 dura unos minutos, y cada una de las sesiones 1–5 tiene 6 tareas. En total, unas 6–10 h
(estimación del preregistro, sin medir).
