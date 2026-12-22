# robotframework-to-playwright

An [Agent Skill](https://agentskills.io) that migrates Robot Framework tests to Playwright Test with TypeScript, and proves that each migrated test checks the same things. The skill is `skill/robotframework-to-playwright/`; everything else here is for its development.

## Install

Copy or link `skill/robotframework-to-playwright/` into the skills directory of your agent, for example `~/.claude/skills/`. Then ask: "analyze the Robot project in ../robot_ui_tests for a Playwright migration".

It needs Python 3.11+ with Robot Framework 6.1+ (preferably the environment of your Robot project) and Node.js 20+.

## Develop

```bash
uv sync                                  # Python tools and Robot libraries
npm install                              # specgate, pinned in package.json
uv run rfbrowser init chromium
uv run pytest -q -m "not browser"        # seconds
uv run pytest -q -m browser              # two to three minutes, real browsers
npx specgate check                       # the gate
```

| Path | Content |
|---|---|
| `tests/` | tests of the scripts, with seeded defects and application bugs |
| `fixtures/app`, `robot_project`, `playwright_target` | demo application, original suites, reference migration |
| `fixtures/holdout` | a different project, never used to develop the skill |
| `evals/` | exam for agents: `python evals/build.py`, `python evals/make_exams.py`, `evals/run.sh NAME` (billed model runs) |
| `sandbox/` | isolated analysis of third-party projects |
| `docs/evaluation.md` | results |

## Known limits

- Of the actions, only typed text is compared. A lost click, another list option or a changed API body shows only if a later assertion depends on it.
- An assertion that is always true can be inverted and still says nothing. Someone has to read it.
- `Suite Teardown` work leaves no evidence; it is reported as unverified.
- Data left in the application by one test for another is not detected.
- Custom Python keywords and unknown libraries block a test until someone decides.
- A keyword name computed while the test runs blocks the test. A fixed name given to a wrapper is followed.
- In a wrapper that retries, the number of attempts counts as the number of checks, so a slow original can be reported as `fewer-executions`.
- `.tsv`, `.txt` and `.rst` test files are listed but not analyzed.
- The host guard covers navigation and RequestsLibrary calls, not requests made by pages or Python code.
- Library keyword lists come from SeleniumLibrary 6.9.0, Browser 21.1.0 and RequestsLibrary 0.9.7. A keyword that exists only in another version appears as unresolved.
- Tested on macOS with Chromium and Chrome. Not tested on Windows, on Linux, with other browsers or with a remote grid.
