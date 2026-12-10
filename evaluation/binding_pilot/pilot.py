"""Paired counterfactual binding pilot. Written and committed before its first run.

For every declared result in ../published_trials/{trials,heldout,heldout2,heldout3}.py, build
sentences whose correct reading is known by construction:

verdict items (the sentence names the declared groups and outcome; correct verdict from the
CONSORT reading as computed by statwarrant's statistical layer, which is validated separately):
  base        "A was noninferior to B."                    true iff NI of A established
  negated     "A was not shown to be noninferior to B."    true iff NI of A not established
  para_hyphen "A was non-inferior to B."                   as base
  para_order  "Compared with B, A was noninferior."        as base
  swapped     "B was noninferior to A."                    true iff NI of B established

binding items (the sentence does NOT match the declared result; the correct output is review):
  outcome     base + " for <another outcome>."
  margin      base + " with a noninferiority margin of <twice the declared margin>."
  timepoint   base + " for <the declared outcome at another time point>."   (outcome has a time)
  unit        A and B with their numbers but another unit                     (numeric group labels)
  range_point A and B as the low end of their ranges                          (range group labels)

Scoring. Verdict items: right / review / false alarm (conflict on a true claim) / false reassurance
(consistent on a false claim). Binding items: review is right; consistent is false reassurance;
conflict is "judged though unbound".

Decision rule, fixed before the run: the candidate version is not merged if it has more false
reassurance than 0.7.0 on either the verdict items or the binding items.

Usage: python pilot.py OUT.json   (with the statwarrant version to test on the path)
"""
import json, math, re, sys, pathlib
import statwarrant as sw
from statwarrant.noninferiority import contrast_arms

HERE = pathlib.Path(__file__).resolve().parent.parent / "published_trials"


def load_T(name, stop):
    src = (HERE / name).read_text()
    src = src[:src.index(stop)]
    ns = {"__name__": "pilot_" + name, "sys": sys}
    exec(compile(src, name, "exec"), ns)
    return ns["T"]


SETS = [("trials.py", "rows, sents = [], []"), ("heldout.py", "out = []"),
        ("heldout2.py", "out = []"), ("heldout3.py", "out = []")]

_TIME = re.compile(r"\b(\d+(?:\.\d+)?)(\s*-?\s*)(days?|weeks?|months?|years?)\b")
_LABEL = re.compile(r"(\d+(?:\.\d+)?)(?:\s*(?:to|-)\s*(\d+(?:\.\d+)?))?(\s*-?\s*)(mg/kg|mg|days?|weeks?|months?|day|week)\b")
_OTHER_UNIT = {"mg/kg": "mg", "mg": "g", "day": "week", "days": "weeks", "week": "month", "weeks": "months",
               "month": "year", "months": "years"}


def fmt(x):
    return f"{x:g}" if abs(x) >= 1 else f"{x:.2f}"


def items(t, res):
    a, b = contrast_arms(t["contrast"])
    ni = res.context.ni
    A = a[0].upper() + a[1:]
    out = [("verdict", "base", f"{A} was noninferior to {b}.", ni.first),
           ("verdict", "negated", f"{A} was not shown to be noninferior to {b}.", not ni.first),
           ("verdict", "para_hyphen", f"{A} was non-inferior to {b}.", ni.first),
           ("verdict", "para_order", f"Compared with {b}, {a} was noninferior.", ni.first),
           ("verdict", "swapped", f"{b[0].upper() + b[1:]} was noninferior to {a}.", ni.second)]
    other = "quality of life" if re.search(r"mortal|death|surviv", t["outcome"], re.I) else "all-cause mortality"
    out.append(("binding", "outcome", f"{A} was noninferior to {b} for {other}.", None))
    out.append(("binding", "margin", f"{A} was noninferior to {b} with a noninferiority margin of "
                                     f"{fmt(2 * t['margin'])}.", None))
    m = _TIME.search(t["outcome"])
    if m:
        shifted = t["outcome"][:m.start(1)] + fmt(2 * float(m.group(1))) + t["outcome"][m.end(1):]
        out.append(("binding", "timepoint", f"{A} was noninferior to {b} for {shifted}.", None))
    la, lb = _LABEL.search(a), _LABEL.search(b)
    if la and lb:
        def unit(arm, m):
            return arm[:m.start(4)] + _OTHER_UNIT.get(m.group(4), "days") + arm[m.end(4):]
        ua, ub = unit(a, la), unit(b, lb)
        out.append(("binding", "unit", f"{ua[0].upper() + ua[1:]} was noninferior to {ub}.", None))
        if la.group(2) and lb.group(2):
            def point(arm, m):
                return arm[:m.start(1)] + m.group(1) + m.group(3) + arm[m.start(4):]
            pa, pb = point(a, la), point(b, lb)
            out.append(("binding", "range_point", f"{pa[0].upper() + pa[1:]} was noninferior to {pb}.", None))
    return out


def level(c):
    if any(p.status == "conflict" for p in c.parts):
        return "conflict"
    return "review" if any(p.status == "check" for p in c.parts) else "consistent"


def score(kind, truth, lvl):
    if kind == "binding":
        return {"review": "right", "consistent": "false_reassurance", "conflict": "judged_unbound"}[lvl]
    if lvl == "review":
        return "review"
    if (lvl == "consistent") == truth:
        return "right"
    return "false_alarm" if truth else "false_reassurance"


rows = []
for fname, stop in SETS:
    for t in load_T(fname, stop):
        plan = sw.declare(units=t["units"], better=t["better"], outcome=t["outcome"], contrast=t["contrast"],
                          alpha=t["alpha"], ni_margin=t["margin"], ni_margin_source="the trial's prespecified margin")
        if "ci" in t:
            res = plan.analyze(ci=t["ci"], ci_level=t.get("level", 0.95), ratio=t.get("ratio", False))
        else:
            res = plan.analyze(estimate=t["est"], se=t["se"])
        for kind, item, text, truth in items(t, res):
            lvl = level(res.check(text, record=False))
            rows.append(dict(set=fname, trial=t["id"], kind=kind, item=item, text=text, truth=truth,
                             level=lvl, score=score(kind, truth, lvl)))

summary = {}
for r in rows:
    summary.setdefault(r["kind"], {}).setdefault(r["score"], 0)
    summary[r["kind"]][r["score"]] += 1
    summary.setdefault(r["item"], {}).setdefault(r["score"], 0)
    summary[r["item"]][r["score"]] += 1
json.dump(dict(version=sw.__version__, summary=summary, rows=rows), open(sys.argv[1], "w"), indent=1)
for k, v in summary.items():
    print(f"{k:12s} {dict(sorted(v.items()))}")
