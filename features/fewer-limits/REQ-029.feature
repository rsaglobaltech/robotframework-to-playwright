@change:fewer-limits
Feature: Declare the replacement of Python keywords

  @REQ-029
  Scenario: A Python keyword with a declared replacement
    Given a test blocked only by a Python keyword of the project
    When the user declares where its replacement is
    Then the test is no longer blocked and the report names the keyword, the replacement and who declared it
