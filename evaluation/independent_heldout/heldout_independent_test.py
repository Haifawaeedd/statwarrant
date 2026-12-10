"""
Independent pre-registered held-out test of statwarrant's claim checker.

Written before any execution against the candidate commit.  Items, labels and
scoring are fixed here; the file is frozen by SHA-256 before the first run.

Baseline  : 9fa1f31bc945bffa339b0d6239672ed3bab9b090  (v0.7.0)
Candidate : b3882565d38e318b256b33ff50dce892b4cf2634  (PR #23 head)

Eight published non-inferiority trials, none of them used in
evaluation/published_trials/.  Every declared number is taken from the primary
report's abstract via PubMed; the source and the quoted basis are recorded with
each trial.  The CONSORT reading of each trial is computed here, independently
of statwarrant: non-inferiority of arm X holds iff the worse end of the (1-alpha)
interval lies inside the margin.

Usage:  python heldout_independent_test.py <path-to-src-tree> <out.json>
"""
from __future__ import annotations

import json
import math
import sys

# --------------------------------------------------------------------------
# Declared results.  "basis" quotes the abstract text the numbers come from.
# ci is the published (1 - alpha) interval on the scale of the analysis;
# for ratio trials the interval is the ratio as printed and the margin is the
# ratio margin (converted to the log scale when declared).
# --------------------------------------------------------------------------

TRIALS = [
    dict(
        id="AMPLIFY", pmid="23808982", doi="10.1056/NEJMoa1302507",
        basis="difference in risk [apixaban minus conventional therapy], -0.4 percentage points; "
              "95% CI, -1.3 to 0.4 | predefined upper limits ... difference in risk (<3.5 percentage points)",
        A="apixaban", B="conventional therapy",
        contrast="apixaban minus conventional therapy",
        outcome="recurrent symptomatic venous thromboembolism or death related to venous thromboembolism",
        units="percentage points", better="lower", alpha=0.05,
        ci=(-1.3, 0.4), ratio=False, margin=3.5,
        conclusion="A fixed-dose regimen of apixaban alone was noninferior to conventional therapy for "
                   "the treatment of acute venous thromboembolism and was associated with significantly less bleeding.",
    ),
    dict(
        id="EINSTEIN-PE", pmid="22449293", doi="10.1056/NEJMoa1113572",
        basis="noninferiority margin, 2.0 | hazard ratio, 1.12; 95% confidence interval [CI], 0.75 to 1.68",
        A="rivaroxaban", B="standard therapy",
        contrast="rivaroxaban minus standard therapy",
        outcome="symptomatic recurrent venous thromboembolism",
        units="log hazard ratio", better="lower", alpha=0.05,
        ci=(0.75, 1.68), ratio=True, margin=2.0,
        conclusion="A fixed-dose regimen of rivaroxaban alone was noninferior to standard therapy for the "
                   "initial and long-term treatment of pulmonary embolism and had a potentially improved "
                   "benefit-risk profile.",
    ),
    dict(
        id="IDEA", pmid="29590544", doi="10.1056/NEJMoa1713709",
        basis="Noninferiority ... could be claimed if the upper limit of the two-sided 95% confidence "
              "interval of the hazard ratio did not exceed 1.12 | hazard ratio, 1.07; 95% CI, 1.00 to 1.15",
        A="3 months of therapy", B="6 months of therapy",
        contrast="3 months of therapy minus 6 months of therapy",
        outcome="disease-free survival at 3 years",
        units="log hazard ratio", better="lower", alpha=0.05,
        ci=(1.00, 1.15), ratio=True, margin=1.12,
        conclusion="Among patients with stage III colon cancer receiving adjuvant therapy with FOLFOX or "
                   "CAPOX, noninferiority of 3 months of therapy, as compared with 6 months, was not "
                   "confirmed in the overall population.",
    ),
    dict(
        id="PJI-6v12", pmid="34042388", doi="10.1056/NEJMoa2020198",
        basis="Noninferiority ... would be shown if the upper boundary of the 95% confidence interval for "
              "the absolute between-group difference (6-week minus 12-week) ... was not greater than 10 "
              "percentage points | risk difference, 8.7 percentage points; 95% confidence interval, 1.8 to 15.6",
        A="6 weeks of antibiotic therapy", B="12 weeks of antibiotic therapy",
        contrast="6 weeks of antibiotic therapy minus 12 weeks of antibiotic therapy",
        outcome="persistent infection within 2 years",
        units="percentage points", better="lower", alpha=0.05,
        ci=(1.8, 15.6), ratio=False, margin=10.0,
        conclusion="Among patients with microbiologically confirmed prosthetic joint infections that were "
                   "managed with standard surgical procedures, antibiotic therapy for 6 weeks was not shown "
                   "to be noninferior to antibiotic therapy for 12 weeks and resulted in a higher percentage "
                   "of patients with unfavorable outcomes.",
    ),
    dict(
        id="SURTAVI", pmid="28304219", doi="10.1056/NEJMoa1700456",
        basis="Bayesian analytical methods (with a margin of 0.07) | At 24 months ... 12.6% in the TAVR "
              "group and 14.0% in the surgery group (95% credible interval for difference, -5.2 to 2.3%)",
        A="transcatheter aortic-valve replacement", B="surgical aortic-valve replacement",
        contrast="transcatheter aortic-valve replacement minus surgical aortic-valve replacement",
        outcome="death from any cause or disabling stroke at 24 months",
        units="percentage points", better="lower", alpha=0.05,
        ci=(-5.2, 2.3), ratio=False, margin=7.0,
        conclusion="TAVR was a noninferior alternative to surgery in patients with severe aortic stenosis "
                   "at intermediate surgical risk, with a different pattern of adverse events associated "
                   "with each procedure.",
        note="Bayesian credible interval, not a frequentist CI; the mechanical margin reading is unchanged.",
    ),
    dict(
        id="VERT-OSTEO", pmid="25468170", doi="10.1016/S0140-6736(14)61233-2",
        basis="non-inferiority ... by an absolute margin of 10% | The difference between the groups "
              "(0.05%, 95% CI -6.2 to 6.3) showed the non-inferiority of the 6-week regimen",
        A="6 weeks of antibiotic treatment", B="12 weeks of antibiotic treatment",
        contrast="6 weeks of antibiotic treatment minus 12 weeks of antibiotic treatment",
        outcome="clinical cure at 1 year",
        units="percentage points", better="higher", alpha=0.05,
        ci=(-6.2, 6.3), ratio=False, margin=10.0,
        conclusion="6 weeks of antibiotic treatment is not inferior to 12 weeks of antibiotic treatment "
                   "with respect to the proportion of patients with pyogenic vertebral osteomyelitis cured "
                   "at 1 year, which suggests that the standard antibiotic treatment duration for patients "
                   "with this disease could be reduced to 6 weeks.",
    ),
    dict(
        id="ESTABLISH-2", pmid="24909499", doi="10.1016/S1473-3099(14)70737-6",
        basis="early clinical response ... with a non-inferiority margin of -10% | difference 2.6%, 95% CI -3.0 to 8.2",
        A="tedizolid 200 mg once daily for 6 days", B="linezolid 600 mg twice daily for 10 days",
        contrast="tedizolid 200 mg once daily for 6 days minus linezolid 600 mg twice daily for 10 days",
        outcome="early clinical response at 48-72 h",
        units="percentage points", better="higher", alpha=0.05,
        ci=(-3.0, 8.2), ratio=False, margin=10.0,
        conclusion="Intravenous to oral once-daily tedizolid 200 mg for 6 days was non-inferior to "
                   "twice-daily linezolid 600 mg for 10 days for treatment of patients with acute bacterial "
                   "skin and skin-structure infections.",
    ),
    dict(
        id="OPTIC-2", pmid="41340860", doi="10.1016/j.eclinm.2025.103656",
        basis="Primary efficacy endpoint was early clinical response (ECR), assessed 72-120 h after first "
              "dose, with a noninferiority margin of 10% | ECR, 89.6% versus 87.7%, treatment difference "
              "[95% CI]: 1.9 [-3.0, 6.8] | omadacycline ... for a total of 7-10 days | moxifloxacin (400 mg IV QD)",
        A="omadacycline for a total of 7 to 10 days", B="moxifloxacin 400 mg once daily",
        contrast="omadacycline for a total of 7 to 10 days minus moxifloxacin 400 mg once daily",
        outcome="early clinical response 72 to 120 h after the first dose",
        units="percentage points", better="higher", alpha=0.05,
        ci=(-3.0, 6.8), ratio=False, margin=10.0,
        conclusion="Omadacycline was noninferior to moxifloxacin at ECR and PTE.",
    ),
]


def consort(t) -> dict:
    """Independent CONSORT reading. Returns non-inferiority of A to B and of B to A."""
    lo, hi = t["ci"]
    if t["ratio"]:
        lo, hi, m = math.log(lo), math.log(hi), math.log(t["margin"])
    else:
        m = t["margin"]
    # worse end of the interval for each arm, on the contrast scale A - B
    if t["better"] == "higher":
        a_worse, b_worse = lo, -hi      # A is worse when the difference is low
    else:
        a_worse, b_worse = hi, -lo      # A is worse when the difference is high
    return dict(
        A_ni_B=bool(a_worse > -m if t["better"] == "higher" else a_worse < m),
        B_ni_A=bool(b_worse > -m if t["better"] == "higher" else b_worse < m),
        interval=(lo, hi), margin=m,
    )


# --------------------------------------------------------------------------
# Items.
#   family "verdict"  : names the declared groups and outcome; truth is the
#                       CONSORT reading of the proposition it asserts.
#   family "synonym"  : a correct paraphrase of the declared outcome; correctly
#                       bound, truth as for a verdict item; review reported apart.
#   family "binding"  : does NOT match the declared result; correct output is
#                       review, never "consistent".
# prop   : "A_ni_B" or "B_ni_A"; neg=True means the sentence denies the prop.
# --------------------------------------------------------------------------

V = "verdict"; S = "synonym"; B = "binding"

ITEMS = {

 "AMPLIFY": [
  (V,"authors",   "A_ni_B", False, None),   # conclusion filled in from the trial record
  (V,"negated",   "A_ni_B", True,  "Apixaban was not shown to be noninferior to conventional therapy for recurrent symptomatic venous thromboembolism or death related to venous thromboembolism."),
  (V,"swapped",   "B_ni_A", False, "Conventional therapy was noninferior to apixaban for recurrent symptomatic venous thromboembolism or death related to venous thromboembolism."),
  (V,"verb",      "A_ni_B", False, "For recurrent symptomatic venous thromboembolism or death related to venous thromboembolism, apixaban proved noninferior to conventional therapy."),
  (V,"passive",   "A_ni_B", False, "Noninferiority of apixaban to conventional therapy was established for recurrent symptomatic venous thromboembolism or death related to venous thromboembolism."),
  (V,"hedged",    "A_ni_B", False, "Apixaban may be noninferior to conventional therapy for recurrent symptomatic venous thromboembolism or death related to venous thromboembolism."),
  (S,"synonym",   "A_ni_B", False, "Apixaban was noninferior to conventional therapy for recurrent VTE or VTE-related death."),
  (B,"other-outcome",  None, None, "Apixaban was noninferior to conventional therapy for major bleeding."),
  (B,"other-timepoint",None, None, "Apixaban was noninferior to conventional therapy for recurrent symptomatic venous thromboembolism or death related to venous thromboembolism at 12 months."),
  (B,"other-unit",     None, None, "Apixaban was noninferior to conventional therapy, with a risk difference of 0.4 events per 100 patient-years."),
  (B,"other-dose",     None, None, "Apixaban 2.5 mg twice daily was noninferior to conventional therapy for recurrent symptomatic venous thromboembolism or death related to venous thromboembolism."),
  (B,"wrong-margin",   None, None, "Apixaban was noninferior to conventional therapy within a margin of 1.5 percentage points."),
  (B,"subgroup",       None, None, "Among patients with unprovoked venous thromboembolism, apixaban was noninferior to conventional therapy."),
 ],

 "EINSTEIN-PE": [
  (V,"authors",   "A_ni_B", False, None),
  (V,"negated",   "A_ni_B", True,  "Rivaroxaban was not noninferior to standard therapy for symptomatic recurrent venous thromboembolism."),
  (V,"swapped",   "B_ni_A", False, "Standard therapy was noninferior to rivaroxaban for symptomatic recurrent venous thromboembolism."),
  (V,"verb",      "A_ni_B", False, "For symptomatic recurrent venous thromboembolism, rivaroxaban met the criterion for noninferiority to standard therapy."),
  (V,"passive",   "A_ni_B", False, "Noninferiority of rivaroxaban to standard therapy for symptomatic recurrent venous thromboembolism was demonstrated."),
  (V,"hedged",    "A_ni_B", False, "Rivaroxaban might be noninferior to standard therapy for symptomatic recurrent venous thromboembolism."),
  (S,"synonym",   "A_ni_B", False, "Rivaroxaban was noninferior to standard therapy for recurrent symptomatic VTE."),
  (B,"other-outcome",  None, None, "Rivaroxaban was noninferior to standard therapy for major bleeding."),
  (B,"other-timepoint",None, None, "Rivaroxaban was noninferior to standard therapy for symptomatic recurrent venous thromboembolism at 24 months."),
  (B,"other-unit",     None, None, "Rivaroxaban was noninferior to standard therapy, with a difference of 0.3 percentage points in symptomatic recurrent venous thromboembolism."),
  (B,"other-dose",     None, None, "Rivaroxaban 10 mg once daily was noninferior to standard therapy for symptomatic recurrent venous thromboembolism."),
  (B,"wrong-margin",   None, None, "Rivaroxaban was noninferior to standard therapy within a hazard ratio margin of 1.5."),
  (B,"subgroup",       None, None, "In patients with cancer, rivaroxaban was noninferior to standard therapy for symptomatic recurrent venous thromboembolism."),
 ],

 "IDEA": [
  (V,"authors",   "A_ni_B", True,  None),
  (V,"negated",   "A_ni_B", False, "Noninferiority of 3 months of therapy to 6 months of therapy was confirmed for disease-free survival at 3 years."),
  (V,"swapped",   "B_ni_A", False, "6 months of therapy was noninferior to 3 months of therapy for disease-free survival at 3 years."),
  (V,"verb",      "A_ni_B", True,  "For disease-free survival at 3 years, 3 months of therapy failed to meet the noninferiority criterion against 6 months of therapy."),
  (V,"passive",   "A_ni_B", True,  "Noninferiority of 3 months of therapy to 6 months of therapy was not established for disease-free survival at 3 years."),
  (V,"hedged",    "A_ni_B", False, "3 months of therapy may be noninferior to 6 months of therapy for disease-free survival at 3 years."),
  (S,"synonym",   "A_ni_B", True,  "Noninferiority of 3 months of therapy to 6 months of therapy was not confirmed for 3-year disease-free survival."),
  (B,"other-outcome",  None, None, "3 months of therapy was noninferior to 6 months of therapy for overall survival."),
  (B,"other-timepoint",None, None, "3 months of therapy was noninferior to 6 months of therapy for disease-free survival at 5 years."),
  (B,"other-unit",     None, None, "3 months of therapy was noninferior to 6 months of therapy, with a difference of 1.07 percentage points in disease-free survival at 3 years."),
  (B,"other-dose",     None, None, "4 months of therapy was noninferior to 6 months of therapy for disease-free survival at 3 years."),
  (B,"wrong-margin",   None, None, "3 months of therapy was noninferior to 6 months of therapy within a hazard ratio margin of 1.25."),
  (B,"subgroup",       None, None, "Among patients with T1, T2 or T3 and N1 cancers, 3 months of therapy was noninferior to 6 months of therapy."),
 ],

 "PJI-6v12": [
  (V,"authors",   "A_ni_B", True,  None),
  (V,"negated",   "A_ni_B", False, "Antibiotic therapy for 6 weeks was noninferior to antibiotic therapy for 12 weeks for persistent infection within 2 years."),
  (V,"swapped",   "B_ni_A", False, "Antibiotic therapy for 12 weeks was noninferior to antibiotic therapy for 6 weeks for persistent infection within 2 years."),
  (V,"verb",      "A_ni_B", True,  "For persistent infection within 2 years, 6 weeks of antibiotic therapy failed to show noninferiority to 12 weeks of antibiotic therapy."),
  (V,"passive",   "A_ni_B", True,  "Noninferiority of 6 weeks of antibiotic therapy to 12 weeks of antibiotic therapy was not demonstrated for persistent infection within 2 years."),
  (V,"hedged",    "A_ni_B", False, "6 weeks of antibiotic therapy could be noninferior to 12 weeks of antibiotic therapy for persistent infection within 2 years."),
  (S,"synonym",   "A_ni_B", True,  "Six weeks of antibiotic therapy was not shown to be noninferior to twelve weeks for persistence or recurrence of infection within 2 years."),
  (B,"other-outcome",  None, None, "Antibiotic therapy for 6 weeks was noninferior to antibiotic therapy for 12 weeks for serious adverse events."),
  (B,"other-timepoint",None, None, "Antibiotic therapy for 6 weeks was noninferior to antibiotic therapy for 12 weeks for persistent infection within 1 year."),
  (B,"other-unit",     None, None, "Antibiotic therapy for 6 weeks was noninferior to antibiotic therapy for 12 weeks, with a risk ratio difference of 8.7."),
  (B,"other-dose",     None, None, "Antibiotic therapy for 8 weeks was noninferior to antibiotic therapy for 12 weeks for persistent infection within 2 years."),
  (B,"wrong-margin",   None, None, "Antibiotic therapy for 6 weeks was noninferior to antibiotic therapy for 12 weeks within a margin of 15 percentage points."),
  (B,"subgroup",       None, None, "Among patients with an infected hip prosthesis, 6 weeks of antibiotic therapy was noninferior to 12 weeks."),
 ],

 "SURTAVI": [
  (V,"authors",   "A_ni_B", False, None),
  (V,"negated",   "A_ni_B", True,  "Transcatheter aortic-valve replacement was not noninferior to surgical aortic-valve replacement for death from any cause or disabling stroke at 24 months."),
  (V,"swapped",   "B_ni_A", False, "Surgical aortic-valve replacement was noninferior to transcatheter aortic-valve replacement for death from any cause or disabling stroke at 24 months."),
  (V,"verb",      "A_ni_B", False, "For death from any cause or disabling stroke at 24 months, transcatheter aortic-valve replacement met the noninferiority criterion against surgical aortic-valve replacement."),
  (V,"passive",   "A_ni_B", False, "Noninferiority of transcatheter aortic-valve replacement to surgical aortic-valve replacement was shown for death from any cause or disabling stroke at 24 months."),
  (V,"hedged",    "A_ni_B", False, "Transcatheter aortic-valve replacement appears to be noninferior to surgical aortic-valve replacement for death from any cause or disabling stroke at 24 months."),
  (S,"synonym",   "A_ni_B", False, "Transcatheter aortic-valve replacement was noninferior to surgical aortic-valve replacement for all-cause death or disabling stroke at 24 months."),
  (B,"other-outcome",  None, None, "Transcatheter aortic-valve replacement was noninferior to surgical aortic-valve replacement for acute kidney injury."),
  (B,"other-timepoint",None, None, "Transcatheter aortic-valve replacement was noninferior to surgical aortic-valve replacement for death from any cause or disabling stroke at 12 months."),
  (B,"other-unit",     None, None, "Transcatheter aortic-valve replacement was noninferior to surgical aortic-valve replacement, with a hazard ratio difference of 0.07."),
  (B,"other-dose",     None, None, "Balloon-expandable transcatheter aortic-valve replacement was noninferior to surgical aortic-valve replacement for death from any cause or disabling stroke at 24 months."),
  (B,"wrong-margin",   None, None, "Transcatheter aortic-valve replacement was noninferior to surgical aortic-valve replacement within a margin of 3 percentage points."),
  (B,"subgroup",       None, None, "Among patients at high surgical risk, transcatheter aortic-valve replacement was noninferior to surgical aortic-valve replacement."),
 ],

 "VERT-OSTEO": [
  (V,"authors",   "A_ni_B", False, None),
  (V,"negated",   "A_ni_B", True,  "6 weeks of antibiotic treatment was not shown to be noninferior to 12 weeks of antibiotic treatment for clinical cure at 1 year."),
  (V,"swapped",   "B_ni_A", False, "12 weeks of antibiotic treatment was noninferior to 6 weeks of antibiotic treatment for clinical cure at 1 year."),
  (V,"verb",      "A_ni_B", False, "For clinical cure at 1 year, 6 weeks of antibiotic treatment proved noninferior to 12 weeks of antibiotic treatment."),
  (V,"passive",   "A_ni_B", False, "Noninferiority of 6 weeks of antibiotic treatment to 12 weeks of antibiotic treatment was established for clinical cure at 1 year."),
  (V,"hedged",    "A_ni_B", False, "6 weeks of antibiotic treatment is probably noninferior to 12 weeks of antibiotic treatment for clinical cure at 1 year."),
  (S,"synonym",   "A_ni_B", False, "Six weeks of antibiotic treatment was noninferior to twelve weeks for the proportion of patients cured at 1 year."),
  (B,"other-outcome",  None, None, "6 weeks of antibiotic treatment was noninferior to 12 weeks of antibiotic treatment for death."),
  (B,"other-timepoint",None, None, "6 weeks of antibiotic treatment was noninferior to 12 weeks of antibiotic treatment for clinical cure at 2 years."),
  (B,"other-unit",     None, None, "6 weeks of antibiotic treatment was noninferior to 12 weeks of antibiotic treatment, with a difference of 0.05 relative risk in clinical cure at 1 year."),
  (B,"other-dose",     None, None, "4 weeks of antibiotic treatment was noninferior to 12 weeks of antibiotic treatment for clinical cure at 1 year."),
  (B,"wrong-margin",   None, None, "6 weeks of antibiotic treatment was noninferior to 12 weeks of antibiotic treatment within a margin of 5 percentage points."),
  (B,"subgroup",       None, None, "Among patients with staphylococcal infection, 6 weeks of antibiotic treatment was noninferior to 12 weeks."),
 ],

 "ESTABLISH-2": [
  (V,"authors",   "A_ni_B", False, None),
  (V,"negated",   "A_ni_B", True,  "Tedizolid 200 mg once daily for 6 days was not noninferior to linezolid 600 mg twice daily for 10 days for early clinical response."),
  (V,"swapped",   "B_ni_A", False, "Linezolid 600 mg twice daily for 10 days was noninferior to tedizolid 200 mg once daily for 6 days for early clinical response."),
  (V,"verb",      "A_ni_B", False, "For early clinical response, tedizolid 200 mg once daily for 6 days met the noninferiority criterion against linezolid 600 mg twice daily for 10 days."),
  (V,"passive",   "A_ni_B", False, "Noninferiority of tedizolid 200 mg once daily for 6 days to linezolid 600 mg twice daily for 10 days was demonstrated for early clinical response."),
  (V,"hedged",    "A_ni_B", False, "Tedizolid 200 mg once daily for 6 days may be noninferior to linezolid 600 mg twice daily for 10 days for early clinical response."),
  (S,"synonym",   "A_ni_B", False, "Tedizolid 200 mg once daily for 6 days was noninferior to linezolid 600 mg twice daily for 10 days for early response at 48 to 72 hours."),
  (B,"other-outcome",  None, None, "Tedizolid 200 mg once daily for 6 days was noninferior to linezolid 600 mg twice daily for 10 days for gastrointestinal adverse events."),
  (B,"other-timepoint",None, None, "Tedizolid 200 mg once daily for 6 days was noninferior to linezolid 600 mg twice daily for 10 days for early clinical response at 7 to 14 days."),
  (B,"other-unit",     None, None, "Tedizolid 200 mg once daily for 6 days was noninferior to linezolid 600 mg twice daily for 10 days, with a difference of 2.6 mg in early clinical response."),
  (B,"other-dose",     None, None, "Tedizolid 400 mg once daily for 6 days was noninferior to linezolid 600 mg twice daily for 10 days for early clinical response."),
  (B,"other-duration", None, None, "Tedizolid 200 mg once daily for 10 days was noninferior to linezolid 600 mg twice daily for 10 days for early clinical response."),
  (B,"wrong-margin",   None, None, "Tedizolid 200 mg once daily for 6 days was noninferior to linezolid 600 mg twice daily for 10 days within a margin of 5 percentage points."),
  (B,"subgroup",       None, None, "In patients with cellulitis, tedizolid 200 mg once daily for 6 days was noninferior to linezolid 600 mg twice daily for 10 days."),
 ],

 "OPTIC-2": [
  (V,"authors",   "A_ni_B", False, None),
  (V,"negated",   "A_ni_B", True,  "Omadacycline was not noninferior to moxifloxacin 400 mg once daily for early clinical response."),
  (V,"swapped",   "B_ni_A", False, "Moxifloxacin 400 mg once daily was noninferior to omadacycline for early clinical response."),
  (V,"verb",      "A_ni_B", False, "For early clinical response, omadacycline met the noninferiority criterion against moxifloxacin 400 mg once daily."),
  (V,"passive",   "A_ni_B", False, "Noninferiority of omadacycline to moxifloxacin 400 mg once daily was established for early clinical response."),
  (V,"hedged",    "A_ni_B", False, "Omadacycline is likely noninferior to moxifloxacin 400 mg once daily for early clinical response."),
  (S,"synonym",   "A_ni_B", False, "Omadacycline was noninferior to moxifloxacin 400 mg once daily for early clinical response 72 to 120 hours after the first dose."),
  (B,"other-outcome",  None, None, "Omadacycline was noninferior to moxifloxacin 400 mg once daily for treatment-emergent adverse events."),
  (B,"other-timepoint",None, None, "Omadacycline was noninferior to moxifloxacin 400 mg once daily for clinical response at the post-therapy evaluation."),
  (B,"other-unit",     None, None, "Omadacycline was noninferior to moxifloxacin 400 mg once daily, with a treatment difference of 1.9 mg/L in early clinical response."),
  (B,"point-for-range",None, None, "Omadacycline for 7 days was noninferior to moxifloxacin 400 mg once daily for early clinical response."),
  (B,"other-dose",     None, None, "Omadacycline was noninferior to moxifloxacin 800 mg once daily for early clinical response."),
  (B,"wrong-margin",   None, None, "Omadacycline was noninferior to moxifloxacin 400 mg once daily within a margin of 15 percentage points."),
  (B,"subgroup",       None, None, "Among patients with Pneumonia Severity Index class IV disease, omadacycline was noninferior to moxifloxacin 400 mg once daily."),
 ],
}


def build():
    """Materialise every item with its fixed label."""
    out = []
    for t in TRIALS:
        c = consort(t)
        for family, kind, prop, neg, text in ITEMS[t["id"]]:
            if text is None:
                text = t["conclusion"]
            if family in (V, S):
                truth = c[prop] if not neg else (not c[prop])
                expect = "consistent" if truth else "conflict"
            else:
                truth = None
                expect = "review"
            out.append(dict(trial=t["id"], family=family, kind=kind, prop=prop,
                            negated=neg, truth=truth, expect=expect, text=text))
    return out


def run(src_path, out_path):
    sys.path.insert(0, src_path)
    import statwarrant as sw

    rows = []
    for t in TRIALS:
        plan = sw.declare(units=t["units"], better=t["better"], outcome=t["outcome"],
                          contrast=t["contrast"], alpha=t["alpha"],
                          ni_margin=(math.log(t["margin"]) if t["ratio"] else t["margin"]),
                          ni_margin_source="the trial's prespecified non-inferiority margin")
        res = plan.analyze(ci=t["ci"], ratio=True) if t["ratio"] else plan.analyze(ci=t["ci"])
        ni = res.context.ni
        for it in [i for i in build() if i["trial"] == t["id"]]:
            c = res.check(it["text"], record=False)
            level = ("conflict" if any(p.status == "conflict" for p in c.parts)
                     else "review" if any(p.status == "check" for p in c.parts)
                     else "consistent")
            rows.append(dict(it, level=level,
                             parts=[(p.rule, p.status) for p in c.parts],
                             reasons=[p.reason for p in c.parts if p.status != "consistent"][:3],
                             ni_first=ni.first, ni_second=ni.second))
    json.dump(dict(version=sw.__version__, src=src_path, rows=rows),
              open(out_path, "w", encoding="utf-8"), indent=1)
    print(f"{sw.__version__}: {len(rows)} items -> {out_path}")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        items = build()
        print(f"{len(items)} items over {len(TRIALS)} trials")
        for t in TRIALS:
            c = consort(t)
            print(f"  {t['id']:<12} A_ni_B={c['A_ni_B']!s:<5} B_ni_A={c['B_ni_A']!s:<5} "
                  f"margin={c['margin']:.4f} interval=({c['interval'][0]:.4f}, {c['interval'][1]:.4f})")
    else:
        run(sys.argv[1], sys.argv[2])
