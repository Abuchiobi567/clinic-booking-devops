"""
Unit tests for the release script (scripts/build_release.py).

The release ZIP is what gets delivered, so the script that builds it is tested too.
Each test uses a small fake project in a temporary folder, so the real dist folder
is never touched.
"""

import hashlib
import zipfile

import pytest

from scripts import build_release


@pytest.fixture
def fake_project(tmp_path, monkeypatch):
    """A tiny project with the files the release script expects."""
    (tmp_path / "README.md").write_text("readme", encoding="utf-8")
    (tmp_path / "requirements.txt").write_text("pytest", encoding="utf-8")
    (tmp_path / "VERSION").write_text("1.1.0\n", encoding="utf-8")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "booking_rules.py").write_text("# code", encoding="utf-8")

    monkeypatch.setattr(build_release, "PROJECT_ROOT", tmp_path)
    return tmp_path


# ---------- Version check ----------

def test_a_valid_version_is_read(fake_project):
    assert build_release.read_version() == "1.1.0"


@pytest.mark.parametrize("bad_version", ["1.0", "v1.0.0", "1.0.x", "1.0.0.0", ""])
def test_packaging_stops_for_a_badly_formed_version(fake_project, bad_version):
    (fake_project / "VERSION").write_text(bad_version, encoding="utf-8")

    with pytest.raises(SystemExit):
        build_release.read_version()


# ---------- Release information ----------

@pytest.mark.regression
def test_release_info_records_the_jenkins_build_and_git_commit(monkeypatch):
    # Build #4 recorded "Git commit: unknown". The pipeline now passes the commit in.
    monkeypatch.setenv("BUILD_NUMBER", "5")
    monkeypatch.setenv("GIT_COMMIT", "7a3475c")

    release_info = build_release.build_release_info("1.1.0")

    assert "Version: 1.1.0" in release_info
    assert "Jenkins build: 5" in release_info
    assert "Git commit: 7a3475c" in release_info


def test_release_info_outside_jenkins_says_local_and_unknown(monkeypatch):
    monkeypatch.delenv("BUILD_NUMBER", raising=False)
    monkeypatch.delenv("GIT_COMMIT", raising=False)

    release_info = build_release.build_release_info("1.1.0")

    assert "Jenkins build: local" in release_info
    assert "Git commit: unknown" in release_info


# ---------- ZIP and checksum ----------

def test_zip_contains_the_release_files_and_release_info(fake_project, tmp_path):
    zip_path = tmp_path / "release.zip"

    build_release.create_zip(zip_path, "1.1.0")

    with zipfile.ZipFile(zip_path) as release_zip:
        names = release_zip.namelist()
    assert "README.md" in names
    assert "VERSION" in names
    assert "src/booking_rules.py" in names
    assert "release-info.txt" in names


def test_checksum_file_matches_the_zip(fake_project, tmp_path):
    zip_path = tmp_path / "release.zip"
    build_release.create_zip(zip_path, "1.1.0")

    checksum = build_release.write_checksum(zip_path)

    expected = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    checksum_file = tmp_path / "release.zip.sha256"
    assert checksum == expected
    assert checksum_file.read_text(encoding="utf-8") == f"{expected}  release.zip\n"
