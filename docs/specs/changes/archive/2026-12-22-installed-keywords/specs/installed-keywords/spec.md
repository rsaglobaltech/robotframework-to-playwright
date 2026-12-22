# Delta — installed-keywords

## ADDED Requirements

### Requirement: REQ-022 — Read keywords from installed packages

The system SHALL resolve imports of resource files, variable files and libraries in the package folders that the user names, without running or changing those files.

#### Scenario: A shared resource in a package

- GIVEN a suite that imports a resource file from a package folder outside the project
- WHEN the project is analysed with that folder named
- THEN the keywords of that resource are resolved and its tests are not blocked by them

<!-- specgate:trace status=Implemented feature=features/installed-keywords/REQ-022.feature uc=UC-001 actor=QA-engineer kind=functional -->

### Requirement: REQ-023 — Recognise libraries loaded while a test runs

The system SHALL resolve the keywords of a library that a test or keyword loads while it runs, when the library name is written literally.

#### Scenario: A keyword that loads a library

- GIVEN a keyword that loads a standard library and then uses one of its keywords
- WHEN the project is analysed
- THEN the keyword of that library is resolved

<!-- specgate:trace status=Implemented feature=features/installed-keywords/REQ-023.feature uc=UC-001 actor=QA-engineer kind=functional -->

### Requirement: REQ-024 — Declare the replacement of server keywords

The system SHALL keep a test blocked while it uses a server-provided keyword without a declared replacement, and name in the report every replacement that a person declared.

#### Scenario: A server keyword with a declared replacement

- GIVEN a test blocked only by a keyword that the server offers
- WHEN the user declares where its replacement is in the migrated code
- THEN the test is no longer blocked and the report names the keyword, the replacement and who declared it

<!-- specgate:trace status=Implemented feature=features/installed-keywords/REQ-024.feature uc=UC-001 actor=QA-engineer kind=functional -->
