*** Settings ***
Documentation     Iframes, tabs and delayed content with SeleniumLibrary.
Resource          ../Resources/common.resource
Suite Setup       Open App
Suite Teardown    Close All Browsers
Test Setup        Go To    ${BASE_URL}/frames

*** Test Cases ***
Text Inside Iframe
    [Tags]    ID-401
    Select Frame    id:inner
    Element Text Should Be    id:frame-text    Inside the frame
    Click Button    id:frame-button
    Element Text Should Be    id:frame-text    Frame clicked
    [Teardown]    Unselect Frame

Link Opens New Tab
    [Tags]    ID-402
    Click Link    id:new-tab
    Switch Window    NEW
    Wait Until Element Is Visible    id:tab-title
    Element Text Should Be    id:tab-title    Second tab
    Close Window
    Switch Window    MAIN
    Title Should Be    Frames

Late Content
    [Tags]    ID-403
    Element Should Not Be Visible    id:late
    Wait Until Element Is Visible    id:late    timeout=3s
    ${ok}=    Run Keyword And Return Status    Element Should Be Visible    id:late
    Should Be True    ${ok}
