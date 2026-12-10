# statwarrant 0.7.1: statistical specification

This document states what statwarrant computes, the defaults and why they were chosen, and what
it does not do. It is written for a statistician reviewing the package. The code is in
`src/statwarrant/_core.py` (tests and classification), `noninferiority.py`, `design.py` and
`adapters.py`; the numerical checks are in `VALIDATION.md`.

## 1. Input and reference distribution

Every decision is made from one estimate $\hat\theta$ of a contrast "A minus B", its standard
error $\mathrm{SE} > 0$ and a reference distribution: Student $t$ with $\nu$ degrees of freedom,
or the standard normal when no $\nu$ is given. Let $c(\gamma)$ be the upper-$\gamma$ quantile and
$T = \hat\theta/\mathrm{SE}$.

Inputs can be an estimate and SE, a published interval at any level (reconstructed under a
symmetric Wald assumption; `ci_level=`), a ratio interval (`ratio=True`, analysed on the natural
log scale), a SciPy or statsmodels result (recomputed and refused on mismatch), or paired item
scores (mean difference, usual paired SE with $\nu = n-1$, or a cluster-robust SE with the
$G/(G-1)$ factor and $\nu = G-1$).

**Assumption.** $(\hat\theta - \theta)/\mathrm{SE}$ follows the reference distribution. statwarrant
does not check the model that produced the estimate.

Decisions are computed from test statistics with the bound subtracted before division by SE;
intervals are for reporting. Rounded interval ends never decide a result.

## 2. The tests

The level $\alpha$ is declared (default 0.05). For an interval reported at another level (for
example 96.2% after interim analyses), declare the matching $\alpha$ (0.038).

| Test | Hypotheses | Rejects when | Reported interval |
| --- | --- | --- | --- |
| Zero | $H_0: \theta = 0$ | $\lvert T\rvert > c(\alpha/2)$ | $(1-\alpha)$ |
| Equivalence (TOST), policy `single` (default) | $H_0: \theta \le L$ or $\theta \ge U$ | $(\hat\theta - L)/\mathrm{SE} > c(\alpha/2)$ and $(U - \hat\theta)/\mathrm{SE} > c(\alpha/2)$ | $(1-\alpha)$ |
| Equivalence, policy `standard` | same | same with $c(\alpha)$ | $(1-2\alpha)$ |
| Minimal effect, `split` (default) | $H_0: L \le \theta \le U$ | $(\hat\theta - U)/\mathrm{SE} > c(\alpha/2)$ or $(L - \hat\theta)/\mathrm{SE} > c(\alpha/2)$ | $(1-\alpha)$ |
| Minimal effect, `relevance` | same | same with $c(a)$, $a$ below | $(1-2a)$ |
| Non-inferiority of A (0.7.0) | higher better: $H_0: \theta \le -m$; lower better: $H_0: \theta \ge m$ | $(\hat\theta + m)/\mathrm{SE} > c(\alpha/2)$, or $(m - \hat\theta)/\mathrm{SE} > c(\alpha/2)$ | $(1-\alpha)$ |
| Non-inferiority of B | the mirror image | the mirror image | $(1-\alpha)$ |

$(L, U)$ is the declared smallest effect size of interest (SESOI), $L < 0 < U$, symmetric $\pm d$
or not. $m > 0$ is the declared non-inferiority margin; it may differ from the SESOI.

**Relevance test (Hodges and Lehmann, 1954; Wellek, 2010).** With $w = 2\min(-L, U)/\mathrm{SE}$,
the per-side level $a \in [\alpha/2, \alpha]$ solves $a + P(T_\nu > w + c(a)) = \alpha$. With known
SE and symmetric bounds the largest type I error over $[L, U]$ is exactly $\alpha$, attained at the
bounds. With an estimated SE, $a$ is chosen from the observed SE: a plug-in procedure, not an exact
test. Simulation (one million replications per cell, $n = 5$ to $200$) found its size between
0.045 and 0.0504 at $\alpha = 0.05$ (`VALIDATION.md`). For asymmetric bounds the narrower
symmetric region is used, which keeps the size at most $\alpha$.

## 3. Why these defaults

* **`single` equivalence policy.** Every decision (zero, equivalence, minimal effect,
  non-inferiority) can then be read from one printed $(1-\alpha)$ interval, so a reader can check
  any statement in the contract against the interval in the report. The cost is power:
  equivalence at $\alpha/2$ per side is more conservative than Schuirmann's TOST at $\alpha$.
  `standard` gives Schuirmann's test; when it establishes equivalence while the $(1-\alpha)$
  interval reaches past a bound, the report states a level conflict.
* **`split` minimal-effect test.** It uses the same interval and needs no level chosen from the
  data. Its size is close to $\alpha/2$ once the bounds are wider than about one SE, so it is
  conservative; `relevance` recovers 7 to 14 points of power in the simulation grid.
* **Non-inferiority at $\alpha/2$ one-sided.** The CONSORT convention for non-inferiority trials
  (a two-sided $(1-\alpha)$ interval inside the margin), and again readable from the same interval.

## 4. Classification

With a SESOI, the result is placed in one class, checked in this order: exceeds the SESOI
(positive or negative) if the minimal-effect test rejects; non-zero but negligible if equivalent
and the zero test rejects; equivalent; importance undetermined (positive or negative) if only the
zero test rejects; otherwise inconclusive (both sides, one side, or at a bound to numerical
precision). Without a SESOI: differs (positive or negative) or inconclusive. The class fixes the
statements in the claim contract. A property test checks that "exceeds" always implies a
difference from zero in the same direction.

**Every threshold at once.** Because decisions are read from intervals, the report gives, for
all symmetric thresholds $d$ at once, the cut-offs above which equivalence holds and below which
an effect beyond $d$ is established. These are re-expressions of the same estimate and SE, not
new tests; choosing $d$ after seeing them is not a confirmatory analysis.

## 5. Design sensitivity

For assumed true effects $A$ (with a stated source), normal approximation with the study's SE:
power $P(\lvert X\rvert > c)$, Type S error $P(\mathrm{sign}\,X \ne \mathrm{sign}\,A \mid \lvert X\rvert > c)$ and
exaggeration ratio $E[\lvert X\rvert \mid \lvert X\rvert > c]/\lvert A\rvert$ from truncated-normal moments (Gelman and
Carlin, 2014). They describe the design, never correct the estimate.

## 6. Claims

Written claims are judged with the tests above, by three routes: a rule-based sentence checker
(English patterns), structured assertions (`res.verify`), and an optional language-model reader
that only extracts assertions. A verdict concerns the statistical proposition, never the wording.
For fully matched templates the text checker binds the stated direction to the
declared order of the two groups before adjudication. An explicit claim of exact
equality is reported separately from equivalence within the declared bounds.
Ambiguous wording goes to review ("to verify"), never to "consistent". Since 0.7.0, claims in a
clause about another outcome or a subgroup are sent to review rather than judged against the
declared result; `ResultSet` links clauses to several declared results. Since 0.7.1, "A was superior to B" is judged
by the zero test in A's favour and, with a non-inferiority margin declared, "A was inferior to B"
by the test of inferiority beyond the margin (worse than zero but within the margin goes to review).
It matches recognized endpoints and subgroup names jointly before testing a claim.
If no declared result fits the explicit scope, `unmatched` means review without a
statistical judgment; a tie is `ambiguous`. This remains a wording heuristic, not
a general solution for detecting all endpoints or subgroup paraphrases. Statistics
inside parentheses or square brackets are kept with their clause.

## 7. What statwarrant does not do

* Check the model, data, coding or standard error behind the estimate.
* Adjust for multiplicity, interim analyses or alpha spending (declare the adjusted $\alpha$
  yourself), or handle Bayesian results.
* Verify that the SESOI or margin was chosen before the data were seen; the plan fingerprint is
  evidence only if registered with a third party.
* Prove an effect is exactly zero; it can only show it is inside the declared bounds.
* Understand meaning: whether "reasoning" describes an accuracy score, or whether a sentence about
  "the drug" means the first or second group, unless the words match the declaration.
* Its sentence checker's accuracy on independently labelled text has not been measured.

## References

Gelman A, Carlin J (2014). Beyond power calculations. *Perspect Psychol Sci* 9:641-651.
Hodges JL, Lehmann EL (1954). Testing the approximate validity of statistical hypotheses. *JRSS B* 16:261-268.
Lakens D, Scheel AM, Isager PM (2018). Equivalence testing for psychological research. *AMPPS* 1:259-269.
Piaggio G et al. (2012). Reporting of noninferiority and equivalence randomized trials: extension of the CONSORT 2010 statement. *JAMA* 308:2594-2604.
Schuirmann DJ (1987). A comparison of the two one-sided tests procedure... *J Pharmacokinet Biopharm* 15:657-680.
Wellek S (2010). *Testing Statistical Hypotheses of Equivalence and Noninferiority*, 2nd ed.
