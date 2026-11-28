# statwarrant vs language models on MedLitSpin

Open `statwarrant_medlitspin_experiment.ipynb` in Jupyter and run all cells (Kernel → Restart & Run All).
It already contains the outputs from a full run, so you can read it before running it.

Requirements: `pip install statwarrant==0.6.0 pandas scipy statsmodels` (0.6.1 gives the same results).

Folders
- `data/` — MedLitSpin abstracts and labels (Apache-2.0, licence included), the protocol, both extractions, the code key.
- `published_llm_outputs/` — per-abstract answers of the 22 models published by Yun et al. (2025).
- `llm_answers/` — the Claude answers recorded for this study, and the exact texts the models were given.

`data/primary_linked.csv` classifies each conflict raised by the rules by whether it concerns the primary
result (one rater). The Claude runs used the "haiku", "sonnet" and "opus" models of Anthropic's agent
framework on 27 November 2026, 30 items per context; exact model identifiers were not logged.

## Rerun with statwarrant 0.7.0

The notebook pins 0.6.0, which reproduces the paper's figures (0.6.1 and 0.6.2 give the same
results). With 0.7.0, claims about other outcomes and subgroups are sent to review instead of
being judged against the primary result. The rule condition then gives a conflict on 14 of 30
spun conclusions (19 with 0.6.0) and 1 of 30 neutral ones (2 with 0.6.0). All 8 conflicts on
claims about the primary result remain; the 5 spun conclusions that lost their conflict had it
on claims about secondary outcomes or subgroups (`data/primary_linked.csv`). The 0.7.0 rules were
written after seeing this benchmark, so these are development figures.
