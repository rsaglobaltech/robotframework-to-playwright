*** Settings ***
Documentation     Data-driven negative tests.
Resource          ../Resources/login.resource
Suite Setup       Open App
Suite Teardown    Close All Browsers
Test Template     Login Should Fail With

*** Test Cases ***                USER       PASS         MESSAGE
Wrong Password                    demo       wrong        Invalid credentials
    [Tags]    negative    ID-201
Unknown User                      ghost      whatever     Invalid credentials
    [Tags]    negative    ID-202
Missing Fields
    [Tags]    negative    ID-203
    ${EMPTY}    x           Username and password are required
    demo        ${EMPTY}    Username and password are required
