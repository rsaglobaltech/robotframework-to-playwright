Feature: Persist migration state

  @REQ-006
  Scenario: Validated cannot be set by hand
    Given a generated test without validation evidence
    When its status is set to validated
    Then the manifest refuses the change
