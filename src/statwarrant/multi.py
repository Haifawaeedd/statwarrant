"""Several declared results, and claims linked to the result they are about (added in 0.7.0).

A conclusion often mentions more than one outcome or a subgroup: "Treatment A improved
progression-free survival but not overall survival, particularly in HER-2-positive patients."
Checked against one result, every claim is judged against that result, which is wrong for the
claims about the others. :class:`ResultSet` holds one result per declared outcome or subgroup,
splits a text into clauses, and checks each clause against the result it names.

Linking is by the words of each result's declared outcome and subgroup. It is a heuristic,
reported with every check. Explicit outcomes and population scopes are matched jointly.
Ties and unrepresented scopes are sent to review without testing against another result.
Ordinary text with no detected scope can still fall back to the primary whole-cohort result.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Mapping, Optional, Sequence, Union

from .claims import (
    CHECK, MAX_SENTENCE_CHARS, CheckResult, Part, _COMPILED, _normalize, _OUTCOME_MENTION, _outcome_words,
    _SUBGROUP_SCOPE,
)

_GENERIC = set("""rate rates score scores time to of the a an at in on for with and or by from level levels
mean change total median patients participants""".split())
_BOUNDARY = re.compile(
    r"[()\[\]]|(?<=[.!?])\s+(?=[A-Z(])|;\s*|(?<!\s),?\s+\b(?:but|whereas|while|although|however)\b\s+"
)
_SUBGROUP_MENTION = next(pattern for rule, pattern in _COMPILED if rule == "subgroup")


def _subgroup_name(name: str) -> str:
    # Preserve every meaningful token; a shared biomarker prefix is not a match.
    return " ".join(re.findall(r"[a-z0-9]+", name))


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
    link: str                    # "named", "primary", "ambiguous" or "unmatched"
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
        original, _ = _normalize(clause)
        words = _name_words(original)
        literal = f" {_subgroup_name(original)} "
        scopes = [m for m in _SUBGROUP_MENTION.finditer(original)
                  if not re.search(r"(?<!sub)group\b", m.group())
                  and _SUBGROUP_SCOPE.search(original[max(0, m.start() - 25):m.end() + 60])]
        mentions = [_outcome_words(m.group()) for m in _OUTCOME_MENTION.finditer(original)]
        # Score detected endpoints independently before applying the population constraint.
        # A PFS subgroup cannot be satisfied by an overall-survival subgroup result.
        endpoint = {i for i, res in enumerate(self.results) if res.plan.outcome}

        def strongest(mention, *, partial):
            scores = {}
            for i, res in enumerate(self.results):
                name = _name_words(res.plan.outcome)
                if name and (partial or mention <= name or name <= mention):
                    score = len(name & mention)
                    if score:
                        scores[i] = score
            best = max(scores.values(), default=0)
            return {i for i, score in scores.items() if score == best}

        for mention in mentions:
            endpoint &= strongest(mention, partial=False)
        if mentions and not endpoint:
            # Multiple endpoints or a detected endpoint outside the declarations.
            return None, "unmatched"
        if not mentions:
            endpoint = strongest(words, partial=True)

        subgroup_matches = {}
        for i, res in enumerate(self.results):
            if res.plan.subgroup:
                name, _ = _normalize(res.plan.subgroup)
                key = _subgroup_name(name)
                if key and f" {key} " in literal:
                    subgroup_matches[i] = key
        if scopes or subgroup_matches:
            keys = set(subgroup_matches.values())
            if len(keys) > 1:
                return None, "ambiguous"
            key = next(iter(keys), "")
            if not key or any(
                f" {key} " not in f" {_subgroup_name(m.group())} " for m in scopes
            ):
                return None, "unmatched"
            eligible = endpoint & subgroup_matches.keys()
            if not eligible:
                return None, "unmatched"
        else:
            eligible = {i for i in endpoint if not self.results[i].plan.subgroup}
            if not eligible:
                if endpoint or self.results[0].plan.subgroup:
                    return None, "unmatched"
                return 0, "primary"
        if len(eligible) != 1:
            return None, "ambiguous"
        return next(iter(eligible)), "named"

    def clauses(self, text: str) -> List[str]:
        out = []
        brackets: List[str] = []
        start = 0
        for m in _BOUNDARY.finditer(text):
            separator = m.group()
            if separator in ("(", "["):
                brackets.append(separator)
            elif separator in (")", "]"):
                if brackets and brackets[-1] == {")": "(", "]": "["}[separator]:
                    brackets.pop()
            elif not brackets:
                clause = text[start:m.start()].strip()
                if clause:
                    out.append(clause)
                start = m.end()
        if text[start:].strip():
            out.append(text[start:].strip())
        return out

    def check(self, text: str) -> List[LinkedCheck]:
        """Check every clause of ``text`` against the result it names. Warnings only, never a clearance."""
        out = []
        for clause in self.clauses(text):
            if len(clause) > MAX_SENTENCE_CHARS:
                raise ValueError(f"Text is longer than {MAX_SENTENCE_CHARS:,} characters; split it into sentences.")
            i, link = self._link(clause)
            if i is None:
                reason = ("More than one declared result could apply."
                          if link == "ambiguous" else
                          "No declared result could be matched to the outcome and population together.")
                part = Part("result-link", clause, CHECK, reason,
                            "Specify the outcome and population, or verify against their result by hand.",
                            ((0, len(clause)),))
                out.append(LinkedCheck(clause, None, link, CheckResult(clause, (part,))))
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
