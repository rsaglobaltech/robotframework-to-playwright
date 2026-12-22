# SeleniumLibrary to Playwright

Contents: locators · actions · assertions and waits · browser, windows, frames · reading values · no direct equivalent

`expect` below is the one a `check` body receives. Playwright locators wait and retry; SeleniumLibrary mostly acts once. See `state-and-isolation.md` for what that changes.

## Locators

| SeleniumLibrary | Playwright |
|---|---|
| `id:x`, `id=x` | `page.locator('#x')`; use `[id="x"]` when the id has special characters |
| `name:x` | `page.locator('[name="x"]')` |
| `css:sel` | `page.locator('sel')` |
| `xpath://...`, `//...` | `page.locator('xpath=//...')` |
| `class:x` | `page.locator('.x')` |
| `tag:x` | `page.locator('x')` |
| `link:Text` | `page.getByRole('link', { name: 'Text', exact: true })` |
| `partial link:Text` | `page.getByRole('link', { name: 'Text' })` |
| `data:name:value` | `page.locator('[data-name="value"]')` |
| `text` with no prefix | default strategy: matches `id` or `name`; for links also the text. Confirm which one matched in the original run |
| `dom:`, `jquery:`, `sizzle:` | rewrite as CSS, and confirm that it finds the same element |

SeleniumLibrary uses the first match; Playwright fails when an action matches several. If the original locator matches several elements, use `.first()` and say so in a comment. Do not replace a working locator by a nicer one during migration: keep it, and propose `getByRole` as a later step.

## Actions

| Keyword | Playwright |
|---|---|
| `Click Element`, `Click Button`, `Click Link`, `Click Image` | `locator.click()`. `Click Button    Text` finds by id, name, value or text |
| `Click Element` with `modifier=CTRL` | `click({ modifiers: ['Control'] })` |
| `Click Element At Coordinates` | `click({ position })`; Selenium measures from the centre, Playwright from the top left |
| `Double Click Element` | `dblclick()` |
| `Open Context Menu` | `click({ button: 'right' })` |
| `Input Text`, `Input Password` | `fill()`. With `clear=False`: `pressSequentially()`. Selenium sends key events and `fill()` does not, so a search or autocomplete box that ignores `fill()` needs `clear()` and then `pressSequentially()` |
| `Clear Element Text` | `clear()` |
| `Press Keys`, `Press Key` | `press('Control+A')`, or `page.keyboard`; `RETURN` is `Enter` |
| `Select From List By Value` / `Label` / `Index` | `selectOption({ value })` / `{ label }` / `{ index }` |
| `Select All From List`, `Unselect From List By Value` / `Label` / `Index`, `Unselect All From List` | `selectOption([...])` with the complete final selection |
| `Select Checkbox`, `Unselect Checkbox` | `check()`, `uncheck()` |
| `Select Radio Button    group    value` | `page.locator('[name="group"][value="value"]').check()` |
| `Choose File` | `setInputFiles()` |
| `Mouse Over`, `Mouse Out` | `hover()`; move the mouse away with `page.mouse.move()` |
| `Mouse Down`, `Mouse Up`, `Mouse Down On Link`, `Mouse Down On Image` | `hover()`, then `page.mouse.down()` / `up()` |
| `Drag And Drop` | `dragTo()` |
| `Drag And Drop By Offset`, `Drag And Drop Across Frames` | `page.mouse` steps from `boundingBox()` |
| `Submit Form` | click the submit button if there is one; otherwise `evaluate((f) => f.requestSubmit())` |
| `Set Focus To Element` | `focus()` |
| `Scroll Element Into View` | `scrollIntoViewIfNeeded()`; usually unnecessary before an action |
| `Simulate Event` | `dispatchEvent('change')` |
| `Execute Javascript`, `Execute Async Javascript` | `page.evaluate()`. `ARGUMENTS` becomes the second parameter |

## Assertions and waits

| Keyword | Inside `check` |
|---|---|
| `Element Text Should Be` | `toHaveText('x')` with a string. Selenium compares visible text; for CSS-transformed text add `{ useInnerText: true }` |
| `Element Text Should Not Be` | `not.toHaveText('x')` |
| `Element Should Contain`, `Element Should Not Contain` | `toContainText('x')`, `not.toContainText('x')` |
| `Element Should Be Visible`, `Wait Until Element Is Visible` | `toBeVisible()` |
| `Element Should Not Be Visible`, `Wait Until Element Is Not Visible` | `toBeHidden()`. Both accept a missing element |
| `Page Should Contain Element`, `Wait Until Page Contains Element` | `toBeAttached()`; with `limit=n`: `toHaveCount(n)` |
| `Page Should Not Contain Element`, `Wait Until Page Does Not Contain Element` | `toHaveCount(0)`. Not `toBeHidden()`, which accepts a hidden element |
| `Page Should Contain Button` / `Link` / `Image` / `Checkbox` / `Radio Button` / `Textfield` / `List` | same as `Page Should Contain Element`, for that element type; same for `Page Should Not Contain ...` |
| `Page Should Contain`, `Wait Until Page Contains` | `expect(page.locator('body')).toContainText('x')`. The original also searches frames: check each one it could match |
| `Page Should Not Contain`, `Wait Until Page Does Not Contain` | `not.toContainText('x')`, in every frame too |
| `Current Frame Should Contain`, `Frame Should Contain`, `Current Frame Should Not Contain` | the same on `frameLocator(...).locator('body')` |
| `Element Attribute Value Should Be` | `toHaveAttribute('name', 'x')`; for the live value of an input: `toHaveValue('x')` |
| `Element Should Be Enabled`, `Element Should Be Disabled`, `Wait Until Element Is Enabled` | `toBeEnabled()`, `toBeDisabled()`. Selenium also treats read-only as disabled |
| `Element Should Be Focused` | `toBeFocused()` |
| `Checkbox Should Be Selected`, `Checkbox Should Not Be Selected` | `toBeChecked()`, `not.toBeChecked()` |
| `Radio Button Should Be Set To`, `Radio Button Should Not Be Selected` | `expect(page.locator('[name="g"][value="v"]')).toBeChecked()`; for none: `expect(page.locator('[name="g"]:checked')).toHaveCount(0)` |
| `Textfield Value Should Be`, `Textarea Value Should Be` | `toHaveValue('x')` |
| `Textfield Should Contain`, `Textarea Should Contain` | `toHaveValue(/x/)` with the text escaped |
| `List Selection Should Be`, `List Should Have No Selections` | `toHaveValue` / `toHaveValues`; labels: check `option:checked` with `toHaveText([...])` |
| `Title Should Be` | `expect(page).toHaveTitle('x')` with a string |
| `Location Should Be`, `Wait Until Location Is`, `Wait Until Location Is Not` | `expect(page).toHaveURL('x')`, `not.toHaveURL('x')` |
| `Location Should Contain`, `Wait Until Location Contains`, `Wait Until Location Does Not Contain` | `toHaveURL(/x/)` with the text escaped, or `not` |
| `Wait Until Element Contains`, `Wait Until Element Does Not Contain` | `toContainText('x')`, `not.toContainText('x')` |
| `Table Should Contain`, `Table Cell Should Contain`, `Table Row Should Contain`, `Table Column Should Contain`, `Table Header Should Contain`, `Table Footer Should Contain` | `toContainText` on the table, `tr:nth-child(r)`, `td:nth-child(c)`, `thead`, `tfoot`. Negative indexes count from the end |
| `Alert Should Be Present`, `Alert Should Not Be Present`, `Handle Alert`, `Input Text Into Alert` | register `page.once('dialog', ...)` before the action, keep `dialog.message()`, accept or dismiss as the original does, then assert the message |
| `Wait For Condition` | `page.waitForFunction()` |
| `Wait For Expected Condition` | the matching `expect`, for example `toHaveTitle` |

`timeout=3s` on a keyword becomes `{ timeout: 3_000 }` on the matcher.

## Browser, windows and frames

| Keyword | Playwright |
|---|---|
| `Open Browser`, `Create Webdriver` | the `page` fixture plus `page.goto()`; options belong in the project settings. For the installed browser, use `channel: 'chrome'` for `chrome` and `channel: 'msedge'` for `edge`; without a channel Playwright runs its own Chromium. `remote_url` needs a decision: `connectOptions`, or a hosted grid that supports Playwright |
| `Close Browser`, `Close All Browsers` | nothing: fixtures close their context |
| `Switch Browser`, `Get Browser Ids`, `Get Browser Aliases` | one `browser.newContext()` per user, kept in named variables |
| `Go To`, `Go Back`, `Reload Page` | `goto()`, `goBack()`, `reload()` |
| `Switch Window    NEW` | start `context.waitForEvent('page')` before the click that opens it |
| `Switch Window    MAIN`, `Close Window` | use the first `page` variable; `tab.close()` |
| `Get Window Handles`, `Get Window Identifiers`, `Get Window Names`, `Get Window Titles`, `Get Locations` | `context.pages()` |
| `Select Frame`, `Unselect Frame` | `page.frameLocator('#x').locator(...)`. Selecting is a state in Selenium: follow it until `Unselect Frame`, through keyword calls |
| `Set Window Size`, `Get Window Size`, `Maximize Browser Window` | `page.setViewportSize()`, `viewportSize()`; there is no maximise, choose a size |
| `Add Cookie`, `Get Cookie`, `Get Cookies`, `Delete Cookie`, `Delete All Cookies` | `context.addCookies()`, `cookies()`, `clearCookies()` |
| `Set Selenium Timeout`, `Get Selenium Timeout` | `expect.timeout` in the configuration, or per call |
| `Set Selenium Implicit Wait`, `Set Browser Implicit Wait`, `Get Selenium Implicit Wait` | drop; locators wait. Record its value, because it hid slowness in the original |
| `Set Selenium Speed`, `Get Selenium Speed`, `Set Action Chain Delay`, `Get Action Chain Delay` | drop. If the test fails without it, find the missing wait |
| `Set Selenium Page Load Timeout`, `Get Selenium Page Load Timeout` | `navigationTimeout` |
| `Capture Page Screenshot`, `Capture Element Screenshot`, `Set Screenshot Directory`, `Register Keyword To Run On Failure` | `screenshot` and `trace` in the configuration; explicit ones: `page.screenshot()` |

## Reading values

`Get Text` is `innerText()`. `Get Value` is `inputValue()`. `Get Element Attribute` and `Get Dom Attribute` are `getAttribute()`. `Get Property` is `evaluate((e) => e.x)`. `Get CSS Property Value` is `evaluate` with `getComputedStyle`. `Get Element Count` is `count()`. `Get WebElement`, `Get WebElements`, `Get All Links` are a locator, or `locator.all()`. `Get Element Size`, `Get Horizontal Position`, `Get Vertical Position` come from `boundingBox()`. `Get Title`, `Get Location`, `Get Source` are `title()`, `url()`, `content()`. `Get List Items`, `Get Selected List Label`, `Get Selected List Labels`, `Get Selected List Value`, `Get Selected List Values` read `option` or `option:checked`. `Get Table Cell` is a row and cell locator.

A value that is read once and asserted later was asserted once. Where the original reads and then compares, a retrying `expect(locator)` is usually right; keep the one-time read when the test checks a state at that moment. `Log Title`, `Log Location`, `Log Source` carry no assertion: drop them, the trace has the same information.

## No direct equivalent

`Add Location Strategy`, `Remove Location Strategy` (custom strategies: read their code, write a helper), `Assign Id To Element` (use a locator variable), `Cover Element`, `Print Page As Pdf` (`page.pdf()`, Chromium only), `Set Window Position`, `Get Window Position`, `Minimize Browser Window`, `Get Session Id`. Ask before you replace one with something else.
