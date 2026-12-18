"""Collect installed dependency license files for the Windows installer."""

import argparse
import importlib.metadata
import re
import shutil
import sys
from pathlib import Path


DISTRIBUTIONS = (
    "PySide6",
    "PySide6-Essentials",
    "PySide6-Addons",
    "shiboken6",
    "psutil",
    "pyinstaller",
    "pyinstaller-hooks-contrib",
)
LICENSE_MARKERS = ("license", "copying", "notice", "copyright")


def _safe_name(value):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", value)


def collect(output_dir):
    output_dir = Path(output_dir)
    if output_dir.exists():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True)

    index = [
        "# Windows bundle dependency license files",
        "",
        "Generated from the exact installed dependency versions used by the build.",
        "Retain these files with the binary and review obligations before release.",
        "",
    ]
    for distribution_name in DISTRIBUTIONS:
        distribution = importlib.metadata.distribution(distribution_name)
        package_dir = output_dir / _safe_name(distribution.metadata["Name"])
        copied = []
        for entry in distribution.files or ():
            relative = Path(str(entry))
            filename = relative.name.casefold()
            if not any(marker in filename for marker in LICENSE_MARKERS):
                continue
            source = Path(distribution.locate_file(entry))
            if not source.is_file():
                continue
            destination = package_dir / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, destination)
            copied.append(destination.relative_to(output_dir).as_posix())

        if not copied:
            raise RuntimeError(
                "No license files found in installed distribution %s %s"
                % (distribution.metadata["Name"], distribution.version)
            )
        index.append(
            "- %s %s: %s"
            % (distribution.metadata["Name"], distribution.version, ", ".join(copied))
        )

    python_license = Path(sys.base_prefix) / "LICENSE.txt"
    if python_license.is_file():
        destination = output_dir / "Python" / "LICENSE.txt"
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(python_license, destination)
        index.append("- Python runtime: Python/LICENSE.txt")

    (output_dir / "INDEX.md").write_text("\n".join(index) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", nargs="?", default="dist/third_party_licenses")
    args = parser.parse_args()
    collect(args.output)


if __name__ == "__main__":
    main()
