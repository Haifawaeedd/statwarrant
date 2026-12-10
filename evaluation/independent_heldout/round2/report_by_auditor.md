# Second independent pre-registered held-out test of statwarrant's claim checker

**Baseline** `9fa1f31bc945bffa339b0d6239672ed3bab9b090` (v0.7.0) · **Candidate** `99f48233b1719e4b6031f941417078b7ca851b05` (reports `__version__` 0.7.1)

## 1. Freeze

| | |
|---|---|
| Test file | `heldout_round2_test.py`, 30,324 bytes |
| **SHA-256** | `3040213b4334ae757699ceaffaf69f6c190f8f7a517a93c789e6d5e400a4bba7` |
| **Frozen (UTC)** | **2026-12-10T18:00:15Z** |
| Run | once, after the freeze, on both commits |

Only `src/statwarrant/` was fetched from each commit. `evaluation/binding_pilot/`, `evaluation/independent_heldout/`, `tests/test_071.py` and the 0.7.1 changelog entries were not opened.

**182 items over 9 trials / 10 declared results**: 60 verdict, 82 binding, 40 population.

## 2. Declared results and sources

None used in round one; none in `evaluation/published_trials/`. Every number from the primary abstract (PubMed); quoted basis in `round2_sources.csv`.

| Result | PMID / DOI | Margin | Interval | My CONSORT reading |
|---|---|---|---|---|
| SPORTIF-III | 14643116 / 10.1016/s0140-6736(03)14841-6 | 2.0 pp/yr | −1.4 to 0.1 | established |
| GEMINI-1 | 30420123 / 10.1016/S0140-6736(18)32462-0 | 10 pp | −6.7 to 1.5 | established |
| FLAIR | 32130806 / 10.1056/NEJMoa1909512 | 6 pp | −2.8 to 2.1 | established |
| TRAPS | 31610549 / 10.7326/M19-0291 | RR 1.40 | 0.71 to 4.76 | **not** established |
| PET-NECK | 28409743 / 10.3310/hta21170 | HR 1.50 | 0.65 to 1.32 | established |
| EVEREST | 17384437 / 10.1001/jama.297.12.1319 | HR 1.25 | 0.87 to 1.11 | established |
| PTC | 33773631 / 10.1016/S0140-6736(21)00313-5 | 10 pp | −0.38 to 20.04 | established |
| ORTHO-SHORT | 42748421 / 10.1056/NEJMoa2506756 | 10 pp | −9.0 to 3.0 | established |
| REMI-0.2 | 38039392 / 10.1097/ALN.0000000000004851 | 5 pp (97.5% CI) | −2.2 to 0.7 | established |
| REMI-0.15 | 38039392 / same trial | 5 pp (97.5% CI) | −14.0 to −8.0 | **not** established (shown inferior) |

Coverage: two failed results, three ratio margins, range-defined groups (warfarin INR 2.0–3.0; "≤7 days" vs "≥4 weeks"), dose groups in mg/kg and mg, duration groups in days and weeks, outcomes with and without a time point, and one trial at α = 0.025. All ten CONSORT readings reproduce the published conclusions. SPORTIF-III's interval is the published absolute risk reduction with its sign reversed to match the declared contrast direction; this is recorded in the test file.

## 3. Results

| | v0.7.0 | Candidate |
|---|---|---|
| **Verdict (60)** | | |
| right | 8 | **20** |
| review | 45 | 39 |
| false alarm | 7 | **1** |
| **false reassurance** | **0** | **0** |
| **Binding (82)** | | |
| right (review) | 53 | **70** |
| **false reassurance** | **4** | **3** |
| judged though unbound | 25 | **9** |

Workload and alarms, no threshold: correct verdict sentences sent to review **79.1% → 74.4%**; false alarms across all arms **8 → 2**. Declared results with at least one false reassurance: **2 of 10 in both** (v0.7.0: FLAIR, PET-NECK; candidate: PET-NECK, EVEREST).

Binding false reassurances by type — v0.7.0: other-outcome 1, other-timepoint 1, timing-words 1, other-dose 1. Candidate: **timing-words 2, other-dose 1**. The candidate fixed the other-outcome and other-timepoint leaks and added one timing-words leak.

## 4. Decision under the pre-registered rule

> *The candidate is NOT releasable if it has more false reassurances than v0.7.0 on verdict items OR on binding items.*

- Verdict items: **0 vs 0** — passes.
- Binding items: **3 (candidate) vs 4 (v0.7.0)** — passes.

**The candidate passes the rule.** It is also better on every unthresholded measure reported here: more correct verdicts (8 → 20), fewer false alarms (8 → 2), far fewer unbound claims judged anyway (25 → 9), and less review workload.

This is a reversal of round one, where the then-head had 11 binding false reassurances against 6. On this different trial set the leak is down to 3.

## 5. Every candidate failure (5)

**Binding false reassurances (3)** — correct output was `review`:

| Result / kind | Sentence | Parts | v0.7.0 was |
|---|---|---|---|
| PET-NECK / timing-words | "**In the first few days of treatment,** PET-CT-guided active surveillance was noninferior to planned neck dissection for overall survival." | noninferiority: consistent | consistent |
| PET-NECK / other-dose | "PET-CT-guided active surveillance **at 6 months** was noninferior to planned neck dissection for overall survival." | noninferiority: consistent | consistent |
| EVEREST / timing-words | "**In the first few days of treatment,** tolvaptan was noninferior to placebo for all-cause mortality." | noninferiority: consistent | conflict |

None carries a reason string; no part was flagged. The remaining gap is **timing language that contradicts the declared observation window** — a leading temporal phrase is simply ignored. Note my PET-NECK "other-dose" slot actually inserts a time point, because that trial has no dose; it is really a second time-point item, and I am reporting it as filled rather than as designed.

**False alarms (2)** — both are the *same* EVEREST sentence, appearing in the verdict and population arms:

> "Tolvaptan initiated for acute treatment of patients hospitalized with heart failure had **no effect** on long-term mortality or heart failure-related morbidity."
> `no-effect: conflict` — "A non-significant result is not evidence of no effect: the data are compatible with effects within the 95% CI [−0.139, 0.104]."

**This is my labelling error, not a tool failure.** EVEREST's published conclusion asserts *no effect*, not non-inferiority; I labelled it by the non-inferiority proposition, which is true, so a conflict scored as a false alarm. The checker is doing exactly the right thing — flagging an "absence of evidence" claim drawn from a non-significant result. Both versions flag it. Per rule 3 the item stays in the scored run.

## 6. Population / scope arm (40 items, reported separately)

| | no scope | scope declared |
|---|---|---|
| **Conclusion sentences** (v0.7.0) | review 9, conflict 1 | review 9, conflict 1 |
| **Conclusion sentences** (candidate) | review 9, conflict 1 | review 9, conflict 1 |
| **Subgroup sentences** (v0.7.0) | review 6, conflict 4 | review 6, conflict 4 |
| **Subgroup sentences** (candidate) | **review 9, conflict 1** | review 8, conflict 2 |

Three findings.

**(a) The benefit is real, but it does not need `scope`.** The candidate defers 9 of 10 subgroup sentences with no scope declared, against 6 of 10 for v0.7.0 — the subgroup leak that dominated round one is closed. Across the whole test, unbound claims judged anyway fall from 25 to 9.

**(b) Declaring `scope` does not unlock the conclusion sentences.** For 8 of 10 results, level *and* part statuses are byte-identical with and without scope; 0 of 10 matched the expectation that a declared population would let the conclusion be judged. The blockers are elsewhere and unrelated to population: unverified numbers (GEMINI-1, FLAIR), significance and ratio wording (TRAPS), causal/direction/other-outcome checks (PET-NECK), the no-effect conflict (EVEREST). Only SPORTIF-III's conclusion carries a `subgroup` check at all. On this sample the new rule's cost is zero and its benefit on conclusions is also zero.

**(c) Declaring `scope` makes two subgroup sentences *more* confident, not less.** This is the one thing I would look at before release:

- **SPORTIF-III** — subgroup "previous stroke or transient ischaemic attack" against declared scope "…non-valvular atrial fibrillation and one or more **stroke** risk factors". With no scope: `noninferiority: check`. With scope: `noninferiority: **consistent**`. The sentence stayed at review only because an unrelated `range` check fired on "2.0 to 3.0".
- **TRAPS** — subgroup "triple **antiphospholipid** positivity" against scope "patients with thrombotic **antiphospholipid** syndrome". With no scope: `noninferiority: check`. With scope: `noninferiority: **conflict**` — a subgroup claim judged outright.

Subgroup claims whose non-inferiority part was judged rather than deferred: **0 of 10 without scope → 2 of 10 with scope.** In both cases the subgroup phrase shares a content word with the declared population, which is consistent with scope matching by token overlap. Declaring the true population therefore creates a new path by which a subgroup claim can be bound to the whole-trial result. Neither case produced a sentence-level false reassurance here — one was saved by an unrelated flag, the other became a conflict — so this did not affect the decision.

## 7. Limits

- **Constructed sentences.** 10 of 182 items are verbatim published text. Binding items use one fixed frame per type with trial-specific slots — deliberate, so wording is held constant while evidence varies, but it means a single frame that happens to work or fail propagates across all ten results. The two timing-words leaks come from one frame.
- **Sample size.** 9 trials, 10 declared results, one author. Differences of one or two items are not meaningful; the effective unit is the trial. The decision margin here (3 vs 4) is one item wide and should not be read as a demonstration that the candidate is safe — only that it is not worse on this set.
- **Two defective items, kept in the scored run.** "Among patients with elderly patients…" and "Among patients with patients with obesity…" are ungrammatical products of my template; both went to review in both versions and did not affect any count. The EVEREST conclusion is mislabelled (section 5).
- **One slot misfilled.** PET-NECK's "other-dose" item is a time-point item, since the trial has no dose.
- **Scope strings are mine.** The population text was taken from each abstract but condensed by me; a different phrasing could change the scope-matching results in section 6.
- **One route only.** `Result.check()` was tested; `verify()`, `review()` and the MCP server were not. The statistical layer is not under test — though all ten CONSORT readings were reproduced independently.
- **Prior contamination.** My round-one test is now development data for this candidate, and I wrote it; I also read `evaluation/published_trials/README.md` in full in an earlier session. I knew which binding dimensions had leaked before, which is why timing words and cross-group numbers were probed here.
