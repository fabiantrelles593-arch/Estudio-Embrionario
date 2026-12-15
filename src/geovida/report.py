"""Informe de investigación de 13 apartados a partir de un registro de ``geovida.weblab`` (GEOVIDA 2.0, bloque IX).

El informe no calcula nada nuevo: ordena lo que el registro ya contiene (entrada, parámetros, resultado, huellas, entorno)
y añade, por operación, el método que el código aplica (pregunta, procedimiento, fórmulas, limitaciones y referencias).
Lo que el registro no contiene se dice con «no consta», nunca se rellena.

Los resultados negativos, las abstenciones, las entradas rechazadas y los errores producen informe igual que un
resultado evaluado: es un requisito del bloque IX, no un caso de error.

La misma función corre en CPython (``scripts/informe.py``) y en el navegador con Pyodide; por eso no depende de nada
fuera de la biblioteca estándar.
"""
from __future__ import annotations

import hashlib
import json
import math
import re

TITLES = ("Identificación", "Pregunta", "Datos", "Procedimiento", "Fórmulas", "Variables", "Parámetros", "Resultados",
          "Gráficas", "Incertidumbre", "Limitaciones", "Referencias", "Información de reproducción")

NOT_RECORDED = "no consta en el registro"

# Referencias de los métodos que usa el código. Solo publicaciones comprobadas (autor, revista, DOI).
REF = {
    "otsu": "Otsu N (1979). A threshold selection method from gray-level histograms. IEEE Trans Syst Man Cybern 9(1):62–66. doi:10.1109/TSMC.1979.4310076",
    "lorensen": "Lorensen WE, Cline HE (1987). Marching cubes: a high resolution 3D surface construction algorithm. Comput Graph 21(4):163–169. doi:10.1145/37402.37422",
    "kong": "Kong TY, Rosenfeld A (1989). Digital topology: introduction and survey. Comput Vis Graph Image Process 48(3):357–393. doi:10.1016/0734-189X(89)90147-3",
    "dice": "Dice LR (1945). Measures of the amount of ecologic association between species. Ecology 26(3):297–302. doi:10.2307/1932409",
    "taha": "Taha AA, Hanbury A (2015). Metrics for evaluating 3D medical image segmentation: analysis, selection, and tool. BMC Med Imaging 15:29. doi:10.1186/s12880-015-0068-x",
    "maier": "Maier-Hein L et al. (2024). Metrics reloaded: recommendations for image analysis validation. Nat Methods 21:195–212. doi:10.1038/s41592-023-02151-z",
    "wilson": "Wilson EB (1927). Probable inference, the law of succession, and statistical inference. J Am Stat Assoc 22(158):209–212. doi:10.1080/01621459.1927.10502953",
    "pearson": "Pearson JE (1993). Complex patterns in a simple system. Science 261(5118):189–192. doi:10.1126/science.261.5118.189",
    "hc18": "van den Heuvel TLA et al. (2018). Automated measurement of fetal head circumference using 2D ultrasound images. PLoS ONE 13(8):e0200412. doi:10.1371/journal.pone.0200412",
    "metodos": "GEOVIDA, docs/METODOS.md (métodos del motor, con sus comprobaciones analíticas en tests/)",
}

_TOPO = ("b0 y b2 por etiquetado de componentes con adyacencias complementarias (26, 6); χ = número de Euler; "
         "b1 = b0 + b2 − χ")
_VOL = "V = N · Δx · Δy · Δz (N = vóxeles de la máscara)"
_AREA = "S = área de la malla de marching cubes sobre la máscara suavizada"
_REL = "error relativo e = (m − m_verdad) / m_verdad"
_PHANTOM_LIMIT = ("Fantoma sintético: la verdad es analítica y la imagen la genera el propio motor. No es una "
                  "observación biológica ni dice nada de un embrión.")
_SEG_LIMIT = ("Segmentadores por umbral sin limpieza morfológica: los errores topológicos se ven a propósito. No son "
              "segmentadores anatómicos.")

METHODS: dict[str, dict] = {
    "2d.fantoma": {
        "pregunta": "¿Cuánto se alejan las medidas 2D (área, perímetro, Betti) de su verdad analítica en un fantoma con esta resolución, este perfil de imagen y este segmentador?",
        "procedimiento": "phantoms2d genera la forma con su verdad; se simula la adquisición; se segmenta con el segmentador elegido; twod.measure_mask_2d mide y se compara con la verdad.",
        "formulas": ["A = N · Δ²", "P: perímetro de Crofton (geovida.twod, 4 direcciones)", "Circunferencia de la elipse equivalente: aproximación II de Ramanujan", "β₀, β₁ con adyacencia (8, 4) y (4, 8)", _REL],
        "limitaciones": [_PHANTOM_LIMIT, _SEG_LIMIT],
        "referencias": ["otsu", "kong", "metodos"],
        "incertidumbre": "Una sola realización (una semilla): no hay intervalo. Para la variabilidad, repita con otras semillas.",
    },
    "2d.mascara": {
        "pregunta": "¿Qué área, perímetro, forma y topología tiene la máscara 2D subida, con el tamaño de píxel declarado?",
        "procedimiento": "Se lee la imagen, se binariza con el umbral declarado y demo_runs.morphometry_2d mide el componente mayor.",
        "formulas": ["A = N · Δ²", "P: perímetro de Crofton (geovida.twod)", "circularidad = 4πA / P²", "Circunferencia de la elipse equivalente: aproximación II de Ramanujan", "momentos de Hu de la máscara"],
        "limitaciones": ["El tamaño de píxel lo declara quien sube el archivo: si es erróneo, todas las medidas en mm lo son.", "Solo se mide el componente mayor.", "Sin verdad conocida: no hay error, solo la medida."],
        "referencias": ["kong", "hc18", "metodos"],
        "incertidumbre": "El registro no estima incertidumbre para una máscara subida.",
    },
    "2d.corte": {
        "pregunta": "¿Qué área, perímetro y topología tiene la etiqueta elegida en este corte de un espécimen real?",
        "procedimiento": "El visor envía la tira de etiquetas verificada por SHA-256; se aísla la etiqueta y se mide con demo_runs.morphometry_2d.",
        "formulas": ["A = N · Δfilas · Δcolumnas", "P: perímetro de Crofton (geovida.twod)", "β₀, β₁ con adyacencia (8, 4)"],
        "limitaciones": ["Es la medida de una etiqueta en un corte 2D: no es un volumen ni una medida anatómica validada.", "Las etiquetas propagadas por registro desde un atlas no son anotación de este espécimen."],
        "referencias": ["kong", "metodos"],
        "incertidumbre": "Sin estimación de incertidumbre: es una medida directa de una etiqueta.",
    },
    "2d.comparar": {
        "pregunta": "¿Cuánto coincide la segmentación automática de este corte con la referencia manual?",
        "procedimiento": "Se segmenta la imagen del corte con un segmentador preregistrado y agreement.compare_masks la compara con la referencia.",
        "formulas": ["Dice = 2|A ∩ B| / (|A| + |B|)", "IoU = |A ∩ B| / |A ∪ B|", "HD95: percentil 95 de las distancias de superficie", "ASSD: media de las distancias de superficie en los dos sentidos"],
        "limitaciones": ["La referencia es una anotación, no la verdad: el acuerdo no es exactitud.", _SEG_LIMIT],
        "referencias": ["dice", "taha", "maier", "otsu"],
        "incertidumbre": "Un solo corte: sin intervalo. Las métricas de acuerdo no son error respecto a una verdad.",
    },
    "2d.acuerdo": {
        "pregunta": "¿Cuánto coinciden dos máscaras 2D subidas del mismo campo de imagen, con el tamaño de píxel declarado?",
        "procedimiento": "Se leen los dos archivos, se binarizan con el mismo umbral y agreement.compare_masks compara la máscara A con la B como referencia.",
        "formulas": ["Dice = 2|A ∩ B| / (|A| + |B|)", "IoU = |A ∩ B| / |A ∪ B|", "HD95: percentil 95 de las distancias de superficie", "ASSD: media de las distancias de superficie en los dos sentidos"],
        "limitaciones": ["El tamaño de píxel y el origen de cada máscara los declara quien sube los archivos; el motor no los comprueba.", "Las dos máscaras deben tener el mismo tamaño en píxeles: el motor no las alinea ni las remuestrea.", "Si la referencia no es una anotación manual, el resultado es acuerdo entre dos segmentaciones, no exactitud."],
        "referencias": ["dice", "taha", "maier"],
        "incertidumbre": "Un solo par de máscaras: sin intervalo. Las métricas de acuerdo no son error respecto a una verdad.",
    },
    "3d.acuerdo": {
        "pregunta": "¿Cuánto coinciden dos máscaras 3D subidas sobre la misma rejilla, con el vóxel en mm declarado o leído de la cabecera?",
        "procedimiento": "Se leen los dos volúmenes (.npy, .nrrd o .mha), se toma todo lo > 0 o una etiqueta en los dos y agreement.compare_masks compara la máscara A con la B como referencia, con el vóxel anisótropo.",
        "formulas": ["Dice = 2|A ∩ B| / (|A| + |B|)", "IoU = |A ∩ B| / |A ∪ B|", "HD95: percentil 95 de las distancias de superficie", "ASSD: media de las distancias de superficie en los dos sentidos"],
        "limitaciones": ["El vóxel (si el archivo no lo declara) y el origen de cada máscara los declara quien sube los archivos; el motor no los comprueba.", "Los dos volúmenes deben tener la misma forma y el mismo vóxel: el motor no los registra ni los remuestrea.", "Si la referencia no es una anotación manual, el resultado es acuerdo entre dos segmentaciones, no exactitud."],
        "referencias": ["dice", "taha", "maier"],
        "incertidumbre": "Un solo par de volúmenes: sin intervalo. Las métricas de acuerdo no son error respecto a una verdad.",
    },
    "3d.fantoma": {
        "pregunta": "¿Cuánto se alejan volumen, superficie y números de Betti de su verdad analítica en este fantoma 3D?",
        "procedimiento": "phantoms genera la forma; imaging simula la adquisición (orientación, volumen parcial, PSF, ruido); segment segmenta; measure y topology miden; se compara con la verdad.",
        "formulas": [_VOL, _AREA, _TOPO, _REL],
        "limitaciones": [_PHANTOM_LIMIT, _SEG_LIMIT],
        "referencias": ["otsu", "lorensen", "kong", "metodos"],
        "incertidumbre": "Una realización. El estudio H1 (docs/PREREGISTRO_H1.md) da las tasas de éxito con intervalos de Wilson.",
    },
    "3d.mascara": {
        "pregunta": "¿Qué volumen, superficie y topología tiene la máscara 3D subida, con el vóxel declarado?",
        "procedimiento": "formats lee el volumen; se toma la etiqueta pedida; measure y topology miden.",
        "formulas": [_VOL, _AREA, _TOPO],
        "limitaciones": ["El vóxel lo declara el archivo o quien lo sube.", "Sin verdad conocida: solo la medida."],
        "referencias": ["lorensen", "kong", "metodos"],
        "incertidumbre": "El registro no estima incertidumbre para una máscara subida.",
    },
    "3d.perfil": {
        "pregunta": "¿Qué volumen, superficie y topología tiene cada estructura del espécimen, y cuánto cambian al engrosar el vóxel?",
        "procedimiento": "profile mide cada estructura de la máscara verificada y scaleaxis repite la medida a ×2 y ×4 (promedio de bloques).",
        "formulas": [_VOL, _AREA, _TOPO, "deriva ×k = |ln(m_k / m_1)|"],
        "limitaciones": ["La escala es una dimensión de la medición, no del espécimen.", "Etiquetas propagadas: su topología es la del atlas."],
        "referencias": ["lorensen", "kong", "metodos"],
        "incertidumbre": "La deriva al engrosar indica la sensibilidad a la discretización; no es un intervalo de confianza.",
    },
    "cert.fantoma": {
        "pregunta": "¿Puede el certificado avalar el volumen y la topología de esta imagen, o debe abstenerse?",
        "procedimiento": "certificate.certify con los modelos congelados de H9: luces de volumen y topología, punto frágil y guardia de dominio (envolvente de calibración).",
        "formulas": ["luz = f(probabilidad de acierto calibrada, umbrales congelados, pertenencia al dominio)", "dominio: observables dentro de los cuantiles 1 % y 99 % de las filas verdes de calibración"],
        "limitaciones": [_PHANTOM_LIMIT, "Fuera del dominio de calibración no hay luz verde, por diseño.", "Una abstención es un resultado válido."],
        "referencias": ["metodos"],
        "incertidumbre": "La probabilidad que da el certificado es la estimación de acierto de un modelo calibrado en fantomas.",
    },
    "cert.volumen": {
        "pregunta": "¿Puede el certificado avalar el volumen y la topología del volumen subido, o debe abstenerse?",
        "procedimiento": "certificate.certify sobre el volumen subido con los modelos congelados de H9 y la guardia de dominio.",
        "formulas": ["luz = f(probabilidad de acierto calibrada, umbrales congelados, pertenencia al dominio)", "dominio: observables dentro de los cuantiles 1 % y 99 % de las filas verdes de calibración"],
        "limitaciones": ["Calibrado en fantomas: en imágenes reales suele quedar fuera de dominio y abstenerse.", "Una abstención es un resultado válido."],
        "referencias": ["metodos"],
        "incertidumbre": "La probabilidad que da el certificado es la estimación de acierto de un modelo calibrado en fantomas.",
    },
    "5d.escala": {
        "pregunta": "¿Cuánto cambian volumen, superficie y topología al medir el mismo fantoma con vóxeles ×2 y ×4?",
        "procedimiento": "scaleaxis degrada la imagen por promedio de bloques, vuelve a segmentar y mide en cada escala.",
        "formulas": [_VOL, _AREA, _TOPO, "deriva ×k = |ln(m_k / m_1)|"],
        "limitaciones": [_PHANTOM_LIMIT, "La escala es una dimensión de la medición, no biológica."],
        "referencias": ["lorensen", "kong", "metodos"],
        "incertidumbre": "La deriva entre escalas es una medida de sensibilidad, no un intervalo.",
    },
    "4d.serie": {
        "pregunta": "¿Qué tendencia de crecimiento muestra la tabla subida, según su tipo declarado?",
        "procedimiento": "series.validate comprueba la tabla; series.growth_rates ajusta la pendiente de ln(valor) frente al tiempo.",
        "formulas": ["tasa = pendiente de mínimos cuadrados de ln(valor) frente a t"],
        "limitaciones": ["Transversal: con un punto por espécimen no existe una tasa individual; es una tendencia de cohorte.", "Los datos y su tipo los declara quien sube la tabla."],
        "referencias": ["metodos"],
        "incertidumbre": "El registro no da intervalo para la pendiente.",
    },
    "4d.estadificacion": {
        "pregunta": "¿Cuánto sesga el error de estadificación la trayectoria media estimada, con este estimador?",
        "procedimiento": "traj4d.evaluate_cell simula cohortes transversales con error de estadio y evalúa sesgo, IRMSE y cobertura bootstrap.",
        "formulas": ["sesgo relativo = (media estimada − verdad) / verdad, por etapa", "IRMSE: raíz del error cuadrático medio integrado", "cobertura: fracción de intervalos bootstrap que contienen la verdad"],
        "limitaciones": ["Simulación de pseudo-tiempo: no son datos observados."],
        "referencias": ["metodos"],
        "incertidumbre": "La cobertura bootstrap es la medida de incertidumbre de este banco.",
    },
    "sint.flujo": {
        "pregunta": "¿Cómo evoluciona un contorno sintético por flujo de curvatura, y cuándo cambia su topología?",
        "procedimiento": "morphogen integra el flujo por conjuntos de nivel y comprueba el resultado con la solución analítica cuando existe.",
        "formulas": ["φ_t = κ|∇φ|", "círculo: r(t)² = r₀² − 2t (comprobación analítica)"],
        "limitaciones": ["MODELO MORFOLÓGICO SINTÉTICO — SIMULACIÓN COMPUTACIONAL. No es una observación embrionaria."],
        "referencias": ["kong", "metodos"],
        "incertidumbre": "Error de discretización frente a la solución analítica (apartado de resultados, «comprobacion»).",
    },
    "sint.rd": {
        "pregunta": "¿Qué patrón produce el modelo de reacción-difusión de Gray-Scott con estos parámetros, y es estable su topología?",
        "procedimiento": "morphogen integra Gray-Scott con diferencias finitas y mide la topología del patrón final con varios umbrales.",
        "formulas": ["u_t = D_u ∇²u − u v² + F(1 − u)", "v_t = D_v ∇²v + u v² − (F + k) v"],
        "limitaciones": ["MODELO MORFOLÓGICO SINTÉTICO — SIMULACIÓN COMPUTACIONAL. No es una observación embrionaria."],
        "referencias": ["pearson", "kong", "metodos"],
        "incertidumbre": "Estabilidad de la topología frente al umbral (resultado «topologia_estable_frente_al_umbral»).",
    },
    "sint.deformacion": {
        "pregunta": "¿Cómo cambian área y forma de una figura sintética al aplicarle un campo de desplazamiento?",
        "procedimiento": "morphogen aplica el campo, compara el área predicha por det A con la del contorno y la de la imagen, y comprueba si el campo pliega.",
        "formulas": ["T(x) = A(x − c) + c + a·(sin 2πy/λ, sin 2πx/λ)", "área afín = det(A) · área inicial", "pliegue si min det J ≤ 0"],
        "limitaciones": ["MODELO MORFOLÓGICO SINTÉTICO — SIMULACIÓN COMPUTACIONAL. No es una observación embrionaria."],
        "referencias": ["metodos"],
        "incertidumbre": "Diferencia relativa entre el área de la imagen y la del campo (resultado «diferencia_imagen_campo_relativa»).",
    },
}

STATUS = {
    "ok": "Evaluado",
    "abstiene": "Abstención: el método no avala la medida. Es un resultado válido y se conserva.",
    "rechazada": "No evaluable: el método rechazó los datos. Se conserva.",
    "entrada_rechazada": "No evaluable: la entrada fue rechazada antes de calcular. Se conserva.",
    "error": "Error de cálculo. Se conserva con su traza.",
}

UNITS = (("_mm3", "mm³"), ("_mm2", "mm²"), ("_mm", "mm"), ("_grados", "°"), ("_s", "s"), ("_px", "px"))
_UNCERTAIN = re.compile(r"(^|[._])(ic|intervalo|cobertura|volteos?|luz|p|margen|deriva|estable|sd|desv)", re.I)


def _flat(o, pre: str = "", out: list | None = None) -> list:
    out = [] if out is None else out
    if isinstance(o, dict):
        for k, v in o.items():
            _flat(v, f"{pre}.{k}" if pre else str(k), out)
    else:
        out.append((pre, o))
    return out


def _fmt(v) -> str:
    if v is None:
        return "—"
    if isinstance(v, bool):
        return "sí" if v else "no"
    if isinstance(v, float):
        return "—" if not math.isfinite(v) else f"{v:.6g}"
    if isinstance(v, list):
        if v and all(isinstance(x, str) for x in v):
            return "; ".join(x.replace("\n", " ") for x in v)
        if v and all(isinstance(x, list) for x in v):
            return f"matriz de {len(v)} × {len(v[0]) if v[0] else 0} (completa en el registro JSON)"
        if v and all(isinstance(x, dict) for x in v):
            return f"{len(v)} filas (tabla en «Gráficas» o en el registro JSON)"
        s = json.dumps(v, ensure_ascii=False)
        return s if len(s) <= 300 else f"lista de {len(v)} valores (completa en el registro JSON)"
    return str(v).replace("\n", " ")


def _unit(key: str) -> str:
    leaf = key.rsplit(".", 1)[-1]
    return next((u for suf, u in UNITS if leaf.endswith(suf)), "—")


def _table(rows, head=("Campo", "Valor")) -> list[str]:
    rows = list(rows)
    if not rows:
        return ["Ninguno."]
    esc = lambda s: str(s).replace("|", "\\|")
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head),
            *("| " + " | ".join(esc(c) for c in r) + " |" for r in rows)]


def _is_num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _series(result) -> list[tuple[str, list]]:
    """Datos de las gráficas: listas numéricas de 5 o más valores y tablas (listas de filas con valores simples).
    Las ternas (vóxel, forma, β) no son gráficas y quedan en «Resultados»."""
    out = []
    for k, v in _flat(result or {}):
        if not isinstance(v, list):
            continue
        if len(v) >= 5 and all(_is_num(x) or x is None for x in v):
            out.append((k, v))
        elif len(v) >= 2 and all(isinstance(x, dict) for x in v):
            out.append((k, v))
    return out


def _graph(key: str, v: list) -> list[str]:
    if all(isinstance(x, dict) for x in v):
        cols = [c for c in v[0] if all(not isinstance(r.get(c), (dict, list)) or
                                       (isinstance(r.get(c), list) and len(r.get(c)) <= 3) for r in v)]
        rows = [[_fmt(r.get(c)) for c in cols] for r in v[:200]]
        extra = [f"(se muestran 200 de {len(v)} filas)"] if len(v) > 200 else []
        return [f"**{key}** ({len(v)} filas):", "", *_table(rows, tuple(cols)), *extra, ""]
    return [f"**{key}** ({len(v)} valores):", "", "```", ", ".join(_fmt(None if x is None else float(x)) for x in v), "```", ""]


def record_sha256(rec: dict) -> str:
    return hashlib.sha256(json.dumps(rec, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def sections(record: dict | str, generated: str | None = None) -> list[dict]:
    """Los 13 apartados como ``[{numero, titulo, lineas}]``. ``generated``: fecha del informe (si se quiere)."""
    rec = json.loads(record) if isinstance(record, str) else dict(record)
    req = rec.get("solicitud") or {}
    op = req.get("op") or str(rec.get("module", "")).removeprefix("weblab.").split(" ")[0]
    m = METHODS.get(op, {})
    inp, par, res = rec.get("input") or {}, rec.get("params") or {}, rec.get("result") or {}
    status = rec.get("status", "")
    unknown = "operación sin ficha de método en geovida.report"

    ident = _table([("Identificador del registro", rec.get("id") or NOT_RECORDED),
                    ("Identificador del certificado", rec.get("certificado_id") or "no aplica"),
                    ("Módulo", rec.get("module") or NOT_RECORDED), ("Operación", op or NOT_RECORDED),
                    ("Estado", status or NOT_RECORDED), ("Fecha de ejecución (UTC)", rec.get("started") or NOT_RECORDED),
                    *([("Fecha del informe", generated)] if generated else []),
                    ("Huella SHA-256 del registro", record_sha256(rec))])

    def field(*keys):
        for k in keys:
            if inp.get(k) not in (None, ""):
                return _fmt(inp[k])
        return None
    synthetic = "fantoma" in op or op.startswith("sint.") or op == "4d.estadificacion" or "sint" in str(inp.get("origen", "")).lower()
    data = _table([
        ("Origen", field("origen", "fuente") or ("archivo subido por quien ejecuta" if req.get("archivo_sha256") else NOT_RECORDED)),
        ("Imagen o archivo original", field("archivo") or ("generado en la ejecución (sintético)" if synthetic else NOT_RECORDED)),
        ("SHA-256 de la entrada", field("sha256", "tabla_sha256", "sha256_pixeles") or req.get("archivo_sha256") or NOT_RECORDED),
        ("Conjunto de datos", field("conjunto", "dataset") or ("ninguno: sintético" if synthetic else NOT_RECORDED)),
        ("Espécimen", field("especimen") or ("ninguno: sintético" if synthetic else NOT_RECORDED)),
        ("Máscara o etiqueta", field("etiqueta", "origen_etiqueta")
         or (_fmt(par["etiqueta"]) if par.get("etiqueta") is not None else "no aplica")),
        ("Segmentación", _fmt(par.get("segmentador")) if par.get("segmentador") else "no aplica (sin segmentación automática)"),
    ]) + ["", "Entrada completa del registro:", ""] + _table((k, _fmt(v)) for k, v in _flat(inp))

    proc = [m.get("procedimiento", unknown)]
    if par.get("procedimiento"):
        proc.append(f"Procedimiento declarado en el registro: {par['procedimiento']}.")
    formulas = [f"- {f}" for f in m.get("formulas", [unknown])]
    for k in ("ecuacion", "campo"):
        if par.get(k):
            formulas.append(f"- Declarada en el registro ({k}): {par[k]}")

    flat_res = _flat(res)
    variables = (_table(((k, _unit(k), type(v).__name__.replace("NoneType", "nulo")) for k, v in flat_res),
                        ("Variable", "Unidad", "Tipo"))
                 + ["", "La unidad sale del sufijo del nombre (_mm, _mm2, _mm3, _grados, _s, _px). «—»: sin unidad o "
                        "en las unidades de la entrada (en un fantoma, las del fantoma). El significado de cada "
                        "variable está en docs/DICCIONARIO_VARIABLES.md y en el código del módulo."])

    results = [f"**{STATUS.get(status, status or NOT_RECORDED)}**", ""]
    if rec.get("errors"):
        results += ["Errores registrados:", "", *(f"- {e.splitlines()[0]}" for e in rec["errors"]), ""]
    for k in ("luz", "motivo", "aviso", "etiqueta"):
        if isinstance(res.get(k), str):
            results.append(f"- {k}: {res[k]}")
    if flat_res:
        results += [""] + _table((k, _fmt(v)) for k, v in flat_res)

    series = _series(res)
    graphs = (["El informe no incrusta imágenes: da los datos de cada gráfica de la página para poder redibujarla.", ""]
              + [ln for k, v in series for ln in _graph(k, v)]
              if series else ["Esta ejecución no produce series de datos para gráficas."])

    unc_rows = [(k, _fmt(v)) for k, v in flat_res if _UNCERTAIN.search(k)]
    uncertainty = [m.get("incertidumbre", unknown), ""] + (_table(unc_rows) if unc_rows else [])

    limits = [f"- {x}" for x in m.get("limitaciones", [unknown])]
    if rec.get("alcance"):
        limits.append(f"- {rec['alcance']}")
    refs = [f"- {REF[r]}" for r in m.get("referencias", ["metodos"])]

    env = rec.get("entorno") or {}
    repro = (_table([("Solicitud original (op)", req.get("op") or NOT_RECORDED),
                     ("Parámetros de la solicitud", json.dumps(req.get("params"), ensure_ascii=False) if req.get("params") is not None else NOT_RECORDED),
                     ("SHA-256 del archivo de entrada", req.get("archivo_sha256") or "sin archivo"),
                     ("Duración (s)", _fmt(rec.get("elapsed_s"))),
                     ("Commit", "no lo registra la ejecución; cada módulo lleva su huella de blob de git (abajo). "
                                "«git log --all --find-object=<huella>» da los commits que contienen ese archivo")])
             + ["", "Código (huella de blob de git de cada módulo usado):", ""]
             + _table((k, v) for k, v in (rec.get("version") or {}).items())
             + ["", "Dependencias y entorno:", ""] + _table((k, _fmt(v)) for k, v in env.items())
             + ["", "Para repetirlo: abra el laboratorio de GEOVIDA, pegue el registro JSON en «Verificar un registro» "
                    "(y el mismo archivo de entrada, si lo hubo). El motor repite la solicitud y compara el resultado. "
                    "El archivo de resultados es el propio registro JSON."])

    bodies = [ident, [m.get("pregunta", unknown)], data, proc, formulas, variables,
              _table((k, _fmt(v)) for k, v in _flat(par)), results, graphs, uncertainty, limits, refs, repro]
    return [{"numero": i + 1, "titulo": t, "lineas": b} for i, (t, b) in enumerate(zip(TITLES, bodies))]


def markdown(record: dict | str, generated: str | None = None) -> str:
    rec = json.loads(record) if isinstance(record, str) else record
    head = [f"# Informe de investigación GEOVIDA — {rec.get('module') or 'registro'}", "",
            "> Generado por geovida.report a partir del registro, sin recalcular. Investigación y educación: no es un "
            "informe clínico ni una medida diagnóstica.", ""]
    body = [ln for s in sections(rec, generated) for ln in (f"## {s['numero']}. {s['titulo']}", "", *s["lineas"], "")]
    return "\n".join(head + body).rstrip() + "\n"
