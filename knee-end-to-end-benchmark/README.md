# Knee end-to-end benchmark

## Purpose

An end-to-end, synthetic-only benchmark for the left-knee workflow in
`work/dashboard-match`. It drives the real chain the HTTP handler uses
(`knee_http_adapter.py`), not just one stage of it:

fixture init -> live model extraction (qwen3:8b via local Ollama) ->
`Finding`/`Citation` construction -> `SyntheticKneeWorkflow.run()`
verification -> authority resolution -> a re-read staleness check.

It is distinct from the existing `tests/stress_qwen3_fictional.py`, which
calls the model in isolation and never exercises verification, authority
resolution, or staleness.

Only the fixed, constructed fictional left-knee fixture is used. No user
files, no VA records, no internet access beyond the local Ollama server.

## Status

**Preview / not a completeness or accuracy certification.** This confirms
the wiring between model extraction and the verification pipeline works and
reports its latency. It does **not** validate clinical accuracy, legal
applicability, or claim strength — those fields stay `not-assessed` or
`unknown` by the design of `finding_contract.verify_finding`, same as the
unit tests already assert.

## Test results (this delivery)

Ran locally against a live Ollama instance, 3 trials, see
`KNEE-END-TO-END-BENCHMARK-RESULTS.json` for the full machine-readable
output. Summary:

| Trial | Available | Extracted | Verified | Authority | Total seconds |
|-------|-----------|-----------|----------|-----------|----------------|
| 1 | true | 3 | 3 | candidate | 6.39 |
| 2 | true | 3 | 3 | candidate | 3.11 |
| 3 | true | 3 | 3 | candidate | 3.22 |

All 3 trials: 3/3 findings extracted and source-quote-verified, authority
resolved to `candidate`, no staleness on re-read. First trial is slower,
consistent with local model warm-up rather than a pipeline issue.

Also ran the existing unit suite covering these modules, unaffected:

```
tests/test_knee_workflow.py        7 tests, OK
tests/test_knee_model_adapter.py   5 tests, OK
tests/test_knee_http_adapter.py    5 tests, OK
```

## Limitations

- Requires a local Ollama server with `qwen3:8b` pulled; a benchmark run
  where the model is unavailable is still recorded (not skipped), but no
  such run is included in this delivery.
- Three trials is a smoke-level sample, not a statistically powered latency
  study.
- Semantic entailment, clinical validation, legal applicability, and
  probative strength are intentionally **not** assessed by this pipeline —
  a passing run is not a medical or legal correctness claim.
- Covers only the fixed left-knee synthetic fixture (3 pages, 3 findings);
  it does not exercise other conditions, multi-document scope, or adverse
  evidence.

## Exact tested version

`work/dashboard-match` is **not currently under git version control**, so
there is no commit hash to cite. In its place, this delivery includes a
`dependencies-snapshot/` of every file the benchmark exercised, as copied
at the time of this test run, with SHA-256 hashes below so the reviewer can
confirm byte-for-byte what was tested.

```
bench_knee_end_to_end.py                              4eb01f682da31015e7a79bbd667bca2e8b2a4ed0f59df930387933951b015754
dependencies-snapshot/finding_contract.py             8da71b1be2a783f9c26cf1c385c048cb71a57342ab019888f71de8d73660c99a
dependencies-snapshot/knee_http_adapter.py            6a4c770923f8fc35b52fab0d56e792759709d8c83973d9475270257e66565962
dependencies-snapshot/knee_model_adapter.py           4c2b12db4a2754dea18d62a0c3961e50f5c24b94c75ae543a8cb206436f51e8e
dependencies-snapshot/knee_workflow.py                29be344637073cf49b796a02002a4400c576e1951f40195b807ac3820d016c84
dependencies-snapshot/rule_applicability.py           de32b9f0a517c3b0aa377e46072bdd345b92fc69a5a01e3df62b6845e0dfb078
dependencies-snapshot/test_knee_http_adapter.py       e559e753d8345cad396de199bc9d0af99b3f764fa716882ce8928529e90bf87e
dependencies-snapshot/test_knee_model_adapter.py      82021038d89fe62bfce1da35568c60226964a2376690ecb5dd7e5522512ef78c
dependencies-snapshot/test_knee_workflow.py           eb0b10f070659bb05b1f7daeebbdb36a20201bb9ec5d599441b074c54880ebb7
```

Recompute with `sha256sum <file>` (or `Get-FileHash -Algorithm SHA256`) to
verify.
