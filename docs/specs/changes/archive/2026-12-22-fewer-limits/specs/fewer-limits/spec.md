# Delta — fewer-limits

## ADDED Requirements

### Requirement: REQ-028 — Compare the values used in actions

The system SHALL report as an error every list option, key, uploaded file or request body that the original used and the migrated test did not.

#### Scenario: Another option of a list

- GIVEN a migrated test that selects another option than the original, with assertions that pass
- WHEN it is validated
- THEN it is not validated and the missing option is named

<!-- specgate:trace status=Implemented feature=features/fewer-limits/REQ-028.feature uc=UC-001 actor=QA-engineer kind=functional -->

### Requirement: REQ-029 — Declare the replacement of Python keywords

The system SHALL keep a test blocked while it uses a Python keyword of the project without a declared replacement, and name every declared replacement in the report.

#### Scenario: A Python keyword with a declared replacement

- GIVEN a test blocked only by a Python keyword of the project
- WHEN the user declares where its replacement is
- THEN the test is no longer blocked and the report names the keyword, the replacement and who declared it

<!-- specgate:trace status=Implemented feature=features/fewer-limits/REQ-029.feature uc=UC-001 actor=QA-engineer kind=functional -->

### Requirement: REQ-030 — Do not count retries as checks

The system SHALL count the attempts of a retry wrapper as one check when it compares the original with the migrated test.

#### Scenario: A slow original

- GIVEN an original whose wrapper needed three attempts and a migrated test that needed one
- WHEN they are compared
- THEN no lost check is reported

<!-- specgate:trace status=Implemented feature=features/fewer-limits/REQ-030.feature uc=UC-001 actor=QA-engineer kind=functional -->

### Requirement: REQ-031 — Compare the work at the end of a suite

The system SHALL report as an error the suite teardown work that the original does and the migrated tests do not.

#### Scenario: A missing suite teardown

- GIVEN a suite that removes its data at the end and migrated tests that do not
- WHEN they are validated
- THEN the missing suite teardown is reported

<!-- specgate:trace status=Implemented feature=features/fewer-limits/REQ-031.feature uc=UC-001 actor=QA-engineer kind=functional -->
