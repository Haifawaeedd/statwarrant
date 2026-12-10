# Evidence-binding pilots (0.7.1, before release)

Prompted by an independent audit of the PR #23 head `a74444c`, which found that a sentence could be
judged consistent although it named another dose, unit or outcome than the declared result
("35 mg/kg per day was noninferior to 70 mg/kg per day" against groups "35 to 50 mg/kg per day" and
"70 to 90 mg/kg per day"; "... for mortality" against "antibiotic re-treatment within 28 days").
A checker that clears a claim about the wrong comparison fails at the step before the statistical
rule: binding the sentence to the declared result.

## Design

For each of the 24 declared results (30 with two-dose and two-regimen trials) in
`../published_trials/{trials,heldout,heldout2,heldout3}.py`, sentences whose correct reading is known
by construction:

* **verdict items** name the declared groups and outcome; the correct verdict is the CONSORT reading
  computed by statwarrant's statistical layer (validated separately: simulation audit of 0.6.2,
  published decisions matched in the trial sets). This part is therefore not independent of
  statwarrant: it tests the wording, not the statistics.
* **binding items** do not match the declared result (another outcome, another time point, another
  unit, a point dose for a range, a wrong margin); the correct output is review.

Scores: verdict items right / review / false alarm / false reassurance (consistent on a false claim);
binding items right (review) / false reassurance (consistent) / judged though unbound (conflict).
Decision rule, written in each script before its first run: the candidate is not released if it has
more false reassurance than 0.7.0 on verdict items or on binding items.

## Runs, in order

`pilot.py` (committed `daa375a` before its first run), first run on three versions:

| Version | Verdict items (150): right / review / false reassurance | Binding items (80): right / false reassurance / judged unbound |
|---|---|---|
| 0.7.0 | 90 / 60 / 0 | 36 / **9** / 35 |
| a74444c (audited PR head) | 131 / 16 / **3** | 33 / **10** / 37 |
| 65500d6 (fixes for the audit's cases) | 131 / 16 / **3** | 35 / **9** / 36 |

Decision: not releasable (3 > 0 verdict false reassurances). Cause: "Compared with B, A was
noninferior" was read with B as the subject, a regression of 0.7.1. Also found: another time point
of the declared outcome passed, "all-cause" triggered the generalization rule, a group name's words
("3-day treatment") bound another outcome, and a generic declared outcome ("primary composite
outcome") could not refuse a named one. Fixed in `0179957`; `pilot.py` is development data from then
on (after the fixes: 150 / 0 / 0 and 70 / 0 / 10, `pilot_after_fixes_development.json`).

`pilot2.py` (new wording templates, committed `aafa7d1` before its only run):

| Version | Verdict items (180): right / review / false alarm / false reassurance | Binding items (109): right / false reassurance / judged unbound |
|---|---|---|
| 0.7.0 | 91 / 60 / 21 / **8** | 43 / **36** / 30 |
| a74444c | 130 / 17 / 21 / **12** | 33 / **43** / 33 |
| 0179957 | 150 / 0 / 21 / **9** | 94 / **0** / 15 |

Decision: not releasable by the rule (9 > 8). The nine are all "A met the criterion for
noninferiority compared with B" when non-inferiority was not established, read as a mention of the
test's name; the same error was in 0.7.0 (eight sentences; the ninth was sent to review in 0.7.0 only
because the "without" in "rifapentine without moxifloxacin" was read as a negation). Fixed after the
run; `pilot2.py` is development data from then on (after the fix: 159 / 0 / 21 / 0 and 94 / 0 / 15).

The 21 false alarms are "A proved noninferior to B": every version flags "proved" by design
("statistics does not prove"), whatever the result. This is a stated policy, not a binding error.

## What this does and does not show

* The clean, first-run evidence for binding is pilot2 on `0179957`: no binding item cleared, against
  36 of 109 in 0.7.0 and 43 of 109 in the audited PR head. The audited head was less safe than 0.7.0
  on binding; the fixed code is much safer.
* There is no clean first-run result for the final code: every set run on it has been used to fix it.
  A third pilot, written by someone who has not seen these runs, is the next honest test.
* Constructed sentences are not a natural distribution; no rate here transfers to real manuscripts.
* "Judged though unbound" counts conflicts on unbound sentences, mostly claims that are false against
  the declared result anyway (a wrong margin restated while non-inferiority failed); they are not
  reassurance, but a stricter checker would send them to review.
