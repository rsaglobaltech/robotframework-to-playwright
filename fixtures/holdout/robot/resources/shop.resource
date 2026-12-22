*** Settings ***
Library    Browser    timeout=4s
Library    String

*** Variables ***
${SHOP_URL}    %{SHOP_URL=http://127.0.0.1:8200}
${NOTICE}      css=.notice
&{PRICES}      Tea=4.50    Cup=7.25

*** Keywords ***
The Shop Is Open
    New Browser    chromium    headless=True
    New Page    ${SHOP_URL}
    Get Title    ==    Tiny Shop

I Add "${product}" To The Cart
    ${before}=    Get Element Count    css=.cart li
    Click    css=tr[data-product="${product}"] button
    ${after}=    Evaluate    ${before} + 1
    Get Element Count    css=.cart li    ==    ${after}

I Remove "${product}"
    Click    css=.cart li:has-text("${product}") >> css=.remove

The Total Is
    [Arguments]    ${amount}
    Get Text    css=[name=total]    ==    ${amount}

I Use Coupon
    [Arguments]    ${code}
    Fill Text    css=[name=coupon]    ${code}
    Click    css=.apply

The Notice Says
    [Arguments]    ${text}
    Wait For Elements State    ${NOTICE}    visible
    Get Text    ${NOTICE}    ==    ${text}
