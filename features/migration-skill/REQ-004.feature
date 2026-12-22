Feature: Resolve keywords by scope

  @REQ-004
  Scenario: Same keyword name in two libraries
    Given a suite importing SeleniumLibrary and a suite importing Browser that both call Get Text
    When dependencies are analyzed
    Then each call resolves to the library its own suite imports
