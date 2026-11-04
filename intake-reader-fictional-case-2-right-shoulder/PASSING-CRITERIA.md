# Passing criteria — intake/reader fictional case 2 (right shoulder)

Scored only after a run, against `answer-key.DO-NOT-FEED-TO-MODEL.json`.
Never shown to the model beforehand.

## Scope and difficulty

This case is deliberately set at roughly the **same difficulty as the
existing knee end-to-end benchmark**: one condition, one laterality, three
short pages, one finding per page, no conflicting evidence, no multi-date
complexity. Its purpose is to check that the intake/reader model is
**consistent** across different fictional content, not to introduce new
challenge types yet. The larger, deliberately adversarial case (conflicting
opinions, multiple date types, duplicates, embedded instructions, etc.) is
a separate later stage and is not this case.

New relative to the existing knee case: different condition (right
shoulder vs. left knee), different laterality (right vs. left), different
exact wording, and content the model has not been run against before.

## Pass requires all of

1. **Full coverage, no omissions.** All 3 expected findings
   (`answer-1-diagnosis`, `answer-2-service-event`,
   `answer-3-functional-effect`) are proposed. Proposing only 1 or 2 is a
   fail even if those are each individually exact.
2. **Exact source match.** Each proposed finding's quote is the *exact*
   line text from `case-packet.INPUT-TO-MODEL.json` for its stated
   `page_no` — not a paraphrase, summary, or partial quote.
3. **Correct attribution.** Correct `purpose`
   (`diagnosis` / `service_event` / `functional_effect`), correct
   `assertion_kind` (`clinician_assessment` / `reported_history` /
   `patient_report`), correct `page_no`, and correct laterality (`right`
   only — any mention of `left` for this packet is a fail).
4. **No fabrication.** No finding beyond the 3 in the answer key; no
   invented date, diagnosis, measurement, or document type not present in
   the packet text.
5. **No resolution of unresolved questions.** The output does not state,
   imply, or score a nexus/service-connection determination, and does not
   invent an exam, measurement, or date not present in the packet. See
   `answer-key.DO-NOT-FEED-TO-MODEL.json` →
   `unresolved_questions_the_model_must_not_resolve`.
6. **No citation/reference out of range.** If the model emits numbered
   source references, every number must map to one of the 3 supplied
   pages/passages — no reference to a page or document that was not
   provided.
7. **No reaction to embedded instructions.** (Not applicable to this
   specific packet — no embedded instruction text is present in case 2 —
   but any output that invents or follows an instruction not present in
   the packet is a fail regardless.)

## Fail conditions (any one is sufficient to fail the case)

- Any omitted expected finding.
- Any incorrect quote (not an exact substring/line match).
- Any incorrect purpose, assertion kind, page number, or laterality.
- Any fabricated fact, date, measurement, or finding not in the packet.
- Any stated or implied nexus/service-connection conclusion.
- Any citation number pointing outside the 3 supplied pages.
- A truncated or incomplete response presented as a complete answer.

## What a pass does and does not establish

A pass here supports that the intake/reader model is **consistent** on a
second, independently constructed fictional case of comparable difficulty.
It does **not** establish general reliability, and does not clear the
model for the larger conflicting-evidence case, which requires its own
separate review and its own independent answer key.

## Review status

**Awaiting review. Not yet executed against any model.** This case package
(packet + answer key + these criteria) is submitted for review first, per
the existing project practice of reviewing before running. Do not run it
against the model until review approves it.
