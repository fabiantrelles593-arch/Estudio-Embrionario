# Guide for reviewers (English)

> **Why this file exists.** The manuscript "Testing Per-Case Reliability Flags for Learned Ultrasound Segmentation"
> (`docs/manuscrito/tuson/manuscript_tuson.tex`) is in English, but the project's working documents (preregistrations,
> results, rules and the reproduction guide) are in Spanish. This guide lets an English-speaking reader find the
> source of every number in the manuscript, read the protocol rules, and rebuild the figures without reading Spanish.
> It adds no result: if it disagrees with a results document, the results document prevails.
>
> Written 29 Nov 2026 for the mouse examples; rows III-F, III-G and IV-B added on 5 Dec 2026 for manuscript
> v1.0-draft, which adds public, de-identified human fetal ultrasound (HC18, Multicentre Fetal Biometry, ACOUSLIC-AI).
> Row III-H added on 9 Dec 2026 for v1.1-draft (H37).
> No clinical data and no clinical claims.

## 1. Where each number in the manuscript comes from

Every number in Sections III and IV of the manuscript was checked against these documents on 29 Nov 2026. The last
column gives the Spanish wording to search for in the document (Ctrl+F).

| Manuscript | Claim | Document | Search for |
|---|---|---|---|
| III-A | Without the guard, all 540 greens would have been false | `docs/h11/RESULTADOS_H11.md` | «540 verdes sin guardia» |
| III-A | Recalibrated on simulated ultrasound: 180 of 180 false greens without the guard | `docs/h11/RESULTADOS_H12R.md` | «180 de 180» |
| III-B | 24 of 27 calibration cases within 10%; 2 of 16 greens failed the gate | `docs/h19/RESULTADOS_H19.md` | «24 de 27», «2 de 16» |
| III-C, Table II | Sealed body test: 21 green, 22 yellow, 1 red; 1 of 21 greens failed (CI 0.0–14.3%); failing green −12.9% | `docs/h20/RESULTADOS_H20.md` | «1 de 21», «21 verdes», «12,9» |
| III-D | Ventricles, unchanged rule: 0 greens of 34 in calibration | `docs/h23/RESULTADOS_H23.md` | «ninguno de los 34» |
| III-D | Boundary-voxel units: 3 greens of 34; guard admitted 5 of 34; contrast ≤ 0 in 27 of 34 | `docs/h24/RESULTADOS_H24.md` | «3 verdes de 34», «5 de 34», «27 de los 34» |
| III-D | Corrected guard admitted 90% of test cases; 19 greens where 20 were required | `docs/h25/RESULTADOS_H25.md` | «90 %», «19 verdes» |
| III-E | 83% power at about 80 cases; about 270 cases for a 10-point gap; false "no separation" in 35% of null simulations; in a fixed-seed rerun, 322 of 328 had no failures among non-greens (erratum E31) | `docs/h25/TAMANO_MUESTRAL_SEPARACION.md` §4; `scripts/diagnostico_no_separa.py` | «83 %», «270», «35 %», «322» |
| III-F | HC18: network trained on 594 images; gate 2 of 180 greens failed; test 3 of 187 greens failed (CI 0–3.7%); 8 failures, separation not evaluable | `docs/h27/RESULTADOS_H27.md` | «594», «2 fallidas», «3 de 187», «8 fallos» |
| III-F, Table III | Replication at other centres: 824 green, 80 yellow, 11 red; 36 of 824 greens failed (CI 2.9–5.9%); 50 failures; separation 11.0 points (CI 3.6–19.5); 849 greens without the guard; bias +2.8%; 0.85% with it corrected | `docs/h28/RESULTADOS_H28.md` | «36 de 824», «50 fallos», «11,0 puntos», «849 verdes», «+2,8 %», «0,85 %» |
| III-G | ACOUSLIC-AI: 12 greens of 114 annotated abdominal frames | `docs/h29/RESULTADOS_H29.md` | «12 verdes», «114» |
| III-G | Structure guard: 17 → 6 greens of 425 (1.4%, CI 0.5–2.6%); ratio 0.35 (CI 0.12–0.60), co-primary not supported | `docs/h31/RESULTADOS_H31.md` | «17 de 425», «6 de 425», «0,35» |
| III-G | The same design defect occurred before | `docs/h30/RESULTADOS_H30.md` | «fallo de diseño» |
| III-H | Classical pipeline on 999 HC18 images: median error 11.2% (CI 10.6–12.3%), rejected; mean signed error −7.0% (5% margin) and +16.5% (30% margin); 11.0% without blur resampling | `docs/h37/RESULTADOS_H37.md`, `results/h37/results.json` | «11,2 %», «[10,6 %; 12,3 %]», «−7,0 %», «+16,5 %», «11,0 %» |
| IV-B | A further study closed before downloading any image (overlap with used data) | `docs/h32/PREREGISTRO_H32_BORRADOR.md` §10–11 | «1562 de 1565» |
| IV-C | A direct replication is preregistered as a base document | `docs/h26/PREREGISTRO_H26_BORRADOR.md` | (whole document) |

Each study also has a preregistration in the same folder (`PREREGISTRO_*.md`). It records the hypotheses, criteria,
predictions and, before the test was opened, the SHA-256 fingerprint of the frozen parameters.

## 2. The protocol rules (English summary of `docs/REGLAS_PREREGISTRO.md`)

**Protocol.**

1. The preregistration, the code and its tests are committed, with continuous integration passing, **before** the
   deciding quantity is computed.
2. Gates come before the test (feasibility G0, calibration). If a gate fails, the test set is not opened.
3. Parameters are frozen and their SHA-256 is written into the preregistration **before** the test. The `test`
   command checks that fingerprint and refuses to run if it differs.
4. A sealed test set is opened **once**. Afterwards it is used, and no later study may decide with it.
5. Each hypothesis has three states: supported; not supported (or "separates", "does not separate"); and **not
   evaluable / inconclusive**. A value that cannot be computed never counts as "not supported".
6. Predictions are written with their probability before measuring and compared with the outcome at closing.
7. Every deviation is dated in the preregistration and approved by the author before the affected quantity is
   computed.

**Separation hypotheses** ("do non-greens fail more often than greens?"):

- **S-1, evaluability.** The hypothesis is evaluable only with at least 5 greens and 5 non-greens, **and** at least
  10 failures in total with at least 1 in each group. Otherwise only descriptive figures are reported.
- **S-2, planned size.** The preregistration declares the expected failure rate and the number of cases, and
  justifies at least 25 expected failures. With fewer, it states in advance that "inconclusive" is the likely outcome.
- **S-3, interval.** Percentile bootstrap resampling embryos (2000 replicates), with the "does not separate" margin
  declared in percentage points.

## 3. Short glossary of terms used in the Spanish documents

| Spanish | English |
|---|---|
| verde, amarilla (amarillo), roja (rojo) | green, yellow, red |
| luz, semáforo | flag (traffic-light flag) |
| puerta (G0, C, S) | gate |
| prueba sellada | sealed test |
| guardia de dominio | domain guard |
| huella (SHA-256) | fingerprint |
| apoyada / no apoyada / no evaluable / no concluyente | supported / not supported / not evaluable / inconclusive |
| fallo | failure (measurement outside the tolerance) |
| vóxeles de borde | boundary voxels |
| desviación | deviation (from the preregistration) |
| preregistro | preregistration |
| calibración, ajuste | calibration, fitting |
| embrión, embriones | embryo(s) |
| IC | confidence interval (CI) |

## 4. Rebuilding the manuscript figures and PDF

From the repository root, with the environment of `docs/REPRODUCCION.md` §1 installed:

```bash
python scripts/figure_manuscript.py     # writes docs/figures/manuscript_*.png from already-measured cases
```

The script reads `results/h20/test_cases.csv` and `results/h25/test_cases.csv`, the per-case outputs of the H20 and
H25 `test` commands. They are not in git because they derive from the dataset, so the tests must be re-run first
(§5). The figures involve no new analysis.

To compile the PDF, download the T-USON LaTeX template from the IEEE Template Selector (it is not redistributed here,
because `TUSON.sty` declares no licence), copy `TUSON.sty` next to `docs/manuscrito/tuson/manuscript_tuson.tex`, and
run `tectonic manuscript_tuson.tex` (or `pdflatex`) in that folder.

## 5. Reproducing the studies

The commands in `docs/REPRODUCCION.md` §3 are in English syntax and can be followed without the Spanish prose. In
short:

- **Data:** the 3-D high-frequency ultrasound mouse embryo dataset of Qiu et al. 2021, IEEE DataPort,
  doi:10.21227/drmd-xq36 (CC BY), downloaded manually with a free account. It is not redistributed.
- **Order matters.** A study runs, in order, its data split and network training (where it has them), the
  feasibility gate `g0`, `calibrate`, and finally `test --sha <fingerprint>`. Each step refuses to run if the
  previous gate failed. H24 and H25 reuse the H23 networks and check their hashes with `check`. H18, H19, H23 and H24 stopped at a gate, so their `test` steps were
  never run.
- **Re-running a test is a check of the code, not a new result.** The sealed tests (H20 for the body, H25 for the
  ventricles) were opened once; anyone reproducing them is verifying that the code gives the same numbers.
- **Code identity.** Every output stores a code fingerprint (`provenance.code_fingerprint`: the git blob of each file
  in `src/` and `scripts/`); `geovida.provenance.compare_fingerprint` compares it with any commit
  (`docs/REPRODUCCION.md` §4).
- **Not guaranteed:** bit-identical network weights across platforms (PyTorch on CPU is not fully deterministic);
  the test commands therefore check the network hashes against the frozen record.
