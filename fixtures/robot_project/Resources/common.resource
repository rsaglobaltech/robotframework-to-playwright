*** Settings ***
Documentation     Shared by both libraries. Imports login.resource, which imports this file back.
Resource          ../Config/env.resource
Resource          login.resource

*** Keywords ***
Build Url
    [Arguments]    ${path}=/login
    ${url}=    Catenate    SEPARATOR=    ${BASE_URL}    ${path}
    RETURN    ${url}

Unique Name
    [Arguments]    ${prefix}
    ${stamp}=    Evaluate    __import__('uuid').uuid4().hex[:8]
    RETURN    ${prefix}-${stamp}
