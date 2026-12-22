@change:installed-keywords
Feature: Declare the replacement of server keywords

  @REQ-024
  Scenario: A server keyword with a declared replacement
    Given a test blocked only by a keyword that the server offers
    When the user declares where its replacement is in the migrated code
    Then the test is no longer blocked and the report names the keyword, the replacement and who declared it
