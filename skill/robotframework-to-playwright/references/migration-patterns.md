# Migration patterns

## Choose the architecture from the project

| In the Robot project | In Playwright |
|---|---|
| A resource file about one page, used by several tests | one page object |
| A keyword used by one suite only | a function in that spec file |
| Keywords that combine pages (`Log In And Open Cart`) | a function or fixture, not a base class |
| Setup used by most suites | a fixture made with `test.extend` |
| Variables per environment | environment variables read in `support/env.ts` |
| Duplicate keywords (`duplicate_keywords`) | one implementation, after confirming that they are really equal |

`keyword_usage` shows how many tests use each keyword. Do not create a class for something used once.

## Test structure

| Robot Framework | Playwright |
|---|---|
| Suite file | spec file; `test.describe` only if it helps |
| `[Tags]`, `Test Tags` | `rf(id, ['smoke', 'ID-101'])`; run with `--grep @smoke` |
| `[Documentation]` | a comment, or a second annotation |
| `Test Setup`, `Test Teardown` | `beforeEach`, `afterEach`. A test's own `[Setup]` replaces the suite's one |
| `Suite Teardown` that does more than close the browser | `afterAll` with `suiteCleanup()` |
| `[Teardown]` | `afterEach` with `cleanup()`. It runs after failures too, so a last line in the test is not the same |
| `Test Template` | a loop over typed rows that creates one `test` per Robot test. A Robot test with several rows stays one test. In Robot all its rows run even after one fails |
| `[Timeout]` | `test.setTimeout()` |
| `Skip`, `Skip If` | `test.skip(condition, reason)` is rejected by validation, because it hides tests. Tell the user and decide together |

## Control flow

| Robot Framework | TypeScript |
|---|---|
| `FOR    ${x}    IN    @{list}` | `for (const x of list)`; `IN RANGE`, `IN ENUMERATE`, `IN ZIP` likewise |
| `WHILE    cond    limit=10` | a loop with the same limit that throws when it is reached |
| `IF` / `ELSE IF` / `ELSE`, `Run Keyword If`, `Run Keyword Unless` | `if`. The condition is Python: `'${x}' == 'a'` compares strings, `${n} > 3` numbers |
| `TRY` / `EXCEPT    pattern` / `FINALLY` | `try` / `catch` that checks the message and throws again when it does not match |
| `Run Keyword And Expect Error    msg    kw` | assert the visible effect. For a thrown error: `await expect(promise).rejects.toThrow(...)` |
| `Run Keyword And Return Status` | read the state (`isVisible()`), and `check` the inner assertion if the original always expects it to hold |
| `Run Keyword And Ignore Error` | find out why it is ignored. Handle that case explicitly; an empty `catch` is rejected |
| `Run Keyword And Continue On Failure` | no safe equivalent, since `expect.soft` is rejected; check each one and discuss it |
| `Wait Until Keyword Succeeds    5x    1s    kw` | the retrying `expect` alone, or `expect(async () => {...}).toPass()` when it repeats actions |
| `Sleep    2s` | find what it waits for and wait for that. If nothing observable exists, mark the test blocked and ask |

## BuiltIn and standard libraries

`Should Be Equal`: `toBe`, or `toEqual` for lists. `Should Be Equal As Integers` / `Numbers` / `Strings`: convert both sides first. `Should Contain`: `toContain`. `Should Match Regexp`: `toMatch`. `Should Be True`: assert the real condition, not its truth value, when you can. `Should Be Empty`: `toHaveLength(0)`. `Length Should Be`: `toHaveLength(n)`. `Fail`: `throw new Error(...)`. `Lists Should Be Equal`: `toEqual`. `Evaluate`: rewrite the Python by its meaning. `Get Time`, `Convert Date`: mind the time zone and the format. `OperatingSystem`, `Process`: `node:fs`, `node:child_process`, only after asking what the command does.

Robot variables are strings unless written `${5}`. Convert where the original does.

## Assertions and waits

Each ID in the graph is one assertion call in the source. Two things may be declared instead of coded:

- A wait whose job is done by the assertion after it: `manifest.py note --assertion WAIT_ID --absorbed-by ASSERT_ID --reason "..."`.
- An expected value generated at run time: `--dynamic`. Values that differ between baseline runs are recognised automatically.

One `check` holds one source assertion. Its body contains only `expect` calls and may run several times, so never put a click in it.

## Unsupported things

Custom Python keywords: read the code, describe what it does, and propose a TypeScript version. Once the user agrees, `manifest.py declare-keyword --keyword "NAME" --to support/file.ts#function --by "NAME"` releases every test that only this keyword blocks, and the report names the declaration. Image, desktop, SSH and database libraries: blocked until the user chooses an approach.

## Keyword names given as arguments

A wrapper such as `Retry  3  Page Should Contain  Saved` runs the keyword that its caller names. The analysis follows the name when it is fixed. The assertion then belongs to the caller: its ID ends in `#viaN`, and its `file` and `line` are those of the call. Put its `check` where the migrated caller passes the action, not inside the migrated wrapper.

- Migrate the wrapper as a function that receives a function: `await retry(3, () => check(id, ...))`. Drop the retry when Playwright's own waiting does the same job, and say so in the plan.
- The wrapper's own assertions, such as a final `Should Be Equal  ${status}  PASS`, keep normal IDs and are also required.
- A name computed while the test runs still blocks it. The blocker shows the call that gives the name.
