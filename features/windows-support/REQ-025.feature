@change:windows-support
Feature: Work on Windows and Linux

  @REQ-025
  Scenario: A project validated on Windows
    Given a project with migrated tests, in a folder whose name has spaces and accents, on Windows
    When the user analyses and validates it from PowerShell
    Then the test ids are the same as on other systems and the equivalent tests are validated
