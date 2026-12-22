*** Settings ***
Documentation     SeleniumLibrary, one browser shared by the suite.
Resource          ../Resources/login.resource
Suite Setup       Open App
Suite Teardown    Close All Browsers
Test Tags         login

*** Test Cases ***
Valid Login Shows Greeting
    [Tags]    smoke    ID-101
    [Setup]    Go To    ${BASE_URL}/login
    Log In    ${USERNAME}    ${PASSWORD}
    Title Should Be    Dashboard
    Page Should Not Contain Element    id:admin-link
    [Teardown]    Click Link    id:logout

Admin Sees Admin Link
    [Tags]    ID-102
    [Setup]    Go To    ${BASE_URL}/login
    log_in    ${ADMIN}[name]    ${ADMIN_PASSWORD}
    Page Should Contain Element    id:admin-link
    ${heading}=    Get Text    id:greeting
    Should Contain    ${heading}    admin
    [Teardown]    Click Link    id:logout
