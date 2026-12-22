# RequestsLibrary to Playwright

Use the `request` fixture. It needs no browser. `page.request` shares the cookies of the page; choose it when the original mixes API calls with a logged-in browser.

| Keyword | Playwright |
|---|---|
| `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, `HEAD` | `request.get(url)` and the method with that name; `OPTIONS`: `request.fetch(url, { method: 'OPTIONS' })` |
| `GET On Session` and similar | the same, on a context from `playwright.request.newContext({ baseURL, extraHTTPHeaders })` |
| `Create Session`, `Update Session`, `Session Exists`, `Delete All Sessions` | that context, created in a fixture and disposed there |
| `Create Client Cert Session`, `Create Digest Session`, `Create Ntlm Session`, `Create Custom Session` | `clientCertificates` or `httpCredentials` (basic only). Digest and NTLM have no equivalent: block and ask |
| `params=`, `json=`, `data=`, `files=`, `headers=` | `params`, `data` (an object is sent as JSON), `form` for form fields, `multipart`, `headers` |
| `Status Should Be    201    ${r}` | `expect(r.status()).toBe(201)`. Without a response it checks the last one |
| `Request Should Be Successful` | `expect(r.status()).toBeLessThan(400)` |
| `${r.json()}`, `${r.text}`, `${r.status_code}` | `await r.json()`, `await r.text()`, `r.status()` |
| `Get Request`, `Post Request`, `To Json` and the other old names | as above, but these never fail on an HTTP error |

## Verbs are assertions

`GET`, `POST` and the others fail when the status is 400 or higher; Playwright returns the response without complaint. The graph lists each call as an assertion, so add its `check`:

```ts
const response = await request.post('/booking', { data: booking });
await check('api.robot/create-booking#1', async (expect) => {
  expect(response.status()).toBeLessThan(400);
});
```

`expected_status=404` becomes `toBe(404)`. With `expected_status=any` there is no assertion.

Other differences: `verify=False` is `ignoreHTTPSErrors: true`; redirects are followed by both, except `HEAD` in RequestsLibrary; `timeout` is in seconds there and in milliseconds in Playwright.
