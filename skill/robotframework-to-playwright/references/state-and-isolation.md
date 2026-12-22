# State and isolation

This is where migrations go wrong most often. Robot suites usually open one browser in `Suite Setup` and use it in every test. Playwright gives every test a new context: no cookies, no login, no open page.

## Read the graph first

- `shared_browser: true`: the suite opens the browser once. Tests may depend on the page where the previous one ended.
- `order_dependent: true` with `order_evidence`: one test sets a variable that a later one reads.
- Neither flag sees data left in the application, such as a record that one test creates and the next deletes. Read the tests for that.

## Choose per suite

1. **Tests are independent** (each starts with a login or `Go To`): use normal isolated tests, and repeat the suite setup in `beforeEach` or a fixture.
2. **Only the login is shared**: use a fixture that logs in, or `storageState`. Keep one test that logs in through the page if the original did.
3. **Tests depend on each other**: keep the dependency, with `test.describe.configure({ mode: 'serial' })` and one `page` opened in `beforeAll`. Making them independent changes the tests; propose it as a separate step after validation.

In serial mode Playwright does not run the tests after a failed one. Robot runs them all. So use serial mode only when the tests share a `page` or variables in memory.

When they share only data in the application, leave serial mode out: with `fullyParallel: false`, the tests of a file already run in order. After a failure Playwright starts a new worker and runs `beforeAll` again. If that resets the data, a later test that needs it can fail as a consequence. Tell the user when either thing changes what a failure shows.

## Evidence in `beforeAll`

`check` works in `beforeAll`: its evidence is added to every test of the file that records evidence of its own. A suite assertion that runs in `beforeEach` is recorded normally.

`check` in `afterAll` leaves no evidence. When the graph says `teardown_required` for the suite, put its work in `suiteCleanup(...)`, from `afterAll`. The validation compares its clicks, typed texts and requests with the original; other work, such as a database query, only has to run without an error.

## Waiting

SeleniumLibrary assertions look once; Playwright's look until the timeout. A migrated test can therefore pass where the original would show that the application was slow. When the speed or the exact moment is what the test checks, read the value once and assert it with a plain `expect(value)`.

Negative assertions have the opposite problem: "the error is not shown" is true before the page has reacted. First wait for something that proves the action finished, then assert the absence.

## Parallel runs

Begin with one worker. Before you raise it, check that tests do not share accounts or records. Files run in parallel by default when there are several workers, which a Robot run never did.
