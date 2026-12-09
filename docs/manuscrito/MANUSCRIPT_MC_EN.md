# Manuscript draft, Methods and Concepts (v1.1-en, IEEE T-USON, 9 Dec 2026)

> **9 Dec 2026, v1.1-en:** synchronized with `docs/manuscrito/tuson/manuscript_tuson.tex` v1.1-draft. Adds
> Section III-H (H37, a preregistered negative result on the classical 2-D pipeline) and one sentence to the
> Conclusion, by the author's decision of 9 Dec 2026. No other change. **The author must review this version.**
>
> **5 Dec 2026, v1.0-en:** synchronized with `docs/manuscrito/tuson/manuscript_tuson.tex` v1.0-draft. Adds the human
> 2-D fetal ultrasound studies: H27 and H28 in a new Section III-F (transfer and external replication, where the flag
> separates correct from failed measurements for the first time) and H29–H31 in Section III-G (off-purpose stress
> tests and the comparator lesson, item P of Table I). Title, abstract, second Highlight, Index Terms, Discussion,
> Conclusion (new in this file; it was already in the `.tex`), data and ethics statements and references [25]–[28]
> change accordingly. The submission date is open again. **The author must review this version**; v0.3-en (mouse
> only) is in the git history.
>
> **Status: internal draft. Not submitted.** Category chosen by the author on 26 Nov 2026: **Methods and Concepts**
> (14 free pages; see `docs/manuscrito/NOTAS_ENVIO_T-USON.md`). This version restructures
> `docs/manuscrito/MANUSCRIPT_DRAFT_EN.md` (v0.2-en) as a protocol paper, with the studies as worked examples. It
> adds no new analysis: every figure cites the results document it comes from; if they disagree, the document
> prevails.
>
> **Still pending before submission:**
>
> - a Scopus or Web of Science search and an external reviewer (on 27 Nov 2026 a PubMed search added references
>   [3], [4], [6] and [9]–[15], and an OpenAlex search covering MICCAI and ISBI proceedings added [5], [7], [18] and [19];
>   see `docs/manuscrito/BUSQUEDA_PUBMED_2026-11-27.md`. On 28 Nov 2026 there was no access to Scopus or Web of
>   Science; the preregistered queries were run in Europe PMC instead and added [8], [16], [17] and [20]; see
>   `docs/manuscrito/BUSQUEDA_SCOPUS_2026-11-28.md`);
> - author data: **completed on 29 Nov 2026** by the author. The paper has a single author, Benjamín F. Ugarte Trelles
>   (known as Fabián Trelles), Independent Researcher, Cusco, Peru. Frank Huanacuni and Darío Alata are thanked in the
>   Acknowledgment; both agreed (confirmed by the author on 29 Nov 2026). The repository link cites the working branch. Funding and competing
>   interests: none. The biography was drafted from the author's own information. Only the submission date is still
>   open;
> - an English language review;
> - the LaTeX version (`docs/manuscrito/tuson/manuscript_tuson.tex`) compiles and fits well within the page limit;
>   it must be kept in step with this file.
>
> **27 Nov 2026:** transferred to the official T-USON LaTeX template as
> `docs/manuscrito/tuson/manuscript_tuson.tex` (v0.4-tex). The template requires a single-paragraph abstract of
> 150–250 words and three Highlights; both are below and in the `.tex`. The list form of the abstract in v0.3 was
> rewritten as one paragraph with the same content.
>
> **29 Nov 2026:** the related-work text was split into three paragraphs, every number in Sections III–IV was checked
> again against its results document, and a cover letter (`docs/manuscrito/COVER_LETTER_T-USON.md`) and a submission
> checklist (`docs/manuscrito/LISTA_ENVIO_T-USON.md`) were added.
>
> No affiliation is invented.

---

## Proposed title

**Testing per-case reliability flags for learned ultrasound segmentation: a preregistered, sealed-test protocol with
worked examples in mouse embryo and human fetal ultrasound**

## Abstract

A segmentation network that measures well on average still fails on some cases, and the reference needed to tell
which is rarely available. A per-case reliability flag (green: trust the measurement; yellow or red: do not)
addresses this, but such flags are easily overrated when thresholds are tuned on test data, test sets are reused,
failures are too few, or negative results go unreported. We describe a protocol for testing such flags: a tolerance
fixed in advance; a flag rule derived from it rather than fitted; a domain guard; calibration gates passed before the
test set is opened; frozen parameters whose fingerprint is recorded beforehand and checked by the code; a single
test; three-state verdicts; and evaluability rules for asking whether a flag separates correct from failed
measurements. We illustrate each step with preregistered studies. In three-dimensional high-frequency ultrasound of
mouse embryos, the gates stopped two flags before they consumed the test set, a guard withheld green where a
certificate calibrated on simulations would have given 540 false greens out of 540, and a stability-based flag failed
in 1 of 21 green cases on a sealed test set. Transferred to fetal head circumference in public two-dimensional human
ultrasound, the frozen flag failed in 3 of 187 greens and, at other centres without retraining, in 36 of 824, where
it also separated correct from failed measurements. A simulation exposed a defect in a common rule for declaring no
separation, which we correct. The protocol, code and preregistrations are public. *(248 words; the template asks for
150–250.)*

**Highlights** (required by the template; at most 200 characters each):

1. A preregistered, sealed-test protocol for testing per-case reliability flags of learned ultrasound segmentation,
   with evaluability rules for the separation question.
2. Mouse embryo 3-D ultrasound: gates stopped two flags; a stability flag failed in 1 of 21 greens. Human fetal head,
   other centres: 36 of 824 greens failed (4.4%).
3. Simulation shows a common no-separation rule misfires when failures are few; requiring at least 10 failures guards
   small validation studies against false conclusions.

**Index Terms**—Deep learning, fetal biometry, high-frequency ultrasound, mouse embryo, preregistration, quality control,
reproducibility, segmentation, uncertainty estimation.

## I. Introduction

Volume and shape measurements from ultrasound increasingly come from learned segmentation. Even accurate networks fail
on some inputs, and the user rarely has a reference to check a given case. A per-case reliability output is therefore
useful: it tells the user when to trust a number.

Disagreement between predictions on transformed inputs is an established estimate of segmentation uncertainty [1], and
it has been used to indicate potential mis-segmentations [2]. Per-case quality control has mostly been approached by
predicting a quality score: reverse classification accuracy predicted the Dice coefficient of each case in thousands of
cardiac magnetic resonance scans [3], and calibrated ensembles were used to predict segmentation quality and to detect
out-of-distribution inputs [4]. Voxel-wise uncertainty that is well calibrated over a whole dataset can still be
miscalibrated for individual subjects [5]. In ultrasound, uncertainty from Monte Carlo dropout, test-time augmentation
and ensembles did not reliably predict bone-surface segmentation performance [6], a warning against assuming that low
uncertainty means a reliable measurement; in fetal ultrasound, segmentation quality has been assessed with a
classifier that separates good from poor masks [7]. On an ultrasound phantom, dropout uncertainty was only weakly
related to segmentation performance, and reference-free indicators missed masks that were wrong but not empty [8].

On the evaluation side, reviews and guidelines describe how bias enters medical imaging studies [9], how validation
metrics should be chosen [10] and what reports of artificial intelligence in imaging should contain [11]; publicly
registering a frozen model before its external validation has been proposed for predictive modelling [12].

Closest to the decision problem, recent work accepts or rejects segmentations by thresholding uncertainty, with the
threshold chosen from the distributions of correct and incorrect cases [13] or by a search that balances the risk of
keeping errors against unnecessary rejections [14]; test-time augmentation and dropout have also been used to score
volume segmentations without a reference [15]. Classifiers trained or validated on thousands of reviewed cases have
been used to accept, reject or rework segmentations before a kidney volume is measured [16] and to withhold
ejection-fraction estimates for inputs at risk of error [17]. A benchmark on five public 3D collections recommended
risk–coverage analysis for evaluating failure detection and found the pairwise Dice score between ensemble members a
strong baseline [18]. Split conformal prediction has been used to turn sampling-based estimates into performance
ranges with a guaranteed coverage, given an exchangeable calibration set [19], and to give intervals for a
reverse-classification estimate of segmentation quality [20]. Our flag rule instead derives its thresholds from the
measurement tolerance and fixes them before any data are seen, because with few failures a fitted threshold is
unstable, and a conformal guarantee holds on average over cases rather than for the cases a flag marks.

Evaluating whether a per-case estimate can support a **decision** about a single case is harder than showing that it
correlates with error. Common pitfalls are:

- thresholds chosen while looking at the evaluation data;
- the same data used to design and to judge the flag;
- test sets reused after a first look;
- conclusions about whether the flag separates correct from failed cases drawn from a handful of failures;
- failed attempts left out of the report.

This paper documents a protocol that guards against those pitfalls, as a reusable practice rather than a single
result. It brings the elements above together for a narrower question, whether a per-case flag can support a
decision, and adds evaluability rules for the separation question that we did not find in the sources we reviewed.
Section II describes the protocol, Section III works through each step with real studies, and Section IV discusses
what the protocol costs and what it does not solve.

The examples use a public dataset of 3D high-frequency ultrasound volumes of mouse embryos with manual segmentations of
the body and brain ventricles [21]–[23]. To test whether the protocol transfers, Sections III-F and III-G apply it to
public 2-D human fetal ultrasound. No new animal or human data were collected.

## II. The protocol

### A. Before any data are seen

1. **Fix the tolerance and the failure definition.** Example: a volume measurement fails if it differs from the
   reference by more than τ = 10%. For a small structure, a relative tolerance can be unreachable, and a tolerance in
   boundary voxels (e_b = |V_M − V_R| / A_R ≤ 0.5 voxels) is more appropriate (Section III-D).
2. **Derive the flag rule from the tolerance, not from data.** Example (Section III-C): green if the spread of the
   measured volume across the 8 flips of the image is ≤ τ/2 and the disagreement between the two network stages is ≤ τ.
   Red if either exceeds 2τ or 3τ. Yellow otherwise. With few failures, any fitted threshold learns noise.
3. **Add a domain guard.** It is an envelope of simple image indices (here, an estimated signal-to-noise ratio and the
   edge width, 1–99% percentiles) outside which the flag never gives green. Check that the guard is **computable** on
   the target structure (Section III-D).
4. **Split by subject** (embryo), never by image, into a part for fitting the network, a calibration part and a test
   part.
5. **Write the preregistration:**
   - hypotheses and criteria;
   - minimum numbers for each hypothesis to be evaluable;
   - predictions with probabilities;
   - what each outcome will mean.

   Upload it with the code and its tests before computing anything that decides.

### B. Gates, freezing and the single test

6. **Feasibility gate (G0)** on a few fitting cases: the signals must be computable and the pipeline must reproduce
   the measurement exactly.
7. **Calibration gate** on held-out calibration subjects. Example: at least 10 greens, and at most 10% of them failing.
   If the gate fails, **the test set is not opened**, and a new preregistration is needed.
8. **Freeze and fingerprint.** Write rules, envelope and network hashes to one file, and record its SHA-256 in the
   preregistration before the test. The test command checks the fingerprint, the network hashes and the code
   thresholds, and refuses to run if any differ.
9. **Open the test once.** Afterwards the test set is *used*: no later study may decide with it.
10. **Report three states.** A hypothesis is supported, not supported, or not evaluable or inconclusive. A value that
    cannot be computed is never "not supported".

### C. The separation question

Showing that greens rarely fail is not the same as showing that the flag adds information. With a low base failure
rate, almost any rule that leaves enough greens meets a "greens rarely fail" criterion. The separation question
compares failure rates between non-greens and greens:

- Δ = failure rate among non-greens − failure rate among greens;
- 95% CI by percentile bootstrap, resampling subjects;
- "separates" if the lower bound is > 0;
- "does not separate" if the upper bound is ≤ 5 points;
- otherwise "inconclusive".

We add three rules learned in Section III-E:

- **S-1, evaluability by failures:** besides at least 5 greens and 5 non-greens, require at least 10 failures in total
  and at least 1 in each group. Otherwise the separation hypothesis is not evaluable.
- **S-2, planning:** declare the expected failure rate and aim for about 25 expected failures. With fewer, state in
  advance that "inconclusive" is the likely outcome.
- **S-3:** keep resampling by subject.

### D. Reporting

- Compare the written predictions with the outcomes.
- Record every deviation with its date, approved before the affected quantity is computed.
- Publish negative and non-evaluable studies with the same detail as positive ones.

Table I lists the protocol as a checklist.

**TABLE I. Checklist for testing a per-case reliability flag**

| # | Item | When | Done if | Example in Section III |
|---|---|---|---|---|
| 1 | Tolerance and failure definition | Before any data | Written in the preregistration, in units the structure can meet | D (relative → boundary voxels) |
| 2 | Flag rule | Before any data | Thresholds derived from the tolerance; nothing fitted | C |
| 3 | Domain guard | Before any data | Indices defined and checked to be computable on the target structure | A, D |
| 4 | Split by subject | Before any data | No subject in two parts | All |
| 5 | Preregistration | Before computing anything decisive | Hypotheses, criteria, minimums, predictions and meanings uploaded with code and tests | All |
| 6 | Feasibility gate (G0) | On fitting cases | Signals computable; pipeline reproduces the measurement exactly | C |
| 7 | Calibration gate | On calibration subjects | Passed; otherwise the test is not opened | B, D |
| 8 | Freeze and fingerprint | Before the test | SHA-256 recorded in the preregistration; code refuses mismatches | C, D |
| 9 | Single test | Once | Test opened once, then marked as used | C, D |
| 10 | Three-state verdicts | At closing | Supported / not supported / not evaluable or inconclusive; uncomputable is never "not supported" | All |
| S-1 | Separation evaluability | At planning | ≥ 5 greens and ≥ 5 non-greens; ≥ 10 failures in total and ≥ 1 in each group | E |
| S-2 | Separation planning | At planning | Expected failure rate and number of cases declared; about 25 expected failures | E |
| S-3 | Resampling unit | At planning | Bootstrap by subject | C, D |
| P | Comparator | At planning | When a flag or guard is modified, the primary compares the new and the original instrument on the same cases | G |
| R | Reporting | At closing | Predictions compared with outcomes; dated deviations; negative results published | All |

## III. Worked examples

All studies below follow Section II. Each cites its results document in the public repository.

### A. A domain guard refuses where a simulation-calibrated certificate fails

A certificate calibrated on synthetic data was applied to 1188 real measurements: 180 body and 216 ventricle cases,
each with 3 threshold segmenters. The guard gave no green. Without it, all 540 greens would have been false
[`docs/h11/RESULTADOS_H11.md`]. Recalibrating on simulated ultrasound did not change this: 180 of 180 false greens
without the guard [`docs/h11/RESULTADOS_H12R.md`].

**Lesson (step 3):** the guard is what made the certificate safe on a domain it had never seen.

### B. A calibration gate stops a flag before it consumes the test set

A two-stage network, reimplemented from [21], [23], put 24 of 27 calibration cases within 10% (median Dice 0.938). A
certificate based on image observables then failed the calibration gate: 2 of 16 greens failed (12.5%), a higher rate
than giving green to every case (3 of 27, 11.1%). The test set was not opened [`docs/h19/RESULTADOS_H19.md`].

**Lesson (step 7):** the gate saved the test set for a better candidate.

### C. A stability flag passes and is tested once

The flag of step 2 passed the calibration gate with 12 greens and no failures. After freezing (fingerprint recorded in
the preregistration), the sealed test set (44 cases from 43 embryos) was measured once
[`docs/h20/RESULTADOS_H20.md`]:

| Measure | Value |
|---|---|
| Flags | 21 green, 22 yellow, 1 red |
| Failures among greens (primary) | 1 of 21: 4.8% (CI 0.0–14.3%); supported |
| Failures among non-greens | 2 of 23: 8.7% |
| Difference (non-green − green) | 3.9 points (CI −11.4 to 20.0) |
| Failure rate in all cases | 3 of 44: 6.8% |
| Cases within 10% | 93.2% (median Dice 0.939) |

**Lesson (Section II-C):** the primary criterion was met, but with a 6.8% base failure rate almost any rule would have
met it. The separation interval includes 0. The failing green underestimates volume by 12.9% with both signals low:
the network made the same error on all 8 inputs, which a stability flag cannot see.

### D. Changing the structure exposes the units of the tolerance and a guard defect

The same rule, unchanged, gave no green at all on brain ventricles: 0 of 34 in calibration
[`docs/h23/RESULTADOS_H23.md`].

With the tolerance and signals re-expressed in boundary voxels, the calibration gate still failed: 3 greens of 34. The
guard admitted only 5 of 34 cases, because its indices were not computable for a structure darker than the background
(27 of 34 cases) [`docs/h24/RESULTADOS_H24.md`].

A new preregistration corrected the guard to use the absolute contrast. It then admitted 90% of test cases, against
22.5% for the old guard. The gates passed, and the ventricle test set was opened once (40 cases)
[`docs/h25/RESULTADOS_H25.md`]:

- the network was within 0.5 voxels in 95% of cases;
- the primary hypothesis was not evaluable: 19 greens, where 20 were required;
- separation was inconclusive: 1 of 19 greens and 1 of 21 non-greens failed.

**Lessons (steps 1, 3 and 7):**

- a tolerance must be expressed in units the structure can meet;
- the guard must be checked for computability on each new structure;
- the gates caught both problems without touching the test set.

### E. A sample-size simulation exposes a defect in the "no separation" rule

To plan a future study, we simulated the separation rule of Section II-C
[`docs/h25/TAMANO_MUESTRAL_SEPARACION.md`]:

- **Power:** with about 80 cases and a failure gap like that seen in calibration (5% vs 27%), the rule detects
  separation 83% of the time. A gap of 10 points needs about 270 cases. What matters is the number of failures, not the
  number of cases.
- **A defect:** with no true separation and 40 cases, the rule declared "does not separate" in 35% of simulations. In
  almost all of them there were no failures among non-greens, and the bootstrap interval degenerated (322 of 328 in a
  rerun with a fixed seed, `scripts/diagnostico_no_separa.py`; erratum E31).

No published verdict in the series was affected, but a future study could have concluded "no separation" from this
artefact. Rules S-1 to S-3 (Section II-C) prevent it.

### F. The protocol transfers to human fetal biometry and survives an external replication

To test whether the protocol depends on the modality, we applied the same steps to fetal head circumference (HC) in
public 2-D human ultrasound [`docs/h27/RESULTADOS_H27.md`]:

- **Tolerance:** τ = 5% of the reference HC.
- **Rule:** the relative spread of HC across 4 flipped versions of the image (green if ≤ τ/2) and the misfit between
  the predicted mask and its fitted ellipse, 1 − IoU (green if ≤ τ).
- **Guard:** an envelope of pixel size, absolute contrast and mean intensity of the ultrasound fan.
- **Network:** a small network trained on 594 images of HC18 [25], split by examination.
- **Gate and test:** the calibration gate passed (2 of 180 greens failed), and the frozen instrument was tested once
  on 208 images: 3 of 187 greens failed (1.6%, CI 0–3.7%), so the primary hypothesis was supported; separation was
  not evaluable (8 failures, where S-1 requires 10).

The frozen instrument was then replicated, without retraining or recalibration, on images from other centres, devices
and operators (Multicentre Fetal Biometry, subsets from Barcelona and London [26], [27]; HC18 excluded), under its own
preregistration uploaded before any image was opened [`docs/h28/RESULTADOS_H28.md`]:

**TABLE III. External replication of the frozen HC flag (915 measurements, opened once)**

| Measure | Value |
|---|---|
| Flags | 824 green, 80 yellow, 11 red |
| Failures among greens (primary) | 36 of 824: 4.4% (CI 2.9–5.9%); supported |
| Difference (non-green − green) | 11.0 points (CI 3.6–19.5); separates |
| Without the guard | 849 greens, 4.2% failing |

With 50 failures, rule S-1 made the separation question evaluable for the first time in the series, and the flag
separated. The reference here is a caliper measurement; our HC was 2.8% larger on average, a bias estimated on the
training partition, and with it corrected 7 of 824 greens failed (0.85%).

**Lessons (steps 1–3 and S-1):**

- only the tolerance and the signals had to be redefined for the new modality and structure;
- the separation question became answerable once failures were numerous enough, as S-2 predicts;
- the guard, however, was barely exercised: the pixel sizes fell inside the HC18 envelope, and without the guard the
  failure rate was almost the same. This replication says little about the guard.

### G. Off-purpose stress tests expose an uninformative primary

An HC flag should not give green on images that are not heads.

- On blind-sweep abdominal ultrasound acquired with a low-cost probe by novice operators (ACOUSLIC-AI [28]), the
  frozen instrument gave green in 12 of 114 annotated abdominal frames; the abstention came from the stability
  signals, not from the guard [`docs/h29/RESULTADOS_H29.md`].
- A structure guard, with a threshold fixed in advance on HC18 heads (the 5th percentile of a rim index), was then
  tested once on 234 new cases with 425 annotated abdominal frames [`docs/h31/RESULTADOS_H31.md`]. Greens fell from 17
  (4.0%) with the original guard to 6 (1.4%, CI 0.5–2.6%). The primary criterion (at most 5%, with the upper bound at
  most 8%) was met, but the original guard met it too. The co-primary ratio of new to original greens, 0.35 (CI
  0.12–0.60), missed its criterion (upper bound at most 0.50).

**Lesson (item P in Table I):** when a study modifies an existing flag or guard, the primary hypothesis must compare
the new instrument with the original on the same cases; a criterion that the original already meets cannot show added
value. The same defect had occurred once before in this series [`docs/h30/RESULTADOS_H30.md`].

### H. A preregistered negative result on the classical pipeline

The same protocol was applied to the project's classical 2-D measurement chain (smoothed Otsu thresholding and
maximum Feret length, without learning), which had been tested only in simulation and on a single real image. On 999
HC18 images, with the declared pixel size and a region of interest centred on the reference ellipse with a 15% margin,
the hypothesis was a median absolute error of at most 5% of the reference length [`docs/h37/RESULTADOS_H37.md`]. The
median error was 11.2% (CI 10.6–12.3%), so the hypothesis was rejected. In the preregistered sensitivity analyses the
mean signed error moved from −7.0% to +16.5% as the margin went from 5% to 30%: the segmentation absorbs bright tissue
that is not skull. Removing the blur resampling step left the median error almost unchanged (11.0%).

**Lesson (step 10):** the negative result is reported with the same weight as the positive ones, and it changes what
the software may claim: the classical chain never returns a green flag on real images.

## IV. Discussion

**What the protocol buys.**

- Every claim can be traced to a preregistration fixed before the decisive computation.
- No threshold was changed after seeing test data.
- Each sealed test set was opened at most once.
- Two candidate flags were stopped at their gates (Sections III-B and III-D) before they could consume a test set.
- The same steps transferred from 3-D mouse to 2-D human ultrasound with only the tolerance and the signals redefined
  (Section III-F).

**What it costs.**

- Test sets are used up: in this series, both the mouse test sets are spent, and so is every public human dataset
  with pixel calibration that we found for the off-purpose question. A further study was closed before downloading
  any image because its candidate dataset overlapped the ones already used
  [`docs/h32/PREREGISTRO_H32_BORRADOR.md`].
- Many studies end as "not evaluable"; half of the studies on real data in this series did.

This is the protocol declining to draw conclusions the data could not support, not a failure of the protocol.

**What it does not solve.**

- A flag based on stability cannot see a consistent error.
- A flag cannot be shown to separate correct from failed measurements without enough failures, which an accurate
  network rarely produces on one dataset.
- In mouse ultrasound the examples come from one dataset and one system; a direct replication with new volumes is
  preregistered as a base document [`docs/h26/PREREGISTRO_H26_BORRADOR.md`].
- In human fetal biometry, separation was shown in one replication, on planes already selected by expert operators;
  the guard was not shown to detect a large domain shift there, and a structure guard did not show added value over
  the original one (Section III-G).

**Adapting the protocol.** Steps 1–10 and rules S-1 to S-3 do not depend on the modality or the network. To reuse them,
an author needs:

- a tolerance meaningful for the structure;
- signals available without the reference;
- a guard computable on the target images;
- enough subjects for gates and a single test.

**The human examples use public, de-identified data. None of the examples concerns clinical use, and a flag is not a
diagnosis.**

## V. Conclusion

Per-case reliability flags for learned ultrasound segmentation can be tested without overrating them if the
tolerance, rule and minimums are fixed in advance, gates protect the test set, the frozen instrument is fingerprinted
and the test is opened once. Whether a flag separates correct from failed measurements is a separate question that
needs enough failures to be evaluable; rules S-1 to S-3 make that requirement explicit before the data are collected.
The same steps transferred to human fetal biometry, where an external replication made that question answerable.
The protocol also reports a negative result on the classical pipeline.

## Data and code availability

- **Mouse data:** public, on IEEE DataPort (doi:10.21227/drmd-xq36, CC BY).
- **Human data:** public: HC18 [25] (CC BY 4.0), Multicentre Fetal Biometry [26] and ACOUSLIC-AI [28] (both
  CC BY-NC-SA 4.0).
- No images and no per-image results are redistributed; only aggregate numbers are published.
- **Code, preregistrations, results and the protocol rules** (`docs/REGLAS_PREREGISTRO.md`): in the project repository
  (MIT license), branch `geovida/v0.1-desde-cero`:
  https://github.com/fabiantrelles593-arch/Estudio-Embrionario/tree/geovida/v0.1-desde-cero [24].
- **Reproduction steps:** `docs/REPRODUCCION.md`.
- **English guide for reviewers:** `docs/REVIEWERS_GUIDE_EN.md`. The working documents are in Spanish; the guide gives
  the source of every number in this paper, an English summary of the rules and a glossary.

## Declarations

- **Ethics:** only previously published data were used; no new animal experiments were performed and no human data
  were collected. The human images were acquired and de-identified by the original authors under their local ethics
  approvals [25]–[28]; this project did not obtain its own institutional review. The software is not a medical device
  and was not evaluated for clinical use.
- **Use of AI:** the code and texts were developed with AI assistance (Claude, Anthropic). The work has not had
  external human scientific review.
- **Acknowledgment:** the author thanks Frank Huanacuni and Darío Alata for their support.
- **Funding:** this work received no external funding.
- **Competing interests:** the author declares no competing interests.

## Figures

Generated by `scripts/figure_manuscript.py` from already-measured cases, with no new analysis.

- **Graphical abstract** (`docs/figures/manuscript_graphical_abstract.png`, 660 × 295 px): the protocol as a flow,
  from the preregistration through the gates and the freezing to a single test, with the examples that stopped at each
  gate.
- **Figure 1** (`docs/figures/manuscript_fig1_lights.png`): error of each test case by flag; A, body (H20); B,
  ventricles (H25). Crosses are failures.
- **Figure 2** (`docs/figures/manuscript_fig2_signals.png`): the two stability signals on the body test set (H20), with
  the rule's thresholds.

## References

Numbered in order of first citation (IEEE style; renumbered on 27 Nov 2026). References with a PMID were checked in
PubMed: [1], [2], [21] and [23] on 26 Nov 2026, [8], [16], [17] and [20] on 28 Nov 2026, the rest on 27 Nov 2026.
[5], [7] and [19] are not in PubMed; their metadata were checked in Crossref (or, for [7], on the PMLR proceedings
page) and their abstracts read on arXiv on 27 Nov 2026. The dataset [22] is not indexed in PubMed. Searches recorded
in `docs/manuscrito/BUSQUEDA_PUBMED_2026-11-27.md` and `docs/manuscrito/BUSQUEDA_SCOPUS_2026-11-28.md`.

[1] Wang G, Li W, Aertsen M, Deprest J, Ourselin S, Vercauteren T. Aleatoric uncertainty estimation with test-time
   augmentation for medical image segmentation with convolutional neural networks. Neurocomputing. 2019;335:34–45.
   doi:10.1016/j.neucom.2019.01.103 (PMID 31595105).
[2] Wang G, Li W, Ourselin S, Vercauteren T. Automatic brain tumor segmentation based on cascaded convolutional neural
   networks with uncertainty estimation. Front Comput Neurosci. 2019;13:56. doi:10.3389/fncom.2019.00056
   (PMID 31456678).
[3] Robinson R, Valindria VV, Bai W, Oktay O, Kainz B, Suzuki H, et al. Automated quality control in image
   segmentation: application to the UK Biobank cardiovascular magnetic resonance imaging study. J Cardiovasc Magn
   Reson. 2019;21(1):18. doi:10.1186/s12968-019-0523-x (PMID 30866968).
[4] Mehrtash A, Wells WM, Tempany CM, Abolmaesumi P, Kapur T. Confidence calibration and predictive uncertainty
   estimation for deep medical image segmentation. IEEE Trans Med Imaging. 2020;39(12):3868–3878.
   doi:10.1109/TMI.2020.3006437 (PMID 32746129).
[5] Jungo A, Reyes M. Assessing reliability and challenges of uncertainty estimations for medical image segmentation.
   In: Medical Image Computing and Computer Assisted Intervention – MICCAI 2019. Lecture Notes in Computer Science.
   Cham: Springer; 2019. p. 48–56. doi:10.1007/978-3-030-32245-8_6.
[6] Pandey PU, Guy P, Hodgson AJ. Can uncertainty estimation predict segmentation performance in ultrasound bone
   imaging? Int J Comput Assist Radiol Surg. 2022;17(5):825–832. doi:10.1007/s11548-022-02597-0 (PMID 35377036).
[7] Cengiz S, Almakky I, Yaqub M. FUSQA: fetal ultrasound segmentation quality assessment. In: Medical Imaging with
   Deep Learning. Proceedings of Machine Learning Research, vol. 227. PMLR; 2024. p. 1666–1679.
[8] Bricout A, Hardman D, Inglis S, Pye S, Moran CM. Beyond segmentation accuracy: understanding model reliability
   and failure modes in ultrasound image analysis. Front Med Technol. 2026;8:1918432. doi:10.3389/fmedt.2026.1918432
   (PMID 42846455).
[9] Varoquaux G, Cheplygina V. Machine learning for medical imaging: methodological failures and recommendations for
   the future. NPJ Digit Med. 2022;5(1):48. doi:10.1038/s41746-022-00592-y (PMID 35413988).
[10] Maier-Hein L, Reinke A, Godau P, Tizabi MD, Buettner F, Christodoulou E, et al. Metrics reloaded: recommendations
   for image analysis validation. Nat Methods. 2024;21(2):195–212. doi:10.1038/s41592-023-02151-z (PMID 38347141).
[11] Tejani AS, Klontzas ME, Gatti AA, Mongan JT, Moy L, Park SH, et al. Checklist for Artificial Intelligence in
   Medical Imaging (CLAIM): 2024 update. Radiol Artif Intell. 2024;6(4):e240300. doi:10.1148/ryai.240300
   (PMID 38809149).
[12] Gallitto G, Englert R, Kincses B, Kotikalapudi R, Li J, Hoffschlag K, Bingel U, Spisak T. External validation of
   machine learning models: registered models and adaptive sample splitting. Gigascience. 2025;14:giaf036.
   doi:10.1093/gigascience/giaf036 (PMID 40366867).
[13] van Lente M, Pluim J, Fransson S, Strand R, et al. Enhancing online adaptive radiotherapy with uncertainty based
   segmentation error and out-of-distribution detection. Front Oncol. 2025;15:1637198. doi:10.3389/fonc.2025.1637198
   (PMID 41613551).
[14] Norajitra T, Nonnenmacher T, Haueise T, Isensee F, et al. Ensemble-based uncertainty enables large-scale 3D
   segmentation quality control in population imaging. Med Image Anal. 2026;116:104351.
   doi:10.1016/j.media.2026.104351 (PMID 42981922).
[15] Li Y, Zhang R, Li Y, Zuo X, et al. Deep learning models for separate segmentations of intracerebral and
   intraventricular hemorrhage on head CT and segmentation quality assessment. Med Phys. 2024;51(11):8317–8333.
   doi:10.1002/mp.17343 (PMID 39133935).
[16] Green AE, Dhar MK, Gregory AV, Buchl SC, Holmes HL, Fati F, et al. Downstream-aware automated QC of images and
   AI-generated segmentations. J Imaging Inform Med. 2026 Aug 20. Online ahead of print.
   doi:10.1007/s10278-026-02156-y (PMID 42625024).
[17] Kabra K, Al-Kindi S, Balakrishnan G. Algorithmic guardrails for echocardiography AI: deep feature representations
   for error slicing and selective LVEF estimation. JACC Adv. 2026;5(11 Pt 2):103333.
   doi:10.1016/j.jacadv.2026.103333 (PMID 42868969).
[18] Zenk M, Zimmerer D, Isensee F, Traub J, Norajitra T, Jäger PF, Maier-Hein K. Comparative benchmarking of failure
   detection methods in medical image segmentation: unveiling the role of confidence aggregation. Med Image Anal.
   2025;101:103392. doi:10.1016/j.media.2024.103392 (PMID 39657400).
[19] Wundram AM, Fischer P, Mühlebach M, Koch LM, Baumgartner CF. Conformal performance range prediction for
   segmentation output quality control. In: Uncertainty for Safe Utilization of Machine Learning in Medical Imaging.
   Lecture Notes in Computer Science. Cham: Springer; 2024. p. 81–91. doi:10.1007/978-3-031-73158-7_8.
[20] Cosarinsky M, Billot R, Mansilla L, Jimenez G, Gaggion N, Fu G, Tirer T, Ferrante E. ConfIC-RCA: statistically
   grounded efficient estimation of segmentation quality. IEEE Trans Med Imaging. 2026;45(7):3545–3557.
   doi:10.1109/TMI.2026.3679618 (PMID 41915520).
[21] Qiu Z, Xu T, Langerman J, Das W, Wang C, Nair N, Aristizabal O, Mamou J, Turnbull DH, Ketterling JA, Wang Y. A
   deep learning approach for segmentation, classification, and visualization of 3-D high-frequency ultrasound images
   of mouse embryos. IEEE Trans Ultrason Ferroelectr Freq Control. 2021;68(7):2460–2471.
   doi:10.1109/TUFFC.2021.3068156 (PMID 33755564).
[22] Ultrasound Mouse Embryo Segmentation and Classification [dataset]. IEEE DataPort. doi:10.21227/drmd-xq36. CC BY.
[23] Xu T, Qiu Z, Das W, Wang C, Langerman J, Nair N, Aristizábal O, Mamou J, Turnbull DH, Ketterling JA, Wang Y. Deep
   Mouse: an end-to-end auto-context refinement framework for brain ventricle & body segmentation in embryonic mice
   ultrasound volumes. Proc IEEE Int Symp Biomed Imaging. 2020;2020:122–126. doi:10.1109/isbi45749.2020.9098387
   (PMID 33381278).
[24] Geometría de la Vida project repository, branch geovida/v0.1-desde-cero.
   https://github.com/fabiantrelles593-arch/Estudio-Embrionario/tree/geovida/v0.1-desde-cero
[25] van den Heuvel TLA, de Bruijn D, de Korte CL, van Ginneken B. Automated measurement of fetal head circumference
   using 2D ultrasound images. PLoS One. 2018;13(8):e0200412. doi:10.1371/journal.pone.0200412.
[26] Di Vece C, et al. A multicentre benchmark dataset for comprehensive landmark-based fetal ultrasound biometry. Sci
   Rep. 2026;16:17405. doi:10.1038/s41598-026-47854-3.
[27] Burgos-Artizzu XP, et al. Evaluation of deep convolutional neural networks for automatic classification of common
   maternal fetal ultrasound planes. Sci Rep. 2020;10:10200. doi:10.1038/s41598-020-67076-5.
[28] Sappia MS, et al. ACOUSLIC-AI challenge report: fetal abdominal circumference measurement on blind-sweep
   ultrasound data from low-income countries. Med Image Anal. 2025;105:103640. doi:10.1016/j.media.2025.103640.
