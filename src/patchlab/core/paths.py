"""Shared filesystem checks for application-owned paths."""

import stat
from pathlib import Path


def is_link_or_reparse(path: Path) -> bool:
    """Detect symbolic links and Windows reparse points without following them."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    )
