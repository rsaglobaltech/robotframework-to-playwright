# Evidence — system-commands

> Written by `specgate evidence system-commands` (ADR-0047): each requirement before its code and after it.
> The screens are the last screenshot of each test; videos and traces stay in `.specgate/evidence/`, out of git.

## REQ-019 — Ask before running system commands

- Not delivered yet: `specgate apply REQ-019`
- No screenshots: `specgate doctor` says how to have the runner keep them

### A setup that ends processes

```mermaid
%%{init: {"theme": "neutral"}}%%
sequenceDiagram
  title A setup that ends processes
  actor A as QA-engineer
  participant S as System
  Note over A,S: a test whose setup runs a command that ends processes, and no approval of it
  A->>S: a baseline of that test is requested
  S-->>A: nothing is run and the command is named with its file and line
```

· Drawn from the steps: no endpoint in the code answers them.

New since the base.
