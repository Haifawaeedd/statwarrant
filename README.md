# statwarrant

**What your statistical result warrants you to say.**

[![tests](https://github.com/Haifawaeedd/statwarrant/actions/workflows/tests.yml/badge.svg)](https://github.com/Haifawaeedd/statwarrant/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

`statwarrant` turns an estimate and its uncertainty into a **claim contract**: the
statements your result supports, the statements it does not, and the reason for
each. It shows how the conclusion changes for every possible threshold of practical
importance, and it can flag common misreadings in a sentence you are about to write.

> **Status: experimental alpha.** The statistics follow published methods and are tested
> against SciPy and statsmodels, but the package has not been independently validated,
> and the sentence linter's accuracy has not been measured. Use it as an aid to careful
> reporting, not as a validator, and check its output. Reports of wrong results are very welcome.

> **0.7.2 — public trial.** Please try it on your own results and tell us where it is
> wrong. The sentence checker is pattern-based and partial: a **conflict** is an apparent
> contradiction that can itself be mistaken; **not verified** lists some parts it could
> not check. No warning is never an approval. Always check group order, outcome, contrast and the complete
> sentence yourself. See [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

> **New in 0.7.2.** Fixes from the second independent held-out test: a time named outside the
> outcome ("in the first few days", "at 6 months") is checked against the declared outcome, the
> declared `scope` must cover most of a population phrase (one shared word is not enough), group
> numbers written before a drug name are read correctly, and numbers in names ("HIV-1") are not
> treated as results.

> **New in 0.7.1.** Wording from real non-inferiority trial reports: "A was superior / inferior
> to B" is judged, negated non-inferiority claims ("was not established", "failed to meet the
> criterion for noninferiority") are judged, and labels such as "gram-negative" or "7 days" are no
> longer read as claims. See [evaluation/published_trials](evaluation/published_trials/README.md).

> **New in 0.7.0.** A non-inferiority test against a declared margin (`ni_margin=`),
> claims about other outcomes and subgroups sent to review instead of being judged against the
> declared result, `ResultSet` for several declared results, and "in favour of" read correctly.
> See [CHANGELOG.md](CHANGELOG.md) and [docs/STATISTICAL_SPEC.md](docs/STATISTICAL_SPEC.md).

> **New in 0.6.0.** Structured claims (`res.verify`), an optional language-model reader
> (`res.review`), an MCP server for Claude, ChatGPT and other assistants, the test for
> relevant differences as a minimal-effect test, and an estimand field. The language-model
> reader is **experimental**: its accuracy has not been measured; see [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

**Try it** in the [quick-start notebook on Colab](https://colab.research.google.com/github/Haifawaeedd/statwarrant/blob/main/examples/quickstart.ipynb)
(nothing to install). **Found a sentence the checker judged wrongly?**
[Report it](https://github.com/Haifawaeedd/statwarrant/issues/new?template=linter.yml); this is
the most useful feedback. Reports are public: do not paste confidential or unpublished text.

It does not invent new statistics. It combines established methods (tests of
difference, equivalence and minimal effect; design analysis) into one consistent
reading, and aims to flag claims the data cannot carry.

```python
import statwarrant as sw

plan = sw.declare(
    sesoi=3, sesoi_source="smallest score gain teachers act on",
    units="points", scope="first-year students, one university, one term",
    outcome="exam score", contrast="new method minus existing method",
)
res = plan.analyze(estimate=4.2, se=1.6, df=58)   # or a scipy / statsmodels result

print(res)
```

```text
The effect is positive (95% CI [0.997, 7.4] (endpoints rounded for display)); whether it reaches the smallest effect size of interest (3 points) is not determined by these data. Scope: first-year students, one university, one term.
Do not say: "There is no effect."; "The effect is practically important."; "The two conditions are equivalent."; "The effect generalizes to all settings."; "The results prove the effect is exactly the estimated value."
Every threshold: an effect beyond ±d for any d below 0.9972 points; equivalence within ±d for any d above 7.403 points; neither from 0.9972520253676211 to 7.402747974632379 (exact cut-offs).
```

The result is statistically significant (p = 0.011), yet the declared 3-point threshold
is neither reached nor ruled out. The last line answers the question "what if someone
uses a different threshold?" for every threshold at once.

```python
print(res.check("The new method improved scores by about 4 points and is safe for all students."))
```

```text
[1 conflict, 2 to verify] The new method improved scores by about 4 points and is safe for all students.
  Conflicts with the result:
  - generalization         "for all": An average effect does not show that every individual or
    case is affected, and the evidence comes from 'first-year students, one university, one
    term' only.
    Check: Limit the claim to the declared scope and to the average effect.
  Not verified (statwarrant could not check these; review them by hand):
  - direction              "improved": The direction's relationship to the declared contrast,
    compared groups or time points and their order could not be verified. Check the wording
    and contrast by hand.
  - magnitude              "by about 4 … points": Not checked against the result: this size
    depends on which way the comparison runs, and the wording could not be tied to the
    declared contrast (new method minus existing method). Check it by hand.
  Not checked: "The new method", "scores", "and is safe", "students".
  Unit checking is pattern-based and partial: a limited set of simple units adjacent to a
  recognised effect or estimate are compared. Other units and conversions may be unchecked;
  verify them by hand.
  A warning is a prompt for review, not proof that the sentence is false.
```

The checker only warns; it never approves a sentence. A **conflict** contradicts the
result. **Not verified** lists parts it recognised but could not check, for you to review.
"Is safe" was not checked at all, and the output says so.

## Why

* Between 76% and 85% of psychology articles (2009 to 2021) that discussed a
  non-significant finding read it as evidence that the effect is absent
  (Murphy et al., 2025).
* Language models summarising research overgeneralise conclusions; in one study
  of 10 models, summaries were about five times more likely than human-written ones
  to broaden the scope of a finding (Peters & Chin-Yee, 2025).
* The computations to prevent these mistakes exist, but in Python they are spread
  over several packages, and we know of none that checks the sentences you write
  against the result. (In R, TOSTER already describes equivalence results in plain
  language; see [Related tools](#related-tools).)

## What it does

| Feature | What you get |
| --- | --- |
| Declare first | The smallest effect size of interest (SESOI) needs a stated reason. The plan has a fingerprint you can register before analysis. Without a SESOI, claims about importance and equivalence are withheld. |
| Three tests, one reading | Difference from zero, equivalence (TOST) and minimal effect (MET), read from intervals. |
| Claim contract | Allowed statements with numbers filled in, and a list of blocked statements with reasons. |
| Every threshold at once | Two numbers give the decision for every symmetric threshold: below one, the effect exceeds it; above the other, equivalence holds; in between, neither. |
| Report with provenance | Outcome, contrast, scope, the declared threshold and its reason, the plan fingerprint and registration link, and a list of what statwarrant does not verify. Versioned JSON and a Markdown report. |
| Sentence linter (warnings only) | `res.check("...")` flags possible misreadings in an English sentence, with the exact words, a rule id and what to check. Numbers are read by role (estimate, interval, standard error, threshold) and sign, intervals as ordered pairs; a number whose role is unclear is flagged, not passed. It never approves a sentence and lists the text it did not check. Checked sentences are kept in the report. |
| Level-conflict detection | Under the TOSTER-style policy, flags when equivalence rests on the 90% interval while the 95% interval reaches outside the bounds. |
| Input checks | Adapters check the original statistic and p-value, with limitations for extremely small p-values; see known issues. |
| Design sensitivity | Power, Type S and exaggeration ratio under assumed effects, with the source of each assumption required. |
| Scope | The linter can warn about some generalizations; it does not verify the stated scope or catch every overgeneralization. |
| Absolute and relative | With a `baseline`, both changes are reported side by side. A ratio (`ratio=True`) is reported as a relative change in the quantity compared by the ratio. A baseline is refused for a ratio and recognized log-scale units; free-text units do not guarantee scale detection. |
| Common inputs | scipy t-test results, statsmodels fits, estimate + SE, a published interval, or paired item scores (e.g. two models on the same test questions, with cluster-robust SE). |
| Structured claims (0.6) | `res.verify(Assertion(...))` judges one claim written as fields (kind, direction, size) with the same tests: supported, not established, contradicted or to verify. |
| Language-model reader (0.6, optional) | `res.review(sentence, llm=...)`: any model lists the sentence's claims; statwarrant judges them. The model never decides and is not shown the numbers. |
| AI assistants (0.6) | An MCP server (`statwarrant-mcp`) for Claude, ChatGPT, Cursor and other assistants. |
| Relevance test (0.6) | `met_method="relevance"`: the minimal-effect test of Hodges and Lehmann (1954), with size exactly alpha when the standard error is known and more power for wide bounds. |

## Install

```bash
pip install statwarrant
```

Pin the version you used (for example `pip install statwarrant==0.7.2`), so your analysis
can be reproduced. Requires Python 3.9+, NumPy 1.22+ and SciPy 1.11+. To install a tagged
commit from GitHub instead: `pip install "git+https://github.com/Haifawaeedd/statwarrant@v0.7.2"`.
If an earlier development snapshot is installed, add `--force-reinstall` so it is not
reused silently.

## Real-data regression example

The tests include the historical Longley economic regression and compare its seven
coefficients and standard errors with [NIST-certified reference values](https://www.itl.nist.gov/div898/strd/lls/data/LINKS/v-Longley.shtml).
The p-values and confidence intervals are recomputed from those values using SciPy;
NIST does not certify these derived quantities on that page, and statwarrant also
uses SciPy. Five additional tests use **fixed summaries**, not fresh model fits,
from Norris, Pontius, PlantGrowth, Iris and ChickWeight; their t-tail references
were computed independently using mpmath. The tests use illustrative thresholds,
not established practical standards. Run both groups with:

```bash
pip install -e ".[test]"
pytest -q tests/test_nist_longley_validation.py tests/test_real_data_reference_summaries.py
```

These examples are not certification of all statistical methods or of the sentence
linter. Longley's OLS model has strongly correlated predictors; interpretation of
any estimate depends on the original data and model assumptions, not on statwarrant.

## How it is checked

[VALIDATION.md](VALIDATION.md) lists what has been checked and how: NIST reference values,
independently computed tails, design analysis against numerical integration and a published
worked example, adapters that recompute reported statistics, results from six published
studies, the supported environments, and what has not been checked yet.
[examples/published_results.py](examples/published_results.py) runs statwarrant on results
from two published trials.

## Independent human evaluation

The [human-review starter kit](evaluation/human-review/README.md) contains empty CSV
templates and Arabic instructions for collecting real claims and recording two blinded,
independent human reviews. It contains no study data or completed labels. A 30-claim
pilot can test the process, but does not measure general accuracy; a separate,
held-out evaluation is still needed. Do not commit confidential data or unlicensed text.

## Usage

### From scipy or statsmodels

```python
from scipy import stats
res = plan.analyze(stats.ttest_ind(group_a, group_b))      # two-sided t-tests
res = plan.analyze(stats.ttest_1samp(scores, 100))         # effect = mean - 100

import statsmodels.formula.api as smf
fit = smf.ols("score ~ method + age", data=df).fit()
res = plan.analyze(fit, term="method[T.new]")
```

statwarrant uses the degrees of freedom statsmodels itself uses for inference
(`df_resid_inference`, e.g. G - 1 with cluster-robust errors). Adapters compare
the reported statistic and p-value to recomputed values and generally raise
`AdapterMismatch` for discrepancies. Extremely small p-values have a known
verification limitation; see [KNOWN_ISSUES.md](KNOWN_ISSUES.md).

### From a published interval

```python
res = plan.analyze(ci=(1.0, 7.4), df=58)
res = plan.analyze(estimate=4.2, ci=(1.0, 7.4), df=58)     # estimate is checked against the midpoint

# a published odds, risk, rate or hazard ratio, as printed (analysed on the log scale)
res = sw.declare(units="log hazard ratio").analyze(estimate=0.83, ci=(0.75, 0.93), ratio=True)
```

Intervals are treated as symmetric (estimate ± critical value × SE). An interval that
fails the symmetry check is refused. Endpoints alone cannot prove that the original
interval was symmetric: give `estimate=` too when you have it. An interval far from zero
relative to its width (say 10^14 ± 0.3) is refused because its width cannot be recovered
accurately; give `estimate=` and `se=`. For ratios (odds, risk, rate, hazard), pass the
printed numbers with `ratio=True`, or give log-scale numbers.

The symmetry check uses a heuristic that assumes a common printed precision. A small gap
between the estimate and the midpoint is tolerated (5% of the half-width plus an assumed
rounding allowance); statwarrant uses the midpoint, not the given estimate, and reports
the assumptions. Floats cannot reveal the original precision or whether rounding caused
the difference. The input CI is reconstructed at its given level; the displayed interval
is recalculated at `1 - alpha`, which can be different.

With `ratio=True`, the report adds the reconstructed ratio and relative change when they
can be safely displayed. For `0.83 (0.75 to 0.93)`, the given ratio 0.83 corresponds to
-17%; the reconstructed geometric midpoint is about 0.8352, or -16.5% (95% CI -25% to
-7%, at default settings). Rate, risk, odds and hazard ratios describe different
quantities; check the comparison and interpretation. `ratio=True` uses the natural
logarithm: an explicitly non-natural or unclear log base in `units` is refused, and any
SESOI must be on the natural-log scale. `baseline=` is refused for ratios
and recognized log-scale units in both `analyze()` and `analyze_paired()`: dividing a
transformed estimate by a baseline is not generally a valid change on the original scale.
Unit-name detection is partial. For bootstrap or other asymmetric intervals, give
`estimate=` and `se=` if the corresponding assumptions are appropriate.

### Describing the study

```python
sw.declare(..., design="randomised")      # or "observational"; used to judge causal wording
sw.declare(..., subgroup="patients on mechanical ventilation")   # the result is a subgroup result
```

Both are your own description, reported and never verified. With `"observational"`,
causal wording is a conflict. Otherwise causal wording is always "to verify": the design
helps, but statwarrant cannot check that the intervention, outcome and scope in the
sentence match the result ("the treatment caused cancer" for an exam-score result). With
`subgroup`, a subgroup claim is also "to verify", with the declared subgroup named, because
a word overlap cannot show which group is meant ("women with diabetes" against "men with
diabetes").

### Comparing two models on the same test items

```python
plan = sw.declare(sesoi=0.01, sesoi_source="smallest accuracy gain worth switching models",
                  units="accuracy", scope="MMLU test split, one run per model")
res = plan.analyze_paired(correct_a, correct_b, cluster=passage_ids)
```

The uncertainty is over test items, for these two fixed models. It says nothing about
variation across training runs or seeds.

### Every threshold at once

```python
th = res.thresholds
th.met_below           # 0.99725...: an effect beyond ±d is established for every d below this
th.equivalence_above   # 7.40275...: equivalence within ±d is established for every d above this
th.decision(8)         # 'equivalent'
```

Both cut-offs are strict. In printed reports they are rounded in the safe direction
(0.9972 down, 7.403 up), so "every d below 0.9972" is literally true.

Both decisions are read from intervals, so these two numbers settle every symmetric
threshold. This is a re-reading of the same interval, not a set of new tests, and it is
there so readers with other thresholds can see their answer, not so that a threshold can
be chosen after seeing the data. The report keeps your declared threshold as the
primary one.

### Interval policy

```python
sw.declare(..., interval_policy="single")    # default: every decision from one 95% interval
sw.declare(..., interval_policy="standard")  # equivalence (TOST) from the 90% interval, as in TOSTER
```

The policy only changes the equivalence test. The minimal-effect test ("the effect
exceeds the SESOI") can succeed in either direction, so it always splits alpha over the
two directions (2.5% each) and reads the 95% interval; this keeps its type I error at
or below 5%. (Version 0.1.0 ran it at 5% per side under `"standard"`, which could
reach almost 10%.)

The two levels of `"standard"` can contradict each other. With an estimate of 0.10,
SE 0.058 and a SESOI of 0.2, the 90% interval [0.005, 0.195] lies inside the bounds, so
TOST declares equivalence, while the 95% interval [-0.014, 0.214] reaches past 0.2.
Under `"standard"`, statwarrant reports this conflict; under `"single"` it cannot arise.
The price of `"single"` is slightly less power for equivalence.

### Declaring before analysis

`declare()` records a timestamp, but that is only your computer's clock and proves
nothing. To make the plan verifiable, register its fingerprint (or `plan.to_dict()`)
somewhere a third party timestamps it (OSF, AsPredicted, a public commit) before you
see the result. statwarrant never verifies a registration: the report always says that
the timing is unverified and that the registration reference is your own text.

```python
plan.fingerprint     # SHA-256 of the plan's content; the same plan always gives the same value
sw.declare(..., registration="https://osf.io/...")   # where you registered it (not part of the fingerprint)
plan.fingerprint_for(1)   # the 0.2.0 format, for plans registered with that release
```

### Design sensitivity

```python
res.design([2, 3, 5], source="effects reported in two earlier studies")
```

These numbers describe the design under each assumed effect. They are **not** a
statement about the observed estimate, and should not be used to "correct" it.

### Output

`res.to_markdown()`, `res.to_json()` and `res.to_dict()` give a report: what was
compared (your description), your declared plan, the tests, every threshold at once,
the claims, the sentences you checked with their warnings, input information, and
what statwarrant does not verify. For model objects and paired inputs, the recorded
inputs are summaries, not the original objects or raw data. The JSON carries a schema
version (`statwarrant-result/2`). Name a result with `analyze(..., label="H1")`.
Extreme finite inputs can overflow and prevent JSON export; see known issues.

### What was estimated

```python
res = plan.analyze(stats.ttest_ind(a, b, trim=0.2), estimand="difference in 20% trimmed means")
```

A SciPy t-test result does not record whether it was trimmed (Yuen's test), Welch's or
pooled, so statwarrant cannot tell a difference of trimmed means from a difference of
means. `estimand=` puts your description in the report; without it, SciPy results get a
note saying so.

### Minimal-effect test: split or relevance

```python
sw.declare(..., met_method="split")       # default: the 95% interval beyond a bound
sw.declare(..., met_method="relevance")   # Hodges & Lehmann (1954): size exactly alpha for known SE
```

Under `"split"` the largest type I error of the minimal-effect test is close to alpha / 2
once the bounds are wider than about one standard error (2.5% at alpha = 0.05). The test
for relevant differences chooses its per-side level a from the width of the bounds, so that
the largest type I error is exactly alpha when the standard error is known. With an estimated
standard error, size may fall below alpha in small samples (see VALIDATION.md). The per-side
level a approaches alpha / 2 for bounds near zero and alpha for wide bounds. With the README
example's numbers and an effect of 6, power rises
from 45% to 58%. Its decisions are read from a (1 - 2a) interval, which the report shows.
The choice is part of the plan fingerprint (when not the default), so declare it before
analysis. See VALIDATION.md for the size check by simulation.

### Non-inferiority (0.7.0)

```python
plan = sw.declare(better="lower", outcome="death at 90 days",
                  contrast="aspirin minus low-molecular-weight heparin",
                  ni_margin=0.75, ni_margin_source="trial's pre-specified non-inferiority margin",
                  alpha=0.038)                     # the trial's 96.2% interval
res = plan.analyze(ci=(-0.27, 0.38), ci_level=0.962)
res.check("Aspirin was noninferior to heparin (P<0.001 for noninferiority).")   # consistent
res.verify(Assertion("noninferior"))                                            # supported
```

With contrast "A minus B" and margin m, A is non-inferior to B when the end of the (1 - alpha)
interval on A's worse side lies inside the margin (one-sided test at alpha / 2, the CONSORT
convention); B to A is tested too. The margin is on the scale of the analysis (for
`ratio=True`, the log of the ratio margin) and needs a source. The rule checker reads which
group a sentence calls non-inferior from the group names in the contrast; when it cannot,
the claim goes to review. A non-inferiority p-value that differs from the recomputed one is
sent to review, because the trial's own analysis may differ; it is a conflict only when it
implies non-inferiority that the interval does not show.

### Several outcomes and subgroups (0.7.0)

A claim about another outcome ("significantly increased the R0 resection rate", when the
declared outcome is overall survival) or a subgroup ("in HER-2-positive patients") is no longer
judged against the declared result: it is sent to review. To judge it, declare its own result:

```python
rs = sw.ResultSet({"OS": os_result, "PFS": pfs_result, "OS, HER-2-positive": her2_result})
for c in rs.check(conclusion_text):
    print(c.result, c.link, c.check.level)    # link: "named", "primary", "ambiguous" or "unmatched"
```

Each clause is checked against the result whose declared outcome (and subgroup) it names; a
clause that names none is checked against the first result, and one that names several
equally is sent to review. Linking uses words, not meaning; see KNOWN_ISSUES.md.

### Structured claims

```python
from statwarrant import Assertion

res.verify(Assertion(kind="no_effect"))                               # contradicted
res.verify(Assertion(kind="nonzero", direction="positive"))           # supported
res.verify(Assertion(kind="at_least", value=3, direction="positive")) # not_established
```

Kinds: `nonzero`, `no_effect`, `equivalent`, `important`, `at_least`, `at_most`, `about`,
`causal`, `generalization`, `noninferior` (0.7.0; with `ni_margin` declared). Directions refer to the declared contrast ("positive": its first
term is larger). A verdict concerns the statistical proposition only, never the wording of a
sentence. Denials and hedges (`polarity="denied"` or `"hedged"`) are never cleared.

### Reading sentences with a language model (experimental, optional)

```python
from statwarrant.llm import AnthropicLLM, OpenAILLM, CallableLLM

llm = AnthropicLLM(model="...")                           # pip install "statwarrant[anthropic]"
llm = OpenAILLM(model="...")                              # pip install "statwarrant[openai]"
llm = OpenAILLM(model="...", base_url="http://localhost:11434/v1", api_key="local")  # a local model
review = res.review("The new method had no effect on scores.", llm=llm)
print(review)
```

The model reads the sentence and the plan's descriptions (outcome, contrast, units, scope,
design), never the result's numbers, and lists the claims it makes as structured assertions,
plus what numbers cannot check (a construct such as "reasoning" when the outcome is answer
accuracy, another population). statwarrant judges every assertion and also runs the
rule-based checker. When something conflicts, the model may propose a rewrite from the
allowed statements; the rewrite is checked again and offered only if nothing in it
conflicts. If the model fails, the rule-based check still runs. The sentence and the
descriptions are sent to the model's provider: use a local model for confidential text. The
accuracy of this layer has not been measured.

### Use from Claude, ChatGPT and other assistants (MCP)

```bash
pip install "statwarrant[mcp]"     # Python 3.10+
statwarrant-mcp                    # stdio, for Claude Desktop, Claude Code, Cursor, VS Code ...
statwarrant-mcp --http --port 8000 # Streamable HTTP at http://127.0.0.1:8000/mcp
```

For Claude Desktop, add to its configuration:

```json
{"mcpServers": {"statwarrant": {"command": "statwarrant-mcp"}}}
```

For Claude Code: `claude mcp add statwarrant -- statwarrant-mcp`. Clients that only connect
to remote servers over HTTPS (ChatGPT, claude.ai) need the server hosted; the
[Hugging Face Space recipe](deploy/huggingface-space/) does that. The assistant reads the
sentence itself and calls `verify_assertions`; statwarrant judges. No API key is involved.
Tools: `analyze_result`, `verify_assertions`, `check_sentences`, all read-only.

## What it does not do

* It does not check that your data or model are right; it interprets the estimate it is given.
* It cannot show an effect is exactly zero; only that it is smaller than your SESOI.
* It does not verify your descriptions (outcome, contrast, scope), causal claims, or
  generalisation beyond the data; every report lists these.
* The sentence linter is pattern-based, English-only and warnings-only. No warning is
  not a clearance: it checks only the words it recognises and lists the rest.
* The linter's accuracy has not been measured on sentences annotated by independent
  researchers; until it is, treat it as an experimental aid. The test corpus in
  `tests/test_sentences.py` was annotated by the maintainers and guards against
  regressions only. Sentences it handles wrongly are the most useful feedback you can give.
* It judges each claim against one declared effect (`ResultSet` links clauses to several);
  multiple comparisons are not adjusted. For an interim-adjusted interval, declare the
  matching alpha (for example 0.038 for a 96.2% interval).
* `res.check()` stores each sentence in the report by default. Remove them before sharing a
  report with confidential text, or use `res.check(sentence, record=False)`. To remove all
  previously stored checks from future reports, use `res.checked.clear()`; this does not
  delete previously exported reports or returned check objects. Review all other fields too.
* Paired comparisons with cluster labels refuse missing labels; drop or label those items first.

## Related tools

statwarrant builds on the same methods as these tools and is checked against some of them.

* [TOSTER](https://cran.r-project.org/package=TOSTER) (R): a much fuller toolkit for equivalence and minimal-effect testing (many designs, effect-size options, plots), with plain-language descriptions of results. If you work in R, start there. statwarrant covers far fewer designs; what it adds is a claim contract and a sentence checker, in Python.
* [statsmodels](https://www.statsmodels.org/) (Python): TOST functions; used as a reference in our tests.
* [baycomp](https://baycomp.readthedocs.io/) and [autorank](https://github.com/sherbold/autorank) (Python): Bayesian comparison of models with a region of practical equivalence.
* [retrodesign](https://cran.r-project.org/package=retrodesign) (R): Type S and Type M errors.
* [metacheck](https://scienceverse.github.io/metacheck) (R): automated checks of research papers, including matching reported numbers to analyses.
* [statcheck](https://michelenuijten.shinyapps.io/statcheck-web/) (R): extracts reported test statistics from papers and recomputes their p-values.

None of statwarrant's ingredients is new. What it tries to add is their combination in
one Python workflow: a declared threshold, the tests, every threshold at once, a claim
contract and a record of the sentences checked. We have not surveyed every tool, so we
do not claim it is the first or only one.

## Feedback

This is an early release and your opinion shapes it.

* **A sentence the checker handled wrongly** (a false warning, or a misreading it missed):
  [report it](https://github.com/Haifawaeedd/statwarrant/issues/new?template=linter.yml). This is
  the most useful report we can get.
* **A wrong number, a crash or contradictory output:**
  [bug report](https://github.com/Haifawaeedd/statwarrant/issues/new?template=bug_report.yml).
* **How it went overall:** [feedback form](https://github.com/Haifawaeedd/statwarrant/issues/new?template=feedback.yml).
* **Questions and ideas:** [Discussions](https://github.com/Haifawaeedd/statwarrant/discussions).

Feedback here is public and used to improve the software. Do not paste confidential or
unpublished text. Security problems: see [SECURITY.md](SECURITY.md).

## How statwarrant is developed

statwarrant is designed and maintained by Haifaa Owayed, who chooses its scope, methods,
claim wording and validation plan. Much of the code, tests and documentation is written
with AI coding assistants (including Claude by Anthropic), and several review rounds were
carried out with AI systems; these are not independent human reviews. The statistics are
tested against SciPy, statsmodels and published reference values; independent human
validation of the sentence checker is still to come (see [KNOWN_ISSUES.md](KNOWN_ISSUES.md)
and the [human-review kit](evaluation/human-review/README.md)).

## Citing

See [CITATION.cff](CITATION.cff). Please also cite the methods you rely on (below).

## References

* Schuirmann, D. J. (1987). A comparison of the two one-sided tests procedure and the power approach for assessing the equivalence of average bioavailability. *Journal of Pharmacokinetics and Biopharmaceutics*, 15, 657–680.
* Lakens, D., Scheel, A. M., & Isager, P. M. (2018). Equivalence testing for psychological research: A tutorial. *Advances in Methods and Practices in Psychological Science*, 1(2), 259–269.
* Gelman, A., & Carlin, J. (2014). Beyond power calculations: Assessing Type S (sign) and Type M (magnitude) errors. *Perspectives on Psychological Science*, 9(6), 641–651.
* Hodges, J. L., & Lehmann, E. L. (1954). Testing the approximate validity of statistical hypotheses. *Journal of the Royal Statistical Society: Series B*, 16(2), 261–268.
* Lu, J., Qiu, Y., & Deng, A. (2018). A note on Type S/M errors in hypothesis testing. *British Journal of Mathematical and Statistical Psychology*.
* Miller, E. (2024). Adding error bars to evals: A statistical approach to language model evaluations. arXiv:2411.00640.
* Murphy, S. L., Merz, R., Reimann, L.-E., & Fernández, A. (2025). Nonsignificance misinterpreted as an effect's absence in psychology. *Royal Society Open Science*, 12, 242167.
* Peters, U., & Chin-Yee, B. (2025). Generalization bias in large language model summarization of scientific research. *Royal Society Open Science*, 12, 241776.

* Wellek, S. (2010). *Testing Statistical Hypotheses of Equivalence and Noninferiority* (2nd ed.). Chapman & Hall/CRC.

## License

MIT. See [LICENSE](LICENSE).
