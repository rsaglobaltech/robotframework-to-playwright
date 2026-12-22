*** Settings ***
Library           Browser    timeout=5s
Resource          ../Config/env.resource

*** Keywords ***
Open Items As Demo
    New Browser    chromium    headless=True
    New Context
    New Page    ${BASE_URL}/login
    Fill Text    id=username    ${USERNAME}
    Fill Secret    id=password    $PASSWORD
    Click    id=submit
    Get Text    id=greeting    ==    Welcome, ${USERNAME}
    Go To    ${BASE_URL}/items

Add Item
    [Arguments]    ${name}
    Fill Text    id=new-item    ${name}
    Click    id=add
    Get Element Count    css=.item[data-name="${name}"]    ==    1

Delete Item ${name}
    Click    css=.item[data-name="${name}"] >> css=.delete
    Get Element Count    css=.item[data-name="${name}"]    ==    0

Unique Name
    [Documentation]    Duplicate of the keyword in common.resource.
    [Arguments]    ${prefix}
    ${stamp}=    Evaluate    __import__('uuid').uuid4().hex[:8]
    RETURN    ${prefix}-${stamp}
