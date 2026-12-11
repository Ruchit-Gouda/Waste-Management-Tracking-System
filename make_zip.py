"""Create ../Waste_Management_Tracker.zip from the project root, excluding caches, DBs, and backups."""

import os
import zipfile
from pathlib import Path

EXCLUDED_DIRS = {"__pycache__", "waste_tracker_backup"}
EXCLUDED_SUFFIXES = {".pyc", ".db"}


def should_exclude(path: Path, project_root: Path) -> bool:
    """Return True if a file or any parent directory should be excluded from the zip."""
    rel_parts = path.relative_to(project_root).parts
    if any(part in EXCLUDED_DIRS for part in rel_parts):
        return True
    if path.suffix.lower() in EXCLUDED_SUFFIXES:
        return True
    return False


def create_project_zip():
    """Bundle project files into ../Waste_Management_Tracker.zip."""
    project_root = Path(__file__).resolve().parent
    zip_path = project_root.parent / "Waste_Management_Tracker.zip"

    added_count = 0
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(project_root):
            # Prune excluded directories in-place so os.walk skips them
            dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS)
            root_path = Path(root)

            for filename in sorted(files):
                file_path = root_path / filename
                if should_exclude(file_path, project_root):
                    continue
                arcname = file_path.relative_to(project_root)
                zf.write(file_path, arcname=arcname)
                added_count += 1

    print(f"Created {zip_path} ({added_count} files included)")


if __name__ == "__main__":
    create_project_zip()
