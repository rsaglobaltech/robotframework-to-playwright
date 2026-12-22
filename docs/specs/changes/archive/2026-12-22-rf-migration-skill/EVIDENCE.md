# Evidence — rf-migration-skill

> Written by `specgate evidence rf-migration-skill` (ADR-0047): each requirement before its code and after it.
> The screens are the last screenshot of each test; videos and traces stay in `.specgate/evidence/`, out of git.

## REQ-002 — Inventory a Robot project

- No before: `specgate evidence before REQ-002`
- Not delivered yet: `specgate apply REQ-002`

### Inventory equals the hand-written expectation

```mermaid
%%{init: {"theme": "neutral"}}%%
sequenceDiagram
  title Inventory equals the hand-written expectation
  actor A as QA-engineer
  participant S as System
  Note over A,S: the synthetic Robot project
  A->>S: discovery runs
  S-->>A: the inventory equals the hand-written expected inventory
```

· Drawn from the steps: no endpoint in the code answers them.

New since the base.

## REQ-003 — Never write into the source project

- No before: `specgate evidence before REQ-003`
- Not delivered yet: `specgate apply REQ-003`

### Output inside the source is refused

```mermaid
%%{init: {"theme": "neutral"}}%%
sequenceDiagram
  title Output inside the source is refused
  actor A as QA-engineer
  participant S as System
  Note over A,S: an output directory inside the Robot project
  A->>S: any script is asked to write there
  S-->>A: it exits with an error and the source tree hash is unchanged
```

· Drawn from the steps: no endpoint in the code answers them.

New since the base.

## REQ-004 — Resolve keywords by scope

- No before: `specgate evidence before REQ-004`
- Not delivered yet: `specgate apply REQ-004`

### Same keyword name in two libraries

```mermaid
%%{init: {"theme": "neutral"}}%%
sequenceDiagram
  title Same keyword name in two libraries
  actor A as QA-engineer
  participant S as System
  Note over A,S: a suite importing SeleniumLibrary and a suite importing Browser that both call Get Text
  A->>S: dependencies are analyzed
  S-->>A: each call resolves to the library its own suite imports
```

· Drawn from the steps: no endpoint in the code answers them.

New since the base.

## REQ-005 — Order the migration

- No before: `specgate evidence before REQ-005`
- Not delivered yet: `specgate apply REQ-005`

### Circular resources are reported

```mermaid
%%{init: {"theme": "neutral"}}%%
sequenceDiagram
  title Circular resources are reported
  actor A as QA-engineer
  participant S as System
  Note over A,S: two resource files importing each other
  A->>S: dependencies are analyzed
  S-->>A: the cycle is reported and the analysis still completes
```

· Drawn from the steps: no endpoint in the code answers them.

New since the base.

## REQ-006 — Persist migration state

- Not delivered yet: `specgate apply REQ-006`
- No screenshots: `specgate doctor` says how to have the runner keep them

### Validated cannot be set by hand

```mermaid
%%{init: {"theme": "neutral"}}%%
sequenceDiagram
  title Validated cannot be set by hand
  actor A as QA-engineer
  participant S as System
  Note over A,S: a generated test without validation evidence
  A->>S: its status is set to validated
  S-->>A: the manifest refuses the change
```

· Drawn from the steps: no endpoint in the code answers them.

New since the base.

## REQ-007 — Require plan approval

- Not delivered yet: `specgate apply REQ-007`
- No screenshots: `specgate doctor` says how to have the runner keep them

### Edited plan loses approval

```mermaid
%%{init: {"theme": "neutral"}}%%
sequenceDiagram
  title Edited plan loses approval
  actor A as QA-engineer
  participant S as System
  Note over A,S: an approved plan that was edited afterwards
  A->>S: a test is recorded as generated
  S-->>A: the manifest refuses and asks for approval
```

· Drawn from the steps: no endpoint in the code answers them.

New since the base.

## REQ-008 — Guard execution hosts

- Not delivered yet: `specgate apply REQ-008`
- No screenshots: `specgate doctor` says how to have the runner keep them

### Remote host is refused

```mermaid
%%{init: {"theme": "neutral"}}%%
sequenceDiagram
  title Remote host is refused
  actor A as QA-engineer
  participant S as System
  Note over A,S: a suite whose URL points to a host that is not approved
  A->>S: a run is requested
  S-->>A: nothing is executed and the host is named
```

· Drawn from the steps: no endpoint in the code answers them.

New since the base.

## REQ-009 — Redact secrets

- No before: `specgate evidence before REQ-009`
- Not delivered yet: `specgate apply REQ-009`

### Password in a variables table

```mermaid
%%{init: {"theme": "neutral"}}%%
sequenceDiagram
  title Password in a variables table
  actor A as QA-engineer
  participant S as System
  Note over A,S: a variable named PASSWORD with a literal value
  A->>S: discovery runs
  S-->>A: the literal value appears in no output file
```

· Drawn from the steps: no endpoint in the code answers them.

New since the base.

## REQ-010 — Resume without redoing work

- Not delivered yet: `specgate apply REQ-010`
- No screenshots: `specgate doctor` says how to have the runner keep them

### Shared keyword changed after validation

```mermaid
%%{init: {"theme": "neutral"}}%%
sequenceDiagram
  title Shared keyword changed after validation
  actor A as QA-engineer
  participant S as System
  Note over A,S: a validated test whose shared keyword was edited
  A->>S: the migration is resumed
  S-->>A: that test is stale and unrelated validated tests are untouched
```

· Drawn from the steps: no endpoint in the code answers them.

New since the base.

## REQ-011 — Establish a baseline

- Not delivered yet: `specgate apply REQ-011`
- No screenshots: `specgate doctor` says how to have the runner keep them

### Inconsistent baseline

```mermaid
%%{init: {"theme": "neutral"}}%%
sequenceDiagram
  title Inconsistent baseline
  actor A as QA-engineer
  participant S as System
  Note over A,S: an original test that passes in one run and fails in another
  A->>S: the baseline is computed
  S-->>A: it is classified flaky and cannot lead to validated
```

· Drawn from the steps: no endpoint in the code answers them.

New since the base.

## REQ-012 — Prove assertion parity

- Not delivered yet: `specgate apply REQ-012`
- No screenshots: `specgate doctor` says how to have the runner keep them

### Dropped assertion

```mermaid
%%{init: {"theme": "neutral"}}%%
sequenceDiagram
  title Dropped assertion
  actor A as QA-engineer
  participant S as System
  Note over A,S: a passing migrated test that omits one source assertion
  A->>S: results are compared
  S-->>A: the missing assertion is named and the test is not validated
```

· Drawn from the steps: no endpoint in the code answers them.

New since the base.

## REQ-013 — Detect weakened tests

- Not delivered yet: `specgate apply REQ-013`
- No screenshots: `specgate doctor` says how to have the runner keep them

### Skipped test

```mermaid
%%{init: {"theme": "neutral"}}%%
sequenceDiagram
  title Skipped test
  actor A as QA-engineer
  participant S as System
  Note over A,S: a migrated file containing test.skip
  A->>S: validation runs
  S-->>A: validation fails and names the file and line
```

· Drawn from the steps: no endpoint in the code answers them.

New since the base.

## REQ-014 — Prove assertions can fail

- Not delivered yet: `specgate apply REQ-014`
- No screenshots: `specgate doctor` says how to have the runner keep them

### Assertion that cannot fail

```mermaid
%%{init: {"theme": "neutral"}}%%
sequenceDiagram
  title Assertion that cannot fail
  actor A as QA-engineer
  participant S as System
  Note over A,S: a migrated assertion that passes even when inverted
  A->>S: the mutation check runs
  S-->>A: the assertion is reported as ineffective and the test is not validated
```

· Drawn from the steps: no endpoint in the code answers them.

New since the base.

## REQ-015 — Report progress

- Not delivered yet: `specgate apply REQ-015`
- No screenshots: `specgate doctor` says how to have the runner keep them

### Unverified is not success

```mermaid
%%{init: {"theme": "neutral"}}%%
sequenceDiagram
  title Unverified is not success
  actor A as QA-engineer
  participant S as System
  Note over A,S: a manifest with generated tests that never ran
  A->>S: a report is generated
  S-->>A: they are counted as unverified and not as validated
```

· Drawn from the steps: no endpoint in the code answers them.

New since the base.
