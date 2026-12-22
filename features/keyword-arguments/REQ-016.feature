Feature: Follow keyword names given as arguments

  @REQ-016
  Scenario: Retry wrapper with a fixed name
    Given a user keyword that runs the keyword named by its argument, and a test that calls it with the name of a known keyword
    When dependencies are analyzed
    Then the named keyword is among the dependencies of the test and the wrapper does not block it
