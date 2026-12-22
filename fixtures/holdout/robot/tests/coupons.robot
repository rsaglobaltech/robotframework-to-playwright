*** Settings ***
Resource          ../resources/shop.resource
Test Setup        The Shop Is Open
Test Teardown     Close Browser    ALL
Test Template     Coupon Should Give

*** Test Cases ***          CODE     NOTICE            TOTAL
Valid Coupon                TEN      Coupon applied    26.10
    [Tags]    TC-4
Unknown Coupon              FREE     Unknown coupon    29.00
    [Tags]    TC-5    negative

*** Keywords ***
Coupon Should Give
    [Arguments]    ${code}    ${notice}    ${total}
    FOR    ${_}    IN RANGE    4
        I add "Cup" to the cart
    END
    I Use Coupon    ${code}
    The Notice Says    ${notice}
    The Total Is    ${total}
