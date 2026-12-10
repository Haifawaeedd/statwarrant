"""Held-out check, written before running: trials and sentences not used while fixing 0.7.1."""
import json, math, sys
import statwarrant as sw
from scipy.stats import norm

def se1(est, bound, level=0.95):  # one-sided bound
    return abs(est - bound) / norm.ppf(level)

# TRACE-2 from published counts (Lancet 2023): 439/705 vs 405/696, mRS 0-1, RR margin 0.937
p1, p2 = 439/705, 405/696
logrr = math.log(p1/p2); se_rr = math.sqrt((1-p1)/439 + (1-p2)/405)
T = [
 dict(id="TRACE-2", contrast="tenecteplase minus alteplase", outcome="mRS 0-1 at 90 days", better="higher",
      margin=-math.log(0.937), units="log risk ratio", est=logrr, se=se_rr, alpha=0.05),
 dict(id="ARISTOTLE", contrast="apixaban minus warfarin", outcome="stroke or systemic embolism", better="lower",
      margin=math.log(1.38), units="log hazard ratio", ci=(0.66, 0.95), ratio=True, alpha=0.05),
 dict(id="CAP-IT dose", contrast="35 to 50 mg/kg per day minus 70 to 90 mg/kg per day",
      outcome="antibiotic re-treatment within 28 days", better="lower", margin=8.0, units="percentage points",
      est=0.2, se=se1(0.2, 4.0), alpha=0.10),
 dict(id="CAP-IT duration", contrast="3-day treatment minus 7-day treatment",
      outcome="antibiotic re-treatment within 28 days", better="lower", margin=8.0, units="percentage points",
      est=0.1, se=se1(0.1, 3.9), alpha=0.10),
 dict(id="ATTEST-2", contrast="tenecteplase minus alteplase", outcome="mRS score distribution at 90 days",
      better="higher", margin=-math.log(0.75), units="log odds ratio", ci=(0.90, 1.27), ratio=True, alpha=0.05),
 dict(id="ACOSOG Z6051 (citing articles)", contrast="laparoscopic resection minus open resection",
      outcome="successful resection", better="higher", margin=6.0, units="percentage points",
      est=-5.3, se=se1(-5.3, -10.8), alpha=0.10),
]
S = {
 "TRACE-2": [("summary (ACC)", "ok", "Among patients with acute ischemic stroke, tenecteplase was noninferior to alteplase."),
             ("constructed", "conflict", "Tenecteplase improved functional outcome compared with alteplase.")],
 "ARISTOTLE": [("authors", "ok", "In patients with atrial fibrillation, apixaban was superior to warfarin in preventing stroke or systemic embolism, caused less bleeding, and resulted in lower mortality."),
               ("constructed", "conflict", "Warfarin was noninferior to apixaban.")],
 "CAP-IT dose": [("authors", "ok", "Among children with community-acquired pneumonia discharged from an emergency department, observational unit, or inpatient ward, further outpatient treatment with oral amoxicillin at a dose of 35 to 50 mg/kg per day was noninferior to a dose of 70 to 90 mg/kg per day."),
                 ("constructed", "conflict", "The lower dose was inferior to the higher dose.")],
 "CAP-IT duration": [("authors", "ok", "3 days was noninferior to 7 days with regard to the need for later antibiotic re-treatment.")],
 "ATTEST-2": [("authors", "ok", "Tenecteplase was non-inferior to alteplase for mRS score distribution at 90 days, but was not superior."),
              ("constructed", "conflict", "Tenecteplase was superior to alteplase for mRS score distribution at 90 days.")],
 "ACOSOG Z6051 (citing articles)": [
     ("published (Acuna 2018)", "ok", "Two recent randomized clinical trials failed to show that laparoscopy was noninferior to open surgery in a composite score of immediate oncologic outcomes."),
     ("published (Acuna 2018)", "ok", "However, it is important to realize that failure to show non-inferiority cannot be used to imply inferiority.")],
}
out = []
for t in T:
    plan = sw.declare(units=t["units"], better=t["better"], outcome=t["outcome"], contrast=t["contrast"],
                      alpha=t["alpha"], ni_margin=t["margin"], ni_margin_source="the trial's prespecified margin")
    res = plan.analyze(ci=t["ci"], ratio=True) if "ci" in t else plan.analyze(estimate=t["est"], se=t["se"])
    ni = res.context.ni
    for kind, expect, text in S[t["id"]]:
        c = res.check(text, record=False)
        lvl = "conflict" if any(p.status == "conflict" for p in c.parts) else (
              "review" if any(p.status == "check" for p in c.parts) else "consistent")
        out.append(dict(trial=t["id"], kind=kind, expect=expect, level=lvl, text=text,
                        parts=[(p.rule, p.status) for p in c.parts],
                        reasons=[p.reason for p in c.parts if p.status != "consistent"][:3],
                        ni_first=ni.first, ni_second=ni.second, interval=[round(x, 4) for x in ni.interval]))
json.dump(dict(version=sw.__version__, rows=out), open(sys.argv[1], "w"), indent=1)
for r in out:
    print(f"{r['trial'][:16]:16s} {r['expect']:8s} -> {r['level']:10s} NI={r['ni_first']},{r['ni_second']} {r['parts']} | {r['text'][:60]}")
