Feature: Establish a baseline

  @REQ-011
  Scenario: Inconsistent baseline
    Given an original test that passes in one run and fails in another
    When the baseline is computed
    Then it is classified flaky and cannot lead to validated
