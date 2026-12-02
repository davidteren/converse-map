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
