# 🤝 Contributing

Thank you for helping. Reports from real projects are the most useful thing you can send. Issues and pull requests in English or Spanish are welcome.

## 🔐 Before you send anything

Do not include passwords, tokens, private addresses or code that you may not share. Never attach `W/evidence/`: screenshots, traces and Robot logs are not masked, and they can hold typed passwords.

## 🐞 Report a problem

[Open an issue](https://github.com/rsaglobaltech/robotframework-to-playwright/issues/new/choose) with:

- the smallest `.robot` file that shows it
- the command, and its complete message
- the output of `python skill/robotframework-to-playwright/scripts/preflight.py`

The most serious problem is a test marked `validated` that does not check the same as the original. Say so in the title.

## 🛠️ Prepare your computer

You need [uv](https://docs.astral.sh/uv/), Node.js 26.15.1 or later (or an updated 22 or 24), and Chrome.

```bash
git clone https://github.com/YOUR_USER/robotframework-to-playwright     # your fork
cd robotframework-to-playwright
uv sync
npm install
uv run rfbrowser init chromium
uv run pytest -q -m "not browser"      # one or two minutes, for every change
npx specgate check                     # everything, browsers included: about four minutes
```

## ✏️ Make a change

| Change | What to do |
|---|---|
| Text, a mapping in `references/`, an example | Change it and open a pull request |
| A defect | First a test that fails because of it, then the fix |
| New behaviour | Open an issue first. After we agree, `npx specgate propose <change-id>` writes the proposal; a maintainer approves it before the code |

Rules that keep the results trustworthy:

- **Never delete or weaken a test** to get a pass, and do not edit `spec.md`, `features/` or `docs/specs/` for that reason.
- **When in doubt, do not validate.** A false alarm costs time; a false `validated` costs trust.
- **No project-specific cases.** A fix must work for any Robot Framework project.
- Scripts use only Python and Robot Framework, and work on macOS, Linux and Windows.
- Name the requirement in the test when there is one, for example `test_req_013_...`.

Do not run third-party suites against servers that are not yours.

## 📬 Open the pull request

1. One subject for each pull request.
2. `npx specgate check` passes. If you could not run it, say so.
3. Explain what failed before and what happens now.
4. You may use AI tools. You answer for the result, so read it before you send it.

By contributing, you agree that your work is published under the [MIT license](LICENSE).
