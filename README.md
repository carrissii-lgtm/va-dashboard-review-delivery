# Review delivery

A private review repository, separate from the application repository.
Each subfolder is one deliverable item, with its own README covering
purpose, status, test results, limitations, and the exact tested version
of the code.

This repository has no integration with, dependency from, or pull request
into any application repository. It exists solely so a reviewer can look
at a specific deliverable in isolation.

## Items

- [`knee-end-to-end-benchmark/`](knee-end-to-end-benchmark/) — end-to-end
  benchmark of the fictional left-knee workflow (fixture -> model
  extraction -> verification -> authority -> staleness check). Reviewed,
  executed; see its README for results.
- [`intake-reader-fictional-case-2-right-shoulder/`](intake-reader-fictional-case-2-right-shoulder/)
  — a second fictional intake/reader case (right shoulder), roughly the
  same difficulty as the knee benchmark, with a separate reviewer answer
  key kept out of the model's input and explicit pass/fail criteria.
  **Awaiting review — not yet executed against any model.** A larger,
  deliberately conflicting multi-condition case is planned for a later
  stage once this one clears review.
