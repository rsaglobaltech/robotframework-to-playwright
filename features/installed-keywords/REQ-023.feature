@change:installed-keywords
Feature: Recognise libraries loaded while a test runs

  @REQ-023
  Scenario: A keyword that loads a library
    Given a keyword that loads a standard library and then uses one of its keywords
    When the project is analysed
    Then the keyword of that library is resolved
