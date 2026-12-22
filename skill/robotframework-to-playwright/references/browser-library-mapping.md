# Browser Library to Playwright

Contents: selectors · assertion operators · getters · actions · browser, context, page · waiting and promises · network and storage · no direct equivalent

Browser Library runs on Playwright, so most keywords have a direct method. The differences are in selectors, assertion operators and shared state.

## Selectors

| Browser Library | Playwright |
|---|---|
| `css=x`, `xpath=//x`, `text=x` | the same string in `page.locator()` |
| `id=x` | `page.locator('id=x')` or `#x` |
| `a >> b` | the same string, or `locator('a').locator('b')` |
| `iframe >>> x` | `page.frameLocator('iframe').locator('x')` |
| `"Text"` | `page.getByText('Text', { exact: true })` |
| `Set Selector Prefix` | a base locator that every other one starts from |
| `Set Strict Mode    False` | `.first()` where the original relied on it, with a comment |
| `Get Element`, `Get Elements` | a locator; `locator.all()` for loops |
| `Get Element By Role`, `Get Element By` | `getByRole()`, `getByLabel()`, `getByText()`, `getByTestId()` and similar |

## Assertion operators

A getter with an operator is an assertion; without one it only reads.

| Operator | Matcher |
|---|---|
| `==`, `equal`, `should be` | the exact matcher with a string, such as `toHaveText('x')`; `toBe` for a value |
| `!=`, `inequal`, `should not be` | the same with `not` |
| `*=`, `contains` | `toContainText('x')`, or `toContain` for a value |
| `not contains` | `not.toContainText('x')` |
| `^=`, `should start with`, `$=`, `should end with` | a regular expression with `^` or `$`, text escaped |
| `matches` | `toHaveText(/x/)` with the same flags |
| `>`, `<`, `>=`, `<=` | `toBeGreaterThan` and similar; wrap the read in `expect.poll()` to keep the retry |
| `validate`, `evaluate` | the same condition in TypeScript, asserted with `expect.poll()`. The expression is Python: translate it with care |
| `then` | no assertion: it returns a changed value |

Browser Library retries an assertion for 1 second (`Set Retry Assertions For`); Playwright for `expect.timeout`. `Set Assertion Formatters` changes what is compared (`strip`, `normalize spaces`): `toHaveText` with a string already normalises white space, `toBe` does not.

## Getters

| Keyword | Assertion | Read |
|---|---|---|
| `Get Text` | `toHaveText`; `toHaveValue` for inputs, because the keyword reads their value | `innerText()`, `inputValue()` |
| `Get Element Count` | `toHaveCount(n)` | `count()` |
| `Get Title`, `Get Url` | `toHaveTitle`, `toHaveURL` | `title()`, `url()` |
| `Get Attribute`, `Get Attribute Names` | `toHaveAttribute` | `getAttribute()` |
| `Get Property` | `toHaveJSProperty` | `evaluate()` |
| `Get Classes` | `toContainClass`, or `toHaveClass` for the full list | |
| `Get Style` | `toHaveCSS` | |
| `Get Checkbox State` | `toBeChecked()`, or `not` | `isChecked()` |
| `Get Element States` | `visible`: `toBeVisible`; `hidden`: `toBeHidden`; `attached`: `toBeAttached`; `detached`: `toHaveCount(0)`; `enabled`, `disabled`, `editable`, `focused`, `checked`: the matcher with that name | |
| `Get Selected Options`, `Get Select Options` | `toHaveValue`, `toHaveValues`; labels: `option:checked` with `toHaveText` | |
| `Get Table Cell Element`, `Get Table Cell Index`, `Get Table Row Index` | a row and cell locator | |
| `Get BoundingBox`, `Get Client Size`, `Get Scroll Size`, `Get Scroll Position`, `Get Viewport Size` | `expect.poll` on the value | `boundingBox()`, `evaluate()`, `viewportSize()` |
| `Get Page Source` | | `content()` |
| `Get Aria Snapshot` | `toMatchAriaSnapshot` | `ariaSnapshot()` |
| `Get Console Log`, `Get Page Errors` | collect with `page.on('console')` / `page.on('pageerror')` from the start of the test, then assert | |
| `LocalStorage Get Item`, `SessionStorage Get Item` | `expect.poll` on `evaluate()` | |

## Actions

`Click`, `Click With Options`, `Tap`, `Hover`, `Focus`, `Blur`, `Fill Text`, `Clear Text`, `Check Checkbox`, `Uncheck Checkbox`, `Drag And Drop` are the locator methods with that meaning (`click`, `tap`, `hover`, `focus`, `blur`, `fill`, `clear`, `check`, `uncheck`, `dragTo`). `Fill Secret` and `Type Secret` are `fill` and `pressSequentially` with a value from the environment. `Type Text` is `pressSequentially`. `Press Keys` is `press`. `Keyboard Key` and `Keyboard Input` are `page.keyboard`. `Mouse Button`, `Mouse Move`, `Mouse Move Relative To`, `Mouse Wheel`, `Drag And Drop By Coordinates`, `Drag And Drop Relative To` are `page.mouse`. `Select Options By    sel    value    x` is `selectOption({ value: 'x' })`, and `Deselect Options` is `selectOption([])`. `Upload File By Selector` is `setInputFiles`. `Scroll To Element` is `scrollIntoViewIfNeeded`; `Scroll To` and `Scroll By` are `evaluate`. `Evaluate JavaScript` is `evaluate`, on the locator when a selector is given.

## Browser, context and page

| Keyword | Playwright |
|---|---|
| `New Browser`, `Open Browser` | the project in `playwright.config.ts`; `channel=msedge` or `channel=chrome` becomes `channel: 'msedge'` or `channel: 'chrome'` in its `use` |
| `New Context` | the `context` fixture; its options go in `test.use()` or the project |
| `New Page` | the `page` fixture plus `goto()` |
| `New Persistent Context` | `chromium.launchPersistentContext()` in a fixture |
| `Connect To Browser`, `Launch Browser Server`, `Close Browser Server` | `connectOptions`; a remote host needs approval |
| `Close Browser`, `Close Context`, `Close Page` | nothing, or `page.close()` in the middle of a test |
| `Switch Page    NEW` | `context.waitForEvent('page')`, started before the click |
| `Switch Context`, `Switch Browser`, `Get Browser Ids`, `Get Context Ids`, `Get Page Ids`, `Get Browser Catalog` | named variables |
| `Go To`, `Go Back`, `Go Forward`, `Reload` | the page methods with that name |
| `Set Viewport Size`, `Get Device`, `Get Devices` | `viewport`, `devices['...']` |
| `Set Browser Timeout` | `actionTimeout`, `expect.timeout` |
| `Save Storage State`, `Set Storage State` | `context.storageState()`; the file holds sessions, so never commit it |
| `Set Geolocation`, `Set Offline`, `Set HTTP Credentials`, `Set Extra HTTP Headers`, `Grant Permissions`, `Clear Permissions`, `Emulate Media` | context options or methods with that name |
| `Set Time`, `Advance Clock`, `Resume Clock` | `page.clock` |
| `Take Screenshot`, `Save Page As Pdf`, `Start Tracing`, `Stop Tracing` | configuration, `page.screenshot()`, `page.pdf()` |

Without `New Context`, pages in a Robot suite share cookies. Playwright gives each test a new context.

## Waiting and promises

| Keyword | Playwright |
|---|---|
| `Wait For Elements State    sel    visible` | `toBeVisible()`; `hidden`: `toBeHidden()`; `detached`: `toHaveCount(0)`; and so on |
| `Wait For Condition    Text    sel    ==    x` | the assertion for that getter, with the timeout |
| `Wait For Function` | `page.waitForFunction()` |
| `Wait For Load State`, `Wait For Navigation` | `waitForLoadState()`, `waitForURL()` |
| `Wait For Request`, `Wait For Response` | `waitForRequest()`, `waitForResponse()` |
| `Promise To` then `Wait For`, `Wait For All Promises` | keep the promise in a variable before the action and `await` it afterwards, in the same order |
| `Promise To Wait For Download`, `Download`, `Get Download State`, `Cancel Download` | `page.waitForEvent('download')` |
| `Promise To Upload File` | `page.waitForEvent('filechooser')` |
| `Wait For Alert`, `Wait For Alerts`, `Handle Future Dialogs` | `page.once('dialog', ...)`, registered before the action |

## Network and storage

`Mock Responses`, `Modify Responses`, `Abort Requests`, `Remove Route Rule`, `Remove All Route Rules` are `page.route()` with `fulfill`, `continue` or `abort`, and `unroute()`. `Http` runs `fetch` inside the page: `page.evaluate`, or `page.request`, which shares the cookies. `Send API Request` is the `request` fixture. `Add Cookie`, `Get Cookie`, `Get Cookies`, `Delete All Cookies`, `Eat All Cookies` are `addCookies()`, `cookies()`, `clearCookies()`. `LocalStorage Set Item`, `LocalStorage Remove Item`, `LocalStorage Clear`, `SessionStorage Set Item`, `SessionStorage Remove Item`, `SessionStorage Clear` are `evaluate`. `Add Init Script`, `Add Script Tag`, `Add Style Tag` keep their names. `Add Locator Handler Click`, `Add Locator Handler Custom`, `Remove Locator Handler` are `addLocatorHandler()`, `removeLocatorHandler()`.

## No direct equivalent

`Crawl Site`, `Pause At`, `Record Selector`, `Record Keyword`, `Record Keywords`, `Highlight Elements`, `Set Highlight On Failure`, `Set Presenter Mode`, `Show Keyword Banner` (tools for people: usually dropped, and reported), `Create Credential`, `Install Credential`, `Get Credential`, `Delete Credential`, `Start Coverage`, `Stop Coverage`, `Merge Coverage Reports`, `Set Default Run Before Unload`, `Register Keyword To Run On Failure` (use `trace` and `screenshot`). Read the documentation of the installed version, and ask before you replace one. JavaScript extensions (`jsextension`) are project code: read them and port the function.
