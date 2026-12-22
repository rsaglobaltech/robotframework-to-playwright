Feature: Ask before running system commands

  @REQ-019
  Scenario: A setup that ends processes
    Given a test whose setup runs a command that ends processes, and no approval of it
    When a baseline of that test is requested
    Then nothing is run and the command is named with its file and line
