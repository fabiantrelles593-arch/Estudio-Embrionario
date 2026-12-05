# Cover letter draft for IEEE Transactions on Ultrasonics (29 Nov 2026)

> **Status: draft, not sent.** The author fills in every **[TO BE COMPLETED]** field, reviews the wording and pastes
> the letter into the IEEE Author Portal when submitting. Claude does not send it. No affiliation, name or reviewer is invented
> here.
>
> Facts used: category and page limits from `docs/manuscrito/NOTAS_ENVIO_T-USON.md` §1; numbers from the manuscript,
> which cites the results document for each one.

---

**[TO BE COMPLETED by the author: submission date]**

To the Editor-in-Chief
IEEE Transactions on Ultrasonics

Dear Editor,

I submit the manuscript "Testing Per-Case Reliability Flags for Learned Ultrasound Segmentation: A Preregistered,
Sealed-Test Protocol With Worked Examples in Mouse Embryo and Human Fetal Ultrasound" for consideration as a
**Methods and Concepts** article.

**What the manuscript offers.** Learned segmentation increasingly supplies volume and shape measurements from
ultrasound, and per-case reliability flags are proposed to tell the user when to trust a number. Such flags are easily
overrated: thresholds are tuned on evaluation data, test sets are reused, conclusions are drawn from a handful of
failures, and negative results go unreported. The manuscript documents a protocol that prevents these errors: a
tolerance fixed in advance, a flag rule derived from it rather than fitted, a domain guard, calibration gates that
protect the test set, a frozen and fingerprinted instrument, a test set opened once, three-state verdicts, and
evaluability and sample-size rules for the question of whether a flag separates correct from failed measurements.

**Why Methods and Concepts.** The contribution is a reusable good practice for testing a method, not a new network.
Each step is illustrated with a preregistered study on a public dataset of 3-D high-frequency ultrasound volumes of
mouse embryos, including the studies that failed: two flags were stopped at their calibration gates before they could
consume a test set, a domain guard withheld green where a simulation-calibrated certificate would have given 540 false
greens out of 540, and a sample-size simulation exposed a defect in a common rule for declaring no separation, which
the manuscript corrects. The same steps then transferred to fetal head circumference in public 2-D human
ultrasound, where an external replication at other centres, without retraining, kept failures among greens at 4.4%
and, with 50 failures, made the separation question answerable for the first time in the series.

**Openness.** All data are public (mouse: IEEE DataPort, CC BY; human: HC18, CC BY 4.0, and Multicentre Fetal
Biometry and ACOUSLIC-AI, CC BY-NC-SA 4.0) and are not redistributed; only aggregate numbers are published. Code, preregistrations, results and
the protocol rules are in a public repository under the MIT license:
https://github.com/fabiantrelles593-arch/Estudio-Embrionario/tree/geovida/v0.1-desde-cero.

**Limitations stated in the manuscript.** In mouse ultrasound the examples come from one dataset and one imaging
system; a direct replication on new volumes is preregistered as a base document. In human fetal biometry, separation
was shown in one replication on planes selected by expert operators; the domain guard was not shown to detect a large
shift there, and a structure guard did not show added value over the original guard.

**Declarations.**

- The manuscript is original, has not been published, and is not under consideration elsewhere.
  **[TO BE CONFIRMED by the author]**
- Only previously published data were used; no new animal experiments were performed and no human data were
  collected. The human images were acquired and de-identified by their original authors under local ethics approval;
  this project did not obtain its own institutional review. The software is not a medical device.
- Funding: this work received no external funding.
- Competing interests: the author declares no competing interests.
- The code and texts were developed with AI assistance (Claude, Anthropic), as stated in the Acknowledgment. The
  author takes responsibility for the content. **[TO BE CONFIRMED by the author]**
- Suggested or opposed reviewers, if the submission system asks for them: **[TO BE COMPLETED by the author, or
  left blank]**.

Thank you for considering this work.

Sincerely,

Benjamín F. Ugarte Trelles
Independent Researcher, Cusco, Peru
[TO BE COMPLETED by the author: project e-mail address, pending creation]
