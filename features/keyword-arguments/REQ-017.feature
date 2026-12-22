Feature: Keep blocking names that are not fixed

  @REQ-017
  Scenario: Name computed at run time
    Given a test that passes a keyword name returned by another keyword
    When dependencies are analyzed
    Then the test is blocked as a dynamic keyword name with the file and line of the call
