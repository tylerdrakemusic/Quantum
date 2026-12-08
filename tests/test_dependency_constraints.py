import tomllib
from pathlib import Path

from packaging.requirements import Requirement
from packaging.version import Version


REQUIREMENTS_PATH = Path(__file__).resolve().parents[1] / "requirements.txt"
PYPROJECT_PATH = REQUIREMENTS_PATH.with_name("pyproject.toml")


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
    pyproject = tomllib.loads(PYPROJECT_PATH.read_text(encoding="utf-8"))
    package_flask = next(
        Requirement(requirement)
        for requirement in pyproject["project"]["dependencies"]
        if Requirement(requirement).name.lower() == "flask"
    ).specifier

    for manifest, specifier in (
        ("requirements.txt", flask),
        ("pyproject.toml", package_flask),
    ):
        assert not specifier.contains("3.0.3"), f"{manifest} allows vulnerable Flask 3.0.3"
        assert not specifier.contains("3.1.2"), f"{manifest} allows vulnerable Flask 3.1.2"
        assert specifier.contains("3.1.3"), f"{manifest} excludes fixed Flask 3.1.3"


def test_sqlcipher_uses_reviewed_windows_python_311_wheel() -> None:
    binary = _requirement_for("sqlcipher3-binary")
    wheel = _requirement_for("sqlcipher3-wheels")
    windows_python_311 = {"sys_platform": "win32", "python_version": "3.11"}
    linux_python_311 = {"sys_platform": "linux", "python_version": "3.11"}
    requirements = REQUIREMENTS_PATH.read_text(encoding="utf-8")

    assert binary.marker is not None
    assert not binary.marker.evaluate(windows_python_311)
    assert binary.marker.evaluate(linux_python_311)
    assert str(wheel.specifier) == "==0.5.7"
    assert wheel.marker is not None
    assert wheel.marker.evaluate(windows_python_311)
    assert not wheel.marker.evaluate(linux_python_311)
    assert "0b4eebca17f96ec1e59bd0e749a84fd1f3f2aa3e48cb22bef6382bda4bab9281" in requirements


def test_quantum_venv_tooling_excludes_audited_affected_versions() -> None:
    vulnerable_to_fixed = {
        "pip": ("23.1.2", "26.1.2"),
        "pytest": ("8.4.2", "9.0.3"),
        "setuptools": ("65.5.0", "84.1.0"),
    }

    for package, (vulnerable, fixed) in vulnerable_to_fixed.items():
        specifier = _requirement_for(package).specifier
        assert not specifier.contains(Version(vulnerable)), (
            f"{package} requirement still allows vulnerable {vulnerable}"
        )
        assert specifier.contains(Version(fixed)), (
            f"{package} requirement excludes fixed {fixed}"
        )




def test_quantum_build_isolation_uses_the_audited_setuptools_floor() -> None:
    build_system = tomllib.loads(PYPROJECT_PATH.read_text(encoding="utf-8"))["build-system"]
    setuptools = next(
        Requirement(requirement)
        for requirement in build_system["requires"]
        if Requirement(requirement).name.lower() == "setuptools"
    )

    assert not setuptools.specifier.contains(Version("84.0.0")), (
        "pyproject.toml build isolation permits setuptools below the audited floor"
    )
    assert setuptools.specifier.contains(Version("84.1.0")), (
        "pyproject.toml build isolation excludes the audited fixed version"
    )