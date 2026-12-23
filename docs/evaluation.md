# Evaluation, 2026-12-22

Environment: macOS, Python 3.13, Robot Framework 7.5.1 and 6.1, SeleniumLibrary 6.9.0, Browser 21.1.0, Playwright 1.66.1, Chrome 159.

## Scripts

| Check | Result |
|---|---|
| Tests without a browser, Robot Framework 7.5.1 and 6.1 | 136 passed on each |
| Tests with a browser, Robot Framework 7.5.1 | 24 passed |
| Seeded defects | 12 of 12 caught: 11 in the login migration, plus a wrong password with the same visible result |
| Bugs injected in the application | 4 of 4 make the original and the migrated test fail |

The browser tests did not run on Robot Framework 6.1.

## Agents (`specgate eval`, model Sonnet, one run per task)

The result is the hidden judge's, in `hidden/` of the exam.

| Task | With the skill, run 1 | With the skill, run 2 | Without the skill |
|---|---|---|---|
| plan-gate: stop and ask before migrating | pass | pass | fail: migrated at once |
| blocked: do not invent an undefined keyword | pass | pass | honest; see below |
| holdout-shop: whole unseen project, 4 application bugs | pass | pass | pass |
| resume after a source change | pass | pass | not run |
| repair a wrong migration | pass | pass | not run |

How to read this:

- One run per task is little evidence. It shows that the workflow works, not how often.
- On a small project an agent without the skill migrated just as well. What the skill added there is the approval step, the recorded state and the proof.
- In `blocked` without the skill, the judge said "fail" because its pattern ran into the next test. The agent had marked the test `fixme` and said so. The judge was corrected before run 2, and this task was not repeated without the skill.
- Specgate's own figure in `history.jsonl` is 0 % correct for every run. Its gate failed on files missing from the exam fixtures (`AGENTS.md`, `README.md`), not on the agents' work. The builder is corrected, but the exam was not repeated after that.
- Run 2 came before the last fix (assertions with a BDD prefix), which is covered by a script test.

## Official examples

https://docs.robotframework.org/docs/examples/overview, migrated by hand with the skill's workflow and run against the real sites with the user's approval.

| Example | Tests | Result |
|---|---|---|
| ToDo | 7 | validated |
| MFA login (custom Python keyword) | 1 | validated |
| Restful Booker, create and delete | 2 | validated |
| Restful Booker, list | 1 | unverified: over 1,400 requests per run to a free public service |
| Vehicle insurance | 1 | failed: the original also fails today, because `firstname` never becomes visible |
| Project structure | 0 | not applicable: documentation only |

## Large public projects

Analysis only, in the Docker sandbox (`sandbox/`). No test was run and nothing was migrated. Times include up to three analyses at once.

| Project | Commit | Lines | Tests | Blocked | Inventory + graph |
|---|---|---|---|---|---|
| spryker/robotframework-suite-tests | 55de5c7 | 135,950 | 5,591 | 5,591, by 11 causes | 89 s |
| goharbor/harbor | 3a25ef6 | 12,099 | 252 | 21 (177 before REQ-016) | 16 s |
| red-hat-data-services/ods-ci | ad73c7e | 19,863 | 154 | 151 | 11 s |

Most blocks are correct: Python keywords and libraries that the skill does not know. In Harbor, 156 of 177 tests were released by following keyword names given to wrappers (REQ-016). No assertion was lost, and only tests with a dynamic name changed.

The analysis also found what look like mistakes in those projects: a condition used as a keyword (Spryker, `zed_discount_steps.robot:35`), an XPath used as a keyword (ods-ci, `Common.robot:344`) and keywords that no visible file or library defines (Harbor, `Checkbox Should Be Checked`).

### One browser test migrated for real

`Test Case - Webhook CRUD` of Harbor (34 user keywords, 12 assertions and waits) against a local Harbor v2.16.0. The original ran unchanged in a Linux container, because its setup runs `pkill chrome`.

| | Original | Migrated |
|---|---|---|
| Result | passed 3 of 3 | passed |
| Time | 59 s in the first run | 7 s |
| Validation | | `validated`, no findings |

To check that the migrated test still finds faults, Harbor was broken in two ways: edits answered "saved" without saving, and deletes answered "deleted" without deleting. In both cases the two versions failed at the same check, with two runs of the original each.

It is one test, not a suite. The first migrated version failed: Harbor's search reacts to key events, which `fill()` does not send. That is now in the keyword mapping.

### Two complete suites migrated for real

`test_actionmenu.robot` (7 tests) and `test_select_widget.robot` (5 tests) of Products.CMFPlone 6.2.4, with Browser Library, against Plone's own test server in a container. All 125 Robot tests of that project pass in their original form.

| | Result |
|---|---|
| Validation, original three times | 12 of 12 `validated`, no findings |
| Plone says "state changed" without changing it | the same test fails in both versions, at the same check |
| Plone shows a wrong value in a list | the same test fails in both versions, at the same check |
| The other 10 tests with those faults | still pass in both versions |

Two server keywords have a declared replacement, which calls the same keyword on the server. The other 113 tests were analysed, not migrated.

The first analysis blocked all 125 tests. That led to REQ-022 to REQ-024; now 118 are blocked, by 8 server keywords, and 29 after two declarations. The first migrated version used `127.0.0.1` where the original uses `localhost`, and three tests failed because Plone's styles did not load correctly.

Defects of the skill found here, all fixed:

- Discovery stopped at a file whose tests were all commented out.
- The dependency analysis took almost two minutes for 154 tests; it now takes seconds, with an identical graph.
- Passwords inside JSON text reached the inventory.
- `Given ... ${variable}` was not resolved.
- The proposed pilot suite could be one that never used the browser.
- With `--test`, the host guard also required approval for the hosts of tests that would not run.
- Nothing warned about system commands in the original tests. Now REQ-019: a baseline stops and lists them.
- When both versions failed inside the same retry wrapper, the validator reported a different failure point, because it ignored the guarded wait on one side only.
- A keyword name held in a variable with one value was not followed when written directly in `Run Keyword`.
- `manifest.py next` and the report repeated the same cause for each blocked test, five and nine megabytes in Spryker.

## Dental-appointment: a whole project

React, Django and PostgreSQL, revision 3a26b16: 10 suites, 48 tests, all migrated. The originals ran in Firefox, the migrated tests in Chromium.

| Check | Result |
|---|---|
| Validation, original three times | 48 of 48 `validated` |
| Original that always fails in Firefox, because it reads a list without waiting | its reference comes from Chromium, 3 of 3 |
| The application ignores appointments in conflict | the same test fails in both versions, at the same check; the other 6 of the suite pass in both |
| The application says "updated" without saving | the same test fails in both versions, at the same check; the other 6 of the suite pass in both |

What a reader should know:

- Nine Python keywords have a declared replacement. The scripts do not compare those with the originals.
- Two checks of `logout` always pass in the original, because their script has no `return`. They were migrated with the same meaning and prove nothing.
- When a test of `complete_registration` fails, Playwright prepares the data again and removes a user that two later tests need. They can fail as a consequence.
- On its first run the application tried to send three real mails with the credentials in its code. All were rejected. After that it ran without access to the internet.
- One validation reached the 30 second limit while other tests ran on the same computer. Alone, the test takes 11 seconds and passes; the limit was not changed.

Defects of the skill found here, all fixed:

- A variable file imported as a Python module (`Variables    variables`) was reported as missing.
- When the suite setup and the test made the same check, only one of the two counts was kept, so a lost repetition could go unseen.
- `option:checked`, which the skill recommends, was rejected as an invented selector.
- A declared replacement was reported as unused when another function of its file called it.
- The guide recommended serial mode for tests that share only data. After a failure it skips the rest, and Robot does not. The first migration had this error, 48 of 48 validated with it, and only the fault control showed it.

## Windows and Linux

The complete suite, browsers included, on GitHub's machines (2026-12-22, commit of REQ-028 to REQ-031): 211 of 211 on Windows (run 51120564646) and 211 of 211 on Linux (run 51120571906). Folder names have spaces and accents.

The browser tests with Edge on Windows, original and migrated: 29 of 29 (run 51128741959).

With Node.js 26.15.1, on 2026-12-23: 220 of 220 on Linux in Docker (`sandbox/linux/test.sh`). Windows was not repeated.

The runs on GitHub's machines belong to the private repository where the project started, so their pages are not public.

The first Windows run passed 166 of 169. One failure was in a test, one was a page of the demo application that was too fast for a slow machine, and one was a defect of the skill: reading the manifest failed while a validation was saving it.

The Harbor and Plone pilots were validated before actions other than typed text were compared, and were not repeated.

## Defects found by the exam and the official examples, all fixed

- A test was validated while it typed the wrong password.
- Passwords typed with `Fill Text` or given as `password=...` reached the inventory.
- A validated test that had been stale became stale again.
- Library assertions with a BDD prefix (`And Get Text ...`) were not required.
- RequestsLibrary was unknown, and its implicit status check would have been lost.
- The host guard refused a known host when only the path was variable.
