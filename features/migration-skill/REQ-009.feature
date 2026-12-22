Feature: Redact secrets

  @REQ-009
  Scenario: Password in a variables table
    Given a variable named PASSWORD with a literal value
    When discovery runs
    Then the literal value appears in no output file
