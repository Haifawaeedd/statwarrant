# Independent held-out test (auditor-written, pre-registered)

Written by an independent auditor (an AI system working separately from the one that wrote the
0.7.1 code), who had not seen the binding pilots, tests or 0.7.1 changelog. The test file was
frozen before its run: SHA-256 `bf46151f97cde9e529e0a590ad19fa19c16a5dad2706adbe8e6e644c110ca924`,
2026-12-10T15:41:54Z (`FREEZE.json`); the copy here has the same hash. The auditor disclosed partial
contamination: earlier reading of `published_trials/README.md` and the 0.7.0 `KNOWN_ISSUES.md`.

Eight published non-inferiority trials not used before (AMPLIFY, EINSTEIN-PE, IDEA, the 6-versus-12-week
prosthetic joint infection trial, SURTAVI, the vertebral osteomyelitis trial, ESTABLISH-2, OPTIC-2),
106 sentences: 48 verdict, 8 outcome synonyms, 50 binding. Numbers and sources: 
`declared_results_sources.csv`. The CONSORT reading is computed in the test file independently of
statwarrant. Decision rule, written before the run: the candidate is not releasable if it has more
false reassurances than 0.7.0 on verdict items or on binding items.

## Result of the only run (reproduced exactly by the maintainers from the frozen file)

| | v0.7.0 | candidate b388256 |
|---|---|---|
| Verdict (48): right / review / false alarm / false reassurance | 7 / 36 / 5 / 0 | 25 / 19 / 4 / 0 |
| Synonym (8): right / review / false alarm | 3 / 4 / 1 | 3 / 5 / 0 |
| Binding (50): right / **false reassurance** / judged unbound | 43 / **6** / 1 | 33 / **11** / 6 |

**Decision: not releasable (11 > 6).** The 11: six claims about a subgroup ("among patients with
X"), two time points absent from the declared outcome ("at 12 months"), one number on another scale
("0.05 relative risk"), one group's duration written for the other group ("tedizolid ... for 10
days"), one timing phrase ("at the post-therapy evaluation"). Six of them had been sent to review
by 0.7.0 only because it flagged every unexplained number. Full report: `report_by_auditor.md`.

## After fixes (development data from here on)

Fixed in response: a population or subgroup named in a non-inferiority or superior/inferior claim
is judged only when it matches the declared `scope` (none declared: review); a time point or timing
word the declared outcome does not have; a group's numeric label written next to the other group;
a ratio-scale number against a difference result; "for the treatment of X" is the indication, not an
outcome; word forms ("cure" / "cured") bind.

| | after fixes (`run_after_fixes_development.json`) |
|---|---|
| Verdict (48): right / review / false alarm / false reassurance | 24 / 20 / 4 / 0 |
| Synonym (8): right / review | 4 / 4 |
| Binding (50): right / false reassurance / judged unbound | 46 / 0 / 4 |

These numbers are not a held-out result: the fixes were written after seeing the failures.
Remaining false alarms: "proved noninferior" (flagged by design, two), and two published
conclusions whose other clauses ("a potentially improved benefit-risk profile", "could be reduced
to 6 weeks") are read as direction claims against an interval that includes zero (also in 0.7.0).

Cost of the population rule on the other sets (no scope declared there): eight correct published
conclusions that begin "Among/In patients with X" now go to review instead of consistent. Declaring
`scope` lets the non-inferiority part be judged when the population matches, but the second
independent test (`round2/`) found that it rarely changes the sentence's level and that scope is
matched by a single shared word.

A second independent test was run on `99f4823`: see `round2/README.md`. The candidate passed it.
