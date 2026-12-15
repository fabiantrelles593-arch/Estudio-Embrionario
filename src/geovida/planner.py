"""Planificador de análisis y resúmenes técnicos del asistente (GEOVIDA 2.0, bloque VIII).

Sin modelo de lenguaje. Dos funciones del asistente que la búsqueda documental no cubría:

* **Ayudar a configurar un análisis** (``plan``): a partir de tres respuestas cerradas (qué se quiere saber, con qué
  datos y si se conoce la escala física) devuelve qué página y qué operación del motor lo hacen, qué entrada piden, qué
  devuelven, qué comprobar y qué límites tiene. Las reglas están escritas aquí una sola vez; la página
  ``/planificador/`` solo busca la combinación elegida en ``portal/planificador.json``, que escribe
  ``scripts/build_planificador.py``. Cuando nada en el portal hace lo pedido, el plan lo dice y nombra el componente
  que falta (``bloqueo``); no propone sustitutos que inventen datos (una escala supuesta, una secuencia longitudinal
  que no existe, grupos simulados presentados como experimento).
* **Generar resúmenes técnicos** (``technical_summary``): resumen extractivo de los estudios de un motor o de un
  grupo a partir de ``portal/estudios.json``. Cada frase sale de un campo del registro y lleva su documento fuente.
  Los estudios de simulación, los metodológicos, los animales y los humanos se cuentan por separado: nunca se suman en
  una misma cifra.

``tests/test_planner.py`` comprueba que cada operación citada existe en ``geovida.weblab.OPS``, que cada página existe
en el portal, que cada documento citado existe en el repositorio y que ningún plan sin escala conocida promete
medidas en milímetros.

Investigación y educación. No es un dispositivo médico; nada de esto interpreta imágenes de personas.
"""
from __future__ import annotations

from collections import Counter

NOT_CLINICAL = ("Investigación y educación. No es un dispositivo médico, no interpreta imágenes de personas y no "
                "evalúa la salud de ningún embrión o feto.")

OBJECTIVES = {
    "forma": "Medir tamaño y forma (área, volumen, superficie, descriptores)",
    "topologia": "Contar componentes, túneles y cavidades (números de Betti)",
    "segmentacion": "Comparar una segmentación automática con una de referencia",
    "grupos": "Comparar estadios o grupos de especímenes",
    "escala": "Saber cuánto cambia una medida con la resolución",
    "fiabilidad": "Saber si una medida es fiable (certificado y abstención)",
    "crecimiento": "Estudiar el cambio en el tiempo",
    "sintetico": "Explorar un modelo morfológico sintético",
}
SOURCES = {
    "catalogo": "Especímenes del visor (imágenes publicadas de embriones de ratón)",
    "propios_2d": "Mi máscara 2D (PNG o JPEG)",
    "propios_3d": "Mi volumen 3D (.npy, .nrrd o .mha)",
    "serie": "Mi tabla de valores en el tiempo (CSV)",
    "ninguno": "Sin datos: fantoma o modelo sintético",
}
SCALES = {
    "conocida": "Conozco el tamaño del píxel o vóxel en mm (por la cabecera o por la fuente)",
    "desconocida": "No conozco la escala física",
    "cabecera": "La escala viene de la cabecera del original (se comprueba)",
    "no_aplica": "La pregunta no depende de la escala de una imagen",
}
# Solo los datos propios preguntan por la escala; el catálogo la lee y comprueba en la cabecera.
SCALES_FOR = {"catalogo": ("cabecera",), "propios_2d": ("conocida", "desconocida"),
              "propios_3d": ("conocida", "desconocida"), "serie": ("no_aplica",), "ninguno": ("no_aplica",)}

# Páginas del portal que el planificador puede citar (ruta → nombre); la prueba las coteja con el portal.
PAGES = {
    "visor": "Visor de bioimágenes (laboratorios 1, 2, 3 y 7)",
    "volumen": "Visor volumétrico 3D",
    "laboratorio": "Laboratorio web del motor",
    "comparacion": "Laboratorio 4 · Comparación estadística entre estadios",
    "estadios": "Comparación entre estadios (cápsula nasal)",
    "multiescala": "Laboratorio 6 · Validación multiescala",
    "morfogenesis": "Laboratorio 5 · Modelos sintéticos de morfogénesis",
    "topologia": "Laboratorio de topología (rejilla editable)",
    "semaforo": "Motor X · Certificado de fiabilidad",
}

_MANUAL = "docs/plataforma/MANUAL_USUARIO.md"
_TECH = "docs/plataforma/MANUAL_TECNICO.md"
_ERRATA = "docs/ERRATA.md"


def _step(page: str, op: str | None, modules: list[str], entrada: str, salida: str) -> dict:
    return {"pagina": page, "pagina_nombre": PAGES[page], "operacion": op, "modulos": modules,
            "entrada": entrada, "salida": salida}


def _unavailable(bloqueo: str, alternativa: str | None = None, fuentes: list[str] | None = None) -> dict:
    return {"estado": "no_disponible", "pasos": [], "comprobaciones": [], "limites": [], "bloqueo": bloqueo,
            "alternativa": alternativa, "fuentes": fuentes or [_MANUAL]}


def _available(pasos: list[dict], comprobaciones: list[str], limites: list[str], fuentes: list[str]) -> dict:
    return {"estado": "disponible", "pasos": pasos, "comprobaciones": comprobaciones, "limites": limites,
            "bloqueo": None, "alternativa": None, "fuentes": fuentes}


# --- textos compartidos (cada uno describe una comprobación que el motor ya hace) ----------------------------------

_LABEL_ORIGIN = ("Mire el origen de cada etiqueta: «manual» es la segmentación publicada con el conjunto; «propagada» "
                 "viene de un atlas por registro y no es una anotación experta de ese espécimen.")
_HEADER = ("Las máscaras cuya cabecera no coincide con la imagen se ven pero no se miden (ERRATA E34): el visor lo "
           "indica en la ficha.")
_MOUSE = "Los especímenes del catálogo son embriones de ratón (Qiu 2021, MusMorph, Matula 2021, LAMA), no humanos."
_NO_SCALE = ("El motor no inventa la escala: sin el tamaño del píxel o del vóxel en mm la operación se niega. "
             "Búsquela en la cabecera del archivo o en la publicación de la que procede.")
_SYNTH = ("Material computacional sintético con verdad analítica: no es una imagen experimental ni evidencia "
          "embrionaria.")
_ATLAS = ("No atribuya a la biología diferencias que puedan venir de distintos atlas, anotaciones o equipos de "
          "adquisición: compare dentro de un mismo conjunto.")


def _forma(datos: str, escala: str) -> dict:
    if datos == "catalogo":
        return _available(
            [_step("visor", "3d.perfil", ["maskqc", "scaleaxis", "profile"],
                   "Un espécimen del catálogo; el volumen de etiquetas se comprueba contra su SHA-256",
                   "Volumen y superficie por estructura, en mm³ y mm², y qué medida es fiable con la regla τ = 10 %"),
             _step("visor", "2d.corte", ["twod", "demo_runs"], "Una etiqueta en un corte del espécimen",
                   "Área, perímetro (Crofton), circularidad, solidez, ejes y momentos de Hu del corte")],
            [_LABEL_ORIGIN, _HEADER],
            [_MOUSE, "Un corte 2D no representa el volumen: su área depende de dónde se corte."],
            [_MANUAL, _TECH, _ERRATA, "src/geovida/profile.py", "src/geovida/twod.py"])
    if datos == "propios_2d":
        if escala == "desconocida":
            return _unavailable("Falta la escala física (mm por píxel). " + _NO_SCALE,
                                "Si solo necesita contar componentes y agujeros, vea el objetivo de topología.")
        return _available(
            [_step("laboratorio", "2d.mascara", ["demo_runs", "twod"],
                   "Su máscara PNG o JPEG y la escala en mm por píxel; el archivo no sale del navegador",
                   "Área, perímetro, circularidad, solidez, excentricidad, ejes, β₀ y β₁ del componente mayor")],
            ["Compruebe en la vista que el umbral separa bien el objeto; marque «invertir» si el objeto es oscuro."],
            ["Mide solo el componente mayor.", "La escala la declara usted: el resultado es tan bueno como ella."],
            [_MANUAL, "src/geovida/weblab.py", "src/geovida/demo_runs.py"])
    if datos == "propios_3d":
        if escala == "desconocida":
            return _unavailable("Falta la escala física (mm por vóxel). " + _NO_SCALE,
                                "Si solo necesita contar componentes, túneles y cavidades, vea el objetivo de topología.")
        return _available(
            [_step("laboratorio", "3d.mascara", ["formats", "measure", "topology"],
                   "Su volumen .npy (con el vóxel declarado) o .nrrd / .mha (unidades de la cabecera o confirmadas "
                   "por usted); máximo 64 MiB",
                   "Volumen, superficie (marching cubes), números de Betti con las adyacencias 26/6 y 6/26")],
            ["Elija la etiqueta si el volumen tiene varias; vacío mide todo lo mayor que 0."],
            ["Si la cabecera no declara unidades, la operación pide que usted confirme que están en mm."],
            [_MANUAL, "src/geovida/weblab.py", "src/geovida/measure.py"])
    if datos == "serie":
        return _unavailable("Una tabla de valores no contiene la forma: no hay máscara que medir.",
                            "Para el cambio de un valor en el tiempo, vea el objetivo de crecimiento.")
    return _available(
        [_step("laboratorio", "2d.fantoma", ["phantoms", "imaging", "segment", "twod"],
               "Forma, perfil de adquisición y segmentador", "Medidas del segmentador frente a la verdad analítica"),
         _step("laboratorio", "3d.fantoma", ["phantoms", "imaging", "segment", "measure"],
               "Forma 3D (esfera, esfera hueca, toro, dos esferas) y vóxel", "Volumen, superficie y Betti con su error")],
        ["El registro guarda la verdad del fantoma junto a la medida: compare las dos."],
        [_SYNTH],
        [_MANUAL, "src/geovida/phantoms.py"])


def _topologia(datos: str, escala: str) -> dict:
    if datos == "catalogo":
        return _available(
            [_step("visor", "3d.perfil", ["maskqc", "topology"],
                   "Un espécimen del catálogo, comprobado contra su SHA-256",
                   "β₀, β₁ y β₂ por estructura con las dos adyacencias y si coinciden")],
            [_LABEL_ORIGIN, _HEADER, "Si las dos adyacencias dan Betti distintos, la topología no es una evidencia."],
            [_MOUSE, "La topología de una máscara propagada describe el atlas registrado, no al espécimen."],
            [_MANUAL, _TECH, "src/geovida/maskqc.py", "src/geovida/topology.py"])
    if datos in ("propios_2d", "propios_3d"):
        op, what = ("2d.mascara", "β₀ y β₁") if datos == "propios_2d" else ("3d.mascara", "β₀, β₁ y β₂")
        if escala == "desconocida":
            return _unavailable(
                f"La operación {op} del portal pide la escala porque mide también en mm. " + _NO_SCALE,
                "Los números de Betti no dependen de la escala: en Python, geovida.topology.betti_numbers(mask) los "
                "calcula sin ella, fuera del portal. No escriba una escala supuesta en el portal para obtenerlos: las "
                "demás cifras del registro serían inventadas.",
                [_MANUAL, "src/geovida/topology.py"])
        return _available(
            [_step("laboratorio", op, ["topology", "twod" if datos == "propios_2d" else "measure"],
                   "Su máscara y su escala", f"{what} junto a las medidas de forma")],
            ["Una máscara con ruido de un píxel cambia β₀: revise la vista antes de leer la cifra."],
            ["Betti depende de la conectividad elegida; el registro dice cuál se usó."],
            [_MANUAL, "src/geovida/topology.py"])
    if datos == "serie":
        return _unavailable("Una tabla de valores no tiene topología.")
    return _available(
        [_step("topologia", None, [], "Una rejilla que usted dibuja", "β₀, β₁ y χ con conectividad 8 y 4"),
         _step("laboratorio", "3d.fantoma", ["phantoms", "measure", "topology"],
               "Un toro o una esfera hueca", "Betti medido frente al verdadero tras simular la adquisición")],
        [], [_SYNTH], [_MANUAL, "src/geovida/topology.py"])


def _segmentacion(datos: str, escala: str) -> dict:
    if datos == "catalogo":
        return _available(
            [_step("visor", "2d.comparar", ["agreement", "segment", "twod"],
                   "Un corte con segmentación manual publicada",
                   "Dice, IoU, HD95 y ASSD del umbral automático del motor frente a la segmentación manual")],
            [_LABEL_ORIGIN + " Solo una etiqueta manual sirve de referencia."],
            [_MOUSE, "Es un corte, no el volumen; y la referencia es la de un único anotador publicado.",
             "El segmentador trabaja sobre el derivado de 8 bits con ventana del visor, no sobre las intensidades "
             "originales."],
            [_MANUAL, "src/geovida/agreement.py"])
    if datos == "propios_2d":
        if escala == "desconocida":
            return _unavailable(
                "Falta la escala física (mm por píxel): HD95 y ASSD son distancias en mm. " + _NO_SCALE,
                "Fuera del portal, geovida.agreement.compare_masks(a, b, spacing=(1, 1)) da Dice e IoU, que no "
                "dependen de la escala, y las distancias en píxeles.",
                [_MANUAL, "src/geovida/agreement.py"])
        return _available(
            [_step("laboratorio", "2d.acuerdo", ["agreement"],
                   "Dos máscaras PNG o JPEG del mismo campo y del mismo tamaño en píxeles (A, la que se evalúa, y B, "
                   "la referencia), la escala en mm por píxel y el origen declarado de cada una",
                   "Dice, IoU, HD95, ASSD, diferencia relativa de área y los píxeles de cada clase")],
            ["Compruebe en la vista que el umbral reproduce las dos máscaras.",
             "Declare el origen de cada máscara: si B no es una anotación manual, no es una referencia de exactitud."],
            ["El acuerdo con una referencia no es exactitud: la referencia es una anotación, no la verdad.",
             "El motor no alinea ni remuestrea las máscaras; si no cubren el mismo campo, el resultado no significa "
             "nada.", "El origen de cada máscara lo declara usted; el motor no lo comprueba."],
            [_MANUAL, "src/geovida/agreement.py", "src/geovida/weblab.py"])
    if datos == "propios_3d":
        if escala == "desconocida":
            return _unavailable(
                "Falta la escala física (mm por vóxel): HD95 y ASSD son distancias en mm. " + _NO_SCALE,
                "Fuera del portal, geovida.agreement.compare_masks(a, b, spacing=(1, 1, 1)) da Dice e IoU, que no "
                "dependen de la escala, y las distancias en vóxeles.",
                [_MANUAL, "src/geovida/agreement.py"])
        return _available(
            [_step("laboratorio", "3d.acuerdo", ["agreement", "formats"],
                   "Dos volúmenes .npy, .nrrd o .mha sobre la misma rejilla (misma forma y mismo vóxel): A, el que se "
                   "evalúa, y B, la referencia; el vóxel en mm (declarado o de la cabecera) y el origen de cada uno",
                   "Dice, IoU, HD95, ASSD, diferencia relativa de volumen y los vóxeles de cada clase")],
            ["Elija la misma etiqueta para los dos volúmenes, o deje vacío para todo lo mayor que 0.",
             "Declare el origen de cada máscara: si B no es una anotación manual, no es una referencia de exactitud."],
            ["El acuerdo con una referencia no es exactitud: la referencia es una anotación, no la verdad.",
             "El motor no registra ni remuestrea los volúmenes: si la forma o el vóxel difieren, se niega; si tienen "
             "la misma rejilla pero no están alineados, el resultado no significa nada.",
             "El origen de cada máscara lo declara usted; el motor no lo comprueba."],
            [_MANUAL, "src/geovida/agreement.py", "src/geovida/weblab.py"])
    if datos == "serie":
        return _unavailable("Una tabla de valores no contiene segmentaciones.")
    return _available(
        [_step("laboratorio", "2d.fantoma", ["phantoms", "imaging", "segment", "twod"],
               "Forma, perfil de adquisición y segmentador", "Error del segmentador frente a la verdad analítica")],
        [], [_SYNTH], [_MANUAL, "src/geovida/segment.py"])


def _grupos(datos: str, escala: str) -> dict:
    if datos == "catalogo":
        return _available(
            [_step("comparacion", None, [], "139 embriones de control de Qiu 2021 (cifras precalculadas)",
                   "Volumen y superficie del cuerpo, volumen de los ventrículos y su cociente por fecha, con el embrión "
                   "como unidad e intervalos de confianza"),
             _step("estadios", None, [], "Siete máscaras manuales de la cápsula nasal (Matula 2021), E12.5–E18.5",
                   "Medidas por estadio en una rejilla común")],
            [_ATLAS, "Mire el número de embriones por fecha antes de leer una diferencia."],
            [_MOUSE, "Son datos transversales: especímenes distintos en cada fecha, no un mismo embrión seguido.",
             "Mutantes frente a controles queda en TRACE-D, preregistrado y sin medir."],
            ["docs/plataforma/LABORATORIO_4_COMPARACION.md", _MANUAL])
    if datos == "ninguno":
        return _unavailable(
            "Comparar grupos de datos sintéticos aparentaría un experimento que no se hizo.",
            "Para saber cuánto sesga el error de estadificación una trayectoria media, el banco 4d.estadificacion "
            "lo simula y lo declara como simulación (objetivo de crecimiento).")
    return _unavailable(
        "Ninguna operación del portal compara grupos de datos subidos; el laboratorio 4 solo muestra cifras "
        "precalculadas del catálogo.",
        "Mida cada espécimen con la operación de forma y compare las cifras con su propio diseño estadístico; "
        "4d.serie comprueba si una tabla es transversal o longitudinal." if datos != "serie" else
        "4d.serie valida el tipo de su tabla y calcula la tasa de crecimiento; no contrasta grupos.")


def _escala(datos: str, escala: str) -> dict:
    if datos == "catalogo":
        return _available(
            [_step("multiescala", None, [], "Los 13 especímenes del visor con imagen",
                   "Volumen, superficie y Betti de sus máscaras a ×1, ×2 y ×4 del vóxel, y la luz del certificado a "
                   "cada escala; deriva ×2 de los 231 perfiles de Qiu 2021")],
            ["Una deriva pequeña es necesaria, pero no suficiente, para fiarse de la medida nativa."],
            ["La escala es una dimensión de la medición, no del embrión: un vóxel mayor no es otro estadio."],
            ["docs/plataforma/LABORATORIO_6_MULTIESCALA.md", "src/geovida/multiscale.py"])
    if datos == "propios_3d":
        if escala == "desconocida":
            return _unavailable("Falta la escala física (mm por vóxel). " + _NO_SCALE)
        return _available(
            [_step("laboratorio", "5d.escala", ["scaleaxis", "measure", "demo_runs"],
                   "Su volumen (todo lo mayor que 0 es la máscara) y su vóxel",
                   "Las medidas a k = 1, 2 y 4 (promedio de bloques) y su deriva")],
            ["Una deriva pequeña es necesaria, pero no suficiente, para fiarse de la medida nativa."],
            ["La escala es una dimensión de la medición, no del objeto."],
            [_MANUAL, "src/geovida/scaleaxis.py"])
    if datos == "propios_2d":
        return _unavailable("5d.escala solo acepta volúmenes 3D; no hay operación de escala para máscaras 2D.")
    if datos == "serie":
        return _unavailable("Una tabla de valores no tiene vóxel que engrosar.")
    return _available(
        [_step("laboratorio", "5d.escala", ["phantoms", "scaleaxis", "measure"],
               "Sin archivo: un fantoma 3D", "Las medidas a k = 1, 2 y 4 frente a la verdad del fantoma")],
        [], [_SYNTH], [_MANUAL, "src/geovida/scaleaxis.py"])


def _fiabilidad(datos: str, escala: str) -> dict:
    if datos == "catalogo":
        return _available(
            [_step("visor", None, ["reliability", "certificate", "domain", "agreement", "topomargin"],
                   "Un espécimen del catálogo",
                   "Su ficha de fiabilidad (laboratorio 7): certificado, dominio de calibración, acuerdo y margen "
                   "topológico, con abstención cuando corresponde")],
            ["La abstención es un resultado válido: la imagen se sigue viendo y la evidencia se puede inspeccionar."],
            ["El certificado está calibrado con imágenes sintéticas; fuera de su dominio no da luz verde.",
             "La luz habla de la medida, no del objeto medido."],
            ["docs/plataforma/LABORATORIO_7_FIABILIDAD.md", "src/geovida/reliability.py"])
    if datos == "propios_3d":
        if escala == "desconocida":
            return _unavailable("Falta la escala física (mm por vóxel). " + _NO_SCALE)
        return _available(
            [_step("laboratorio", "cert.volumen", ["certificate", "domain", "segment", "measure"],
                   "Su imagen 3D de intensidades (no una máscara): objeto claro sobre fondo oscuro",
                   "Una luz para el volumen y otra para la topología, el dominio y dónde es más frágil la topología")],
            ["Amarillo y rojo son abstención: el certificado no se pronuncia, no dice que el objeto sea anómalo."],
            ["Calibrado con imágenes sintéticas (H9/H10); fuera de su dominio no da luz verde."],
            [_MANUAL, "src/geovida/certificate.py"])
    if datos == "propios_2d":
        return _unavailable("El certificado del portal trabaja sobre volúmenes 3D de intensidades; no hay uno para "
                            "máscaras 2D.")
    if datos == "serie":
        return _unavailable("El certificado evalúa medidas de imagen, no tablas.")
    return _available(
        [_step("laboratorio", "cert.fantoma", ["phantoms", "certificate", "domain"],
               "Un fantoma 3D renderizado", "Las luces del certificado, con la verdad guardada para compararlas")],
        [], [_SYNTH], [_MANUAL, "src/geovida/certificate.py"])


def _crecimiento(datos: str, escala: str) -> dict:
    if datos == "serie":
        return _available(
            [_step("laboratorio", "4d.serie", ["series"],
                   "Su tabla (especimen, tiempo, valor), el tipo de serie, la base temporal, el organismo y la "
                   "modalidad", "Si el tipo declarado cuadra con los datos y la pendiente de ln(valor)")],
            ["Un espécimen por tiempo es una serie transversal, no un seguimiento: el motor se niega si se declara "
             "longitudinal."],
            ["Hasta 5000 filas."],
            [_MANUAL, "src/geovida/series.py"])
    if datos == "catalogo":
        return _available(
            [_step("comparacion", None, [], "139 embriones de control de Qiu 2021, por fecha",
                   "Cómo cambian volumen y superficie entre fechas, con un embrión distinto en cada una")],
            [_ATLAS],
            ["Ningún embrión del catálogo está seguido en el tiempo: no hay secuencias longitudinales ni "
             "interpolaciones entre especímenes.", _MOUSE],
            ["docs/plataforma/LABORATORIO_4_COMPARACION.md"])
    if datos == "ninguno":
        return _available(
            [_step("laboratorio", "4d.estadificacion", ["traj4d"],
                   "Trayectoria verdadera, estimador, especímenes por etapa y error de estadificación σ_s",
                   "Cuánto sesga σ_s la trayectoria media y si el intervalo bootstrap la cubre")],
            [], ["Es una simulación del banco de H2, no datos observados."],
            [_MANUAL, "src/geovida/traj4d.py"])
    return _unavailable("Una sola imagen no contiene tiempo.",
                        "Mida cada imagen con la operación de forma y reúna los valores en una tabla CSV para 4d.serie.")


def _sintetico(datos: str, escala: str) -> dict:
    if datos == "ninguno":
        return _available(
            [_step("morfogenesis", "sint.flujo", ["morphogen"], "Forma inicial y parámetros",
                   "Flujo por curvatura con su verdad analítica"),
             _step("morfogenesis", "sint.rd", ["morphogen"], "Parámetros de Gray-Scott",
                   "El patrón de reacción-difusión y su topología a tres umbrales"),
             _step("morfogenesis", "sint.deformacion", ["morphogen"], "Un campo de desplazamiento",
                   "La forma deformada y ∫ det J frente al área medida")],
            ["Cada fotograma lleva grabada la etiqueta «MODELO MORFOLÓGICO SINTÉTICO — SIMULACIÓN COMPUTACIONAL»."],
            [_SYNTH, "Los modelos no se ajustan a imágenes reales en esta versión."],
            ["docs/plataforma/LABORATORIO_5_MODELOS_SINTETICOS.md", "src/geovida/morphogen.py"])
    return _unavailable("Los modelos sintéticos de esta versión no se ajustan a datos reales ni a tablas.",
                        "Elija «Sin datos» para explorarlos; no se presentan como observaciones.",
                        ["docs/plataforma/LABORATORIO_5_MODELOS_SINTETICOS.md"])


_RULES = {"forma": _forma, "topologia": _topologia, "segmentacion": _segmentacion, "grupos": _grupos,
          "escala": _escala, "fiabilidad": _fiabilidad, "crecimiento": _crecimiento, "sintetico": _sintetico}


def plan(objetivo: str, datos: str, escala: str | None = None) -> dict:
    """Plan para una combinación. ``escala`` solo cuenta con datos propios; si falta, se toma la única posible."""
    if objetivo not in OBJECTIVES:
        raise ValueError(f"objetivo desconocido: {objetivo!r}")
    if datos not in SOURCES:
        raise ValueError(f"datos desconocidos: {datos!r}")
    allowed = SCALES_FOR[datos]
    if escala is None and len(allowed) == 1:
        escala = allowed[0]
    if escala not in allowed:
        raise ValueError(f"escala {escala!r} no aplica a {datos!r} (opciones: {', '.join(allowed)})")
    body = _RULES[objetivo](datos, escala)
    return {"clave": f"{objetivo}|{datos}|{escala}", "objetivo": objetivo, "datos": datos, "escala": escala,
            **body, "alcance": NOT_CLINICAL}


def all_plans() -> list[dict]:
    """Todas las combinaciones válidas, en orden fijo."""
    return [plan(o, d, e) for o in OBJECTIVES for d in SOURCES for e in SCALES_FOR[d]]


# --- resúmenes técnicos -------------------------------------------------------------------------------------------

MOTORS = {"2d": "Motor 2D", "3d": "Motor 3D", "4d": "Motor 4D", "5d": "Motor 5D", "cert": "Motor X · Fiabilidad",
          "mt": "MORPHO-TRACE"}


def technical_summary(registry: dict, field: str, value: str) -> dict:
    """Resumen extractivo de los estudios con ``registry['estudios'][i][field] == value``.

    Cada frase procede de campos del registro y cita el documento de resultados. Los conteos se dan por grupo de
    evidencia (simulación, metodológico, animal, humano) y no se suman entre grupos.
    """
    if field not in ("motor", "grupo"):
        raise ValueError("el resumen se agrupa por 'motor' o por 'grupo'")
    names = MOTORS if field == "motor" else {k: v for k, v in registry["grupos"].items()}
    if value not in names:
        raise ValueError(f"{field} desconocido: {value!r}")
    states, groups = registry["estados"], registry["grupos"]
    studies = [s for s in registry["estudios"] if s.get(field) == value]
    secciones = []
    for g in groups:
        rows = [s for s in studies if s["grupo"] == g]
        if not rows:
            continue
        count = Counter(s["estado"] for s in rows)
        conteo = "; ".join(f"{n} {states[k][0].lower()}" for k, n in sorted(count.items(), key=lambda kv: (-kv[1], kv[0])))
        secciones.append({
            "grupo": g, "grupo_nombre": groups[g], "n": len(rows),
            "frase": f"{len(rows)} estudio{'s' if len(rows) != 1 else ''} de este grupo: {conteo}.",
            "estudios": [{"id": s["id"], "nombre": s["nombre"], "estado": s["estado"], "estado_nombre": states[s["estado"]][0],
                          "resumen": s["resumen"], "limite": s.get("limite") or None, "especie": s["especie"],
                          "modalidad": s["modalidad"], "doc": s["doc"]} for s in rows],
        })
    return {"campo": field, "valor": value, "titulo": names[value], "n": len(studies), "secciones": secciones,
            "nota": ("Resumen extractivo: cada frase copia campos de portal/estudios.json y cita el documento de "
                     "resultados. Los grupos de evidencia no se suman entre sí."),
            "fuente": "portal/estudios.json"}


def build_payload(registry: dict) -> dict:
    """Lo que lee la página ``/planificador/``: opciones, planes y resúmenes. Determinista (sin fechas)."""
    summaries = [technical_summary(registry, "motor", m) for m in MOTORS]
    summaries += [technical_summary(registry, "grupo", g) for g in registry["grupos"]]
    return {"generado_por": "scripts/build_planificador.py (geovida.planner)", "alcance": NOT_CLINICAL,
            "opciones": {"objetivos": OBJECTIVES, "datos": SOURCES, "escalas": SCALES,
                         "escalas_por_datos": {k: list(v) for k, v in SCALES_FOR.items()}},
            "paginas": PAGES, "planes": all_plans(), "resumenes": summaries}
