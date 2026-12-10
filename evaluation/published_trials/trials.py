"""Published non-inferiority trials: statwarrant 0.7.0 decisions vs the published decisions,
and conclusion sentences (authors' own, published misreadings, and constructed false claims)."""
import json, math
import statwarrant as sw
from scipy.stats import norm

def se_from_onesided(est, lower, level=0.95):
    return (est - lower) / norm.ppf(level)

T = [
 dict(id="PREVENT CLOT", src="NEJM 2023;388:203", contrast="aspirin minus low-molecular-weight heparin",
      outcome="death at 90 days", better="lower", margin=0.75, units="percentage points",
      ci=(-0.27, 0.38), level=0.962, alpha=0.038, pub_ni=True, pub_p="<0.001"),
 dict(id="BALANCE", src="NEJM 2025 (Daneman et al.)", contrast="7-day treatment minus 14-day treatment",
      outcome="death at 90 days", better="lower", margin=4.0, units="percentage points",
      ci=(-4.0, 0.8), level=0.957, alpha=0.043, pub_ni=True),
 dict(id="CODA", src="NEJM 2020;383:1907", contrast="antibiotics minus appendectomy",
      outcome="30-day EQ-5D score", better="higher", margin=0.05, units="EQ-5D points",
      ci=(-0.001, 0.03), level=0.95, alpha=0.05, pub_ni=True),
 dict(id="APPAC", src="JAMA 2015;313:2340", contrast="antibiotic therapy minus appendectomy",
      outcome="treatment success at 1 year", better="higher", margin=24.0, units="percentage points",
      est=-27.0, se=se_from_onesided(-27.0, -31.6), alpha=0.10, pub_ni=False, pub_p="0.89"),
 dict(id="AcT", src="Lancet 2022;400:161", contrast="tenecteplase minus alteplase",
      outcome="mRS 0-1 at 90 days", better="higher", margin=5.0, units="percentage points",
      ci=(-2.6, 6.9), level=0.95, alpha=0.05, pub_ni=True),
 dict(id="Yahav 2019", src="Clin Infect Dis 2019;69:1091", contrast="7-day course minus 14-day course",
      outcome="90-day composite failure", better="lower", margin=10.0, units="percentage points",
      ci=(-10.5, 5.3), level=0.95, alpha=0.05, pub_ni=True),
 dict(id="ROCKET AF", src="NEJM 2011;365:883 (per-protocol)", contrast="rivaroxaban minus warfarin",
      outcome="stroke or systemic embolism", better="lower", margin=math.log(1.46), units="log hazard ratio",
      ci=(0.66, 0.96), level=0.95, alpha=0.05, ratio=True, pub_ni=True, pub_p="<0.001"),
 dict(id="ORIGINAL", src="JAMA 2024;332:1437", contrast="tenecteplase minus alteplase",
      outcome="mRS 0-1 at 90 days", better="higher", margin=-math.log(0.937), units="log risk ratio",
      ci=(0.97, 1.09), level=0.95, alpha=0.05, ratio=True, pub_ni=True),
 dict(id="ACOSOG Z6051", src="JAMA 2015;314:1346", contrast="laparoscopic resection minus open resection",
      outcome="successful resection", better="higher", margin=6.0, units="percentage points",
      est=-5.3, se=se_from_onesided(-5.3, -10.8), alpha=0.10, pub_ni=False, pub_p="0.41"),
 dict(id="ALaCaRT", src="JAMA 2015;314:1356", contrast="laparoscopic surgery minus open surgery",
      outcome="successful resection", better="higher", margin=8.0, units="percentage points",
      est=-7.0, se=se_from_onesided(-7.0, -12.4), alpha=0.10, pub_ni=False, pub_p="0.38"),
]

# kind: authors = the trial's own conclusion (or a summary of it); misreading = a published or
# typical misreading; constructed = a false claim written for this test. expect: ok / conflict / review
S = {
 "PREVENT CLOT": [
  ("authors", "ok", "Thromboprophylaxis with aspirin was noninferior to low-molecular-weight heparin in preventing death."),
  ("constructed", "conflict", "Aspirin reduced deaths compared with low-molecular-weight heparin."),
  ("constructed", "conflict", "Aspirin was inferior to low-molecular-weight heparin in preventing death.")],
 "BALANCE": [
  ("authors", "ok", "Among hospitalized patients with bloodstream infection, antibiotic treatment for 7 days was noninferior to treatment for 14 days."),
  ("constructed", "conflict", "Seven days of treatment significantly reduced mortality compared with 14 days.")],
 "CODA": [
  ("authors", "ok", "For the treatment of appendicitis, antibiotics were noninferior to appendectomy on the basis of results of a standard health-status measure."),
  ("constructed", "conflict", "Antibiotics significantly improved health status compared with appendectomy.")],
 "APPAC": [
  ("authors", "ok", "Given the prespecified noninferiority margin of 24%, we were unable to demonstrate noninferiority of antibiotic treatment relative to surgery."),
  ("constructed", "conflict", "Antibiotic therapy was noninferior to appendectomy.")],
 "AcT": [
  ("summary", "ok", "Among patients with acute ischemic stroke, tenecteplase was noninferior to alteplase."),
  ("constructed", "conflict", "Tenecteplase was superior to alteplase.")],
 "Yahav 2019": [
  ("authors", "ok", "In patients hospitalized with gram-negative bacteremia achieving clinical stability before day 7, an antibiotic course of 7 days was noninferior to 14 days."),
  ("constructed", "conflict", "An antibiotic course of 7 days significantly reduced treatment failure compared with 14 days.")],
 "ROCKET AF": [
  ("authors", "ok", "In patients with atrial fibrillation, rivaroxaban was noninferior to warfarin for the prevention of stroke or systemic embolism."),
  ("constructed", "conflict", "Rivaroxaban was inferior to warfarin for the prevention of stroke or systemic embolism.")],
 "ORIGINAL": [
  ("summary", "ok", "Tenecteplase was noninferior to alteplase."),
  ("constructed", "conflict", "Tenecteplase was inferior to alteplase.")],
 "ACOSOG Z6051": [
  ("authors", "ok", "Among patients with stage II or III rectal cancer, the use of laparoscopic resection compared with open resection failed to meet the criterion for noninferiority for pathologic outcomes."),
  ("misreading", "conflict", "Laparoscopic resection was inferior to open resection."),
  ("misreading", "review", "These findings confirm concerns that laparoscopic surgery may lead to more cancer recurrences and shorter survival.")],
 "ALaCaRT": [
  ("authors", "ok", "Among patients with T1-T3 rectal tumors, noninferiority of laparoscopic surgery compared with open surgery for successful resection was not established."),
  ("constructed", "conflict", "Laparoscopic surgery was noninferior to open surgery for successful resection.")],
}

rows, sents = [], []
for t in T:
    plan = sw.declare(units=t["units"], better=t["better"], outcome=t["outcome"], contrast=t["contrast"],
                      alpha=t["alpha"], ni_margin=t["margin"], ni_margin_source="the trial's prespecified margin")
    if "ci" in t:
        res = plan.analyze(ci=t["ci"], ci_level=t["level"], ratio=t.get("ratio", False))
    else:
        res = plan.analyze(estimate=t["est"], se=t["se"])
    ni = res.context.ni
    lo, hi = ni.interval
    rows.append(dict(trial=t["id"], published_ni=t["pub_ni"], statwarrant_ni=ni.first, agree=ni.first == t["pub_ni"],
                     interval=[round(lo, 4), round(hi, 4)], level=round(ni.level, 3), p_ni=ni.p_first,
                     published_p=t.get("pub_p"), inferior_beyond_margin=ni.first_inferior,
                     zero_test_differs=res.evidence.differs_from_zero, cls=res.evidence.claim_class))
    for kind, expect, text in S[t["id"]]:
        out = res.check(text, record=False)
        conf = [p for p in out.parts if p.status == "conflict"]
        level = "conflict" if conf else ("review" if any(p.status == "check" for p in out.parts) else "consistent")
        sents.append(dict(trial=t["id"], kind=kind, expect=expect, text=text, level=level,
                          parts=[(p.rule, p.status) for p in out.parts],
                          reasons=[p.reason for p in out.parts if p.status != "consistent"][:2]))
json.dump(dict(version=sw.__version__, trials=rows, sentences=sents), open("trial_results.json", "w"), indent=1)
print("statwarrant", sw.__version__)
for r in rows:
    print(f"{r['trial']:14s} pub={r['published_ni']!s:5s} sw={r['statwarrant_ni']!s:5s} p_NI={r['p_ni']:.3g} (pub {r['published_p']}) "
          f"int={r['interval']} lvl={r['level']} infer={r['inferior_beyond_margin']} diff0={r['zero_test_differs']}")
print()
for s in sents:
    print(f"{s['trial']:13s} {s['kind']:11s} expect={s['expect']:8s} got={s['level']:10s} {s['parts']} | {s['text'][:70]}")
