"""Third held-out set. Written and committed BEFORE its first run, after the fixes found by heldout2.py.
No code changes follow it.

Four trials not used before (five comparisons), from published abstracts or ACC summaries:
NOBLE (Lancet 2016), PARTNER 3 (NEJM 2019), REMoxTB (NEJM 2014, two regimens), EXCEL (NEJM 2016).
expect: "ok" = a correct reading (consistent right, review acceptable, conflict a false alarm);
"false" = a wrong reading (conflict right, review a miss to a human, consistent a failure).
"""
import json, math, sys
import statwarrant as sw

T = [
 # NOBLE: PCI vs CABG, 5-year MACCE, HR 1.48 (95% CI 1.11-1.96), margin HR 1.35
 dict(id="NOBLE", contrast="PCI minus CABG", outcome="major adverse cardiac or cerebrovascular events", better="lower",
      margin=math.log(1.35), units="log hazard ratio", ci=(1.11, 1.96), ratio=True, level=0.95, alpha=0.05),
 # PARTNER 3: TAVR vs SAVR, death, stroke or rehospitalization at 1 year, -6.6 (-10.8 to -2.5), margin 6 pp
 dict(id="PARTNER 3", contrast="TAVR minus SAVR", outcome="death, stroke, or rehospitalization at 1 year", better="lower",
      margin=6.0, units="percentage points", ci=(-10.8, -2.5), level=0.95, alpha=0.05),
 # REMoxTB: unfavourable outcome, margin 6 pp, 97.5% CIs: 6.1 (1.7 to 10.5) and 11.4 (6.7 to 16.1)
 dict(id="REMoxTB isoniazid arm", contrast="moxifloxacin-isoniazid regimen minus control regimen",
      outcome="unfavorable outcome", better="lower", margin=6.0, units="percentage points", ci=(1.7, 10.5),
      level=0.975, alpha=0.025),
 dict(id="REMoxTB ethambutol arm", contrast="moxifloxacin-ethambutol regimen minus control regimen",
      outcome="unfavorable outcome", better="lower", margin=6.0, units="percentage points", ci=(6.7, 16.1),
      level=0.975, alpha=0.025),
 # EXCEL: PCI vs CABG, 0.7 pp, upper one-sided 97.5% limit 4.0, margin 4.2
 dict(id="EXCEL", contrast="PCI minus CABG", outcome="death, stroke, or myocardial infarction at 3 years", better="lower",
      margin=4.2, units="percentage points", est=0.7, se=(4.0 - 0.7) / 1.959964, alpha=0.05),
]
S = {
 "NOBLE": [("authors", "ok", "The findings of this study suggest that CABG might be better than PCI for treatment of left main stem coronary artery disease."),
           ("authors (results)", "ok", "CABG was significantly better than PCI."),
           ("summary (ACC)", "ok", "The NOBLE trial showed that PCI with biodegradable polymer DES (88% biolimus) is inferior to CABG for clinical outcomes at 5 years following revascularization of unprotected left main lesions."),
           ("constructed", "ok", "Noninferiority of PCI to CABG was not established."),
           ("constructed", "false", "PCI was noninferior to CABG for major adverse cardiac or cerebrovascular events."),
           ("constructed", "false", "PCI was superior to CABG.")],
 "PARTNER 3": [("summary (ACC)", "ok", "Among low-risk patients with aortic stenosis, TAVR was superior to SAVR at preventing death, stroke, or rehospitalization at 1 year."),
               ("constructed", "ok", "TAVR was noninferior to SAVR for death, stroke, or rehospitalization at 1 year."),
               ("constructed", "false", "TAVR was not shown to be noninferior to SAVR."),
               ("constructed", "false", "SAVR was superior to TAVR."),
               ("constructed", "false", "TAVR was inferior to SAVR.")],
 "REMoxTB isoniazid arm": [
               ("authors", "ok", "However, noninferiority for these regimens was not shown, which indicates that shortening treatment to 4 months was not effective in this setting."),
               ("constructed", "false", "The moxifloxacin-isoniazid regimen was noninferior to the control regimen.")],
 "REMoxTB ethambutol arm": [
               ("authors", "ok", "However, noninferiority for these regimens was not shown, which indicates that shortening treatment to 4 months was not effective in this setting."),
               ("constructed", "ok", "The moxifloxacin-ethambutol regimen was inferior to the control regimen."),
               ("constructed", "false", "The moxifloxacin-ethambutol regimen was superior to the control regimen.")],
 "EXCEL": [("authors", "ok", "In patients with left main coronary artery disease and low or intermediate SYNTAX scores by site assessment, PCI with everolimus-eluting stents was noninferior to CABG with respect to the rate of the composite end point of death, stroke, or myocardial infarction at 3 years."),
           ("constructed", "false", "PCI was superior to CABG with respect to death, stroke, or myocardial infarction."),
           ("constructed", "false", "PCI was inferior to CABG."),
           ("constructed", "false", "Noninferiority of PCI to CABG was not established.")],
}
out = []
for t in T:
    plan = sw.declare(units=t["units"], better=t["better"], outcome=t["outcome"], contrast=t["contrast"],
                      alpha=t["alpha"], ni_margin=t["margin"], ni_margin_source="the trial's prespecified margin")
    res = (plan.analyze(ci=t["ci"], ci_level=t["level"], ratio=t.get("ratio", False)) if "ci" in t
           else plan.analyze(estimate=t["est"], se=t["se"]))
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
