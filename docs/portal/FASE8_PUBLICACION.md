# Fase 8 — Publicación (13 dic 2026)

Responde a la fase 8 del prompt maestro de reingeniería: «Preparar una versión desplegable que incluya: frontend,
backend, API, base de datos, almacenamiento, configuración segura, manual de instalación, manual de usuario, manual
técnico, política de datos y registro de versiones».

## 1. Entregables

| Pide el prompt | Dónde está | Estado |
|---|---|---|
| Frontend | `portal/v2/template.html`, `scripts/portal_multipage.py`, `web/visor/` | Existe y está desplegado (fases 4 a 7) |
| Backend | No hay servidor (decisión del autor, 11 dic). El motor corre en CPython al construir y en el navegador con Pyodide | Documentado en `docs/plataforma/MANUAL_TECNICO.md` §1 |
| API | `geovida_api`, solo local | Existe; no se publica |
| Base de datos | No hay: catálogos JSON versionados y generados por scripts | Documentado en el manual técnico §1 |
| Almacenamiento | Originales y derivados fuera de git; resultados en git | Documentado en `docs/plataforma/POLITICA_DE_DATOS.md` §3 |
| Configuración segura | CSP por página y cabeceras globales; ahora comprobadas antes de cada despliegue por `scripts/verificar_despliegue.py` | Nuevo script con sus pruebas |
| Manual de instalación | `docs/plataforma/MANUAL_INSTALACION.md` | Nuevo |
| Manual de usuario | `docs/plataforma/MANUAL_USUARIO.md` | Nuevo |
| Manual técnico | `docs/plataforma/MANUAL_TECNICO.md` | Nuevo; `docs/ARQUITECTURA.md` remite a él |
| Política de datos | `docs/plataforma/POLITICA_DE_DATOS.md` | Nueva, **técnica y no legal**: los textos legales siguen en borrador |
| Registro de versiones | `CHANGELOG.md` | Nuevo, desde la versión 1.0.0 |

## 2. Comprobación previa al despliegue

`scripts/verificar_despliegue.py` repite las comprobaciones que antes se hacían a mano:

- los archivos necesarios;
- la CSP de cada página y las cabeceras globales;
- que el visor publicado sea el compilado;
- la huella de cada imagen derivada;
- la paridad del motor;
- que no se publiquen rutas locales ni correos personales.

Sobre el sitio desplegado hoy (deploy `6b1e9db5`) da: 26 páginas, 102 de 102 derivados del visor, 7 de 7 máscaras
de los estadios, 13 casos de paridad, ningún fallo.

`tests/test_verificar_despliegue.py` construye el sitio y comprueba que el script pasa con él y que encuentra cada uno
de estos fallos:

- una tira alterada;
- una página sin CSP;
- una cabecera global ausente;
- un visor desactualizado;
- un caso de paridad roto;
- una ruta local de Windows o de Linux;
- un correo personal.

No da por fallo las palabras «Desarrollo embrionario» ni el correo del proyecto.

## 3. Pruebas de los documentos

`tests/test_publicacion_fase8.py` comprueba:

- **Rutas:** cada ruta del repositorio que citan los cuatro documentos existe.
- **Manual de instalación:** cada orden nombra un script real con opciones que el script define.
- **Política de datos:** da la licencia de cada conjunto tal como la da el catálogo, dice que no es un texto legal y
  que no hay aprobación ética institucional propia.
- **Manual de usuario:** explica los once estados de estudio con la etiqueta del sitio y nombra cada página.
- **Registro de versiones:** cada commit que cita existe y conserva la versión 1.0.0 sin inventar un número nuevo.

## 4. Limitaciones

- **Política de datos:** describe lo que hace el software; no sustituye a una política de privacidad revisada por un
  asesor jurídico. El procedimiento de retirada a petición de un titular está marcado como pendiente de que el autor
  lo confirme.
- **Número de versión:** la rama no lo tiene; lo decide el autor al cerrarla.
- **Historial en la CI:** la CI clona sin historial, así que allí la prueba de los commits del registro se omite; en
  local se ejecuta.
- **Despliegue:** sigue siendo un paso manual en la cuenta del autor, con su autorización cada vez.
- **Metadatos del paquete:** `pyproject.toml` nombraba como autor a «Fabián Trelles», mientras que `CITATION.cff` y
  el sitio usan «Benjamín F. Ugarte Trelles». Con el visto bueno del autor (13 dic 2026), el paquete usa ya el mismo
  nombre, y `tests/test_publicacion_fase8.py` lo comprueba. El `alias` de `CITATION.cff` no se tocó.

## 5. Siguiente tarea técnica

Con las ocho fases hechas, lo que queda es una decisión del autor:

- cerrar la rama `geovida/bioimagen` con un número de versión;
- decidir si se fusiona, con su autorización;
- revisar los textos legales con un adulto responsable y un asesor.
