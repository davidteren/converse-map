"""docs/install-lines.json is the one source of the install lines (shared decision 7 in docs/plans/INDEX-release.md)."""

import json
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).parents[1]
LINES = json.loads((ROOT / "docs/install-lines.json").read_text())


def all_lines(data: dict) -> list[str]:
    return [*data["sources"][data["active_source"]].values(), *data["lines"].values()]


def test_one_version_in_pyproject_the_file_and_the_changelog():
    package = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    top = re.search(r"^## (\S+)", (ROOT / "CHANGELOG.md").read_text(), re.M).group(1)
    assert LINES["version"] == package == top


def test_each_git_line_names_the_repo_the_tag_and_python_3_12():
    for key, line in LINES["sources"]["git"].items():
        repo = LINES["repo_url"].removeprefix("https://") if key == "install_ssh" else LINES["repo_url"]
        assert repo.split("github.com", 1)[1] in line and f"@v{LINES['version']}" in line, key
        assert "--python 3.12" in line, key


def test_the_only_source_is_git_and_it_is_active():
    assert set(LINES["sources"]) == {"git"} and LINES["active_source"] == "git"


def test_no_line_holds_or_sets_a_key():
    for line in all_lines(LINES):
        assert "OPENROUTER_API_KEY" not in line and "--env" not in line and " -e " not in line


README = (ROOT / "README.md").read_text()
INSTALLERS = ("uv tool ", "pipx ")


def code_lines(readme: str) -> list[str]:
    """Each line inside a fenced code block, without its indent."""
    blocks = re.findall(r"^ *```[a-z]*\n(.*?)^ *```", readme, re.S | re.M)
    return [line.strip() for block in blocks for line in block.splitlines() if line.strip()]


def readme_problems(readme: str, data: dict) -> list[str]:
    """The install lines the README and the file disagree on. Empty when they agree."""
    known = set(all_lines(data))
    shown = code_lines(readme)
    problems = [f"not in the file: {line}" for line in shown if line.startswith(INSTALLERS) and line not in known]
    problems += [f"not in the README: {line}" for line in known if line not in shown]
    return problems


def quickstart(readme: str) -> str:
    return readme.split("## Quickstart", 1)[1].split("\n## ", 1)[0]


def test_the_readme_shows_exactly_the_lines_in_the_file():
    assert readme_problems(README, LINES) == []


def test_the_quickstart_holds_the_install_line_and_the_setup_line():
    lines = code_lines(quickstart(README))
    assert LINES["sources"][LINES["active_source"]]["install"] in lines and LINES["lines"]["setup"] in lines


def test_the_readme_shows_no_pypi_install():
    for line in code_lines(README):
        if line.startswith(INSTALLERS):
            assert "git+" in line or line in LINES["lines"].values(), line


def test_the_compare_finds_a_changed_install_line():
    install = LINES["sources"]["git"]["install"]
    changed = README.replace(install, install.replace("--python 3.12", "--python 3.13"))
    assert any("--python 3.13" in problem for problem in readme_problems(changed, LINES))
