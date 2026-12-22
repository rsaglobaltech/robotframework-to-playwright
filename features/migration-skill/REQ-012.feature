Feature: Prove assertion parity

  @REQ-012
  Scenario: Dropped assertion
    Given a passing migrated test that omits one source assertion
    When results are compared
    Then the missing assertion is named and the test is not validated
