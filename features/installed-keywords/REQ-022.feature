@change:installed-keywords
Feature: Read keywords from installed packages

  @REQ-022
  Scenario: A shared resource in a package
    Given a suite that imports a resource file from a package folder outside the project
    When the project is analysed with that folder named
    Then the keywords of that resource are resolved and its tests are not blocked by them
