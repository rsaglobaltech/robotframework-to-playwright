Feature: Report progress

  @REQ-015
  Scenario: Unverified is not success
    Given a manifest with generated tests that never ran
    When a report is generated
    Then they are counted as unverified and not as validated
