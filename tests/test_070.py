"""0.7.0: non-inferiority against a declared margin, intervals at any level, "in favour of",
claims about other outcomes and subgroups, and several declared results."""
import math

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from scipy.stats import norm, t as tdist

import statwarrant as sw
from statwarrant.noninferiority import FIRST, SECOND, arm_in, contrast_arms

# PREVENT CLOT (O'Toole et al., NEJM 2023): difference 0.05 percentage points in death at 90 days,
# 96.2% CI -0.27 to 0.38, non-inferiority margin 0.75, P<0.001 for non-inferiority.
SE = (0.38 + 0.27) / (2 * norm.ppf(1 - (1 - 0.962) / 2))


def clot_plan(**kw):
    args = dict(units="percentage points", better="lower", outcome="death at 90 days",
                contrast="aspirin minus low-molecular-weight heparin", alpha=0.038,
                ni_margin=0.75, ni_margin_source="trial non-inferiority margin")
    args.update(kw)
    return sw.declare(**args)


def statuses(out, rule):
    return [p.status for p in out.parts if p.rule == rule]


# ------------------------------------------------------------------ core
def test_noninferiority_numbers_match_a_direct_computation():
    res = clot_plan().analyze(ci=(-0.27, 0.38), ci_level=0.962)
    ni = res.context.ni
    lo, hi = ni.interval
    assert lo == pytest.approx(-0.27, abs=1e-12) and hi == pytest.approx(0.38, abs=1e-12)
    est = (0.38 - 0.27) / 2
    assert ni.p_first == pytest.approx(norm.sf((0.75 - est) / SE), rel=1e-9)
    assert ni.p_second == pytest.approx(norm.sf((est + 0.75) / SE), rel=1e-9)
    assert ni.first and ni.second and not ni.first_inferior
    assert ni.level == pytest.approx(0.962)


def test_noninferiority_with_t_reference_and_higher_is_better():
    res = sw.declare(contrast="new minus old", ni_margin=2, ni_margin_source="protocol").analyze(
        estimate=-0.5, se=0.9, df=40)
    ni = res.context.ni
    c = tdist.isf(0.025, 40)
    assert ni.first == ((-0.5 + 2) / 0.9 > c)
    assert ni.p_first == pytest.approx(tdist.sf((-0.5 + 2) / 0.9, 40))
    assert ni.worse_end(FIRST) == pytest.approx(-0.5 - c * 0.9)


@settings(max_examples=300, deadline=None)
@given(est=st.floats(-5, 5), se=st.floats(0.05, 3), m=st.floats(0.05, 5), higher=st.booleans())
def test_decision_is_read_from_the_interval(est, se, m, higher):
    plan = sw.declare(contrast="A minus B", better="higher" if higher else "lower",
                      ni_margin=m, ni_margin_source="x")
    ni = plan.analyze(estimate=est, se=se).context.ni
    lo, hi = ni.interval
    if higher:
        first, second = lo > -m, hi < m
    else:
        first, second = hi < m, lo > -m
    # equality at the boundary is decided by the test statistic, not by the rounded interval
    if not (math.isclose(lo, -m, abs_tol=1e-9) or math.isclose(hi, m, abs_tol=1e-9)):
        assert ni.first == first and ni.second == second
    assert not (ni.first and ni.first_inferior)
    assert (ni.p_first < plan.alpha / 2) == ni.first or math.isclose(ni.p_first, plan.alpha / 2, rel_tol=1e-6)


def test_margin_needs_a_source_and_a_positive_value():
    with pytest.raises(ValueError, match="ni_margin_source"):
        sw.declare(ni_margin=1)
    with pytest.raises(ValueError, match="positive"):
        sw.declare(ni_margin=-1, ni_margin_source="x")
    with pytest.raises(ValueError, match="without ni_margin"):
        sw.declare(ni_margin_source="x")


def test_fingerprints_without_a_margin_are_unchanged():
    # value computed with statwarrant 0.6.2
    assert sw.declare(better="lower", contrast="aspirin minus heparin").fingerprint.startswith("6afcd5528f23")
    assert clot_plan().fingerprint != clot_plan(ni_margin=None, ni_margin_source=None).fingerprint


def test_report_and_dict_show_the_test():
    res = clot_plan().analyze(estimate=0.05, se=SE)
    md = res.to_markdown()
    assert "aspirin non-inferior to low-molecular-weight heparin (margin 0.75)" in md
    assert "Non-inferiority margin:** 0.75" in md
    d = res.to_dict()
    assert d["noninferiority"]["first_noninferior"] is True
    assert d["plan"]["ni_margin"] == 0.75
    assert any("Non-inferiority of aspirin" in c.text for c in res.claims.allowed)
    assert "noninferiority" not in sw.declare().analyze(estimate=1, se=1).to_dict()


def test_ratio_margin_is_read_on_the_log_scale():
    plan = sw.declare(units="log hazard ratio", better="lower", contrast="A minus B",
                      ni_margin=math.log(1.3), ni_margin_source="protocol")
    res = plan.analyze(ci=(0.8, 1.2), ratio=True)
    assert any("log scale" in n for n in res.claims.notes)
    assert res.context.ni.first


# ------------------------------------------------------------------ rule checker
@pytest.mark.parametrize("estimate,expected", [(0.05, "consistent"), (0.6, "conflict")])
def test_noninferiority_claims_are_judged_against_the_margin(estimate, expected):
    res = clot_plan().analyze(estimate=estimate, se=SE)
    out = res.check("Aspirin was noninferior to low-molecular-weight heparin.", record=False)
    assert statuses(out, "noninferiority") == [expected]


def test_the_group_named_non_inferior_is_read_from_the_contrast():
    res = clot_plan().analyze(estimate=-0.6, se=SE)   # aspirin better; heparin not non-inferior
    assert res.context.ni.first and not res.context.ni.second
    assert statuses(res.check("Aspirin was noninferior to heparin.", record=False), "noninferiority") == ["consistent"]
    assert statuses(res.check("Heparin was noninferior to aspirin.", record=False), "noninferiority") == ["conflict"]
    assert statuses(res.check("Non-inferiority of heparin to aspirin was shown.", record=False),
                    "noninferiority") == ["conflict"]
    # an unnamed group with mixed decisions goes to review
    assert statuses(res.check("The drug was non-inferior.", record=False), "noninferiority") == ["check"]


def test_hedged_claims_go_to_review():
    res = clot_plan().analyze(estimate=0.05, se=SE)
    assert statuses(res.check("Aspirin may be noninferior to heparin.", record=False), "noninferiority") == ["check"]


def test_negated_claims_are_judged_since_071():
    # 0.7.0 sent negated claims to review; 0.7.1 judges them: "not shown" is false when it was shown.
    res = clot_plan().analyze(estimate=0.05, se=SE)
    assert statuses(res.check("Aspirin was not shown to be noninferior to heparin.", record=False),
                    "noninferiority") == ["conflict"]


def test_noninferiority_p_value():
    good = clot_plan().analyze(estimate=0.05, se=SE)
    out = good.check("Aspirin was noninferior to heparin (P<0.001 for noninferiority).", record=False)
    assert statuses(out, "p-value") == ["consistent"]
    out = good.check("Aspirin was noninferior to heparin (P=0.04 for noninferiority).", record=False)
    assert statuses(out, "p-value") == ["check"]       # the trial's own analysis may differ: review
    bad = clot_plan().analyze(estimate=0.6, se=SE)
    out = bad.check("Aspirin was noninferior to heparin (P<0.001 for noninferiority).", record=False)
    assert statuses(out, "p-value") == ["conflict"]


def test_without_a_margin_noninferiority_is_still_sent_to_review():
    res = clot_plan(ni_margin=None, ni_margin_source=None).analyze(estimate=0.05, se=SE)
    assert statuses(res.check("Aspirin was noninferior to heparin.", record=False), "noninferiority") == ["check"]


# ------------------------------------------------------------------ assertions
def test_noninferior_assertion():
    plan = sw.declare(better="lower", contrast="aspirin minus heparin", ni_margin=0.75, ni_margin_source="p")
    for est, first, second in [(0.05, "supported", "supported"), (0.6, "not_established", "supported"),
                               (1.5, "contradicted", "supported")]:
        res = plan.analyze(estimate=est, se=0.16)
        assert res.verify(sw.Assertion("noninferior")).status == first
        assert res.verify(sw.Assertion("noninferior", direction="negative")).status == second
    assert sw.declare().analyze(estimate=1, se=1).verify({"kind": "noninferior"}).status == "to_verify"
    hedged = plan.analyze(estimate=0.05, se=0.16).verify(sw.Assertion("noninferior", polarity="hedged"))
    assert hedged.status == "contradicted"   # hedging on an established finding, as for other kinds


# ------------------------------------------------------------------ interval levels
def test_a_96_2_percent_interval_is_read_at_its_own_level():
    res = sw.declare(alpha=0.038).analyze(ci=(-0.27, 0.38), ci_level=0.962)
    lo, hi = res.evidence.zero_interval
    assert (lo, hi) == (pytest.approx(-0.27), pytest.approx(0.38))
    assert res.evidence.zero_level == pytest.approx(0.962)


# ------------------------------------------------------------------ in favour of
BP = sw.declare(sesoi=5, sesoi_source="x", units="mmHg", better="lower", outcome="systolic blood pressure",
                contrast="new drug minus standard drug").analyze(estimate=-1.9, se=0.66)


def test_in_favour_of_the_group_the_result_favours():
    out = BP.check("The difference was 1.9 mmHg in favour of the new drug (95% CI 0.6 to 3.2), "
                   "real but too small to matter.", record=False)
    assert out.level != "conflict"
    assert statuses(out, "range") == ["consistent"]
    assert statuses(out, "direction") == ["consistent"]


def test_in_favour_of_the_other_group_is_a_conflict():
    out = BP.check("The difference was 1.9 mmHg in favour of the standard drug (95% CI 0.6 to 3.2).", record=False)
    assert statuses(out, "direction") == ["conflict"]


def test_in_favour_of_an_unmatched_group_goes_to_review():
    out = BP.check("The difference was 1.9 mmHg in favour of treatment (95% CI 0.6 to 3.2).", record=False)
    assert out.level == "check"


def test_wrong_numbers_in_favour_are_still_caught():
    out = BP.check("The difference was 2.9 mmHg in favour of the new drug (95% CI 1.6 to 4.2).", record=False)
    assert statuses(out, "range") == ["conflict"]


def test_arm_matching():
    arms = contrast_arms("new drug minus standard drug")
    assert arm_in("the new drug", arms) == FIRST and arm_in("the standard drug", arms) == SECOND
    assert arm_in("treatment", arms) is None
    assert arm_in("A", contrast_arms("A minus B")) == FIRST
    assert contrast_arms("no contrast here") is None


# ------------------------------------------------------------------ other outcomes and subgroups
OS = sw.declare(outcome="overall survival", contrast="treatment A minus placebo",
                design="randomised").analyze(estimate=0.4, se=1.0)


def test_a_claim_about_another_outcome_is_not_judged_against_the_declared_one():
    out = OS.check("Treatment A significantly increased the R0 resection rate.", record=False)
    assert out.level == "check"
    assert statuses(out, "other-outcome") == ["check"]


def test_a_claim_about_the_declared_outcome_is_still_judged():
    out = OS.check("Treatment A significantly improved overall survival.", record=False)
    assert out.level == "conflict"
    out = OS.check("There was no difference in PFS, ORR and OS.", record=False)
    assert "conflict" in statuses(out, "no-effect")


def test_an_outcome_outside_the_vocabulary_is_not_scoped():
    res = sw.declare(outcome="radiation dermatitis", contrast="A minus placebo").analyze(estimate=0.3, se=1)
    out = res.check("Patients receiving A had significantly reduced acute skin toxicity.", record=False)
    assert out.level == "conflict"


def test_a_subgroup_claim_is_not_judged_against_the_whole_population():
    out = OS.check("Treatment A significantly improved survival in HER-2-positive patients.", record=False)
    assert out.level == "check"
    out = OS.check("Treatment A significantly improved survival in women with breast cancer.", record=False)
    assert out.level == "conflict"   # "in women" alone often describes the whole trial population


def test_statistics_in_brackets_stay_in_their_clause():
    res = sw.declare(outcome="complete response", contrast="A minus control").analyze(estimate=0.3, se=1)
    out = res.check("The three-year OS rates were not significantly different (25.6% vs. 31.8%; p=0.38).",
                    record=False)
    assert "conflict" not in statuses(out, "p-value")


# ------------------------------------------------------------------ ResultSet
def make(outcome, est, sub=None):
    return sw.declare(outcome=outcome, contrast="treatment A minus placebo", subgroup=sub).analyze(estimate=est, se=1)


def test_result_set_links_clauses_to_their_results():
    rs = sw.ResultSet([make("overall survival", 0.5), make("progression-free survival", 3.0),
                       make("overall survival", 4.0, "HER-2-positive patients")])
    cs = rs.check("Progression-free survival was significantly longer with treatment A than with placebo, "
                  "but overall survival was significantly longer as well. "
                  "Survival was significantly longer in HER-2-positive patients.")
    assert [c.result for c in cs] == ["progression-free survival", "overall survival",
                                      "overall survival (HER-2-positive patients)"]
    assert [c.link for c in cs] == ["named", "named", "named"]
    assert cs[1].check.level == "conflict"
    assert "significance" in [p.rule for p in cs[2].check.parts if p.status == "consistent"]
    assert "| Clause |" in rs.to_markdown(cs)
    assert cs[0].to_dict()["result"] == "progression-free survival"


def test_result_set_ambiguous_and_primary():
    rs = sw.ResultSet({"OS": make("overall survival", 0.5), "PFS": make("progression-free survival", 3.0)})
    ambiguous, primary = rs.check("Treatment A significantly improved survival. The drug was well tolerated.")
    assert ambiguous.link == "ambiguous" and ambiguous.result is None
    assert all(p.status == "check" for p in ambiguous.check.parts)
    assert primary.link == "primary" and primary.result == "OS"


def test_result_set_needs_outcomes():
    with pytest.raises(ValueError, match="outcome"):
        sw.ResultSet([sw.declare().analyze(estimate=1, se=1)])
    with pytest.raises(ValueError, match="same label"):
        sw.ResultSet([make("x", 1), make("x", 2)])


# ------------------------------------------------------------------ robustness against long inputs
def test_long_digit_runs_are_fast():
    import time
    t0 = time.perf_counter()
    OS.check("1" * 4000, record=False)
    assert time.perf_counter() - t0 < 5


def test_number_pattern_reads_the_same_strings():
    import re
    from statwarrant.claims import _NUM
    old = re.compile(r"-?\d*\.?\d+(?:e[+-]?\d+)?")
    new = re.compile(_NUM)
    for s in ["1", "12", "1.5", ".5", "-0.25", "3e-4", "1.", "10.25e+3", "-.5", "007"]:
        assert old.fullmatch(s) is not None or new.fullmatch(s) is None
        assert (old.fullmatch(s) is None) == (new.fullmatch(s) is None), s


def test_very_long_text_is_refused_with_a_reason():
    with pytest.raises(ValueError, match="split it into sentences"):
        OS.check("word " * 2000, record=False)
    with pytest.raises(TypeError):
        OS.check(None, record=False)
