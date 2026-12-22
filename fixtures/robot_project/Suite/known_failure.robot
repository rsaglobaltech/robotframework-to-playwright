*** Settings ***
Documentation     Fails on purpose: the application says "Sign in".
Resource          ../Resources/items.resource
Test Teardown     Close Browser    ALL

*** Test Cases ***
Heading Has Old Text
    [Tags]    known-bug    ID-601
    New Browser    chromium    headless=True
    New Page    ${BASE_URL}/login
    Get Title    ==    Login
    Get Text    css=h1    ==    Log in to continue
    Get Element Count    id=error    ==    0
