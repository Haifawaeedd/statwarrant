"""Several declared results, and claims linked to the result they are about (added in 0.7.0).

A conclusion often mentions more than one outcome or a subgroup: "Treatment A improved
progression-free survival but not overall survival, particularly in HER-2-positive patients."
Checked against one result, every claim is judged against that result, which is wrong for the
claims about the others. :class:`ResultSet` holds one result per declared outcome or subgroup,
splits a text into clauses, and checks each clause against the result it names.

Linking is by the words of each result's declared outcome and subgroup. It is a heuristic,
reported with every check: a clause that names no declared result is checked against the
primary result (the first one), where claims about other outcomes are sent to review; a clause
that names several results equally is left unlinked and sent to review.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Mapping, Optional, Sequence, Union

from .claims import CHECK, CheckResult, Part, _outcome_words

_GENERIC = set("""rate rates score scores time to of the a an at in on for with and or by from level levels
mean change total median patients participants""".split())
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z(])")
_CLAUSE = re.compile(r";\s+|,?\s+\b(?:but|whereas|while|although|however)\b\s+")


def _words(text: str) -> set:
    return set(re.findall(r"[a-z0-9][a-z0-9-]*", text.lower()))


def _name_words(text: Optional[str]) -> set:
    if not text:
        return set()
    words = _outcome_words(text) | _words(text)
    words |= {p for w in list(words) if "-" in w for p in w.split("-")}
    return {w for w in words if w not in _GENERIC and len(w) > 1}


@dataclass(frozen=True)
class LinkedCheck:
    """One clause, the result it was checked against, and why."""

    text: str
    result: Optional[str]        # the label of the result used, or None
    link: str                    # "named", "primary" or "ambiguous"
    check: CheckResult

    def to_dict(self) -> dict:
        return {"text": self.text, "result": self.result, "link": self.link, "check": self.check.to_dict()}


class ResultSet:
    """Results for several outcomes or subgroups of one study, checked together.

    ``results`` is a list (the first is the primary result) or a mapping from labels to results.
    Each result should declare its ``outcome`` (and ``subgroup`` for a subgroup result).
    """

    def __init__(self, results: Union[Sequence, Mapping[str, object]]):
        if isinstance(results, Mapping):
            items = list(results.items())
        else:
            items = [(None, r) for r in results]
        if not items:
            raise ValueError("a ResultSet needs at least one result")
        self.labels: List[str] = []
        self.results = []
        for label, res in items:
            plan = res.plan
            name = label or res.label or plan.outcome or f"result {len(self.results) + 1}"
            if plan.subgroup and not label and not res.label:
                name = f"{name} ({plan.subgroup})"
            if name in self.labels:
                raise ValueError(f"two results have the same label {name!r}; pass a mapping with distinct labels")
            self.labels.append(name)
            self.results.append(res)
        if not any(r.plan.outcome for r in self.results):
            raise ValueError("declare outcome='...' for the results, so claims can be linked to them")

    def _link(self, clause: str):
        words = _words(clause)
        words |= _outcome_words(clause)
        scores = []
        for i, res in enumerate(self.results):
            plan = res.plan
            o = _name_words(plan.outcome)
            s = _name_words(plan.subgroup)
            hit_o = len(o & words)
            hit_s = len(s & words)
            if plan.subgroup and not hit_s:
                continue  # a subgroup result is used only when its subgroup is named
            if hit_o or hit_s:
                scores.append((hit_s, hit_o, i))
        if not scores:
            return 0, "primary"
        scores.sort(reverse=True)
        if len(scores) > 1 and scores[0][:2] == scores[1][:2]:
            return None, "ambiguous"
        return scores[0][2], "named"

    def clauses(self, text: str) -> List[str]:
        out = []
        for sentence in _SENTENCE.split(text.strip()):
            out += [c.strip() for c in _CLAUSE.split(sentence) if c and c.strip()]
        return out

    def check(self, text: str) -> List[LinkedCheck]:
        """Check every clause of ``text`` against the result it names. Warnings only, never a clearance."""
        out = []
        for clause in self.clauses(text):
            i, link = self._link(clause)
            if i is None:
                res = self.results[0].check(clause, record=False)
                parts = tuple(p if p.status == CHECK else Part(
                    p.rule, p.text, CHECK, "This clause names more than one declared result equally, so it was "
                    "not judged against any one of them. Against the primary result: " + p.reason,
                    "Split the claim by outcome, or check it by hand.", p.spans) for p in res.parts)
                res = CheckResult(res.sentence, parts, res.unchecked)
                out.append(LinkedCheck(clause, None, link, res))
                continue
            out.append(LinkedCheck(clause, self.labels[i], link, self.results[i].check(clause, record=False)))
        return out

    def to_markdown(self, checks: Sequence[LinkedCheck]) -> str:
        lines = ["| Clause | Checked against | Link | Conflicts | To verify |", "| --- | --- | --- | --- | --- |"]
        for c in checks:
            conflicts = sum(p.status == "conflict" for p in c.check.parts)
            todo = sum(p.status == "check" for p in c.check.parts)
            lines.append(f"| {c.text} | {c.result or 'none'} | {c.link} | {conflicts} | {todo} |")
        return "\n".join(lines)
