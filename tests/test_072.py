"""0.7.2: problems found by the second independent held-out test (evaluation/independent_heldout/round2/)."""
import statwarrant as sw


def _r(contrast, ci, better="lower", margin=10.0, outcome="cure at day 15", alpha=0.05, scope=None, level=None):
    p = sw.declare(units="percentage points", better=better, outcome=outcome, contrast=contrast, alpha=alpha,
                   ni_margin=margin, ni_margin_source="prespecified", scope=scope)
    return p.analyze(ci=ci, ci_level=level) if level else p.analyze(ci=ci)


def _ni(res, text):
    return dict((p.rule, p.status) for p in res.check(text, record=False).parts).get("noninferiority")


def test_timing_phrase_outside_the_outcome_is_not_bound():
    r = _r("tolvaptan minus placebo", (-1.0, 1.0), outcome="all-cause mortality", margin=2.0)
    assert _ni(r, "In the first few days of treatment, tolvaptan was noninferior to placebo for all-cause mortality.") == "check"
    assert _ni(r, "Tolvaptan at 6 months was noninferior to placebo for all-cause mortality.") == "check"
    assert _ni(r, "Tolvaptan was noninferior to placebo for all-cause mortality.") == "consistent"


def test_same_time_point_written_the_other_way_round_binds():
    r = _r("drug a minus drug b", (-6.7, 1.5), better="higher", outcome="HIV-1 RNA below 50 copies per mL at week 48")
    assert _ni(r, "Drug A was noninferior to drug B for HIV-1 RNA below 50 copies per mL at 48 weeks.") == "consistent"


def test_scope_needs_more_than_one_shared_word():
    r = _r("ximelagatran minus warfarin", (-1.4, 0.1), margin=2.0, outcome="stroke or systemic embolism",
           scope="patients with non-valvular atrial fibrillation and one or more stroke risk factors")
    assert _ni(r, "Among patients with previous stroke or transient ischaemic attack, ximelagatran was noninferior to warfarin.") == "check"
    assert _ni(r, "Among patients with atrial fibrillation and stroke risk factors, ximelagatran was noninferior to warfarin.") == "consistent"


def test_group_number_written_before_the_drug_name_is_read_correctly():
    r = _r("0.2 mg/kg remimazolam minus 1.5 mg/kg propofol", (-2.2, 0.7), better="higher", margin=5.0,
           outcome="success rate of sedation", alpha=0.025, level=0.975)
    assert _ni(r, "0.2 mg/kg remimazolam met the noninferiority criterion against 1.5 mg/kg propofol.") == "consistent"
    assert _ni(r, "1.5 mg/kg remimazolam was noninferior to 1.5 mg/kg propofol.") == "check"


def test_group_without_a_distinctive_word():
    r = _r("discontinuing beta-lactam treatment after 3 days minus 8 days of beta-lactam treatment", (-0.38, 20.04),
           better="higher")
    assert _ni(r, "Discontinuing beta-lactam treatment after 3 days was noninferior to 8 days of beta-lactam treatment.") == "consistent"
    assert _ni(r, "Discontinuing beta-lactam treatment after 8 days was noninferior to 8 days of beta-lactam treatment.") == "check"


def test_decimal_point_does_not_end_a_negated_claim():
    r = _r("0.15 mg/kg remimazolam minus 1.5 mg/kg propofol", (-14.0, -8.0), better="higher", margin=5.0,
           outcome="success rate of sedation", alpha=0.025, level=0.975)
    assert _ni(r, "Noninferiority of 0.15 mg/kg remimazolam to 1.5 mg/kg propofol was not established.") == "consistent"


def test_numbers_in_names_and_in_the_declared_outcome_are_not_results():
    r = _r("drug a minus drug b", (-6.7, 1.5), better="higher", outcome="HIV-1 RNA of less than 50 copies per mL")
    parts = dict((p.rule, p.status) for p in r.check(
        "Drug A was noninferior to drug B in adults with HIV-1 for HIV-1 RNA of less than 50 copies per mL.",
        record=False).parts)
    assert "unverified-number" not in parts
