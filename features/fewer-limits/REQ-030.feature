@change:fewer-limits
Feature: Do not count retries as checks

  @REQ-030
  Scenario: A slow original
    Given an original whose wrapper needed three attempts and a migrated test that needed one
    When they are compared
    Then no lost check is reported
