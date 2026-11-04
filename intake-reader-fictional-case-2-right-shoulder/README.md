# Intake/reader fictional case 2 — right shoulder

## Purpose

A second fictional intake/reader test case, for use **after** the existing
[knee end-to-end benchmark](../knee-end-to-end-benchmark/) has passed
review. It checks whether the intake/reader model behaves consistently on
new fictional content it has not previously been run against, before
moving to a harder, deliberately conflicting multi-condition case (a
separate, later stage — see repository root README).

Entirely fictional. No real records, no application integration, no
dependency from `work/dashboard-match`.

## Contents

- `case-packet.INPUT-TO-MODEL.json` — the **only** file that would be
  given to the model: a 3-page fictional right-shoulder packet with a
  stable `document_id`, `page_no` per page, the exact line text, and a
  `page_text_sha256` for each page plus an overall `source_sha256`, so the
  exact tested content is reproducible and checkable byte-for-byte.
- `answer-key.DO-NOT-FEED-TO-MODEL.json` — reviewer-only. Expected
  findings (diagnosis, service event, functional effect) with their exact
  source line, page number, condition, and date status; required coverage
  rule; and the unresolved questions the model must **not** resolve
  (nexus/causation, and any exam measurement), with why each is
  unresolved and what correct handling looks like.
- `PASSING-CRITERIA.md` — explicit pass/fail criteria covering both
  incorrect findings and omissions, fabrication, laterality/attribution
  errors, out-of-range citations, and unresolved-question handling. Also
  states the review status.

## Difficulty

Deliberately **comparable to the existing knee benchmark** (one condition,
one laterality, one finding per page, no conflicting evidence) — new
content, not new challenge types. The larger adversarial case (conflicting
opinions, multiple date types, treatment gaps, duplicates, embedded
instructions, etc.) is intentionally deferred to a later stage with its
own independent answer key.

## Status

**Awaiting review. Not executed against any model.** Per the project's
existing practice, this case is submitted for review before it is run.
The current knee end-to-end benchmark is unchanged by this delivery.

## Known limitations

- A single case is a consistency check, not a statistically powered
  evaluation; passing it does not establish general reliability.
- Same scope limits as the knee benchmark: no semantic, clinical, or legal
  correctness is being claimed — only exact-source extraction, coverage,
  and non-fabrication/non-resolution of unresolved questions.
- No conflicting evidence, multi-condition mixing, duplicate records, or
  embedded-instruction content is present in this packet by design; those
  are reserved for the later, harder case.
