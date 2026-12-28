"""Read a single approved hint from bundled challenge resources."""

from importlib.resources.abc import Traversable
from pathlib import Path

from patchlab.core.paths import is_link_or_reparse

_MAX_HINT_BYTES = 16_384


class HintError(ValueError):
    """A requested hint is invalid or unavailable."""


def read_hint(directory: Traversable, level: int) -> str:
    """Read only the selected level from a bundled challenge directory."""
    if isinstance(level, bool) or not isinstance(level, int) or not 1 <= level <= 3:
        raise HintError("Hint level must be 1, 2 or 3.")
    path = directory.joinpath("hints", f"{level:02}.md")
    try:
        if isinstance(path, Path) and (is_link_or_reparse(path.parent) or is_link_or_reparse(path)):
            raise HintError("Bundled hints must not be links.")
        with path.open("rb") as hint:
            content = hint.read(_MAX_HINT_BYTES + 1)
        if len(content) > _MAX_HINT_BYTES:
            raise HintError("Bundled hint exceeds the size limit.")
        text = content.decode("utf-8").replace("\r\n", "\n").strip()
    except (OSError, UnicodeError) as exc:
        raise HintError(f"Hint level {level} is unavailable.") from exc
    if not text or any(not char.isprintable() and char != "\n" for char in text):
        raise HintError("Bundled hint is empty or contains control characters.")
    return text
