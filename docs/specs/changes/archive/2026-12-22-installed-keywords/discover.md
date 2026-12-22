# Discover: installed-keywords

> Owner: product — what the business needs and why. No technology here: the
> design says how.

## Context

Plone has 125 browser tests, and all of them pass in their original form. The skill blocks all 125. Their shared keywords come from an installed package, not from the project folder, and some keywords are offered by the application under test itself. Any organisation that shares keywords between projects through a package has the same problem.

## Use case

1. A QA engineer analyses a project whose keywords come partly from installed packages.
2. They tell the skill where those packages are, and the skill reads them without running them.
3. For keywords that the server offers, the skill lists each one once. The engineer says where its replacement is in the migrated code.
4. The tests that depended on them can be planned and migrated.

## Acceptance criteria

- AC-1: files of a package that the user named are read as part of the project, and are never changed or run by the analysis.
- AC-2: a library that a keyword loads while it runs is recognised when its name is written in the test.
- AC-3: a server keyword stays blocked until somebody says where its replacement is.
- AC-4: projects that need none of this give the same analysis as before.

## Questions

- Q-1: find installed packages automatically, or ask? Proposed answer: ask for the folder. Guessing could read a different version from the one the tests use.
- Q-2: how much of a package goes into the inventory? Proposed answer: only the files that the tests import, directly or through other files.
- Q-3: can the skill check that the replacement of a server keyword does the same? Proposed answer: not by itself. The report lists these keywords as declared by a person, and the checks of the test still have to pass.
