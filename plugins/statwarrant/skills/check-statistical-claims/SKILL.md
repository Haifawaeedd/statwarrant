---
name: check-statistical-claims
description: Use StatWarrant to check wording or structured claims against a statistical estimate or confidence interval, including claims about direction, equivalence, practical importance, and non-inferiority.
---

Confirm the outcome, comparison order, units, and any named subgroup from the study or the user's input. Use the estimate and standard error, or both confidence interval bounds and the stated confidence level. Ask for missing information when it affects the requested judgment. A p-value alone is insufficient. For practical equivalence, importance, or non-inferiority, use the margin and its source supplied by the user or documented by the study.

- Use `analyze_result` to report which conclusions a result supports and the relevant interval, threshold, and test.
- Use `check_sentences` to check the original English wording. For a claim in another language, preserve the original quote and use `verify_assertions` when you can map its statistical meaning unambiguously.
- Use `verify_assertions` to evaluate propositions with a clear interpretation. Match each proposition to the corresponding outcome, contrast, and subgroup. If the matching evidence is missing, label the claim for manual review.

Report the exact claim, the tool's judgment and reason, and the evidence it used. Distinguish a request for manual verification from a contradiction. Keep causal and generalization judgments within the study design and scope. A sentence with no flagged issue can still contain wording and propositions the checker did not evaluate. If asked to rephrase, judge the proposed statement against the same result before showing it.
