from pathlib import Path

from packaging.requirements import Requirement


REQUIREMENTS_PATH = Path(__file__).resolve().parents[1] / "requirements.txt"


def _requirement_for(package_name: str) -> Requirement:
    for line in REQUIREMENTS_PATH.read_text(encoding="utf-8").splitlines():
        requirement_text = line.split("#", 1)[0].strip()
        if not requirement_text:
            continue
        requirement = Requirement(requirement_text)
        if requirement.name.lower() == package_name.lower():
            return requirement
    raise AssertionError(f"Missing requirement for {package_name}")


def test_flask_dependency_excludes_the_audited_affected_version() -> None:
    flask = _requirement_for("Flask").specifier

    assert not flask.contains("3.0.3")
    assert not flask.contains("3.1.2")
    assert flask.contains("3.1.3")