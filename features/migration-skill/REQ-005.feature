Feature: Order the migration

  @REQ-005
  Scenario: Circular resources are reported
    Given two resource files importing each other
    When dependencies are analyzed
    Then the cycle is reported and the analysis still completes
