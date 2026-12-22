# Files in the work directory

| File | Written by | Content |
|---|---|---|
| `inventory.json` | `discover.py` | files, imports, variables, suites, tests, keywords; secrets masked |
| `graph.json` | `analyze_dependencies.py` | resolution, assertions, order, blockers |
| `plan.md` | you | the plan the user approves |
| `manifest.json` | `manifest.py`, `validate_migration.py` | state; never edit it by hand |
| `report.md`, `report.json` | `generate_report.py` | progress |
| `evidence/` | the run scripts | raw output, not masked, ignored by git |

## IDs

- Test: `Suite/login.robot::Valid Login`
- Keyword: `Resources/login.resource::Log In`
- A file from a package folder starts with `pythonpath:`, for example `pythonpath:acme/ui/shared.resource::Log In`.
- Assertion: `Resources/login.resource/log-in#2`, the second assertion or wait written in that keyword. It does not change when lines move. It does change when an assertion is added before it, and the test then becomes `stale`.

## graph.json, per test

`user_keywords`, `library_keywords` (`target` is the library), `variables`, `assertions` and `suite_assertions` (`id`, `kind`: `assert` or `wait`, `keyword`, `args`, `file`, `line`, `guarded`), `teardown_required`, `blockers`, `source_hash`, `score`.

`guarded` is `true` when a failure is caught (`Run Keyword And Return Status`, `TRY`), and `retry` inside `Wait Until Keyword Succeeds`.

Blockers: `unresolved-keyword`, `ambiguous-keyword`, `dynamic-keyword-name`, `custom-python-keyword`, `server-keyword`.

`server-keyword`: the suite uses the `Remote` library, so the server under test decides which keywords exist. It can also be a misspelled name: look for its definition in the server's code. When you know what it does, propose a replacement to the user and record their answer: `manifest.py declare-keyword --work W --keyword "Create Content" --to support/server.ts#createContent --by "NAME"`. The keyword then appears in `library_keywords` with target `Remote`, validation requires that the migrated test uses the replacement, and the report lists it as declared by a person. A `custom-python-keyword` is declared in the same way, and its target is `python:LIBRARY`.

Import problems: `dynamic`, `missing`, `outside-project`, `unknown-library`, `custom-python-library`, `server-library`, `variable-file`. When a suite imports an unknown library, one of its keywords may have the same name as one that was resolved; check them.

## manifest.json, per test

`status`, `reason`, `source_hash`, `target_file`, `target_hash`, `baseline`, `playwright`, `validation` (`findings`, `assertions_proven`, `evidence`), `history`.

| Status | Set by |
|---|---|
| `discovered`, `planned` | `init`, `approve` |
| `generated` | `manifest.py generated`, needs a current approval |
| `validated`, `equivalent-failing` | only `validate_migration.py` |
| `failed`, `unverified` | validation, or `set` with a reason |
| `blocked` | analysis, or `set` with a reason |
| `stale` | synchronisation, when the source or validated code changed |

Top level: `plan` (path, hash, who approved), `approved_hosts`, `keywords` (where each shared keyword now lives), `assertion_notes`, `selector_notes`, `approved_commands`, `server_keywords` (replacement, who declared it).
