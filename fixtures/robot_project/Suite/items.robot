*** Settings ***
Documentation     Browser Library, loops and conditions.
Resource          ../Resources/items.resource
Test Setup        Open Items As Demo
Test Teardown     Close Browser    ALL
Test Tags         items

*** Variables ***
@{NAMES}          apple    pear    plum

*** Test Cases ***
Add Several Items
    [Tags]    ID-301
    [Timeout]    30s
    FOR    ${name}    IN    @{NAMES}
        Add Item    ${name}
    END
    Get Text    id=count    ==    3
    ${texts}=    Create List
    ${elements}=    Get Elements    css=.item .name
    FOR    ${el}    IN    @{elements}
        ${t}=    Get Text    ${el}
        Append To List    ${texts}    ${t}
    END
    Lists Should Be Equal    ${texts}    ${NAMES}

Delete Item
    [Tags]    ID-302
    ${name}=    Unique Name    temp
    Add Item    ${name}
    Delete Item ${name}
    Get Element States    id=empty    contains    visible

Conditional Filter
    [Tags]    ID-303
    ${count}=    Get Element Count    css=.item
    IF    ${count} == 0
        Add Item    first
    ELSE
        Fail    A new session must start empty
    END
    Select Options By    id=filter    value    open
    Get Selected Options    id=filter    value    ==    open
    Check Checkbox    id=confirm
    Get Checkbox State    id=confirm    ==    checked

*** Settings ***
Library           Collections
