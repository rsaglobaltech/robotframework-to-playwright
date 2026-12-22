Feature: Prove assertions can fail

  @REQ-014
  Scenario: Assertion that cannot fail
    Given a migrated assertion that passes even when inverted
    When the mutation check runs
    Then the assertion is reported as ineffective and the test is not validated
