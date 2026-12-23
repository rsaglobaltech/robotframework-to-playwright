# Validation rules

`validate_migration.py` gives `validated` only when all of this holds:

1. The code has no pattern that hides failures, and it compiles.
2. The original gives the same result in every baseline run.
3. The migrated test ran and has the same outcome.
4. Every text, list option, key, file and request body that the original uses is used.
5. Every assertion and wait that the original executed left evidence, as often and with the same expected value.
6. Every one of those assertions fails when it is inverted.
7. Tags and a required teardown are present.

## Findings

| Code | Meaning | What to do |
|---|---|---|
| `missing-assertion`, `missing-wait` | the original ran it, the migrated test did not | add the `check`; a wait may be declared absorbed |
| `missing-input` | a value that the original types was not typed, so the test may pass for the wrong reason | type the same value |
| `missing-action` | another list option, key, file or request body than in the original | use the same one. Select an option by the same property as the original (value, label or index). `fill` and `blur` count as replacement of keys that only edit or leave a field |
| `actions-not-recorded` | the test has no trace, so its actions cannot be compared | do not turn the trace off in the test |
| `missing-suite-teardown` | the work at the end of the suite is lost or incomplete | put it in `suiteCleanup`, from `afterAll` |
| `missing-replacement` | the migrated code does not use the declared replacement of a server or Python keyword | call it, or correct the declaration with `declare-keyword` |
| `fewer-executions` | a loop or a template row was lost | restore it |
| `weaker-matcher` | exact became partial, visible became present | use the exact matcher |
| `different-expected-value` | the expected text or number changed | restore it; use `--dynamic` only for generated data |
| `polarity-differs`, `hidden-is-not-absent` | a negative assertion changed its meaning | see the mapping of that keyword |
| `empty-check`, `unknown-assertion-id` | the evidence proves nothing | correct the `check` |
| `ineffective-assertion` | it passes even when inverted | usually a missing `await`, or an `expect` that is not the one `check` provides |
| `mutation-not-run` | no proof that it can fail | repair the inverted run |
| `outcome-differs`, `not-run`, `test-not-found` | the results do not match, or there is none | read the error; for the trace, see `repair` in `SKILL.md` |
| `flaky-baseline`, `no-baseline` | the original cannot be a reference | stabilise its data or environment first; do not migrate a coin toss |
| `fails-elsewhere`, `fails-outside-assertion` | both fail, but not provably for the same reason | compare the two errors |
| `missing-tag`, `missing-teardown` | lost metadata or cleanup | restore it |
| `skipped-test`, `focused-test`, `expected-failure`, `added-retries`, `arbitrary-sleep`, `swallowed-error`, `soft-assertion`, `constant-assertion`, `type-check-disabled`, `type-error` | the code hides failures, or does not compile | remove it |
| `untraceable-selector` | the selector does not come from the Robot source | use the original one; if the page changed and you saw it, `manifest.py note --selector` |

Warnings do not block. `fewer-actions`: the migrated test clicks less or sends fewer requests; one action can replace several, so check that nothing is lost. `not-exercised` marks a branch that the baseline never entered: its migration is unproven, so list it as a coverage gap.

## Statuses

`equivalent-failing`: both versions fail at the same assertion. The migration is faithful, but there is no working test. The owner decides what is wrong. Do not count it as validated.

## What this does not prove

- An assertion that is always true, such as comparing a count with `>= 0`, can be inverted and still says nothing. Read each `check` against its source line.
- Generated values are not compared. A click on another element, an uploaded file with other content and the files of a multipart request show only if a later assertion depends on them, so compare those steps yourself.
- Requests are read from Playwright's `request`. One that the test sends in another way, such as Node's `fetch`, is reported as missing.
- Equivalence holds for the tested environment and data.

The strongest extra check is to run both versions against an application with a known defect: both should fail at the same assertion.
