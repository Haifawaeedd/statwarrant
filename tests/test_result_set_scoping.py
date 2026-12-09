"""Regression tests for outcome and population routing before adjudication."""
import pytest

import statwarrant as sw


def make(outcome, estimate, subgroup=None):
    return sw.declare(
        outcome=outcome, contrast="treatment A minus placebo", subgroup=subgroup
    ).analyze(estimate=estimate, se=1)


@pytest.fixture
def results():
    return sw.ResultSet({
        "OS": make("overall survival", 0.5),
        "PFS": make("progression-free survival", 3.0),
        "OS positive": make("overall survival", 4.0, "HER-2-positive patients"),
    })


@pytest.mark.parametrize("sentence", [
    "Overall survival was significantly longer in HER-2-negative patients.",
    "Progression-free survival was significantly longer in HER-2-positive patients.",
    "Objective response rate improved significantly in HER-2-positive patients.",
    "Overall survival and objective response rate improved significantly.",
])
def test_explicit_scope_without_one_matching_result_only_gets_review(results, sentence):
    check, = results.check(sentence)
    assert (check.result, check.link, check.check.level) == (None, "unmatched", "check")
    part, = check.check.parts
    assert (part.rule, part.status) == ("result-link", "check")


@pytest.mark.parametrize("punctuation", [",", ";"])
def test_parenthetical_statistics_stay_bound_to_their_outcome(results, punctuation):
    sentence = f"Progression-free survival improved ([HR 0.75]{punctuation} p=0.003)."
    check, = results.check(sentence)
    assert (check.result, check.link) == ("PFS", "named")
    assert any(p.rule == "p-value" and p.status == "consistent" for p in check.check.parts)


def test_top_level_semicolon_still_separates_outcomes(results):
    checks = results.check("PFS was significant; overall survival was significant.")
    assert [c.result for c in checks] == ["PFS", "OS"]


def test_explicit_subgroup_and_endpoint_can_link_together(results):
    check, = results.check("Overall survival was significantly longer in HER-2-positive patients.")
    assert (check.result, check.link) == ("OS positive", "named")
    assert any(p.rule == "significance" and p.status == "consistent" for p in check.check.parts)


def test_an_unqualified_claim_never_falls_back_to_a_subgroup():
    results = sw.ResultSet([make("overall survival", 4, "HER-2-positive patients")])
    check, = results.check("The drug was well tolerated.")
    assert (check.result, check.link, check.check.level) == (None, "unmatched", "check")


def test_nonbreaking_hyphens_do_not_change_routing(results):
    check, = results.check("Overall survival was significantly longer in HER‑2‑positive patients.")
    assert (check.result, check.link) == ("OS positive", "named")
