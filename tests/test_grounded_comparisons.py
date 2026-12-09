import pytest

import statwarrant as sw


@pytest.mark.parametrize("template", [
    "Writing completion time was significantly {adj} with {first} than with {second}.",
    "Writing completion time was statistically significantly {adj} in {first} than in {second}.",
    "Writing completion time was significantly {adj} for {first} than for {second}.",
    "{first} had significantly {adj} writing completion time than {second}.",
])
@pytest.mark.parametrize("estimate,expected", [(-3, "consistent"), (0, "conflict"), (3, "conflict")])
@pytest.mark.parametrize("reverse", [False, True])
def test_fully_named_comparisons_use_the_correct_order(template, estimate, expected, reverse):
    result = sw.declare(outcome="writing completion time", contrast="AI access minus standard workflow",
                        better="lower").analyze(estimate=estimate, se=1)
    first, second = ("standard workflow", "AI access") if reverse else ("AI access", "standard workflow")
    text = template.format(adj="longer" if reverse else "shorter", first=first, second=second)
    parts = {p.rule: p.status for p in result.check(text).parts}
    assert parts["direction"] == parts["significance"] == expected


@pytest.mark.parametrize("text", [
    "Writing completion time was significantly shorter with AI access than with standard workflow after adjustment.",
    "Writing completion time was significantly shorter with AI access than with another workflow.",
    "Reading completion time was significantly shorter with AI access than with standard workflow.",
    "Writing completion time may be significantly shorter with AI access than with standard workflow.",
])
def test_incomplete_or_hedged_comparisons_are_not_bound(text):
    r = sw.declare(outcome="writing completion time", contrast="AI access minus standard workflow").analyze(
        estimate=-3, se=1)
    parts = [p for p in r.check(text).parts if p.rule in ("significance", "direction")]
    assert parts and all(p.status == "check" for p in parts)


@pytest.mark.parametrize("text", [
    "The interventions had exactly the same effect on weekly walking time.",
    "The interventions had identical effects on weekly walking time.",
    "The effects were exactly equal.",
])
def test_exact_equality_is_not_equivalence(text):
    r = sw.declare(outcome="weekly walking time", sesoi=30, sesoi_source="trial",
                   interval_policy="standard").analyze(ci=(-23.8, 29.4), ci_level=0.9)
    found = {p.rule: p for p in r.check(text).parts}
    assert found["exact-equality"].status == "conflict"
    assert "not established to be exactly zero" in found["exact-equality"].reason
    assert "equivalence" not in found


@pytest.mark.parametrize("text", [
    "The interventions did not have exactly the same effect.",
    "The interventions may have exactly the same effect.",
])
def test_negated_or_hedged_exact_equality_goes_to_review(text):
    r = sw.declare().analyze(estimate=0, se=1)
    assert [p.status for p in r.check(text).parts if p.rule == "exact-equality"] == ["check"]


def test_practical_equivalence_and_numeric_equality_are_separate():
    r = sw.declare(sesoi=5, sesoi_source="design margin").analyze(estimate=0, se=1)
    assert [(p.rule, p.status) for p in r.check("The effects were practically equivalent.").parts] == [
        ("equivalence", "consistent")
    ]
    assert all(p.rule != "exact-equality" for p in r.check("The sample mean was exactly equal to 3.").parts)
