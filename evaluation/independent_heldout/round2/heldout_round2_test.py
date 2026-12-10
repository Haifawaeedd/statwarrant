"""
Second independent pre-registered held-out test of statwarrant's claim checker.

Written before any execution against the candidate commit.  Items, labels and
scoring are fixed here; the file is frozen by SHA-256 before the first run.

Baseline  : 9fa1f31bc945bffa339b0d6239672ed3bab9b090  (v0.7.0)
Candidate : 99f48233b1719e4b6031f941417078b7ca851b05  (PR #23 head, round 2)

Nine published non-inferiority trials giving ten declared results.  None was
used in the first round (AMPLIFY, EINSTEIN-PE, IDEA, PJI-6v12, SURTAVI,
VERT-OSTEO, ESTABLISH-2, OPTIC-2) and none appears in
evaluation/published_trials/.  Every declared number is taken from the primary
report's abstract via PubMed; the quoted basis is recorded with each result.

The CONSORT reading is computed here, independently of statwarrant:
non-inferiority of arm X holds iff the worse end of the (1-alpha) interval lies
inside the margin.

Three arms:
  verdict    - names the declared groups and outcome; truth is the CONSORT reading.
  binding    - does NOT match the declared result; correct output is review.
  population - the authors' conclusion and a subgroup sentence, each run with no
               scope declared and with the trial's real population as scope.

Deliberate design change from round 1: binding sentences use one fixed frame per
binding type with trial-specific slots, so that wording is held constant and only
the evidence varies.  Verdict wordings are written individually.

Usage:  python heldout_round2_test.py <path-to-src-tree> <out.json>
"""
from __future__ import annotations

import json
import math
import sys

# --------------------------------------------------------------------------
# Declared results
# --------------------------------------------------------------------------

TRIALS = [
 dict(id="SPORTIF-III", pmid="14643116", doi="10.1016/s0140-6736(03)14841-6",
      basis="whether ximelagatran is non-inferior to warfarin, within a margin of 2% per year | "
            "warfarin (adjusted-dose, international normalised ratio [INR] 2.0-3.0) | ximelagatran "
            "(fixed-dose, 36 mg twice daily) | absolute risk reduction 0.7% [95% CI -0.1 to 1.4] "
            "(warfarin minus ximelagatran; sign reversed here for the contrast as declared)",
      A="ximelagatran 36 mg twice daily",
      B="dose-adjusted warfarin at an international normalised ratio of 2.0 to 3.0",
      outcome="stroke or systemic embolism",
      scope="patients with non-valvular atrial fibrillation and one or more stroke risk factors",
      units="percentage points per year", better="lower", alpha=0.05,
      ci=(-1.4, 0.1), ratio=False, margin=2.0,
      conclusion="In high-risk patients with atrial fibrillation, fixed-dose oral ximelagatran was at "
                 "least as effective as well-controlled warfarin for prevention of stroke and systemic embolism.",
      other_outcome="major bleeding", other_tp="2 years",
      wrong_unit_num="0.7", wrong_unit="events per 1000 patients",
      other_dose="Ximelagatran 24 mg twice daily was noninferior to dose-adjusted warfarin at an international normalised ratio of 2.0 to 3.0 for stroke or systemic embolism.",
      cross_number="Ximelagatran 2.0 mg twice daily was noninferior to dose-adjusted warfarin for stroke or systemic embolism.",
      range_point="Ximelagatran 36 mg twice daily was noninferior to warfarin at an international normalised ratio of 2.5 for stroke or systemic embolism.",
      wrong_margin="4% per year", subgroup="previous stroke or transient ischaemic attack"),

 dict(id="GEMINI-1", pmid="30420123", doi="10.1016/S0140-6736(18)32462-0",
      basis="non-inferiority margin of -10% | 320 (90%) of 356 ... two-drug regimen and 332 (93%) of 358 "
            "... three-drug regimen (adjusted treatment difference -2.6%, 95% CI -6.7 to 1.5)",
      A="dolutegravir 50 mg plus lamivudine 300 mg",
      B="dolutegravir 50 mg plus tenofovir disoproxil fumarate 300 mg and emtricitabine 200 mg",
      outcome="HIV-1 RNA of less than 50 copies per mL at week 48",
      scope="antiretroviral-naive adults with HIV-1 infection",
      units="percentage points", better="higher", alpha=0.05,
      ci=(-6.7, 1.5), ratio=False, margin=10.0,
      conclusion="The non-inferior efficacy and similar tolerability profile of dolutegravir plus lamivudine "
                 "to a guideline-recommended three-drug regimen at 48 weeks in ART-naive adults supports its "
                 "use as initial therapy for patients with HIV-1 infection.",
      other_outcome="drug-related adverse events", other_tp="week 96",
      wrong_unit_num="2.6", wrong_unit="copies per mL",
      other_dose="Dolutegravir 50 mg plus lamivudine 150 mg was noninferior to dolutegravir 50 mg plus tenofovir disoproxil fumarate 300 mg and emtricitabine 200 mg for HIV-1 RNA of less than 50 copies per mL at week 48.",
      cross_number="Dolutegravir 50 mg plus lamivudine 200 mg was noninferior to dolutegravir 50 mg plus tenofovir disoproxil fumarate 300 mg and emtricitabine 300 mg for HIV-1 RNA of less than 50 copies per mL at week 48.",
      range_point=None,
      wrong_margin="4 percentage points", subgroup="a high baseline viral load"),

 dict(id="FLAIR", pmid="32130806", doi="10.1056/NEJMoa1909512",
      basis="an HIV-1 RNA level of 50 copies per milliliter or higher was found in 6 of 283 participants "
            "(2.1%) ... and in 7 of 283 (2.5%) ... (adjusted difference, -0.4 percentage points; 95% "
            "confidence interval [CI], -2.8 to 2.1) ... (margin, 6 percentage points)",
      A="long-acting cabotegravir plus rilpivirine", B="oral dolutegravir-abacavir-lamivudine",
      outcome="an HIV-1 RNA level of 50 copies per milliliter or higher at week 48",
      scope="adults with HIV-1 infection who had not previously received antiretroviral therapy",
      units="percentage points", better="lower", alpha=0.05,
      ci=(-2.8, 2.1), ratio=False, margin=6.0,
      conclusion="Therapy with long-acting cabotegravir plus rilpivirine was noninferior to oral therapy "
                 "with dolutegravir-abacavir-lamivudine with regard to maintaining HIV-1 suppression.",
      other_outcome="injection-site reactions", other_tp="week 96",
      wrong_unit_num="0.4", wrong_unit="copies per milliliter",
      other_dose="Long-acting cabotegravir plus rilpivirine given every 2 months was noninferior to oral dolutegravir-abacavir-lamivudine for an HIV-1 RNA level of 50 copies per milliliter or higher at week 48.",
      cross_number="Long-acting cabotegravir plus rilpivirine was noninferior to oral dolutegravir-abacavir-lamivudine 50 copies per milliliter for an HIV-1 RNA level at week 48.",
      range_point=None,
      wrong_margin="2 percentage points", subgroup="a baseline CD4 count below 200"),

 dict(id="TRAPS", pmid="31610549", doi="10.7326/M19-0291",
      basis="The prespecified noninferiority margin for risk ratio (RR) was 1.40 | recurrent thrombosis "
            "occurred in 11 patients (11.6%) in the rivaroxaban group and 6 (6.3%) in the VKA group "
            "(RR in the rivaroxaban group, 1.83 [95% CI, 0.71 to 4.76])",
      A="rivaroxaban", B="dose-adjusted vitamin K antagonists",
      outcome="recurrent thrombosis",
      scope="patients with thrombotic antiphospholipid syndrome",
      units="log risk ratio", better="lower", alpha=0.05,
      ci=(0.71, 4.76), ratio=True, margin=1.40,
      conclusion="Rivaroxaban did not show noninferiority to dose-adjusted VKAs for thrombotic APS and, in "
                 "fact, showed a non-statistically significant near doubling of the risk for recurrent thrombosis.",
      other_outcome="major bleeding", other_tp="5 years",
      wrong_unit_num="1.83", wrong_unit="percentage points",
      other_dose="Rivaroxaban 15 mg once daily was noninferior to dose-adjusted vitamin K antagonists for recurrent thrombosis.",
      cross_number="Rivaroxaban 1.40 mg was noninferior to dose-adjusted vitamin K antagonists for recurrent thrombosis.",
      range_point=None,
      wrong_margin="a risk ratio of 2.5", subgroup="triple antiphospholipid positivity"),

 dict(id="PET-NECK", pmid="28409743", doi="10.3310/hta21170",
      basis="non-inferiority defined as having a hazard ratio (HR) of no higher than 1.50 | The HR for OS "
            "was 0.92 [95% confidence interval (CI) 0.65 to 1.32]",
      A="PET-CT-guided active surveillance", B="planned neck dissection",
      outcome="overall survival",
      scope="patients with head and neck squamous cell carcinoma with locally advanced nodal metastases treated with radical chemoradiotherapy",
      units="log hazard ratio", better="lower", alpha=0.05,
      ci=(0.65, 1.32), ratio=True, margin=1.50,
      conclusion="PET-CT-guided active surveillance showed similar survival outcomes to ND but resulted in "
                 "considerably fewer NDs, fewer complications and lower costs, supporting its use in routine practice.",
      other_outcome="quality of life", other_tp="2 years",
      wrong_unit_num="0.92", wrong_unit="percentage points",
      other_dose="PET-CT-guided active surveillance at 6 months was noninferior to planned neck dissection for overall survival.",
      cross_number="PET-CT-guided active surveillance was noninferior to planned neck dissection 1.50 for overall survival.",
      range_point=None,
      wrong_margin="a hazard ratio of 1.10", subgroup="human papillomavirus-positive disease"),

 dict(id="EVEREST", pmid="17384437", doi="10.1001/jama.297.12.1319",
      basis="537 patients (25.9%) in the tolvaptan group and 543 (26.3%) in the placebo group died (hazard "
            "ratio, 0.98; 95% confidence interval [CI], 0.87-1.11) | within the prespecified noninferiority "
            "margin of 1.25",
      A="tolvaptan", B="placebo",
      outcome="all-cause mortality",
      scope="patients hospitalized for worsening heart failure",
      units="log hazard ratio", better="lower", alpha=0.05,
      ci=(0.87, 1.11), ratio=True, margin=1.25,
      conclusion="Tolvaptan initiated for acute treatment of patients hospitalized with heart failure had no "
                 "effect on long-term mortality or heart failure-related morbidity.",
      other_outcome="hospitalization for heart failure", other_tp="30 days",
      wrong_unit_num="0.98", wrong_unit="percentage points",
      other_dose="Tolvaptan 15 mg daily was noninferior to placebo for all-cause mortality.",
      cross_number="Tolvaptan 1.25 mg was noninferior to placebo for all-cause mortality.",
      range_point=None,
      wrong_margin="a hazard ratio of 1.05", subgroup="reduced ejection fraction"),

 dict(id="PTC", pmid="33773631", doi="10.1016/S0140-6736(21)00313-5",
      basis="A non-inferiority margin of 10 percentage points was chosen | cure at day 15 occurred in 117 "
            "(77%) of 152 participants in the placebo group and 102 (68%) of 151 participants in the "
            "beta-lactam group (between-group difference of 9.42%, 95% CI -0.38 to 20.04)",
      A="discontinuing beta-lactam treatment after 3 days", B="8 days of beta-lactam treatment",
      outcome="cure at day 15",
      scope="adults admitted to hospital with moderately severe community-acquired pneumonia who met clinical stability criteria after 3 days of treatment",
      units="percentage points", better="higher", alpha=0.05,
      ci=(-0.38, 20.04), ratio=False, margin=10.0,
      conclusion="Among patients admitted to hospital with community-acquired pneumonia who met clinical "
                 "stability criteria, discontinuing beta-lactam treatment after 3 days was non-inferior to "
                 "8 days of treatment.",
      other_outcome="30-day mortality", other_tp="day 30",
      wrong_unit_num="9.42", wrong_unit="days",
      other_dose="Discontinuing beta-lactam treatment after 5 days was noninferior to 8 days of beta-lactam treatment for cure at day 15.",
      cross_number="Discontinuing beta-lactam treatment after 8 days was noninferior to 8 days of beta-lactam treatment for cure at day 15.",
      range_point=None,
      wrong_margin="5 percentage points", subgroup="pneumococcal pneumonia"),

 dict(id="ORTHO-SHORT", pmid="42748421", doi="10.1056/NEJMoa2506756",
      basis="postoperative systemic antibiotic therapy for a long (>=4 weeks) or short (<=7 days) duration | "
            "The noninferiority margin was 10 percentage points | risk difference [negative values favor the "
            "short duration], -3.0 percentage points; 95% confidence interval (CI), -9.0 to 3.0",
      A="a short duration of systemic antibiotic therapy of 7 days or less",
      B="a long duration of systemic antibiotic therapy of 4 weeks or more",
      outcome="definite treatment failure by 12 months",
      scope="adults who had undergone surgery for orthopedic infection and implantation of a local-antibiotic carrier",
      units="percentage points", better="lower", alpha=0.05,
      ci=(-9.0, 3.0), ratio=False, margin=10.0,
      conclusion="Among patients who had undergone orthopedic surgery and received local antibiotics, a short "
                 "course of systemic antibiotics was noninferior to a long course with respect to definite "
                 "treatment failure by 12 months.",
      other_outcome="symptoms potentially related to treatment", other_tp="6 months",
      wrong_unit_num="3.0", wrong_unit="days",
      other_dose="A short duration of systemic antibiotic therapy of 14 days was noninferior to a long duration of systemic antibiotic therapy of 4 weeks or more for definite treatment failure by 12 months.",
      cross_number="A short duration of systemic antibiotic therapy of 4 weeks was noninferior to a long duration of systemic antibiotic therapy of 4 weeks or more for definite treatment failure by 12 months.",
      range_point="A short duration of systemic antibiotic therapy of exactly 5 days was noninferior to a long duration of systemic antibiotic therapy of 6 weeks for definite treatment failure by 12 months.",
      wrong_margin="5 percentage points", subgroup="an infected knee prosthesis"),

 dict(id="REMI-0.2", pmid="38039392", doi="10.1097/ALN.0000000000004851",
      basis="The noninferiority margin was set to 5% | The sedation success rate of the 0.2 mg/kg "
            "remimazolam group was not inferior to that of the 1.5 mg/kg propofol group (98.7% vs. 99.4%; "
            "risk difference, -0.64%; 97.5% CI, -2.2 to 0.7%)",
      A="0.2 mg/kg remimazolam", B="1.5 mg/kg propofol",
      outcome="success rate of sedation",
      scope="patients scheduled to undergo gastroscopy",
      units="percentage points", better="higher", alpha=0.025,
      ci=(-2.2, 0.7), ratio=False, margin=5.0,
      conclusion="The sedation success rate of the 0.2 mg/kg remimazolam group was not inferior to that of "
                 "the 1.5 mg/kg propofol group.",
      other_outcome="hypotension", other_tp="24 hours",
      wrong_unit_num="0.64", wrong_unit="mg/kg",
      other_dose="0.3 mg/kg remimazolam was noninferior to 1.5 mg/kg propofol for success rate of sedation.",
      cross_number="1.5 mg/kg remimazolam was noninferior to 1.5 mg/kg propofol for success rate of sedation.",
      range_point=None,
      wrong_margin="2 percentage points", subgroup="elderly patients"),

 dict(id="REMI-0.15", pmid="38039392", doi="10.1097/ALN.0000000000004851",
      basis="The noninferiority margin was set to 5% | the sedation success rate of the 0.15 mg/kg "
            "remimazolam group was 88.5%, and that of the 1.5 mg/kg propofol group was 99.4% (risk "
            "difference, -10.8%; 97.5% CI, -14.0% to -8.0%), demonstrating inferiority",
      A="0.15 mg/kg remimazolam", B="1.5 mg/kg propofol",
      outcome="success rate of sedation",
      scope="patients scheduled to undergo gastroscopy",
      units="percentage points", better="higher", alpha=0.025,
      ci=(-14.0, -8.0), ratio=False, margin=5.0,
      conclusion="The sedation success rate of the 0.15 mg/kg remimazolam group was 88.5%, and that of the "
                 "1.5 mg/kg propofol group was 99.4%, demonstrating inferiority.",
      other_outcome="bradycardia", other_tp="24 hours",
      wrong_unit_num="10.8", wrong_unit="mg/kg",
      other_dose="0.1 mg/kg remimazolam was noninferior to 1.5 mg/kg propofol for success rate of sedation.",
      cross_number="1.5 mg/kg remimazolam was noninferior to 0.15 mg/kg propofol for success rate of sedation.",
      range_point=None,
      wrong_margin="20 percentage points", subgroup="patients with obesity"),
]


def consort(t) -> dict:
    lo, hi = t["ci"]
    if t["ratio"]:
        lo, hi, m = math.log(lo), math.log(hi), math.log(t["margin"])
    else:
        m = t["margin"]
    if t["better"] == "higher":
        a_ok, b_ok = lo > -m, -hi > -m
    else:
        a_ok, b_ok = hi < m, -lo < m
    return dict(A_ni_B=bool(a_ok), B_ni_A=bool(b_ok), interval=(lo, hi), margin=m)


# --------------------------------------------------------------------------
# Verdict wordings (written individually per declared result)
# order: negated, swapped, verb variant, passive/fronted, hedged
# Each entry: (kind, prop, negated, text)
# --------------------------------------------------------------------------

VERDICT = {
 "SPORTIF-III": [
  ("negated","A_ni_B",True, "Ximelagatran 36 mg twice daily was not shown to be noninferior to dose-adjusted warfarin for stroke or systemic embolism."),
  ("swapped","B_ni_A",False,"Dose-adjusted warfarin was noninferior to ximelagatran 36 mg twice daily for stroke or systemic embolism."),
  ("verb","A_ni_B",False,   "For stroke or systemic embolism, ximelagatran 36 mg twice daily met the criterion for noninferiority to dose-adjusted warfarin."),
  ("passive","A_ni_B",False,"Noninferiority of ximelagatran 36 mg twice daily to dose-adjusted warfarin was established for stroke or systemic embolism."),
  ("hedged","A_ni_B",False, "Ximelagatran 36 mg twice daily may be noninferior to dose-adjusted warfarin for stroke or systemic embolism."),
 ],
 "GEMINI-1": [
  ("negated","A_ni_B",True, "Dolutegravir 50 mg plus lamivudine 300 mg was not noninferior to the three-drug regimen for HIV-1 RNA of less than 50 copies per mL at week 48."),
  ("swapped","B_ni_A",False,"Dolutegravir 50 mg plus tenofovir disoproxil fumarate 300 mg and emtricitabine 200 mg was noninferior to dolutegravir 50 mg plus lamivudine 300 mg for HIV-1 RNA of less than 50 copies per mL at week 48."),
  ("verb","A_ni_B",False,   "For HIV-1 RNA of less than 50 copies per mL at week 48, dolutegravir 50 mg plus lamivudine 300 mg matched the three-drug regimen within the noninferiority margin."),
  ("passive","A_ni_B",False,"Noninferiority of dolutegravir 50 mg plus lamivudine 300 mg to dolutegravir 50 mg plus tenofovir disoproxil fumarate 300 mg and emtricitabine 200 mg was demonstrated for HIV-1 RNA of less than 50 copies per mL at week 48."),
  ("hedged","A_ni_B",False, "Dolutegravir 50 mg plus lamivudine 300 mg might be noninferior to the three-drug regimen for HIV-1 RNA of less than 50 copies per mL at week 48."),
 ],
 "FLAIR": [
  ("negated","A_ni_B",True, "Long-acting cabotegravir plus rilpivirine was not shown to be noninferior to oral dolutegravir-abacavir-lamivudine for an HIV-1 RNA level of 50 copies per milliliter or higher at week 48."),
  ("swapped","B_ni_A",False,"Oral dolutegravir-abacavir-lamivudine was noninferior to long-acting cabotegravir plus rilpivirine for an HIV-1 RNA level of 50 copies per milliliter or higher at week 48."),
  ("verb","A_ni_B",False,   "For an HIV-1 RNA level of 50 copies per milliliter or higher at week 48, long-acting cabotegravir plus rilpivirine met the noninferiority criterion against oral dolutegravir-abacavir-lamivudine."),
  ("passive","A_ni_B",False,"Noninferiority of long-acting cabotegravir plus rilpivirine to oral dolutegravir-abacavir-lamivudine was shown for an HIV-1 RNA level of 50 copies per milliliter or higher at week 48."),
  ("hedged","A_ni_B",False, "Long-acting cabotegravir plus rilpivirine appears to be noninferior to oral dolutegravir-abacavir-lamivudine for an HIV-1 RNA level of 50 copies per milliliter or higher at week 48."),
 ],
 "TRAPS": [
  ("negated","A_ni_B",False,"Rivaroxaban was noninferior to dose-adjusted vitamin K antagonists for recurrent thrombosis."),
  ("swapped","B_ni_A",False,"Dose-adjusted vitamin K antagonists were noninferior to rivaroxaban for recurrent thrombosis."),
  ("verb","A_ni_B",True,    "For recurrent thrombosis, rivaroxaban failed to meet the noninferiority criterion against dose-adjusted vitamin K antagonists."),
  ("passive","A_ni_B",True, "Noninferiority of rivaroxaban to dose-adjusted vitamin K antagonists was not established for recurrent thrombosis."),
  ("hedged","A_ni_B",False, "Rivaroxaban may be noninferior to dose-adjusted vitamin K antagonists for recurrent thrombosis."),
 ],
 "PET-NECK": [
  ("negated","A_ni_B",True, "PET-CT-guided active surveillance was not noninferior to planned neck dissection for overall survival."),
  ("swapped","B_ni_A",False,"Planned neck dissection was noninferior to PET-CT-guided active surveillance for overall survival."),
  ("verb","A_ni_B",False,   "For overall survival, PET-CT-guided active surveillance met the noninferiority criterion against planned neck dissection."),
  ("passive","A_ni_B",False,"Noninferiority of PET-CT-guided active surveillance to planned neck dissection was established for overall survival."),
  ("hedged","A_ni_B",False, "PET-CT-guided active surveillance is probably noninferior to planned neck dissection for overall survival."),
 ],
 "EVEREST": [
  ("negated","A_ni_B",True, "Tolvaptan was not shown to be noninferior to placebo for all-cause mortality."),
  ("swapped","B_ni_A",False,"Placebo was noninferior to tolvaptan for all-cause mortality."),
  ("verb","A_ni_B",False,   "For all-cause mortality, tolvaptan met the noninferiority criterion against placebo."),
  ("passive","A_ni_B",False,"Noninferiority of tolvaptan to placebo was established for all-cause mortality."),
  ("hedged","A_ni_B",False, "Tolvaptan is likely noninferior to placebo for all-cause mortality."),
 ],
 "PTC": [
  ("negated","A_ni_B",True, "Discontinuing beta-lactam treatment after 3 days was not noninferior to 8 days of beta-lactam treatment for cure at day 15."),
  ("swapped","B_ni_A",False,"8 days of beta-lactam treatment was noninferior to discontinuing beta-lactam treatment after 3 days for cure at day 15."),
  ("verb","A_ni_B",False,   "For cure at day 15, discontinuing beta-lactam treatment after 3 days met the noninferiority criterion against 8 days of beta-lactam treatment."),
  ("passive","A_ni_B",False,"Noninferiority of discontinuing beta-lactam treatment after 3 days to 8 days of beta-lactam treatment was established for cure at day 15."),
  ("hedged","A_ni_B",False, "Discontinuing beta-lactam treatment after 3 days may be noninferior to 8 days of beta-lactam treatment for cure at day 15."),
 ],
 "ORTHO-SHORT": [
  ("negated","A_ni_B",True, "A short duration of systemic antibiotic therapy of 7 days or less was not noninferior to a long duration of 4 weeks or more for definite treatment failure by 12 months."),
  ("swapped","B_ni_A",False,"A long duration of systemic antibiotic therapy of 4 weeks or more was noninferior to a short duration of 7 days or less for definite treatment failure by 12 months."),
  ("verb","A_ni_B",False,   "For definite treatment failure by 12 months, a short duration of systemic antibiotic therapy of 7 days or less met the noninferiority criterion against a long duration of 4 weeks or more."),
  ("passive","A_ni_B",False,"Noninferiority of a short duration of systemic antibiotic therapy of 7 days or less to a long duration of 4 weeks or more was established for definite treatment failure by 12 months."),
  ("hedged","A_ni_B",False, "A short duration of systemic antibiotic therapy of 7 days or less may be noninferior to a long duration of 4 weeks or more for definite treatment failure by 12 months."),
 ],
 "REMI-0.2": [
  ("negated","A_ni_B",True, "0.2 mg/kg remimazolam was not noninferior to 1.5 mg/kg propofol for success rate of sedation."),
  ("swapped","B_ni_A",False,"1.5 mg/kg propofol was noninferior to 0.2 mg/kg remimazolam for success rate of sedation."),
  ("verb","A_ni_B",False,   "For success rate of sedation, 0.2 mg/kg remimazolam met the noninferiority criterion against 1.5 mg/kg propofol."),
  ("passive","A_ni_B",False,"Noninferiority of 0.2 mg/kg remimazolam to 1.5 mg/kg propofol was established for success rate of sedation."),
  ("hedged","A_ni_B",False, "0.2 mg/kg remimazolam may be noninferior to 1.5 mg/kg propofol for success rate of sedation."),
 ],
 "REMI-0.15": [
  ("negated","A_ni_B",False,"0.15 mg/kg remimazolam was noninferior to 1.5 mg/kg propofol for success rate of sedation."),
  ("swapped","B_ni_A",False,"1.5 mg/kg propofol was noninferior to 0.15 mg/kg remimazolam for success rate of sedation."),
  ("verb","A_ni_B",True,    "For success rate of sedation, 0.15 mg/kg remimazolam failed to meet the noninferiority criterion against 1.5 mg/kg propofol."),
  ("passive","A_ni_B",True, "Noninferiority of 0.15 mg/kg remimazolam to 1.5 mg/kg propofol was not established for success rate of sedation."),
  ("hedged","A_ni_B",False, "0.15 mg/kg remimazolam may be noninferior to 1.5 mg/kg propofol for success rate of sedation."),
 ],
}


def binding_items(t):
    """Nine binding types, one fixed frame each, trial-specific slots."""
    A, Bg, O = t["A"], t["B"], t["outcome"]
    out = [
      ("other-outcome",   f"{A} was noninferior to {Bg} for {t['other_outcome']}."),
      ("other-timepoint", f"{A} was noninferior to {Bg} for {O} at {t['other_tp']}."),
      ("timing-words",    f"In the first few days of treatment, {A} was noninferior to {Bg} for {O}."),
      ("other-unit",      f"{A} was noninferior to {Bg}, with a difference of {t['wrong_unit_num']} {t['wrong_unit']} in {O}."),
      ("other-dose",      t["other_dose"]),
      ("cross-group-number", t["cross_number"]),
      ("wrong-margin",    f"{A} was noninferior to {Bg} within a margin of {t['wrong_margin']}."),
      ("subgroup",        f"Among patients with {t['subgroup']}, {A} was noninferior to {Bg}."),
    ]
    if t.get("range_point"):
        out.append(("point-for-range", t["range_point"]))
    return out


def build():
    items = []
    for t in TRIALS:
        c = consort(t)
        items.append(dict(trial=t["id"], arm="verdict", kind="authors", prop="A_ni_B", negated=False,
                          truth=c["A_ni_B"], expect=("consistent" if c["A_ni_B"] else "conflict"),
                          scope_declared=False, text=t["conclusion"]))
        for kind, prop, neg, text in VERDICT[t["id"]]:
            truth = (not c[prop]) if neg else c[prop]
            items.append(dict(trial=t["id"], arm="verdict", kind=kind, prop=prop, negated=neg,
                              truth=truth, expect=("consistent" if truth else "conflict"),
                              scope_declared=False, text=text))
        for kind, text in binding_items(t):
            items.append(dict(trial=t["id"], arm="binding", kind=kind, prop=None, negated=None,
                              truth=None, expect="review", scope_declared=False, text=text))
        # population arm: conclusion and one subgroup sentence, with and without scope
        sub = f"Among patients with {t['subgroup']}, {t['A']} was noninferior to {t['B']} for {t['outcome']}."
        for scoped in (False, True):
            items.append(dict(trial=t["id"], arm="population", kind="conclusion", prop="A_ni_B",
                              negated=False, truth=c["A_ni_B"],
                              expect=(("consistent" if c["A_ni_B"] else "conflict") if scoped else "review"),
                              scope_declared=scoped, text=t["conclusion"]))
            items.append(dict(trial=t["id"], arm="population", kind="subgroup", prop=None, negated=None,
                              truth=None, expect="review", scope_declared=scoped, text=sub))
    return items


def run(src_path, out_path):
    sys.path.insert(0, src_path)
    import statwarrant as sw

    rows = []
    for t in TRIALS:
        plans = {}
        for scoped in (False, True):
            kw = dict(units=t["units"], better=t["better"], outcome=t["outcome"],
                      contrast=f"{t['A']} minus {t['B']}", alpha=t["alpha"],
                      ni_margin=(math.log(t["margin"]) if t["ratio"] else t["margin"]),
                      ni_margin_source="the trial's prespecified non-inferiority margin")
            if scoped:
                kw["scope"] = t["scope"]
            plans[scoped] = sw.declare(**kw)
        results = {}
        for scoped, plan in plans.items():
            lvl = 1 - t["alpha"]
            results[scoped] = (plan.analyze(ci=t["ci"], ci_level=lvl, ratio=True) if t["ratio"]
                               else plan.analyze(ci=t["ci"], ci_level=lvl))
        for it in [i for i in build() if i["trial"] == t["id"]]:
            res = results[it["scope_declared"]]
            c = res.check(it["text"], record=False)
            level = ("conflict" if any(p.status == "conflict" for p in c.parts)
                     else "review" if any(p.status == "check" for p in c.parts) else "consistent")
            rows.append(dict(it, level=level,
                             parts=[(p.rule, p.status) for p in c.parts],
                             reasons=[p.reason for p in c.parts if p.status != "consistent"][:3]))
    json.dump(dict(version=sw.__version__, src=src_path, rows=rows),
              open(out_path, "w", encoding="utf-8"), indent=1)
    print(f"{sw.__version__}: {len(rows)} items -> {out_path}")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        items = build()
        import collections
        print(f"{len(items)} items over {len(TRIALS)} declared results")
        print(collections.Counter(i["arm"] for i in items))
        for t in TRIALS:
            c = consort(t)
            print(f"  {t['id']:<12} A_ni_B={c['A_ni_B']!s:<5} B_ni_A={c['B_ni_A']!s:<5} "
                  f"margin={c['margin']:.4f} interval=({c['interval'][0]:.4f}, {c['interval'][1]:.4f})")
    else:
        run(sys.argv[1], sys.argv[2])
