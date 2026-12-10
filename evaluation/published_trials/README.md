# Published non-inferiority trials (0.7.0 → 0.7.1)

An exploratory check of the rule checker on wording from real non-inferiority trial reports.
It is small, chosen by one person working with an AI system, and its ground truth is mechanical:
the CONSORT reading of each published interval against its pre-specified margin. It tests
whether statwarrant reads the sentences correctly, not whether that rule is right.

* `trials.py`: 10 trials (PREVENT CLOT, BALANCE, CODA, APPAC, AcT, Yahav 2019, ROCKET AF,
  ORIGINAL, ACOSOG Z6051, ALaCaRT) and 22 sentences: each trial's own conclusion (or a
  published summary where the abstract was not accessible), one published misreading type
  (Acuna et al., JAMA Surg 2018: 20 of 71 citing articles called laparoscopic surgery
  "inferior" after these two inconclusive trials), and constructed false claims.
  **Development data**: the 0.7.1 fixes were written after seeing these failures.
* `heldout.py`: written before it was first run, with trials and sentences not used for the
  fixes (TRACE-2, ARISTOTLE, CAP-IT dose and duration, ATTEST-2, and two published sentences
  about ACOSOG Z6051 quoted by Acuna et al.). After the first run on the 0.7.1 code, three
  further fixes were made from its failures ("important to realize", "failed to show that ... was
  noninferior", "laparoscopy" vs "laparoscopic"), so only the first 0.7.1 run counts as held-out.

Statistical decisions: statwarrant's non-inferiority decision matched the published one in 10 of
10 trials; non-inferiority p-values matched the published ones where reported (0.42 vs 0.41,
0.38 vs 0.38, <0.001), except APPAC (0.86 vs 0.89), whose standard error was reconstructed
from a one-sided bound.

| Sentences | Version | Correct: consistent / review / conflict | False: conflict / review |
|---|---|---|---|
| Development (10 + 11 + 1 other-outcome) | 0.7.0 | 5 / 3 / **2** | 6 / **5** |
| Development | 0.7.1 | 10 / 0 / 0 | 11 / 0 |
| Held-out (7 correct, 4 false) | 0.7.0 | 1 / 5 / **1** | 2 / **2** |
| Held-out, first 0.7.1 run | 0.7.1 | 2 / 4 / **1** | 3 / **1** |
| Held-out after three more fixes (now development) | 0.7.1 | 3 / 4 / 0 | 3 / 1 |

The held-out row is the honest estimate: on 11 new sentences, 0.7.1 caught 3 of 4 false
claims (0.7.0: 2 of 4) and gave one false conflict on 7 correct sentences (as did 0.7.0),
fixed afterwards. The remaining miss, "The lower dose was inferior to the higher dose", names
the groups by words ("lower dose") that the declared contrast ("35 to 50 mg/kg per day minus 70
to 90 mg/kg per day") does not contain, so it goes to review. Four correct sentences still go to
review, mostly for parts about other outcomes ("caused less bleeding") or for doses written as
numbers. Run `python trials.py` and `python heldout.py out.json` to reproduce.

## Second held-out set (committed before its first run; no code changes after it)

`heldout2.py` was committed (a5a26ec) before it was run: six further trials (OVIVA, POET, LACC,
TB Study 31/A5349 with two regimens, RE-LY with two doses, ENGAGE AF-TIMI 48 with two doses),
nine declared results and 22 sentences, 11 correct readings (authors' conclusions, ACC summaries,
a few constructed) and 11 wrong ones (constructed). Run on both versions:

| Version | Correct: consistent / review / conflict | Wrong: conflict / review / consistent |
|---|---|---|
| 0.7.0 | 3 / 8 / 0 | 2 / 9 / 0 |
| 0.7.1 | 5 / 6 / 0 | **9 / 2** / 0 |

No false conflicts and no wrong sentence called consistent in either version. The two wrong
sentences the first 0.7.1 run left to review were then fixed (commit a9dc1e6), so this set is now
development data (after the fixes: 11 of 11 wrong readings flagged,
`heldout2_results_0.7.1_after_fixes.json`):
* "Rifapentine without moxifloxacin was noninferior to the control": the word "without" in the
  group's name is read as a negation that may apply, so the claim is not judged.
* "Minimally invasive surgery improved disease-free survival compared with open surgery": the
  direction could not be tied to the declared contrast.
The six correct sentences sent to review were sent there for a number in the sentence ("first
6 weeks"), for other outcomes in the same sentence ("bleeding", "overall survival"), or for a
direction word next to a dose ("150 mg twice daily was superior"); a reviewer then reads one
flagged part, not the whole sentence. Results: `heldout2_results_0.7.0.json`,
`heldout2_results_0.7.1.json`.

## Third held-out set

A reserved test set: four published trials, with wrong claims constructed for testing.
`heldout3.py`, with its expected labels, was committed (a5b3065) after the code it was first run
on and before any of its results were committed (dea03cf adds only results and documentation;
see `git diff a5b3065 dea03cf`). That the first local run came after a5b3065 is the account of
whoever ran it; git does not record runs.

Contents:
four further trials and five comparisons (NOBLE, PARTNER 3, REMoxTB with two regimens, EXCEL),
20 sentences, 10 correct readings (authors' conclusions and results, ACC summaries, some
constructed) and 10 wrong ones (constructed). NOBLE and REMoxTB failed non-inferiority; in
REMoxTB one regimen was worse by more than the margin.

| Version | Correct: consistent / review / conflict | Wrong: conflict / review / consistent |
|---|---|---|
| 0.7.0 | 2 / 7 / **1** | 2 / 8 / 0 |
| 0.7.1 at commit 614f9d5..a9dc1e6 code (results in dea03cf) | 4 / 6 / 0 | **10** / 0 / 0 |
| 0.7.1 after the numeric-label fix below | 4 / 6 / 0 | **10** / 0 / 0 (no sentence changed) |

This is the result to quote for 0.7.1: on trials not used in development, every wrong reading
was flagged and no correct one was, though 6 of 10 correct sentences still need a person to
look at one flagged part. Why they went to review: a hedge ("might be better"), "CABG was
significantly better than PCI" (the group named second in the contrast comes first), "is
inferior" where the difference is beyond zero but not beyond the margin, a population phrase read
as a subgroup ("among low-risk patients"), and "these regimens" when the two regimens' results
differ. Results: `heldout3_results_0.7.0.json`, `heldout3_results_0.7.1.json`.

The margins of POET (10 percentage points) and RE-LY (relative risk 1.46), first entered from
memory, were since checked against the original papers. All other numbers are from the published
abstracts or ACC summaries.

## Numeric group labels (fixed before the 0.7.1 release)

A review of the release found that 0.7.1 matched group names by their numbers alone: with the
contrast "35 mg/kg minus 70 mg/kg", the sentence "35 days was noninferior to 70 days." was judged
consistent, with an explanation about doses (0.7.0 sent it to review). A number in a group's name
is now a label only together with its unit; a group's number written with another unit makes the
non-inferiority or superior/inferior part go to review, and the number is flagged as unverified.
Tests: `tests/test_071.py`. None of the 64 sentences of the four sets changed its result, and the
MedLitSpin and outside-benchmark results are unchanged (`heldout3_results_0.7.1_after_unit_fix.json`).
