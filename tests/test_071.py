"""0.7.1: wording from real non-inferiority trial reports.

Each case comes from a failure found by running 0.7.0 on published trial abstracts
(PREVENT CLOT, BALANCE, Yahav 2019, APPAC, ACOSOG Z6051, ALaCaRT and others).
"""
import math

import pytest
from scipy.stats import norm

import statwarrant as sw
from statwarrant.noninferiority import FIRST, SECOND, arm_in, contrast_arms


def plan(contrast, better="higher", margin=6.0, alpha=0.10, outcome="successful resection", scope=None):
    return sw.declare(units="percentage points", better=better, outcome=outcome, contrast=contrast,
                      alpha=alpha, ni_margin=margin, ni_margin_source="the trial's prespecified margin",
                      scope=scope)


def one_sided_se(est, bound):
    return abs(est - bound) / norm.ppf(0.95)


ACOSOG = plan("laparoscopic resection minus open resection").analyze(
    estimate=-5.3, se=one_sided_se(-5.3, -10.8))                       # NI not shown, inconclusive
ALACART = plan("laparoscopic surgery minus open surgery", margin=8.0, scope="patients with T1-T3 rectal tumors").analyze(
    estimate=-7.0, se=one_sided_se(-7.0, -12.4))                       # NI not shown, worse than zero
YAHAV = plan("7-day course minus 14-day course", better="lower", margin=10.0, alpha=0.05,
             outcome="90-day composite failure", scope="hospitalized patients with gram-negative bacteremia"
             ).analyze(ci=(-10.5, 5.3))
BALANCE = plan("7-day treatment minus 14-day treatment", better="lower", margin=4.0, alpha=0.043,
               outcome="death at 90 days", scope="hospitalized patients with bloodstream infection"
               ).analyze(ci=(-4.0, 0.8), ci_level=0.957)


def rules(out):
    return {(p.rule, p.status) for p in out.parts}


def level(out):
    if any(p.status == "conflict" for p in out.parts):
        return "conflict"
    return "review" if any(p.status == "check" for p in out.parts) else "consistent"


# ------------------------------------------------------------------ labels are not claims
@pytest.mark.parametrize("text", [
    "In patients hospitalized with gram-negative bacteremia achieving clinical stability before day 7, "
    "an antibiotic course of 7 days was noninferior to 14 days.",
    "In patients with gram negative bacteremia, an antibiotic course of 7 days was noninferior to 14 days.",
])
def test_gram_negative_is_a_label_not_a_direction(text):
    assert level(YAHAV.check(text, record=False)) == "consistent"


def test_compound_direction_words_are_labels():
    res = sw.declare(contrast="A minus B").analyze(estimate=0.2, se=1.0)
    for text in ("Patients with lower-limb fractures were enrolled.", "The higher-dose arm was stopped early.",
                 "Women with HER2-negative tumours were included."):
        assert not any(p.rule == "direction" for p in res.check(text, record=False).parts), text


def test_a_real_direction_word_is_still_read():
    res = sw.declare(contrast="A minus B").analyze(estimate=0.2, se=1.0)
    assert level(res.check("A significantly lowered the score compared with B.", record=False)) == "conflict"


# ------------------------------------------------------------------ negated non-inferiority claims
@pytest.mark.parametrize("res,text", [
    (ALACART, "Among patients with T1-T3 rectal tumors, noninferiority of laparoscopic surgery compared with "
              "open surgery for successful resection was not established."),
    (ACOSOG, "Two recent randomized clinical trials failed to show that laparoscopy was noninferior to open "
             "surgery in a composite score of immediate oncologic outcomes."),
    (ACOSOG, "Laparoscopic resection was not shown to be noninferior to open resection."),
])
def test_correct_negated_claims_are_consistent(res, text):
    out = res.check(text, record=False)
    assert ("noninferiority", "consistent") in rules(out), out.parts
    assert level(out) != "conflict"


def test_a_false_negated_claim_is_a_conflict():
    out = YAHAV.check("A 7-day course was not shown to be noninferior to a 14-day course.", record=False)
    assert ("noninferiority", "conflict") in rules(out)


# ------------------------------------------------------------------ superior / inferior
def test_inferior_is_a_conflict_when_the_result_is_inconclusive():
    # the misreading counted by Acuna et al. (JAMA Surg 2018) in 20 of 71 citing articles
    out = ACOSOG.check("Laparoscopic resection was inferior to open resection.", record=False)
    assert ("superior-inferior", "conflict") in rules(out)


def test_inferior_goes_to_review_when_worse_but_within_the_margin():
    out = ALACART.check("Laparoscopic surgery was inferior to open surgery.", record=False)
    assert ("superior-inferior", "check") in rules(out)


def test_superior_needs_a_difference_in_that_direction():
    aristotle = sw.declare(units="log hazard ratio", better="lower", outcome="stroke or systemic embolism",
                           contrast="apixaban minus warfarin", ni_margin=math.log(1.38),
                           ni_margin_source="protocol").analyze(ci=(0.66, 0.95), ratio=True)
    assert ("superior-inferior", "consistent") in rules(
        aristotle.check("Apixaban was superior to warfarin in preventing stroke.", record=False))
    assert ("superior-inferior", "conflict") in rules(
        aristotle.check("Warfarin was superior to apixaban in preventing stroke.", record=False))
    assert ("superior-inferior", "conflict") in rules(
        BALANCE.check("Seven days of treatment was superior to 14 days.", record=False))


def test_superior_without_a_contrast_or_with_hedges_goes_to_review():
    bare = sw.declare().analyze(estimate=3, se=1)
    assert ("superior-inferior", "check") in rules(bare.check("The new drug was superior to placebo.", record=False))
    assert ("superior-inferior", "check") in rules(
        ACOSOG.check("Open resection may be superior to laparoscopic resection.", record=False))


# ------------------------------------------------------------------ group names with numbers
def test_numbered_groups_are_matched():
    arms = contrast_arms("7-day treatment minus 14-day treatment")
    assert arm_in("treatment for 7 days", arms) == FIRST
    assert arm_in("treatment for fourteen days", arms) == SECOND
    out = BALANCE.check("Among hospitalized patients with bloodstream infection, antibiotic treatment for 7 days "
                        "was noninferior to treatment for 14 days.", record=False)
    assert level(out) == "consistent", out.parts


def test_word_forms_of_a_group_name_are_matched():
    arms = contrast_arms("laparoscopic resection minus open resection")
    assert arm_in("laparoscopy", arms) == FIRST
    assert arm_in("open surgery", arms) == SECOND


# ------------------------------------------------------------------ other phrasing
def test_the_population_is_not_another_outcome():
    out = BALANCE.check("Among hospitalized patients with bloodstream infection, mortality did not differ.",
                        record=False)
    assert not any(p.rule == "other-outcome" for p in out.parts)


def test_important_to_realize_is_not_an_importance_claim():
    out = ACOSOG.check("However, it is important to realize that failure to show non-inferiority cannot be used "
                       "to imply inferiority.", record=False)
    assert not any(p.rule == "importance" for p in out.parts)


def test_the_margin_restated_is_consistent():
    appac = plan("antibiotic therapy minus appendectomy", margin=24.0).analyze(
        estimate=-27.0, se=one_sided_se(-27.0, -31.6))
    out = appac.check("Given the prespecified noninferiority margin of 24%, we were unable to demonstrate "
                      "noninferiority of antibiotic treatment relative to surgery.", record=False)
    assert level(out) == "consistent", out.parts
    out = appac.check("The noninferiority margin of 15% was not met.", record=False)
    assert ("percentage", "check") in rules(out)


# Found by the second held-out set (heldout2.py); after these fixes that set is development data.
def _ni(contrast, ci, better="lower", margin=6.6, outcome="unfavorable outcome"):
    import statwarrant as sw
    p = sw.declare(units="percentage points", better=better, outcome=outcome, contrast=contrast,
                   alpha=0.05, ni_margin=margin, ni_margin_source="prespecified")
    return p.analyze(ci=ci)


def _level(res, text):
    c = res.check(text, record=False)
    return ("conflict" if any(p.status == "conflict" for p in c.parts) else
            "review" if any(p.status == "check" for p in c.parts) else "consistent")


def test_negation_inside_a_group_name_is_not_a_negation():
    r = _ni("rifapentine without moxifloxacin minus control", (1.2, 7.7))
    assert _level(r, "Rifapentine without moxifloxacin was noninferior to the control.") == "conflict"
    assert _level(r, "Rifapentine without moxifloxacin was not shown to be noninferior to the control.") == "consistent"


def test_without_far_from_the_claim_does_not_negate_it():
    r = _ni("rifapentine without moxifloxacin minus control", (1.2, 7.7))
    c = r.check("Without moxifloxacin, rifapentine was noninferior.", record=False)
    assert not any(p.rule == "noninferiority" and p.status == "consistent" for p in c.parts)


def test_verb_comparison_with_hyphenated_outcome_and_time_qualifier():
    r = _ni("minimally invasive surgery minus open surgery", (-16.4, -4.7), better="higher", margin=7.2,
            outcome="disease-free survival at 4.5 years")
    assert _level(r, "Minimally invasive surgery improved disease-free survival compared with open surgery.") == "conflict"
    assert _level(r, "Minimally invasive surgery reduced disease-free survival compared with open surgery.") == "consistent"
    assert _level(r, "Open surgery improved disease-free survival compared with minimally invasive surgery.") == "consistent"
    assert _level(r, "Disease-free survival was lower with minimally invasive surgery than with open surgery.") == "consistent"


# Numeric group labels are matched with their unit (reported before the 0.7.1 release).
def _dose(ci):
    import statwarrant as sw
    p = sw.declare(units="percentage points", better="lower", outcome="treatment failure",
                   contrast="35 mg/kg minus 70 mg/kg", alpha=0.05, ni_margin=10, ni_margin_source="prespecified")
    return p.analyze(ci=ci)


def _parts(res, text):
    return dict((p.rule, p.status) for p in res.check(text, record=False).parts)


def test_numeric_label_with_the_declared_unit_is_matched():
    from statwarrant.noninferiority import arm_in, FIRST, SECOND
    arms = ("35 mg/kg", "70 mg/kg")
    assert arm_in("35 mg/kg was noninferior", arms) == FIRST
    assert arm_in("the 70 mg/kg dose", arms) == SECOND
    assert _parts(_dose((-2, 5)), "35 mg/kg was noninferior to 70 mg/kg.") == {"noninferiority": "consistent"}
    assert _parts(_dose((-2, 12)), "35 mg/kg was noninferior to 70 mg/kg.")["noninferiority"] == "conflict"


def test_numeric_label_with_another_unit_goes_to_review():
    from statwarrant.noninferiority import arm_in
    arms = ("35 mg/kg", "70 mg/kg")
    for text in ("35 days was noninferior to 70 days.", "35 mg was noninferior to 70 mg."):
        assert arm_in(text, arms) is None
        for ci in ((-2, 5), (-2, 12)):
            parts = _parts(_dose(ci), text)
            assert parts["noninferiority"] == "check"
            assert parts.get("unverified-number") == "check"
    r = _dose((-2, 5))
    assert _parts(r, "35 days was superior to 70 days.")["superior-inferior"] == "check"


def test_numeric_labels_ranges_and_number_words():
    from statwarrant.noninferiority import numeric_labels, arm_in, FIRST
    assert numeric_labels("35 to 50 mg/kg per day") == {(35.0, 50.0, "mg/kg/day")}
    assert numeric_labels("seven days") == {(7.0, 7.0, "day")} == numeric_labels("7-day treatment")
    assert arm_in("Seven days of treatment was noninferior", ("7-day treatment", "14-day treatment")) == FIRST


# Evidence-binding probes from an independent audit of the PR #23 head (a74444c): the claim must
# name the declared groups and outcome before it is judged.
def _capit():
    import statwarrant as sw
    p = sw.declare(units="percentage points", better="lower", outcome="antibiotic re-treatment within 28 days",
                   contrast="35 to 50 mg/kg per day minus 70 to 90 mg/kg per day", alpha=0.10, ni_margin=8.0,
                   ni_margin_source="the trial's prespecified margin")
    return p.analyze(estimate=0.2, se=(4.0 - 0.2) / 1.6448536)


def test_point_dose_is_not_a_range_defined_group():
    assert _parts(_capit(), "35 mg/kg per day was noninferior to 70 mg/kg per day.")["noninferiority"] == "check"


def test_per_day_is_part_of_the_unit():
    for ci in ((-2, 5), (-2, 12)):
        assert _parts(_dose(ci), "35 mg/kg per day was noninferior to 70 mg/kg per day.")["noninferiority"] == "check"
    from statwarrant.noninferiority import numeric_labels
    assert numeric_labels("35 mg/kg per day") == numeric_labels("35 mg/kg/day") == numeric_labels("35 mg/kg daily")


def test_claim_about_another_outcome_is_not_judged():
    parts = _parts(_capit(), "35 to 50 mg/kg per day was noninferior to 70 to 90 mg/kg per day for mortality.")
    assert parts["noninferiority"] == "check"
    # the declared outcome named in other words still counts
    parts = _parts(_capit(), "35 to 50 mg/kg per day was noninferior to 70 to 90 mg/kg per day for antibiotic re-treatment.")
    assert parts["noninferiority"] == "consistent"


def test_authors_conclusion_with_range_defined_groups_is_consistent():
    text = ("Further outpatient treatment with oral amoxicillin at a dose of 35 to 50 mg/kg per day was "
            "noninferior to a dose of 70 to 90 mg/kg per day.")
    assert _parts(_capit(), text) == {"noninferiority": "consistent"}


def test_outcome_named_in_other_words_goes_to_review():
    # The declared outcome is "successful resection"; the authors call it "pathologic outcomes".
    # The words share nothing, so the claim is not bound to the declared result: review, not a verdict.
    text = ("Among patients with stage II or III rectal cancer, the use of laparoscopic resection compared with "
            "open resection failed to meet the criterion for noninferiority for pathologic outcomes.")
    assert _parts(ACOSOG, text)["noninferiority"] == "check"


# Found by the binding pilot (evaluation/binding_pilot); development data from then on.
def test_fronted_comparator_names_the_subject_after_the_comma():
    r = _ni("rifapentine without moxifloxacin minus control", (1.2, 7.7))
    assert _level(r, "Compared with control, rifapentine without moxifloxacin was noninferior.") == "conflict"


def test_another_time_point_of_the_declared_outcome_is_not_judged():
    import statwarrant as sw
    p = sw.declare(units="percentage points", better="lower", outcome="90-day composite failure",
                   contrast="7-day course minus 14-day course", alpha=0.05, ni_margin=10, ni_margin_source="x")
    r = p.analyze(ci=(-10.5, 5.3))
    assert _parts(r, "7-day course was noninferior to 14-day course for 180-day composite failure.")["noninferiority"] == "check"
    assert _parts(r, "7-day course was noninferior to 14-day course for 90-day composite failure.") == {"noninferiority": "consistent"}


def test_all_cause_is_a_term_not_a_generalization():
    import statwarrant as sw
    p = sw.declare(units="log hazard ratio", better="lower", outcome="primary composite outcome",
                   contrast="oral treatment minus intravenous treatment", alpha=0.05, ni_margin=0.3, ni_margin_source="x")
    r = p.analyze(ci=(0.7, 1.1), ratio=True)
    parts = _parts(r, "Oral treatment was noninferior to intravenous treatment for all-cause mortality.")
    assert parts.get("generalization") is None
    assert parts["noninferiority"] == "check"   # a generic declared outcome cannot be tied to "mortality"


def test_group_label_is_not_a_time_point_of_the_outcome():
    import statwarrant as sw
    p = sw.declare(units="percentage points", better="lower", outcome="antibiotic re-treatment within 28 days",
                   contrast="3-day treatment minus 7-day treatment", alpha=0.10, ni_margin=8, ni_margin_source="x")
    r = p.analyze(estimate=0.1, se=(3.9 - 0.1) / 1.6448536)
    text = "3 days was noninferior to 7 days with regard to the need for later antibiotic re-treatment."
    assert _parts(r, text) == {"noninferiority": "consistent"}


def test_group_name_words_do_not_bind_another_outcome():
    import statwarrant as sw
    p = sw.declare(units="percentage points", better="lower", outcome="antibiotic re-treatment within 28 days",
                   contrast="3-day treatment minus 7-day treatment", alpha=0.10, ni_margin=8, ni_margin_source="x")
    r = p.analyze(estimate=0.1, se=(3.9 - 0.1) / 1.6448536)
    assert _parts(r, "3-day treatment was noninferior to 7-day treatment for all-cause mortality.")["noninferiority"] == "check"


# Found by the second binding pilot (pilot2.py); development data from then on.
def test_met_the_criterion_for_noninferiority_is_a_claim():
    assert _level(ACOSOG, "Laparoscopic resection met the criterion for noninferiority compared with open resection.") == "conflict"
    r = _ni("rifapentine without moxifloxacin minus control", (1.2, 7.7))
    assert _level(r, "Rifapentine without moxifloxacin met the criterion for noninferiority compared with control.") == "conflict"
    assert _parts(_dose((-2, 5)), "P<0.001 for noninferiority.").get("noninferiority") == "consistent"



# From the independent held-out test (heldout_independent_test.py, frozen bf46151f..., run on b388256);
# development data from then on.
def test_population_in_a_comparison_claim_needs_a_declared_scope():
    text = "Among patients with cellulitis, 7-day course was noninferior to 14-day course."
    no_scope = plan("7-day course minus 14-day course", better="lower", margin=10.0, alpha=0.05,
                    outcome="90-day composite failure").analyze(ci=(-10.5, 5.3))
    assert dict((p.rule, p.status) for p in no_scope.check(text, record=False).parts)["noninferiority"] == "check"
    assert dict((p.rule, p.status) for p in YAHAV.check(text, record=False).parts)["noninferiority"] == "check"
    ok = "In patients with gram-negative bacteremia, a 7-day course was noninferior to a 14-day course."
    assert level(YAHAV.check(ok, record=False)) == "consistent"


def test_one_groups_number_next_to_the_other_group_is_not_bound():
    r = plan("tedizolid 200 mg once daily for 6 days minus linezolid 600 mg twice daily for 10 days",
             margin=10.0, alpha=0.05, outcome="early clinical response at 48-72 h").analyze(ci=(-3.0, 8.2))
    bad = "Tedizolid 200 mg once daily for 10 days was noninferior to linezolid 600 mg twice daily for 10 days."
    assert dict((p.rule, p.status) for p in r.check(bad, record=False).parts)["noninferiority"] == "check"
    good = "Linezolid 600 mg twice daily for 10 days was noninferior to tedizolid 200 mg once daily for 6 days."
    assert dict((p.rule, p.status) for p in r.check(good, record=False).parts)["noninferiority"] == "consistent"


def test_time_point_or_timing_word_absent_from_the_declared_outcome_is_not_bound():
    r = plan("apixaban minus conventional therapy", better="lower", margin=3.5, alpha=0.05,
             outcome="recurrent venous thromboembolism").analyze(ci=(-1.3, 0.4))
    for text in ("Apixaban was noninferior to conventional therapy for recurrent venous thromboembolism at 12 months.",
                 "Apixaban was noninferior to conventional therapy for late recurrent venous thromboembolism."):
        assert dict((p.rule, p.status) for p in r.check(text, record=False).parts)["noninferiority"] == "check"


def test_ratio_scale_number_against_a_difference_result_is_not_checked():
    r = plan("6 weeks minus 12 weeks", margin=10.0, alpha=0.05, outcome="clinical cure at 1 year").analyze(
        estimate=0.05, se=3.2)
    parts = dict((p.rule, p.status) for p in r.check("The difference was 0.05 relative risk.", record=False).parts)
    assert parts.get("reported-number") == "check"


def test_indication_is_not_an_outcome_and_word_forms_bind():
    r = plan("rivaroxaban minus standard therapy", better="lower", margin=0.69, alpha=0.05,
             outcome="symptomatic recurrent venous thromboembolism").analyze(ci=(-0.29, 0.52))
    text = "Rivaroxaban was noninferior to standard therapy for the initial and long-term treatment of pulmonary embolism."
    assert dict((p.rule, p.status) for p in r.check(text, record=False).parts)["noninferiority"] == "consistent"
    r2 = plan("6 weeks minus 12 weeks", margin=10.0, alpha=0.05, outcome="clinical cure at 1 year").analyze(ci=(-6.2, 6.3))
    text2 = "6 weeks was noninferior to 12 weeks with respect to the proportion of patients cured at 1 year."
    assert dict((p.rule, p.status) for p in r2.check(text2, record=False).parts)["noninferiority"] == "consistent"
