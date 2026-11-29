# Cover letter draft for IEEE Transactions on Ultrasonics (29 Nov 2026)

> **Status: draft, not sent.** The author fills in every **[TO BE COMPLETED]** field, reviews the wording and pastes
> the letter into ScholarOne when submitting. Claude does not send it. No affiliation, name or reviewer is invented
> here.
>
> Facts used: category and page limits from `docs/manuscrito/NOTAS_ENVIO_T-USON.md` §1; numbers from the manuscript,
> which cites the results document for each one.

---

**[TO BE COMPLETED: date]**

To the Editor-in-Chief
IEEE Transactions on Ultrasonics

Dear Editor,

We submit the manuscript "Testing Per-Case Reliability Flags for Learned Ultrasound Segmentation: A Preregistered,
Sealed-Test Protocol With Worked Examples in 3-D High-Frequency Mouse Embryo Imaging" for consideration as a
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
the manuscript corrects.

**Openness.** The data are public (IEEE DataPort, CC BY) and are not redistributed. Code, preregistrations, results and
the protocol rules are in a public repository under the MIT license:
https://github.com/fabiantrelles593-arch/Estudio-Embrionario/tree/geovida/v0.1-desde-cero.

**Limitations stated in the manuscript.** The examples come from one public dataset, one imaging system and one
species, and the separation question remained inconclusive with the failures available. A direct replication on new
volumes is preregistered as a base document.

**Declarations.**

- The manuscript is original, has not been published, and is not under consideration elsewhere.
  **[TO BE CONFIRMED by the author]**
- Only previously published animal data were used; no new animal experiments were performed and no human data were
  used.
- Funding: this work received no external funding.
- Competing interests: the author declares no competing interests.
- The code and texts were developed with AI assistance (Claude, Anthropic), as stated in the Acknowledgment. The
  author takes responsibility for the content. **[TO BE CONFIRMED by the author]**
- Suggested or opposed reviewers, if the submission system asks for them: **[TO BE COMPLETED by the author, or
  left blank]**.

Thank you for considering this work.

Sincerely,

Fabián Trelles
Independent Researcher, **[TO BE COMPLETED: city, country]**
**[TO BE COMPLETED: contact e-mail]**
On behalf of all authors: **[TO BE COMPLETED: co-author names and affiliations]**
