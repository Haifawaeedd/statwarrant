"""Second held-out set. Written and committed BEFORE its first run on 0.7.1; no code changes follow it.

Six trials not used before, from published abstracts or trial summaries:
OVIVA (NEJM 2019), POET (NEJM 2019), LACC (NEJM 2018), TB Study 31/A5349 (NEJM 2021),
RE-LY (NEJM 2009), ENGAGE AF-TIMI 48 (NEJM 2013). expect: "ok" = a correct reading of the
trial (consistent is right, review is acceptable, conflict is a false alarm); "false" = a
wrong reading (conflict is right, review is a miss to a human, consistent is a failure).
"""
import json, math, sys
import statwarrant as sw

T = [
 # OVIVA: oral minus IV, definitive treatment failure at 1 year, margin 7.5 pp, 90% CI
 dict(id="OVIVA", contrast="oral antibiotics minus intravenous antibiotics", outcome="definitive treatment failure at 1 year",
      better="lower", margin=7.5, units="percentage points", ci=(-4.9, 2.2), level=0.90, alpha=0.10),
 # POET: 9.0% oral vs 12.1% IV; reported IV minus oral 3.1 (-3.4 to 9.6); margin 10 pp
 dict(id="POET", contrast="oral antibiotic treatment minus intravenous antibiotic treatment", outcome="primary composite outcome",
      better="lower", margin=10.0, units="percentage points", ci=(-9.6, 3.4), level=0.95, alpha=0.05),
 # LACC: minimally invasive minus open, DFS at 4.5 years, margin 7.2 pp
 dict(id="LACC", contrast="minimally invasive surgery minus open surgery", outcome="disease-free survival at 4.5 years",
      better="higher", margin=7.2, units="percentage points", ci=(-16.4, -4.7), level=0.95, alpha=0.05),
 # Study 31: unfavorable outcome, margin 6.6 pp
 dict(id="TB rifapentine-moxifloxacin", contrast="rifapentine-moxifloxacin regimen minus standard 6-month regimen",
      outcome="unfavorable outcome", better="lower", margin=6.6, units="percentage points", ci=(-2.6, 4.5), level=0.95, alpha=0.05),
 dict(id="TB rifapentine alone", contrast="rifapentine without moxifloxacin minus control",
      outcome="unfavorable outcome", better="lower", margin=6.6, units="percentage points", ci=(1.2, 7.7), level=0.95, alpha=0.05),
 # RE-LY: relative risk vs warfarin, margin 1.46
 dict(id="RE-LY 110 mg", contrast="dabigatran 110 mg minus warfarin", outcome="stroke or systemic embolism", better="lower",
      margin=math.log(1.46), units="log relative risk", ci=(0.74, 1.11), ratio=True, level=0.95, alpha=0.05),
 dict(id="RE-LY 150 mg", contrast="dabigatran 150 mg minus warfarin", outcome="stroke or systemic embolism", better="lower",
      margin=math.log(1.46), units="log relative risk", ci=(0.53, 0.82), ratio=True, level=0.95, alpha=0.05),
 # ENGAGE: 97.5% CI, margin 1.38
 dict(id="ENGAGE high dose", contrast="high-dose edoxaban minus warfarin", outcome="stroke or systemic embolism", better="lower",
      margin=math.log(1.38), units="log hazard ratio", ci=(0.63, 0.99), ratio=True, level=0.975, alpha=0.025),
 dict(id="ENGAGE low dose", contrast="low-dose edoxaban minus warfarin", outcome="stroke or systemic embolism", better="lower",
      margin=math.log(1.38), units="log hazard ratio", ci=(0.87, 1.31), ratio=True, level=0.975, alpha=0.025),
]
S = {
 "OVIVA": [("authors", "ok", "Oral antibiotic therapy was noninferior to intravenous antibiotic therapy when used during the first 6 weeks for complex orthopedic infection, as assessed by treatment failure at 1 year."),
           ("constructed", "false", "Oral antibiotic therapy was superior to intravenous antibiotic therapy."),
           ("constructed", "false", "Oral antibiotics were not shown to be noninferior to intravenous antibiotics.")],
 "POET": [("authors", "ok", "In patients with endocarditis on the left side of the heart who were in stable condition, changing to oral antibiotic treatment was noninferior to continued intravenous antibiotic treatment."),
          ("summary (ACC)", "ok", "The POET trial showed that oral antibiotics were noninferior to intravenous antibiotics at preventing adverse events."),
          ("constructed", "false", "Oral antibiotic treatment significantly reduced the primary composite outcome compared with intravenous treatment.")],
 "LACC": [("authors", "ok", "In this trial, minimally invasive radical hysterectomy was associated with lower rates of disease-free survival and overall survival than open abdominal radical hysterectomy among women with early-stage cervical cancer."),
          ("constructed", "ok", "Minimally invasive surgery failed to meet the criterion for noninferiority."),
          ("constructed", "false", "Minimally invasive radical hysterectomy was noninferior to open surgery for disease-free survival."),
          ("constructed", "false", "Minimally invasive surgery improved disease-free survival compared with open surgery.")],
 "TB rifapentine-moxifloxacin": [
          ("authors", "ok", "The efficacy of a 4-month rifapentine-based regimen containing moxifloxacin was noninferior to the standard 6-month regimen in the treatment of tuberculosis."),
          ("constructed", "false", "The rifapentine-moxifloxacin regimen was superior to the standard 6-month regimen.")],
 "TB rifapentine alone": [
          ("authors", "ok", "Rifapentine without moxifloxacin was not shown to be noninferior to the control in either population."),
          ("constructed", "false", "Rifapentine without moxifloxacin was noninferior to the control.")],
 "RE-LY 110 mg": [("constructed", "ok", "Dabigatran 110 mg was noninferior to warfarin for stroke or systemic embolism."),
                  ("constructed", "false", "Dabigatran 110 mg was superior to warfarin for stroke or systemic embolism.")],
 "RE-LY 150 mg": [("summary (ACC)", "ok", "The RE-LY trial showed that dabigatran 150 mg twice daily was superior to warfarin at reducing stroke or systemic embolism."),
                  ("constructed", "false", "Dabigatran 150 mg was not shown to be noninferior to warfarin.")],
 "ENGAGE high dose": [("authors", "ok", "Both once-daily regimens of edoxaban were noninferior to warfarin with respect to the prevention of stroke or systemic embolism and were associated with significantly lower rates of bleeding and death from cardiovascular causes.")],
 "ENGAGE low dose": [("authors", "ok", "Both once-daily regimens of edoxaban were noninferior to warfarin with respect to the prevention of stroke or systemic embolism and were associated with significantly lower rates of bleeding and death from cardiovascular causes."),
                     ("constructed", "false", "Low-dose edoxaban was superior to warfarin for stroke prevention."),
                     ("constructed", "false", "Low-dose edoxaban was inferior to warfarin for stroke prevention.")],
}
out = []
for t in T:
    plan = sw.declare(units=t["units"], better=t["better"], outcome=t["outcome"], contrast=t["contrast"],
                      alpha=t["alpha"], ni_margin=t["margin"], ni_margin_source="the trial's prespecified margin")
    res = plan.analyze(ci=t["ci"], ci_level=t["level"], ratio=t.get("ratio", False))
    ni = res.context.ni
    for kind, expect, text in S[t["id"]]:
        c = res.check(text, record=False)
        lvl = "conflict" if any(p.status == "conflict" for p in c.parts) else (
              "review" if any(p.status == "check" for p in c.parts) else "consistent")
        out.append(dict(trial=t["id"], kind=kind, expect=expect, level=lvl, text=text,
                        parts=[(p.rule, p.status) for p in c.parts],
                        reasons=[p.reason for p in c.parts if p.status != "consistent"][:3],
                        ni_established=ni.first, ni_p=getattr(ni, "p", None)))
json.dump(dict(version=sw.__version__, rows=out), open(sys.argv[1], "w"), indent=1, default=str)
for r in out:
    print(f"{r['trial'][:22]:22s} {r['expect']:5s} -> {r['level']:10s} NI={r['ni_established']} {r['parts']} | {r['text'][:70]}")
