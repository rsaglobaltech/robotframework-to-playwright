*** Settings ***
Library           SeleniumLibrary    timeout=5s
Resource          common.resource

*** Variables ***
${LOC_USER}       id:username
${LOC_PASS}       id=password
${LOC_SUBMIT}     css:#submit
${LOC_ERROR}      xpath://p[@id='error']

*** Keywords ***
Open App
    ${url}=    Build Url    /login
    Open Browser    ${url}    ${BROWSER}    options=add_argument("--headless=new")
    Set Selenium Timeout    ${TIMEOUT}

Log In
    [Arguments]    ${user}    ${pass}
    Submit Credentials    ${user}    ${pass}
    Greeting Should Name    ${user}

Submit Credentials
    [Arguments]    ${user}    ${pass}
    Input Text    ${LOC_USER}    ${user}
    Input Password    ${LOC_PASS}    ${pass}
    Click Button    ${LOC_SUBMIT}

Greeting Should Name
    [Arguments]    ${user}
    Wait Until Element Is Visible    id:greeting
    Element Text Should Be    id:greeting    Welcome, ${user}

Login Should Fail With
    [Arguments]    ${user}    ${pass}    ${message}
    ${url}=    Build Url    /login
    Go To    ${url}
    Submit Credentials    ${user}    ${pass}
    Wait Until Element Is Visible    ${LOC_ERROR}
    Element Text Should Be    ${LOC_ERROR}    ${message}
    Page Should Not Contain Element    id:greeting
