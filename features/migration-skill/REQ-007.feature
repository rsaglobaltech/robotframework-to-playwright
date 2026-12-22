Feature: Require plan approval

  @REQ-007
  Scenario: Edited plan loses approval
    Given an approved plan that was edited afterwards
    When a test is recorded as generated
    Then the manifest refuses and asks for approval
