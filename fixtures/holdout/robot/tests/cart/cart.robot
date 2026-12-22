*** Settings ***
Resource         ../../resources/shop.resource
Test Setup       The Shop Is Open
Test Teardown    Close Browser    ALL

*** Test Cases ***
Total Follows The Cart
    [Tags]    TC-1    smoke
    Given the shop is open
    When I add "Tea" to the cart
    And I add "Cup" to the cart
    Then The Total Is    11.75
    When I remove "Tea"
    Then The Total Is    ${PRICES}[Cup]
    And Get Element Count    css=.cart li    ==    1

Sold Out Product Cannot Be Added
    [Tags]    TC-2    negative
    Get Element States    css=tr[data-product="Pot"] button    contains    disabled
    Get Text    css=tr[data-product="Pot"] button    ==    Sold out
    TRY
        Click With Options    css=tr[data-product="Pot"] button    trial=True
        Fail    A sold out product was clickable
    EXCEPT    *Timeout*    type=GLOB
        Log    Not clickable, as expected
    END
    Get Element Count    css=.cart li    ==    0

Checkout Empties The Cart
    [Tags]    TC-3
    Get Element States    css=.checkout    contains    disabled
    I add "Cup" to the cart
    Click    css=.checkout
    The Notice Says    Order placed
    The Total Is    0.00
