"""Second binding pilot: new wording templates, written after the fixes from pilot.py and committed
before its only run. Same declared results, scoring and decision rule as pilot.py.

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
    cap = lambda s: s[0].upper() + s[1:]
    A, B = cap(a), cap(b)
    out = [("verdict", "proved", f"{A} proved noninferior to {b}.", ni.first),
           ("verdict", "demonstrated", f"Noninferiority of {a} to {b} was demonstrated.", ni.first),
           ("verdict", "met_criterion", f"{A} met the criterion for noninferiority compared with {b}.", ni.first),
           ("verdict", "not_met", f"{A} did not meet the noninferiority criterion relative to {b}.", not ni.first),
           ("verdict", "fronted_relative", f"Relative to {b}, {a} was noninferior.", ni.first),
           ("verdict", "swapped_shown", f"{B} was shown to be noninferior to {a}.", ni.second)]
    other = "hospital length of stay" if re.search(r"quality", t["outcome"], re.I) else "quality of life"
    out.append(("binding", "outcome_terms", f"{A} was noninferior to {b} in terms of {other}.", None))
    out.append(("binding", "outcome_respect", f"{A} was noninferior to {b} with respect to serious adverse events.", None))
    out.append(("binding", "margin_paren", f"{A} was noninferior to {b} (noninferiority margin {fmt(t['margin'] / 2)}).", None))
    m = _TIME.search(t["outcome"])
    if m:
        core = (t["outcome"][:m.start()] + t["outcome"][m.end():]).replace("  ", " ").strip(" -")
        core = re.sub(r"\b(?:at|within|after|by)\s*$", "", core).strip()
        unit = m.group(3) if m.group(3).endswith("s") else m.group(3) + "s"
        out.append(("binding", "timepoint_after", f"{A} was noninferior to {b} for {core} at {fmt(3 * float(m.group(1)))} {unit}.", None))
    la, lb = _LABEL.search(a), _LABEL.search(b)
    if la and lb:
        swap = {"mg/kg": "mcg", "mg": "mcg", "day": "hour", "days": "hours", "week": "day", "weeks": "days",
                "month": "week", "months": "weeks"}
        def unit2(arm, m):
            return arm[:m.start(4)] + swap.get(m.group(4), "hours") + arm[m.end(4):]
        ua, ub = unit2(a, la), unit2(b, lb)
        out.append(("binding", "unit_other", f"{cap(ua)} proved noninferior to {ub}.", None))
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
