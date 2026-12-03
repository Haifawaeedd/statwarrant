"""A displayed CI is not an exact copy of the original analysis."""
import pytest
from scipy.stats import chi2_contingency, norm

import statwarrant as sw


def p_part(r, text):
    parts = [p for p in r.check(text, record=False).parts if p.rule == "p-value"]
    assert len(parts) == 1, text
    return parts[0]


@pytest.mark.parametrize(("ci","as_printed"), [((1,37),"0.043"), ((6,56),"0.018")])
def test_published_smoking_trial_ci_only_does_not_claim_numerical_conflict(ci, as_printed):
    # PMC1871574, reported between-group risk difference in percentage points.
    r = sw.declare(units="percentage points").analyze(ci=ci)
    assert r.evidence.differs_from_zero
    part = p_part(r, f"The zero test gave p = {as_printed}.")
    assert part.status == "check"
    assert "Wald" in part.reason and "original" in part.reason


def test_six_month_value_independently_reproduces_to_printed_precision():
    published_counts = [[14, 16], [5, 27]]
    reported_like = chi2_contingency(published_counts, correction=True).pvalue
    assert f"{reported_like:.3f}" == "0.018"
    estimate_from_ci = sw.declare().analyze(ci=(6,56)).evidence.p_zero
    assert f"{estimate_from_ci:.3f}" == "0.015"


@pytest.mark.parametrize(("ci","literal","expected"), [
    ((6,56), ".015", "consistent"),
    ((6,56), ".90", "conflict"),
    ((-12,16), ".002", "conflict"),
    ((-12,16), ".4", "check"),
    ((6,56), ".05", "check"),
    ((-12,16), ".05", "check"),
    ((6,56), "0", "conflict"),
    ((6,56), "1.2", "conflict"),
])
def test_ci_only_point_statement_boundaries(ci,literal,expected):
    r = sw.declare().analyze(ci=ci)
    assert p_part(r, f"The zero test gave p = {literal}.").status == expected


def test_opposite_wald_decision_explains_its_assumption():
    r = sw.declare().analyze(ci=(6,56))
    part = p_part(r,"p = .40")
    assert part.status == "conflict"
    assert "Wald" in part.reason and "alpha" in part.reason


def test_alpha_is_declared_not_hardcoded():
    # p approximately .02 from a 95% CI but nonsignificant for alpha .01.
    r = sw.declare(alpha=.01).analyze(ci=(.155,1.845))
    assert p_part(r, "p = .04").status == "check"
    assert p_part(r, "p = .004").status == "conflict"


def test_ratio_intervals_get_the_same_provenance_treatment():
    r = sw.declare().analyze(ci=(1.03,1.97), ratio=True)
    assert r.evidence.differs_from_zero
    assert p_part(r, "p = .04").status == "check"


def test_df_and_supplied_rounded_estimate_do_not_make_p_exact():
    r = sw.declare().analyze(estimate=31,ci=(6,56),df=60)
    assert p_part(r, "p = .021").status == "check"


def test_independent_estimate_and_se_keep_exact_p_mismatch():
    r = sw.declare().analyze(estimate=31, se=25/norm.ppf(.975))
    assert p_part(r,"p = .018").status == "conflict"


def test_inequality_and_other_named_test_behavior_stays_strict():
    r = sw.declare(sesoi=3, sesoi_source="test protocol").analyze(ci=(6,56))
    assert p_part(r,"p < .0001").status == "conflict"
    assert p_part(r,"For equivalence, p = .80").status == "conflict"
