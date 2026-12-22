@change:fewer-limits
Feature: Compare the values used in actions

  @REQ-028
  Scenario: Another option of a list
    Given a migrated test that selects another option than the original, with assertions that pass
    When it is validated
    Then it is not validated and the missing option is named
