# Manual de GEOVIDA: instalación, ejecución, reproducción e interpretación

> Para investigación metodológica y educación. Nada de lo que produce el software es diagnóstico, cribado ni ayuda
> clínica.

## 1. Instalación

```
python -m venv .venv
.venv\Scripts\activate            # Windows   (Linux/macOS: source .venv/bin/activate)
pip install -e .[dev]             # dependencias declaradas en pyproject.toml
```

- **Python:** 3.11 o superior (comprobado con 3.13 en Windows el 1 dic 2026).
- **PyTorch:** solo lo necesitan las líneas que entrenan o usan redes (H19–H30).
- **Datos externos:** se descargan de su fuente oficial a `data/` y no se versionan. Las licencias están en `portal/catalogo.json` y los manifiestos en `data/manifests/`.

## 2. Comprobar la instalación

```
pytest                            # suite completa
```

Resultado el 1 dic 2026 en local: 1174 pruebas superadas y 32 omitidas (las omitidas necesitan datos externos que
no estaban presentes).

## 3. Ejecutar

| Qué | Orden |
|---|---|
| Un estudio preregistrado | `python scripts/run_hXX.py <paso>` (los pasos de cada estudio están en su preregistro) |
| Ejecuciones de demostración con registro trazable | `python scripts/build_demo_runs.py` |
| Medir un par imagen–máscara con registro trazable | `geovida measure IMAGEN MASCARA [--declared-units "mm: cita"] [--out registro.json]` |
| Control topológico de una máscara | `geovida maskqc MASCARA` |
| Leer solo la cabecera: vóxel, unidades y si el vóxel parece un valor por defecto | `geovida header VOLUMEN [--expect-um 14]` (sale con código 2 si el vóxel esperado no se puede confirmar) |
| Inventario de módulos | `python scripts/inventory.py` |
| Diccionario de variables (ejecuta sus comprobaciones y regenera `docs/DICCIONARIO_VARIABLES.md`) | `python scripts/variables_doc.py` |
| Portal estático | `python scripts/portal_v2_build.py` |
| API local con el portal | `python -m geovida_api.app`, y abrir http://127.0.0.1:8792/ |

Uso como biblioteca:
```python
from geovida import measure, topology, realdata
img, mask, vox, issues = realdata.load_pair("img.nii", "mask.nii")   # se niega si las cabeceras no casan
# Formatos: NIfTI, MINC, NRRD (.nrrd, .nhdr) y MetaImage (.mha, .mhd). Sin unidades en la cabecera,
# hay que declararlas con su cita: load_pair(..., declared_units="mm: vóxel de 50 µm (artículo, §III)")
m = measure.measure_mask(mask > 0, vox)          # volumen, superficie, Betti (26/6 y 6/26)
```

## 4. Reproducir un resultado publicado

1. Leer el preregistro del estudio: fija las hipótesis, los criterios y el orden de los pasos.
2. Comprobar la huella SHA-256 del instrumento congelado (anotada en el preregistro) contra
   `results/<estudio>/*_frozen.json`.
3. Ejecutar los pasos en orden. La prueba sellada se abre **una sola vez**: repetirla no reproduce el estudio, lo
   invalida.
4. Comparar con la tabla de resultados. Los resultados por imagen de datos humanos se guardan solo en local (ADR-006).

Cada ejecución de `demo_runs` y de la API guarda su propio registro:
- identificador, módulo y entrada (archivo con su SHA-256, licencia y atribución);
- versión del paquete y huella de blob de git de cada módulo usado;
- parámetros, resultado, estado, errores, hora y duración.

## 5. Interpretar los resultados

- **Luz del certificado:**
  - **verde:** la medida es estable entre volteos, tiene la forma esperada y cae dentro del dominio de calibración, según los criterios congelados del estudio;
  - **amarilla:** no alcanza la verde y no se certifica;
  - **roja:** el sistema se abstiene.
  - **El color habla de la medida, nunca del embrión o del feto.** Una abstención es un resultado válido.
- **Números de Betti:** β₀ cuenta componentes, β₁ túneles (ciclos independientes) y β₂ cavidades cerradas, con χ = β₀ − β₁ + β₂. Dependen del par de adyacencias: `measure_mask` da 26/6 (objeto/fondo) y 6/26. Una diferencia topológica puede deberse a la resolución o a la segmentación; no se interpreta como biológica sin más evidencia (en las máscaras manuales de Qiu 2021, β₀ del cuerpo cambia de 60 a 136 al cambiar la adyacencia).
- **Escala (5D, ADR-007):** que una medida cambie poco al engrosar el vóxel ×2 y ×4 es necesario, pero no suficiente, para darla por convergida.
- **Series temporales:** `geovida.series` distingue longitudinal, transversal, pseudo-tiempo y simulación. Con datos transversales no hay tasas individuales de crecimiento.
- **Estados de evidencia:** véanse `docs/INVENTARIO_MODULOS.md` y `docs/portal/TRAZABILIDAD_PORTAL.md`. Una prueba de software no es validación biológica, y una validación biológica no es validación clínica.

## 6. Limitaciones generales

- Hay datos humanos solo de ecografía fetal 2D pública (cabeza, abdomen, fémur), sin evaluación institucional propia.
- Los datos de embriones son de ratón (ecografía 3D, micro-TC).
- No hay series longitudinales reales.
- Las etapas sin datos están en `docs/COBERTURA_BIOLOGICA.md`.
