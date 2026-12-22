Feature: Never write into the source project

  @REQ-003
  Scenario: Output inside the source is refused
    Given an output directory inside the Robot project
    When any script is asked to write there
    Then it exits with an error and the source tree hash is unchanged
