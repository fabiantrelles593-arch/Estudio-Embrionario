# Geometría de la Vida 1.0.0: notas de la versión (9 dic 2026)

> Versión 1.0 de investigación, autorizada por el autor el 9 dic 2026. Etiqueta anotada `v1.0.0` sobre la rama
> `geovida/v0.1-desde-cero`. **La PR #3 hacia `main` sigue sin fusionar**, por decisión del autor.
> **Solo investigación y educación.** No es un dispositivo médico ni sirve para diagnóstico, cribado, estimación de
> riesgo fetal ni selección de embriones.
> Contacto del proyecto: exilyungeovida@gmail.com.

## 1. Qué es

`geovida` es una plataforma abierta, con licencia MIT, para medir la forma de embriones en imagen y saber cuánto error
mete cada paso: la resolución, el vóxel alargado, el desenfoque, el ruido y la segmentación. Sus piezas:

- **Motor de medida 2D y 3D** (volumen, área, profundidad, topología) calibrado con fantomas de verdad analítica.
- **Certificado por medida:** luz verde, amarilla o roja para el volumen y la topología, calculada sin conocer la
  respuesta, con una **guardia de dominio** que se niega a certificar imágenes distintas de las de su calibración.
- **Protocolo de luz por caso**, preregistrado: tolerancia y regla fijadas antes de ver datos, puertas que protegen
  la prueba, congelado con huella SHA-256, prueba abierta una sola vez y veredictos de tres estados.
- **Eje de escala (5D, ADR-007)** como descriptor, **modelado 4D** con pseudotiempo y error de estadificación, y
  lectores con comprobación de cabeceras (`geovida header`, regla D-1).
- Línea de órdenes `geovida`, prototipo en el navegador (Calibre Geovida) y portal estático.

## 2. Qué se ha comprobado

Cada estudio fijó sus criterios en git antes de medir. El índice completo, con los documentos de resultados, está en
`docs/clinico/TRAZABILIDAD.md`. Lo principal:

| Bloque | Datos | Resultado |
|---|---|---|
| H1–H10, H12–H16 | Fantomas y simulación | El certificado de volumen y el de topología funcionan en simulación; la guardia detecta imágenes fuera de su calibración |
| H11, H12R, H18–H25 | Ecografía 3D real de ratón (Qiu et al. 2021) | La guardia evita verdes falsos; una red mide bien cuerpo y ventrículos, pero con tan pocos fallos no se puede saber si la luz separa aciertos de fallos |
| P3, ONTO-MAP, QC-LM, MORPHO-TRACE (MT-A a MT-F) | Micro-TC de ratón (MusMorph/IMPC) | La diferencia entre estadios a lo largo de la dirección E15.5 → E18.5 es la diferencia entre los dos atlas; falta anotación independiente (MT-D) |
| H27–H31 | Ecografía fetal 2D humana pública (HC18, Multicentre Fetal Biometry, ACOUSLIC-AI) | El protocolo se traslada; en la réplica externa fallan 36 de 824 verdes (4,4 %) y la luz separa aciertos de fallos |
| H33–H35 | Máscaras expertas de ratón (Matula 2021); atlas de LAMA | El eje de escala anticipa el error topológico (H34a), pero no mejor que el margen del certificado |
| H36 | SLICE-2, *Tribolium* con tiempo real | Primer error de estadificación real: σ_s = 0,20 (IC 0,13–0,26), dentro del rango que se simuló |
| H37 | HC18, 999 ecografías | **Rechazada:** la cadena clásica 2D (`real2d`) tiene una mediana de error del 11,2 % frente al 5 % exigido |

Los resultados negativos, no evaluables o archivados se publican igual que los positivos. Hay 32 erratas propias (E1–E32)
documentadas en `docs/ERRATA.md`.

## 3. Límites declarados (ADR-008)

- **Sin anotación manual independiente** de los landmarks 17–22 (MT-D preparado, sin anotador).
- **Eje de escala con una sola fuente** (H34); la réplica H35 no fue evaluable.
- **σ_s real solo en un insecto**, con dos sucesos y censura por la ventana de observación.
- **`real2d` no está validado en imagen real** (H37 rechazada); nunca da luz verde sobre una imagen real.
- **Sin revisión científica externa**, sin búsqueda en Scopus ni Web of Science y con un solo cribador.
- **Reproducción en un segundo equipo sin hacer:** la suite corre en el equipo de trabajo y en la CI (Ubuntu,
  Python 3.12 y 3.13), pero los estudios con datos reales solo se han ejecutado en el equipo de trabajo.
- **Sin validación clínica** ni evaluación institucional propia; los datos humanos son públicos y anonimizados por
  sus autores (ADR-006).

## 4. Publicación

Manuscrito *Testing Per-Case Reliability Flags for Learned Ultrasound Segmentation* para IEEE Transactions on
Ultrasonics (Methods and Concepts), **v1.1-draft aprobada por el autor el 9 dic 2026**. Se envía por el IEEE Author
Portal; el envío lo hace el autor (`docs/manuscrito/LISTA_ENVIO_T-USON.md`).

## 5. Cómo instalar y comprobar

```bash
git clone https://github.com/fabiantrelles593-arch/Estudio-Embrionario
cd Estudio-Embrionario && git checkout v1.0.0
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest                                                  # 1452 pruebas y 28 omitidas en el equipo de trabajo (9 dic 2026)
```

Los estudios con datos reales se rehacen con `docs/REPRODUCCION.md`: descargas con MD5, orden de los pasos y huella
del código congelado de cada estudio.

## 6. Autoría y transparencia

Autor: Benjamín F. Ugarte Trelles (Fabián Trelles), investigador independiente, Cusco, Perú. Desarrollado con
asistencia de IA (Claude, Anthropic); el autor tomó las decisiones de alcance, datos y publicación.
