*** Settings ***
Documentation     Things a migration must report instead of guessing.
Library           Browser
Library           ImageHorizonLibrary
Resource          ../Resources/${REGION}.resource
Resource          ../Resources/missing.resource

*** Test Cases ***
Uses Unknown Keyword
    [Tags]    ID-701
    Approve Invoice In Legacy System    42

Uses Image Library
    [Tags]    ID-702
    Click Image    checkout_button

Uses Dynamic Keyword Name
    [Tags]    ID-703
    ${action}=    Set Variable    Click
    Run Keyword    ${action}    id=submit
