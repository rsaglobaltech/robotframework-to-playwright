"""The mapping documents must name real keywords, cover all of them, and name real Playwright APIs."""
import json
import re

import pytest
from conftest import ROOT, SCRIPTS, SKILL

DATA = json.loads((SCRIPTS / "rfmig/data/library_keywords.json").read_text(encoding="utf-8"))
DOCS = {"SeleniumLibrary": "selenium-library-mapping.md", "Browser": "browser-library-mapping.md"}


@pytest.mark.parametrize("lib", DOCS)
def test_every_library_keyword_is_mapped(lib):
    text = (SKILL / "references" / DOCS[lib]).read_text(encoding="utf-8")
    if lib == "SeleniumLibrary":       # one row covers "Page Should [Not] Contain <type>"
        text += "".join(f"`Page Should {n}Contain {t}`" for n in ("", "Not ") for t in
                        ("Button", "Link", "Image", "Checkbox", "Radio Button", "Textfield", "List"))
        text += "".join(f"`{p} List By {k}`" for p in ("Select From", "Unselect From") for k in ("Value", "Label", "Index"))
    named = {m.strip() for c in re.findall(r"`([^`]+)`", text) for m in [re.split(r"\s{2,}", c)[0]]}
    assert sorted(set(DATA[lib]["keywords"]) - named) == []


@pytest.mark.parametrize("lib", DOCS)
def test_named_playwright_matchers_exist(lib):
    types = ROOT / ".cache/pw-modules/node_modules/playwright/types/test.d.ts"
    if not types.exists():
        pytest.skip("Playwright types are not installed yet; the browser tests install them")
    text, api = (SKILL / "references" / DOCS[lib]).read_text(encoding="utf-8"), types.read_text(encoding="utf-8")
    used = set(re.findall(r"\bto(?:Have|Be|Contain|Match)\w*", text))
    assert sorted(m for m in used if not re.search(rf"\b{m}\b", api)) == []


def test_skill_follows_the_agent_skills_specification():
    """Rules of https://agentskills.io/specification (read 2026-12-22)."""
    import yaml
    _, head, body = (SKILL / "SKILL.md").read_text(encoding="utf-8").split("---\n", 2)
    meta = yaml.safe_load(head)
    assert set(meta) <= {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", meta["name"]) and len(meta["name"]) <= 64
    assert meta["name"] == SKILL.name
    assert 1 <= len(meta["description"]) <= 1024 and 1 <= len(meta["compatibility"]) <= 500
    assert len(body) / 4 < 5000, "instructions should stay under 5000 tokens"
    assert [p for p in SKILL.rglob("SKILL.md") if "node_modules" not in p.parts] == [SKILL / "SKILL.md"]
    for ref in (SKILL / "references").glob("*.md"):       # one level deep: references do not chain to other files' files
        assert not re.search(r"\]\([^)h#][^)]*/", ref.read_text(encoding="utf-8")), ref.name


def test_every_script_documents_itself():
    from conftest import run_script
    for f in SCRIPTS.glob("*.py"):
        p = run_script(f.stem, "--help")
        assert p.returncode == 0 and "usage" in p.stdout.lower(), f.name


def test_skill_is_well_formed():
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    head = re.match(r"^---\n(.*?)\n---\n", text, re.S).group(1)
    assert re.search(r"^name: robotframework-to-playwright$", head, re.M)
    d = re.search(r"^description: (.+)$", head, re.M).group(1)
    assert 100 < len(d) <= 1024 and "<" not in d
    assert len(text.splitlines()) < 200
    for ref in re.findall(r"`((?:references|scripts|assets)/[\w./-]+)`", text):
        assert (SKILL / ref).exists(), ref
    for f in (SKILL / "references").glob("*.md"):
        assert f"references/{f.name}" in text, f"{f.name} is not linked"
