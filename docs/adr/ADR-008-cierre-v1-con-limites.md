# ADR-008: cerrar la versión 1.0 de investigación con límites declarados

- **Estado:** **Aceptada** (8 dic 2026). El autor la aprobó en el chat tal como estaba escrita («Approve both»).
  *(Estado original: «Propuesta, sin aprobar».)*
- **Fecha:** 8 de diciembre de 2026
- **Decisor:** autor del proyecto
- **Depende de:** `docs/QUE_FALTA_PARA_CULMINAR.md`, `docs/REGLAS_PREREGISTRO.md`, ADR-006 (datos humanos) y la
  decisión MT-D D1 («Claude no coloca, corrige ni sugiere ningún landmark»)
- **Modifica:** la definición de «culminar» de `docs/QUE_FALTA_PARA_CULMINAR.md` §1 y el estado de las fases en
  `docs/INFORME_DE_PROGRESO.md` §2

## Contexto

El 8 dic el autor pidió terminar el proyecto «sin depender de terceros». Según `QUE_FALTA_PARA_CULMINAR.md`, varias
fases solo se pueden cerrar del todo con alguien de fuera:

- un anotador (MT-D);
- acceso a Scopus y Web of Science, y un segundo revisor;
- un asesor externo;
- NYU (H26);
- un comité de ética (FI-1);
- especialistas clínicos (fase 9).

Esperar a todos ellos deja el proyecto abierto sin fecha. Pero tampoco se pueden **inventar** esos pasos:

- la anotación de MT-D no la puede hacer este asistente (D1);
- no se crean cuentas ni se envían mensajes en nombre del autor;
- no se presenta nada como validado clínicamente.

## Decisión propuesta

Una fase que hoy solo puede avanzar con un tercero se **cierra con su límite declarado**. Eso significa:

1. el resultado se escribe tal como está, con lo que falta y por qué;
2. el límite figura en el informe, en la trazabilidad y en el manuscrito, si lo cita;
3. **la fase se puede reabrir** si el tercero aparece. El preregistro existente sigue valiendo (por ejemplo, MT-D
   está aprobado desde el 24 nov y se puede ejecutar cuando haya anotador).

**Lo que no cambia:** las fases que dependen del **autor** no son de terceros y siguen pendientes de él. Son el
envío del manuscrito, la versión etiquetada y la aprobación de cada preregistro.

## Cómo quedaría cada fase

| Fase | Cierre propuesto | Límite declarado |
|---|---|---|
| 1 · Estado del arte | Cerrada con límite | Sin Scopus ni Web of Science; un solo cribador |
| 2 · Pregunta y protocolo | Cerrada | Sin asesor externo (era recomendado, no obligatorio) |
| 3 · Motor 2D | Abierta mientras haya trabajo propio: validar `real2d` con HC18 no necesita a nadie de fuera | — |
| 5 · MORPHO-TRACE | Cerrada con límite | Sin anotación independiente. MT-C queda sin resolver: no se sabe si la diferencia entre atlas es biológica o de anotación. MT-K sigue sin publicarse (decisión K2) |
| 6 · 4D | Abierta mientras H36 (SLICE-2) esté en curso | — |
| 7 · Eje de escala | Cerrada con límite | H34 es de una sola fuente; H35 no fue evaluable; FeTA no se usa |
| 7 · Modelo contextual | Cerrada con límite: no se inicia | Dependía de cerrar MT-D |
| 8 · Prenatal | Cerrada con límite | FI-1 sin ética completa; H26 sin respuesta de NYU |
| 9 · Validación externa | Cerrada en su parte documental | Fuera de la meta 1.0: necesita una institución |
| 10 · Publicación | Pendiente del autor | — |

## Consecuencias

- **Lo que se gana:** el proyecto tiene un final comprobable. La v1.0 queda definida por fases cerradas, el
  manuscrito enviado y una versión etiquetada.
- **Lo que se pierde:** la v1.0 tendrá límites grandes y escritos: una sola fuente para el eje de escala, ninguna
  anotación independiente y ninguna validación externa. No se pueden esconder.
- **Lo que no se hace:** nada se marca como «validado» sin serlo, y ningún estudio cerrado cambia de veredicto.
