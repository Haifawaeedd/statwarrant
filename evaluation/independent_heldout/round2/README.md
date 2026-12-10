# Second independent held-out test (auditor-written, pre-registered)

Frozen before its only run: SHA-256 `3040213b4334ae757699ceaffaf69f6c190f8f7a517a93c789e6d5e400a4bba7`,
2026-12-10T18:00:15Z (`FREEZE.json`; the copy here has the same hash). Candidate `99f4823`, baseline
v0.7.0. Ten declared results from nine published trials not used before (SPORTIF III, GEMINI-1, FLAIR,
TRAPS, PET-NECK, EVEREST, PTC, a short-versus-long antibiotic trial after orthopedic surgery,
remimazolam versus propofol at two doses), 182 sentences. The maintainers reproduced both runs
exactly.

| | v0.7.0 | 99f4823 |
|---|---|---|
| Verdict (60): right / review / false alarm / false reassurance | 8 / 45 / 7 / 0 | 20 / 39 / 1 / 0 |
| Binding (82): right / **false reassurance** / judged unbound | 53 / **4** / 25 | 70 / **3** / 9 |

**Decision under the pre-registered rule: releasable** (verdict 0 vs 0, binding 3 vs 4). The one
remaining false alarm is the EVEREST conclusion ("had no effect"), which the auditor reports as a
labelling error: the checker correctly flags a no-effect claim drawn from an interval including zero.
The margin is one sentence and the effective sample is ten declared results; this shows the candidate
is not worse than 0.7.0 on this set, not that it is safe.

## Known problems found here (not fixed in 0.7.1; the code tested is the code released)

1. **Timing outside the outcome phrase is not bound**: "In the first few days of treatment, A was
   noninferior to B" and "A at 6 months was noninferior to B" were judged consistent (3 false
   reassurances).
2. **Declared scope is matched by one shared word**: a subgroup that shares a word with the declared
   population ("previous stroke" with "stroke risk factors"; "triple antiphospholipid positivity" with
   "thrombotic antiphospholipid syndrome") is judged against the whole-trial result. In this test it
   gave no false reassurance, but declaring `scope` should make subgroup claims stricter, not looser.
3. **Group-label false positives** (found by the maintainers when analysing this run): the check that
   a group's number is not written next to the other group decides ownership by the nearest preceding
   group word. It fails when the number comes before the drug name ("1.5 mg/kg propofol") or when a
   group has no distinctive word ("8 days of beta-lactam treatment"). It sent 16 of 60 correct verdict
   sentences (PTC and remimazolam) to review. Safe direction, but a large workload cost.
4. **Declaring `scope` rarely unlocks a published conclusion** (0 of 10 here): other parts still go to
   review: numbers in names ("HIV-1", "50 copies per mL"), clauses about other outcomes, hedges.
5. Workload: 39 of 60 correct-or-false verdict sentences go to review (0.7.0: 45).
