Feature: Resume without redoing work

  @REQ-010
  Scenario: Shared keyword changed after validation
    Given a validated test whose shared keyword was edited
    When the migration is resumed
    Then that test is stale and unrelated validated tests are untouched
