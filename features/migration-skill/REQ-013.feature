Feature: Detect weakened tests

  @REQ-013
  Scenario: Skipped test
    Given a migrated file containing test.skip
    When validation runs
    Then validation fails and names the file and line
