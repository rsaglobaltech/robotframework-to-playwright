*** Settings ***
Documentation     Tests that depend on each other through a suite variable and one session.
Resource          ../Resources/items.resource
Suite Setup       Open Items As Demo
Suite Teardown    Close Browser    ALL

*** Test Cases ***
Create Shared Item
    [Tags]    ID-501
    ${name}=    Unique Name    shared
    Add Item    ${name}
    Set Suite Variable    ${SHARED_ITEM}    ${name}

Remove Shared Item
    [Tags]    ID-502
    Delete Item ${SHARED_ITEM}
    Get Text    id=count    ==    0
