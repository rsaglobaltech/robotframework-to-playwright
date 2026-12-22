@change:fewer-limits
Feature: Compare the work at the end of a suite

  @REQ-031
  Scenario: A missing suite teardown
    Given a suite that removes its data at the end and migrated tests that do not
    When they are validated
    Then the missing suite teardown is reported
