"""Non-inferiority within a declared margin (added in 0.7.0).

With contrast "A minus B" and a margin m > 0 on the scale of the analysis, A is
non-inferior to B when A is shown to be no worse than B by m or more:

* ``better="higher"``: H0 theta <= -m against H1 theta > -m;
* ``better="lower"``:  H0 theta >= +m against H1 theta < +m.

Each one-sided test is run at level alpha / 2, so the decision can be read from the
same (1 - alpha) interval as the zero test: its worse end must lie inside the margin.
This is the convention of CONSORT for non-inferiority trials (a two-sided
(1 - alpha) interval, one-sided alpha / 2). The same arithmetic, mirrored, says
whether B is non-inferior to A. The margin is declared with its source before the
analysis, like the smallest effect size of interest; the two may differ.

Which group a sentence calls non-inferior is read from the declared contrast's group
names ("aspirin minus heparin"); when the names cannot be matched, the claim is left
for review.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from typing import Optional, Tuple

from ._core import _critical_from_tail, _dist, _tail_p, level_text

FIRST, SECOND = "first", "second"


@dataclass(frozen=True)
class NonInferiority:
    """The non-inferiority decisions for both groups of the declared contrast."""

    margin: float
    source: str
    better: str
    level: float                 # level of the two-sided interval the decision is read from (1 - alpha)
    interval: Tuple[float, float]
    p_first: float               # one-sided p: first group (A) non-inferior to B
    p_second: float              # one-sided p: second group (B) non-inferior to A
    first: bool                  # A non-inferior to B within the margin
    second: bool                 # B non-inferior to A within the margin
    first_inferior: bool         # A shown worse than B by more than the margin
    second_inferior: bool        # B shown worse than A by more than the margin

    def established(self, arm: str) -> bool:
        return self.first if arm == FIRST else self.second

    def p(self, arm: str) -> float:
        return self.p_first if arm == FIRST else self.p_second

    def inferior(self, arm: str) -> bool:
        return self.first_inferior if arm == FIRST else self.second_inferior

    def worse_end(self, arm: str) -> float:
        """The end of the interval that decides non-inferiority of ``arm``."""
        lo, hi = self.interval
        a_worse_is_low = self.better == "higher"
        if arm == FIRST:
            return lo if a_worse_is_low else hi
        return hi if a_worse_is_low else lo

    def bound(self, arm: str) -> float:
        """The margin as a signed value of the contrast A minus B."""
        sign = -1.0 if self.better == "higher" else 1.0
        return sign * self.margin if arm == FIRST else -sign * self.margin

    def to_dict(self) -> dict:
        return {"margin": self.margin, "margin_source": self.source, "interval_level": self.level,
                "interval": list(self.interval), "p_first_noninferior": self.p_first,
                "p_second_noninferior": self.p_second, "first_noninferior": self.first,
                "second_noninferior": self.second, "first_inferior": self.first_inferior,
                "second_inferior": self.second_inferior,
                "note": "one-sided tests at alpha/2, read from the (1 - alpha) interval; "
                        "'first' is the first group of the declared contrast"}

    def describe(self, arm: str, names: Tuple[str, str] = ("the first group", "the second group")) -> str:
        a, b = names if arm == FIRST else names[::-1]
        end = self.worse_end(arm)
        lo, hi = self.interval
        ci = f"{level_text(self.level)} CI {_fmt(lo)} to {_fmt(hi)}"
        if self.established(arm):
            return (f"Non-inferiority of {a} to {b} within the margin {_fmt(self.margin)} is established "
                    f"({ci}; one-sided {_fmt_p(self.p(arm))}).")
        if self.inferior(arm):
            return (f"{a[0].upper() + a[1:]} is shown to be worse than {b} by more than the margin "
                    f"{_fmt(self.margin)} ({ci}).")
        return (f"Non-inferiority of {a} to {b} within the margin {_fmt(self.margin)} is not established: "
                f"the interval end {_fmt(end)} lies beyond the margin ({ci}; one-sided {_fmt_p(self.p(arm))}).")


def _fmt(x: float) -> str:
    return f"{x:.4g}"


def _fmt_p(p: float) -> str:
    return "p < 0.001" if p < 0.001 else f"p = {p:.3f}"


def evaluate_noninferiority(estimate: float, se: float, df: Optional[float], alpha: float, margin: float,
                            source: str, better: str) -> NonInferiority:
    dist = _dist(df)
    tail = alpha / 2
    c = _critical_from_tail(tail, df)
    lo, hi = estimate - c * se, estimate + c * se
    # z statistics for "A non-inferior" and "B non-inferior", measured away from each null.
    if better == "higher":
        z_first = (estimate + margin) / se      # H0: theta <= -m
        z_second = (margin - estimate) / se     # H0: theta >= +m  (B no worse than A by m)
    else:
        z_first = (margin - estimate) / se      # H0: theta >= +m
        z_second = (estimate + margin) / se     # H0: theta <= -m
    p_first = _tail_p(dist, z_first, df)
    p_second = _tail_p(dist, z_second, df)
    return NonInferiority(
        margin=margin, source=source, better=better, level=1 - alpha, interval=(lo, hi),
        p_first=p_first, p_second=p_second,
        first=z_first > c, second=z_second > c,
        first_inferior=-z_first > c, second_inferior=-z_second > c,
    )


# --------------------------------------------------------------------------- #
# Which group a sentence names
# --------------------------------------------------------------------------- #

_SPLIT = re.compile(r"\s+(?:minus|versus|vs\.?|compared (?:with|to)|relative to)\s+|\s+-\s+", re.IGNORECASE)
_NAME_STOP = set("""a an the group groups arm arms condition conditions treatment treatments method methods
standard new usual control placebo of with and or in on for to by mean means score scores patients
participants who receiving received given""".split())


def contrast_arms(contrast: Optional[str]) -> Optional[Tuple[str, str]]:
    """The two group descriptions of a contrast written "A minus B" (or "A vs B")."""
    if not contrast:
        return None
    pieces = _SPLIT.split(contrast.strip(), maxsplit=1)
    if len(pieces) != 2 or not all(p.strip() for p in pieces):
        return None
    return pieces[0].strip(), pieces[1].strip()


_ARTICLES = set("a an the of with and or in on for to by group groups arm arms patients participants".split())


_NUMBER_WORDS = {w: str(i) for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
    "seventeen eighteen nineteen twenty".split())}
_NUMBER_WORDS.update({"thirty": "30", "sixty": "60", "ninety": "90"})


# A number in a group's name is a label only together with its unit: "35 mg/kg" is not "35 days",
# "35 mg/kg per day" is not "35 mg/kg", and "35 mg/kg per day" is not the range "35 to 50 mg/kg per day".
_UNIT = (r"(?:mg/kg|mg/m2|mg|mcg|µg|g|kg|ml|iu|units?|%|percent|days?|weeks?|months?|years?|"
         r"hours?|h|minutes?|min|doses?|cycles?|sessions?|fractions?|visits?|times?)"
         r"(?:\s*(?:/|per)\s*(?:day|d|week|wk|month|dose|kg)\b|\s+(?:daily|weekly))?")
_NUMERIC_LABEL = re.compile(
    r"(?<![\d.])(\d+(?:\.\d+)?)(?:\s*(?:to|-|–)\s*(\d+(?:\.\d+)?))?(?:\s*-?\s*(" + _UNIT + r"))?(?![a-z0-9/])",
    re.IGNORECASE)
_NUMBER_WORD_RE = re.compile(r"\b(" + "|".join(sorted(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
    "seventeen eighteen nineteen twenty thirty sixty ninety".split(), key=len, reverse=True)) + r")\b", re.IGNORECASE)


def _unit(u: Optional[str]) -> str:
    if not u:
        return ""
    u = re.sub(r"\s+", " ", u.lower().replace("µg", "mcg")).strip()
    u = re.sub(r"\s*(?:/|\bper\b)\s*", "/", u)
    u = re.sub(r"\s+daily$", "/day", u)
    u = re.sub(r"\s+weekly$", "/week", u)
    u = re.sub(r"/d$", "/day", u).replace("/wk", "/week")
    parts = u.split("/")
    head = {"h": "hour", "min": "minute", "percent": "%"}.get(parts[0], parts[0])
    if len(head) > 3 and head.endswith("s"):
        head = head[:-1]                 # days -> day, doses -> dose, units -> unit
    return "/".join([head] + parts[1:])


def _digits(text: str) -> str:
    """Number words as digits ("seven days" -> "7 days")."""
    return _NUMBER_WORD_RE.sub(lambda m: _NUMBER_WORDS[m.group(1).lower()], text)


def _label(m) -> tuple:
    lo = float(m.group(1))
    hi = float(m.group(2)) if m.group(2) else lo
    return lo, hi, _unit(m.group(3))


def numeric_labels(text: str) -> set:
    """(low, high, unit) labels written in ``text``; a range is one label ("35 to 50 mg/kg")."""
    return {_label(m) for m in _NUMERIC_LABEL.finditer(_digits(text or ""))}


def unit_mismatch(text: str, arms: Optional[Tuple[str, str]]) -> Optional[tuple]:
    """A number label in ``text`` that reuses a number of a group's label but is not that label
    ("35 days" or "35 mg/kg per day" for the group "35 mg/kg"; "35 mg/kg per day" for the group
    "35 to 50 mg/kg per day"), or None. A bare number without a unit is not counted."""
    if not arms:
        return None
    labels = numeric_labels(arms[0]) | numeric_labels(arms[1])
    numbers = {x for lo, hi, _ in labels for x in (lo, hi)}
    for lab in sorted(numeric_labels(text)):
        lo, hi, u = lab
        if u and (lo in numbers or hi in numbers) and lab not in labels:
            return lab
    return None


def label_owner_mismatch(text: str, arms: Optional[Tuple[str, str]]) -> Optional[tuple]:
    """A group's numeric label written next to the other group's name ("tedizolid ... for 10 days"
    when 10 days belongs to linezolid), or None (0.7.1). The nearest group word before the label
    decides whose label it is meant to be."""
    if not arms:
        return None
    la, lb = numeric_labels(arms[0]), numeric_labels(arms[1])
    only_a, only_b = la - lb, lb - la
    if not (only_a or only_b):
        return None
    # every descriptive word counts here, "standard" included: it says which group is meant
    ta, tb = (_tokens(x, _ARTICLES) for x in arms)
    wa, wb = ta - tb, tb - ta
    t = _digits(text)
    # 0.7.2: ownership is read inside the stretch of the sentence that names one group, between
    # comparison words ("A 10 days was noninferior to | B 6 days"), in either direction, so that
    # "1.5 mg/kg propofol" (number first) and groups with no distinctive word are read correctly.
    bounds = [0] + [m.end() for m in _SEGMENT_BREAK.finditer(t.lower())] + [len(t) + 1]
    for m in _NUMERIC_LABEL.finditer(t):
        lab = _label(m)
        owner = "a" if lab in only_a else "b" if lab in only_b else None
        if owner is None:
            continue
        lo = max(b for b in bounds if b <= m.start())
        hi = min(b for b in bounds if b > m.start())
        seg = t[lo:hi].lower()
        has_a = has_b = False
        for w in re.finditer(r"[a-z][a-z-]*", seg):
            word = {w.group(0)} | set(w.group(0).split("-"))
            has_a = has_a or (_matches(wa, word) and not _matches(wb, word))
            has_b = has_b or (_matches(wb, word) and not _matches(wa, word))
        mine, other = (has_a, has_b) if owner == "a" else (has_b, has_a)
        if other and not mine:
            return lab
    return None


_SEGMENT_BREAK = re.compile(r"\b(?:non-?inferior\s+to|inferior\s+to|superior\s+to|compared\s+(?:with|to)|"
                            r"relative\s+to|versus|vs\.?|than|against|criterion\s+for\s+noninferiority\s+to)\b|[,;]")


def label_text(lab: tuple) -> str:
    lo, hi, u = lab
    return (f"{lo:g}" if lo == hi else f"{lo:g} to {hi:g}") + (f" {u}" if u else "")


def numeric_label_at(text: str, start: int) -> Optional[tuple]:
    """The label covering the number that starts at ``start`` (the whole range for either end)."""
    for m in _NUMERIC_LABEL.finditer(text):
        if m.start() <= start < m.end():
            return _label(m)
    return None


def _words(text: str) -> list:
    """Lower-case words, number words as digits ("seven days" -> "7", "days")."""
    return [_NUMBER_WORDS.get(w, w) for w in re.findall(r"[a-z0-9][a-z0-9-]*", text.lower())]


def _tokens(name: str, stop: Optional[set] = None) -> set:
    stop = _NAME_STOP if stop is None else stop
    words = _words(name)
    # numbers are not words here: they are matched with their unit by numeric_labels (0.7.1)
    out = {w for w in words if w not in stop and len(w) > 1 and not w.isdigit()}
    # hyphenated names also match their parts ("low-molecular-weight heparin")
    for w in list(out):
        if "-" in w:
            parts = [p for p in w.split("-") if p]
            if any(p.isdigit() for p in parts):
                out.discard(w)          # "7-day": a numeric label, not a word
            out.update(p for p in parts if p not in stop and len(p) > 2 and not p.isdigit())
    return out


def _distinctive(arms: Tuple[str, str]) -> Tuple[set, set]:
    a, b = (_tokens(x) for x in arms)
    if not (a - b) and not (b - a):
        # "new drug minus standard drug": only the descriptive words tell the groups apart
        a, b = (_tokens(x, _ARTICLES) for x in arms)
    return a - b, b - a


def _same_word(x: str, y: str) -> bool:
    """Equal, or the same long word in another form ("laparoscopic" / "laparoscopy")."""
    if x == y:
        return True
    if len(x) < 6 or len(y) < 6 or x.isdigit() or y.isdigit():
        return False
    k = 0
    for cx, cy in zip(x, y):
        if cx != cy:
            break
        k += 1
    return k >= min(len(x), len(y)) - 2


def _matches(tokens: set, words: set) -> bool:
    return any(_same_word(t, w) for t in tokens for w in words)


def arm_in(text: str, arms: Optional[Tuple[str, str]]) -> Optional[str]:
    """FIRST or SECOND if ``text`` names exactly one group of the contrast, else None.

    Labels such as "new" or "standard" alone do not count: they are common words.
    For explicit labels written in a contrast "A minus B", "A" and "B" are matched as whole words.
    """
    if not arms:
        return None
    a, b = _distinctive(arms)
    words = set(_words(text))
    words |= {p for w in list(words) if "-" in w for p in w.split("-")}
    in_a = _matches(a, words)
    in_b = _matches(b, words)
    # numeric labels: the number and its unit together ("35 mg/kg", "7 days")
    la_, lb_ = numeric_labels(arms[0]), numeric_labels(arms[1])
    na, nb = la_ - lb_, lb_ - la_
    if na or nb:
        said = numeric_labels(text)
        # a group's number with another unit ("35 days" for "35 mg/kg") names neither group
        if unit_mismatch(text, arms) or label_owner_mismatch(text, arms):
            return None
        in_a = in_a or bool(said & na)
        in_b = in_b or bool(said & nb)
    if in_a and not in_b:
        return FIRST
    if in_b and not in_a:
        return SECOND
    # single-letter labels ("A minus B")
    la, lb = (x.strip().lower() for x in arms)
    if len(la) == 1 and len(lb) == 1:
        ha = re.search(r"\b" + re.escape(la) + r"\b", text.lower()) is not None
        hb = re.search(r"\b" + re.escape(lb) + r"\b", text.lower()) is not None
        if ha != hb:
            return FIRST if ha else SECOND
    return None


def check_margin(margin, source) -> Tuple[float, str]:
    try:
        m = float(margin)
    except (TypeError, ValueError):
        raise ValueError("ni_margin must be a positive number on the scale of the analysis") from None
    if not (math.isfinite(m) and m > 0):
        raise ValueError("ni_margin must be a finite positive number on the scale of the analysis "
                         "(for a ratio analysed as logs, pass the log of the ratio margin)")
    if not source or not str(source).strip():
        raise ValueError("a non-inferiority margin needs a stated reason: pass ni_margin_source='...' "
                         "(e.g. 'the trial's pre-specified non-inferiority margin')")
    return m, str(source)
