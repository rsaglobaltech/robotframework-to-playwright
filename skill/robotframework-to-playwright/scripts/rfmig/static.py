"""Look for code that would make a migrated test pass without proving anything."""
import re

RULES = [
    ("skipped-test", r"\b(?:test|it|describe)(?:\.describe)?\.(?:skip|fixme)\b"),
    ("focused-test", r"\b(?:test|it|describe)(?:\.describe)?\.only\b"),
    ("expected-failure", r"\btest\.fail\b"),
    ("added-retries", r"\bretries\s*:(?!\s*0\s*(?:[,}\n]|$))"),
    ("arbitrary-sleep", r"\bwaitForTimeout\s*\(|(?<!test\.)(?<!testInfo\.)\bsetTimeout\s*\("),
    ("swallowed-error", r"\.catch\(\s*(?:async\s*)?\(?[\w\s,]*\)?\s*=>\s*(?:\{\s*\}|undefined|null|true|false)\s*\)|\bcatch\s*(?:\([^)]*\))?\s*\{\s*\}"),
    ("soft-assertion", r"\bexpect\.soft\b"),
    ("constant-assertion", r"\bexpect\(\s*(?:true|false|null|\d+|(['\"`])\s*\1)\s*\)"),
]
WARNINGS = [("forced-action", r"\bforce\s*:\s*true\b"), ("conditional-visibility", r"\bif\s*\(\s*!?\s*await\s+[^)]*\.isVisible\(")]
WORDS = set("""div span input button form table tbody thead row cell label select option textarea iframe body html main nav section
header footer article aside img svg href type name class text role aria data-testid checkbox radio submit password css xpath
has-text nth-child nth-of-type first-child last-child not has visible contains normalize-space following-sibling
preceding-sibling ancestor descendant parent child self and or following position last""".split())


def mask(text):
    """Return (code, no_comments): same length as text, with comments (and in `code` string contents) blanked."""
    code, plain, i, n = list(text), list(text), 0, len(text)

    def blank(buf, a, b):
        for k in range(a, b):
            if buf[k] != "\n":
                buf[k] = " "
    while i < n:
        two, c = text[i:i + 2], text[i]
        if two in ("//", "/*"):
            end = text.find("\n" if two == "//" else "*/", i + 2)
            end = n if end < 0 else end + (0 if two == "//" else 2)
            blank(code, i, end)
            blank(plain, i, end)
            i = end
        elif c in "'\"`":
            j = i + 1
            while j < n and text[j] != c and (c == "`" or text[j] != "\n"):
                j += 2 if text[j] == "\\" else 1
            blank(code, i + 1, min(j, n))
            i = j + 1
        else:
            i += 1
    return "".join(code), "".join(plain)


def selector_words(sel):
    sel = re.sub(r"\$\{[^}]*\}|\boption:checked\b", " ", sel)     # option:checked is the selection of a list, whatever the page
    return [w for w in re.findall(r"[A-Za-z_][\w-]{2,}", sel) if w.lower() not in WORDS]


def scan(files, source_text, selector_notes):
    """source_text: all text of the Robot source closure. Returns findings with file and line."""
    out, source = [], source_text.lower()
    for f in files:
        text = f.read_text(encoding="utf-8")
        code, plain = mask(text)

        def add(name, pos, severity="error", detail=""):
            out.append({"code": name, "severity": severity, "file": str(f), "line": text.count("\n", 0, pos) + 1, "detail": detail or text[pos:pos + 80].split("\n")[0]})
        for m in re.finditer(r"@ts-(?:ignore|nocheck)", text):
            add("type-check-disabled", m.start())
        for name, rx in RULES:
            for m in re.finditer(rx, code):
                add(name, m.start())
        for name, rx in WARNINGS:
            for m in re.finditer(rx, code):
                add(name, m.start(), "warning")
        for m in re.finditer(r"\b(?:locator|frameLocator)\(\s*(['\"`])(.*?)\1", plain):
            missing = [w for w in selector_words(m.group(2)) if w.lower() not in source]
            if missing:
                noted = selector_notes.get(m.group(2))
                add("untraceable-selector", m.start(), "warning" if noted else "error", f"{m.group(2)} is not in the Robot source" + (f" ({noted})" if noted else ""))
        for m in re.finditer(r"\bgetBy\w+\(\s*(?:['\"`]\w+['\"`]\s*,\s*\{[^}]*?name\s*:\s*)?(['\"`])(.*?)\1", plain):
            words = selector_words(m.group(2))
            if words and not all(w.lower() in source for w in words) and m.group(2) not in selector_notes:
                add("unconfirmed-semantic-locator", m.start(), "warning", f"{m.group(2)}: confirm it finds the same element as the original locator")
    return sorted(out, key=lambda x: (x["file"], x["line"]))
