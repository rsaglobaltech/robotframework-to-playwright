Feature: Require assertions that run through a wrapper

  @REQ-018
  Scenario: Two callers of one wrapper
    Given two tests that pass different assertion keywords to the same wrapper
    When one migrated test omits its assertion
    Then validation fails that test and names the missing assertion
