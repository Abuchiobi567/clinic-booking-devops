"""
Package the clinic booking component into a versioned release ZIP.

Creates two files in the dist folder:
  clinic-booking-<version>.zip          the release package
  clinic-booking-<version>.zip.sha256   a checksum to prove the ZIP has not changed

Run from the project root:  python scripts/build_release.py
"""

import hashlib
import os
import shutil
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

APP_NAME = "clinic-booking"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DIST_FOLDER = PROJECT_ROOT / "dist"

# Only the files a user needs to run the component go into the release
FILES_TO_PACKAGE = ["README.md", "requirements.txt", "VERSION"]
SOURCE_FOLDER = "src"


def read_version():
    """Read the version number (for example 1.0.0) from the VERSION file."""
    version = (PROJECT_ROOT / "VERSION").read_text(encoding="utf-8").strip()

    # Stop packaging if the version is not in the form number.number.number
    parts = version.split(".")
    if len(parts) != 3 or not all(part.isdigit() for part in parts):
        print(f"ERROR: VERSION must look like 1.0.0, found '{version}'")
        sys.exit(1)

    return version


def build_release_info(version):
    """Text that links the release to the Jenkins build and Git commit that made it."""
    build_number = os.environ.get("BUILD_NUMBER", "local")
    git_commit = os.environ.get("GIT_COMMIT", "unknown")
    created_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    return (
        f"Application: {APP_NAME}\n"
        f"Version: {version}\n"
        f"Jenkins build: {build_number}\n"
        f"Git commit: {git_commit}\n"
        f"Created: {created_at}\n"
    )


def create_zip(zip_path, version):
    """Write the release files and the release information into the ZIP."""
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as release_zip:
        for file_name in FILES_TO_PACKAGE:
            release_zip.write(PROJECT_ROOT / file_name, arcname=file_name)

        # Add Python source files only (skips __pycache__ and other clutter)
        for source_file in sorted((PROJECT_ROOT / SOURCE_FOLDER).rglob("*.py")):
            archive_name = source_file.relative_to(PROJECT_ROOT).as_posix()
            release_zip.write(source_file, arcname=archive_name)

        release_zip.writestr("release-info.txt", build_release_info(version))


def write_checksum(zip_path):
    """Save the SHA-256 checksum of the ZIP next to it and return the checksum."""
    checksum = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    checksum_path = zip_path.with_name(zip_path.name + ".sha256")
    checksum_path.write_text(f"{checksum}  {zip_path.name}\n", encoding="utf-8")
    return checksum


def main():
    version = read_version()

    # Start from an empty dist folder so old releases are never archived by mistake
    if DIST_FOLDER.exists():
        shutil.rmtree(DIST_FOLDER)
    DIST_FOLDER.mkdir()

    zip_path = DIST_FOLDER / f"{APP_NAME}-{version}.zip"
    create_zip(zip_path, version)
    checksum = write_checksum(zip_path)

    print(f"Release created: dist/{zip_path.name}")
    print(f"SHA-256: {checksum}")


if __name__ == "__main__":
    main()
