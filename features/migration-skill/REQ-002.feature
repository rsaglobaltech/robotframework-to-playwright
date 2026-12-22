Feature: Inventory a Robot project

  @REQ-002
  Scenario: Inventory equals the hand-written expectation
    Given the synthetic Robot project
    When discovery runs
    Then the inventory equals the hand-written expected inventory
