Feature: Guard execution hosts

  @REQ-008
  Scenario: Remote host is refused
    Given a suite whose URL points to a host that is not approved
    When a run is requested
    Then nothing is executed and the host is named
