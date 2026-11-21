"""The distribution docs say what ADR-0022 and SignPath's conditions ask of them (slice d1).

The code-signing policy page states who builds, the roles, the review before a release,
MFA, how to check a download, and privacy; the README and the user guide link it; and
every research claim behind ADR-0022 names a source and the date it was checked.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).parents[1]
POLICY = ROOT / "docs" / "user" / "code-signing.md"
RESEARCH = ROOT / "docs" / "dev" / "research" / "distribution.md"
ADR = ROOT / "docs" / "dev" / "decisions" / "0022-distribution-and-signing.md"


def _sections(path: Path) -> set[str]:
    return {
        line.lstrip("#").strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.startswith("## ")
    }


def test_the_policy_page_is_titled_as_signpath_asks() -> None:
    """SignPath's condition 15: the term "Code signing policy" names the page."""
    assert POLICY.read_text(encoding="utf-8").splitlines()[0] == "# Code signing policy"


def test_the_policy_page_states_each_thing_signpath_asks_for() -> None:
    sections = _sections(POLICY)
    for wanted in (
        "Who builds",
        "Who does what",
        "The review before a release",
        "Accounts",
        "Checking a download",
        "Privacy",
        "Removing the app",
    ):
        assert wanted in sections, wanted
    text = POLICY.read_text(encoding="utf-8")
    for role in ("Authors", "Reviewers", "Approvers"):
        assert f"| {role} |" in text, role
    assert "GitHub-hosted runners" in text
    assert "two-factor authentication" in text
    assert "gh attestation verify" in text
    assert "makes no network calls" in text


def test_the_readme_and_the_user_guide_link_the_policy() -> None:
    assert "(docs/user/code-signing.md)" in (ROOT / "README.md").read_text(encoding="utf-8")
    index = (ROOT / "docs" / "user" / "index.md").read_text(encoding="utf-8")
    assert "(code-signing.md)" in index


def test_every_research_claim_names_a_source() -> None:
    """Each row of the claims table links at least one HTTPS source."""
    rows = [
        line
        for line in RESEARCH.read_text(encoding="utf-8").splitlines()
        if re.match(r"\| [A-Z]\d \|", line)
    ]
    assert len(rows) >= 14, "every claim in ADR-0022 has a row"
    for row in rows:
        assert "](https://" in row, row[:40]


def test_the_research_says_when_it_was_checked_and_the_adr_points_to_it() -> None:
    assert re.search(r"checked on \*\*\d{4}-\d{2}-\d{2}\*\*", RESEARCH.read_text(encoding="utf-8"))
    adr = ADR.read_text(encoding="utf-8")
    assert "(../research/distribution.md)" in adr
    assert "## Amendment (2026-10-25)" in adr


def test_every_workflow_action_is_pinned_to_a_commit() -> None:
    """M3: the policy page says every action is pinned to an exact commit."""
    for workflow in sorted((ROOT / ".github" / "workflows").glob("*.yml")):
        for line in workflow.read_text(encoding="utf-8").splitlines():
            if "uses:" in line and not line.strip().startswith("#"):
                assert re.search(r"@[0-9a-f]{40}\s+# v\d", line), f"{workflow.name}: {line.strip()}"
    assert (ROOT / ".github" / "dependabot.yml").is_file()


def test_the_policy_page_claims_only_what_is_true_today() -> None:
    """M3 and Low 4: MFA in the maintainer's words, required of anyone added; US English."""
    text = POLICY.read_text(encoding="utf-8")
    words = '"Yes, two-factor\nauthentication is on for my GitHub account."'
    assert words in text, "S&R's d6 Low 5: the maintainer's own words, with the date"
    assert "Anyone given write access later\nmust turn it on first" in text
    assert "Every change reaches `main` through review" not in text
    assert "the Trash" in text and "the Bin" not in text
    assert "Flatpak, once it's on Flathub" in text, "it isn't offered yet (d4)"


def test_removing_the_app_gives_the_same_preferences_folders_on_both_pages() -> None:
    """ADR-0025 §10: uninstalling leaves the file, so both pages say where it is."""
    folders = (
        r"`%APPDATA%\CADD Calculator`",
        "`~/Library/Application Support/CADD Calculator`",
        "`~/.config/cadd-calculator`",
        "flatpak uninstall --delete-data",
        "delete the AppImage, or the folder you unpacked the `.tar.gz` into",
    )
    for page in (POLICY, ROOT / "docs" / "user" / "installing.md"):
        removing = page.read_text(encoding="utf-8").split("## Removing the app")[1]
        missing = [folder for folder in folders if folder not in removing]
        assert not missing, f"{page.name} doesn't give {missing}"
    privacy = POLICY.read_text(encoding="utf-8").split("## Privacy")[1].split("\n## ")[0]
    assert "saves your preferences in one small file on your computer" in privacy


def test_the_lgpl_rebuild_route_builds_without_syncing() -> None:
    """S&R's re-check: a plain ``uv run`` would sync the locked PySide6 back first."""
    for doc in (ROOT / "THIRD_PARTY_NOTICES.md", ROOT / "docs" / "dev" / "packaging.md"):
        text = doc.read_text(encoding="utf-8")
        install = text.index("uv pip install <your modified PySide6 wheels>")
        after = text[install : text.index("```", install)]
        assert "uv run --no-sync python packaging/build.py" in after, doc.name
        assert "\nuv run python packaging/build.py" not in after, doc.name
