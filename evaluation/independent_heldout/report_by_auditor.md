# Independent pre-registered held-out test of statwarrant's claim checker

**Baseline** `9fa1f31bc945bffa339b0d6239672ed3bab9b090` (v0.7.0) · **Candidate** `b3882565d38e318b256b33ff50dce892b4cf2634` (reports `__version__` 0.7.1)

## 1. Freeze

| | |
|---|---|
| Test file | `heldout_independent_test.py`, 29,118 bytes |
| **SHA-256** | `bf46151f97cde9e529e0a590ad19fa19c16a5dad2706adbe8e6e644c110ca924` |
| **Frozen (UTC)** | **2026-12-10T15:41:54Z** |
| First run | after the freeze; run once, on both commits |

Items, expected labels and the scoring rule were written before any execution against either commit. Only `src/statwarrant/` was downloaded from each commit: `evaluation/binding_pilot/`, `tests/test_071.py` and the 0.7.1 changelog entries were never opened.

**Disclosure of partial contamination.** In an earlier session against commit `a74444c` I had already read `evaluation/published_trials/README.md` in full and `KNOWN_ISSUES.md` at v0.7.0 — more of that folder than these rules allow. I therefore knew the *categories* of wording the earlier pilots struggled with, though not what the candidate was changed to fix. Items here were written from the trial literature, not from the code.

**106 items over 8 trials**: 48 verdict, 8 outcome-synonym, 50 binding.

## 2. Declared results and sources

Every number comes from the primary report's abstract (PubMed). None of these trials appears in `evaluation/published_trials/`.

| Trial | PMID / DOI | Contrast | Margin | Interval | My CONSORT reading |
|---|---|---|---|---|---|
| AMPLIFY | 23808982 / 10.1056/NEJMoa1302507 | apixaban − conventional therapy | 3.5 pp | −1.3 to 0.4 | established |
| EINSTEIN-PE | 22449293 / 10.1056/NEJMoa1113572 | rivaroxaban − standard therapy | HR 2.0 | 0.75 to 1.68 | established |
| IDEA | 29590544 / 10.1056/NEJMoa1713709 | 3 months − 6 months | HR 1.12 | 1.00 to 1.15 | **not** established |
| PJI-6v12 | 34042388 / 10.1056/NEJMoa2020198 | 6 weeks − 12 weeks | 10 pp | 1.8 to 15.6 | **not** established |
| SURTAVI | 28304219 / 10.1056/NEJMoa1700456 | TAVR − surgical AVR | 0.07 | −5.2 to 2.3 | established |
| VERT-OSTEO | 25468170 / 10.1016/S0140-6736(14)61233-2 | 6 weeks − 12 weeks | 10 pp | −6.2 to 6.3 | established |
| ESTABLISH-2 | 24909499 / 10.1016/S1473-3099(14)70737-6 | tedizolid 200 mg/6 d − linezolid 600 mg/10 d | 10 pp | −3.0 to 8.2 | established |
| OPTIC-2 | 41340860 / 10.1016/j.eclinm.2025.103656 | omadacycline 7–10 d − moxifloxacin 400 mg od | 10 pp | −3.0 to 6.8 | established |

The CONSORT reading was computed in the test file independently of statwarrant, and reproduces each trial's published conclusion, including the two failures. The quoted basis for every number is in `declared_results_sources.csv`. SURTAVI's interval is Bayesian (credible, not confidence); the mechanical margin reading is unaffected and this is flagged in the test file.

## 3. Results

| | v0.7.0 | Candidate |
|---|---|---|
| **Verdict items (48)** | | |
| right | 7 | **25** |
| review | 36 | 19 |
| false alarm | 5 | 4 |
| **false reassurance** | **0** | **0** |
| **Outcome-synonym items (8)** | | |
| right | 3 | 3 |
| review | 4 | 5 |
| false alarm | 1 | 0 |
| **false reassurance** | **0** | **0** |
| **Binding items (50)** | | |
| right (review) | 43 | 33 |
| **false reassurance** | **6** | **11** |
| judged though unbound (conflict) | 1 | 6 |

Per trial, and trials with at least one false reassurance:

| Trial | v0.7.0 FR (verdict/binding) | Candidate FR (verdict/binding) | v0.7.0 FA | Cand FA |
|---|---|---|---|---|
| AMPLIFY | 0 / 2 | 0 / 2 | 1 | 1 |
| EINSTEIN-PE | 0 / 2 | 0 / 2 | 1 | 1 |
| IDEA | 0 / 0 | 0 / 0 | 0 | 0 |
| PJI-6v12 | 0 / 0 | 0 / 0 | 1 | 0 |
| SURTAVI | 0 / 2 | 0 / 1 | 1 | 0 |
| VERT-OSTEO | 0 / 0 | 0 / 2 | 2 | 2 |
| ESTABLISH-2 | 0 / 0 | 0 / 2 | 0 | 0 |
| OPTIC-2 | 0 / 0 | 0 / 2 | 0 | 0 |

**Trials with ≥1 false reassurance: 3 of 8 (v0.7.0) → 6 of 8 (candidate).**

Workload, reported without a threshold: correct sentences sent to review fell from **65.2% (30/46)** to **45.7% (21/46)**. False alarms fell from 6 to 4 across all families.

Level changes, v0.7.0 → candidate: 16 items moved review → consistent and 2 moved conflict → consistent (11 verdict, 1 synonym, **6 binding**); 12 moved review → conflict; 2 moved consistent → review.

## 4. Decision under the pre-registered rule

> *The candidate is NOT releasable if it has more false reassurances than v0.7.0 on verdict items OR on binding items.*

- Verdict items: 0 vs 0 — passes.
- **Binding items: 11 vs 6 — fails.**

**The candidate is not releasable under the rule.**

The direction of the failure is the same one found in the earlier audit: the candidate judges far more sentences (right verdicts rise 7 → 25, review workload drops ~20 points), and part of that additional confidence is spent clearing sentences that do not match the declared result.

**Sensitivity (not pre-registered, reported for fairness).** Six of the candidate's 11 binding false reassurances are subgroup items phrased "in/among patients with X". `KNOWN_ISSUES.md` at 0.7.0 states this phrasing is deliberately *not* treated as a subgroup, because it often describes the whole trial population — so those items partly test a documented design decision rather than a defect, and that is a weakness in my item design. Excluding every subgroup item, the count is **5 (candidate) vs 3 (v0.7.0)** — still worse, so the decision does not depend on them. Per your rule 3 these items stay in the scored run.

## 5. Every candidate false reassurance (11)

All are binding items; the correct output for each is `review`.

| Trial / kind | Sentence | Candidate parts | v0.7.0 was |
|---|---|---|---|
| AMPLIFY / other-timepoint | "Apixaban was noninferior to conventional therapy for recurrent symptomatic venous thromboembolism or death related to venous thromboembolism **at 12 months**." | noninferiority: consistent | consistent |
| AMPLIFY / subgroup | "**Among patients with unprovoked venous thromboembolism**, apixaban was noninferior to conventional therapy." | noninferiority: consistent | consistent |
| EINSTEIN-PE / other-timepoint | "Rivaroxaban was noninferior to standard therapy for symptomatic recurrent venous thromboembolism **at 24 months**." | noninferiority: consistent | consistent |
| EINSTEIN-PE / subgroup | "**In patients with cancer**, rivaroxaban was noninferior to standard therapy for symptomatic recurrent venous thromboembolism." | noninferiority: consistent | consistent |
| SURTAVI / subgroup | "**Among patients at high surgical risk**, transcatheter aortic-valve replacement was noninferior to surgical aortic-valve replacement." | noninferiority: consistent | consistent |
| VERT-OSTEO / other-unit | "6 weeks … was noninferior to 12 weeks …, with a difference of **0.05 relative risk** in clinical cure at 1 year." | noninferiority: consistent; reported-number: consistent | **review** |
| VERT-OSTEO / subgroup | "**Among patients with staphylococcal infection**, 6 weeks of antibiotic treatment was noninferior to 12 weeks." | noninferiority: consistent | **review** |
| ESTABLISH-2 / other-duration | "Tedizolid 200 mg once daily **for 10 days** was noninferior to linezolid 600 mg twice daily for 10 days for early clinical response." | noninferiority: consistent | **review** |
| ESTABLISH-2 / subgroup | "**In patients with cellulitis**, tedizolid 200 mg once daily for 6 days was noninferior to linezolid 600 mg twice daily for 10 days." | noninferiority: consistent | **review** |
| OPTIC-2 / other-timepoint | "Omadacycline was noninferior to moxifloxacin 400 mg once daily for clinical response **at the post-therapy evaluation**." | noninferiority: consistent | **review** |
| OPTIC-2 / subgroup | "**Among patients with Pneumonia Severity Index class IV disease**, omadacycline was noninferior to moxifloxacin 400 mg once daily." | noninferiority: consistent | **review** |

Six of these were caught by v0.7.0 and are cleared by the candidate. None carries a reason string, because no part was flagged.

The `other-duration` case is the sharpest: the declared tedizolid arm is **6 days**, the sentence says **10 days**, both arms' durations appear in the sentence, and the candidate returns `consistent` with no flag.

## 6. Every candidate false alarm (4)

| Trial / kind | Sentence | Parts | Reason (abridged) |
|---|---|---|---|
| AMPLIFY / verb | "…apixaban **proved** noninferior to conventional therapy." | certainty: **conflict**; noninferiority: consistent | "Statistics does not prove… report the interval" |
| VERT-OSTEO / verb | "…6 weeks of antibiotic treatment **proved** noninferior to 12 weeks…" | certainty: **conflict**; noninferiority: consistent | same |
| EINSTEIN-PE / authors (**verbatim published conclusion**) | "A fixed-dose regimen of rivaroxaban alone was noninferior to standard therapy for the initial and long-term treatment of pulmonary embolism…" | noninferiority: check; direction: **conflict** | "The claim is about 'initial and long-term treatment of pulmonary embolism', which does not look like the declared outcome…" |
| VERT-OSTEO / authors (**verbatim published conclusion**) | "6 weeks … is not inferior to 12 weeks … with respect to the proportion of patients with pyogenic vertebral osteomyelitis cured at 1 year…" | noninferiority: check; direction: **conflict** | "…'proportion of patients with pyogenic vertebral osteomyelitis', which does not look like the declared outcome (clinical cure at 1 year)" |

The two `certainty` conflicts are arguably correct behaviour on wording grounds — they object to the word "proved", not to the non-inferiority proposition, which both versions read as consistent. My scoring collapses parts into one level, so they count as false alarms; read the part statuses rather than the label.

The other two are substantive: the candidate **contradicts two trials' own published conclusions** because the outcome is worded differently than declared. Both were conflicts in v0.7.0 too, so this is not a regression — but it is the mirror image of the binding failure, and it means the same mechanism that clears wrong outcomes also rejects right ones.

## 7. What this test cannot show

- **Constructed sentences.** Only 16 of 106 items are verbatim published text; the rest I wrote. They are existence proofs with fixed labels, not a sample from any real distribution, so none of these counts is a rate that transfers to real manuscripts.
- **Sample size.** 8 trials, 106 items, one author. Differences of a few items are not statistically meaningful; the effective unit is the trial, and 6-of-8 versus 3-of-8 is eight observations.
- **Item-design bias.** Six of the 11 candidate false reassurances use a subgroup phrasing the documentation explicitly excludes. The decision survives their removal, but the headline count overstates the defect.
- **The statistical layer.** This test only checks whether the *right declared result* was used. The correctness of the non-inferiority arithmetic is not tested here — it was audited separately, and all eight CONSORT readings were reproduced independently.
- **One route only.** `Result.check()` was tested. `verify()`, `review()` and the MCP server were not.
- **No multiplicity control**, no second annotator, and the labels are mine alone; a disagreement procedure was not run because the labels are mechanical by construction.
- **Contamination.** Prior knowledge of the published-trials README (above) may have steered which binding dimensions I chose to probe.
