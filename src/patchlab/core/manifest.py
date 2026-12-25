"""Read and validate the version-one challenge manifest."""

import re
import tomllib
from collections.abc import Mapping
from dataclasses import dataclass
from importlib.resources.abc import Traversable

MAX_MANIFEST_BYTES = 16_384
DIFFICULTIES = ("beginner", "intermediate", "advanced")
_ID_PATTERN = re.compile(r"PY-[0-9]{3}")
_FIELDS = frozenset(
    {
        "schema_version",
        "id",
        "title",
        "language",
        "difficulty",
        "description",
        "estimated_minutes",
        "tags",
        "runner",
        "timeout_seconds",
    }
)


class ManifestValidationError(ValueError):
    """A manifest is unreadable or violates the supported schema."""


@dataclass(frozen=True)
class Challenge:
    """Validated metadata for a bundled challenge."""

    id: str
    title: str
    language: str
    difficulty: str
    description: str
    estimated_minutes: int
    tags: tuple[str, ...]
    runner: str
    timeout_seconds: int


def is_challenge_id(value: str) -> bool:
    """Return whether a value has the supported challenge ID format."""
    return _ID_PATTERN.fullmatch(value) is not None


def _string(data: Mapping[str, object], key: str, maximum: int) -> str:
    value = data[key]
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ManifestValidationError(
            f"{key} must be a non-empty string of at most {maximum} characters"
        )
    if any(
        not char.isprintable() and not (key == "description" and char == "\n") for char in value
    ):
        raise ManifestValidationError(f"{key} must not contain control characters")
    return value


def _integer(data: Mapping[str, object], key: str, minimum: int, maximum: int) -> int:
    value = data[key]
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise ManifestValidationError(f"{key} must be an integer from {minimum} to {maximum}")
    return value


def validate_manifest(data: Mapping[str, object]) -> Challenge:
    """Validate all fields and return immutable challenge metadata."""
    missing = _FIELDS - data.keys()
    unknown = data.keys() - _FIELDS
    if missing:
        raise ManifestValidationError(f"Missing fields: {', '.join(sorted(missing))}")
    if unknown:
        raise ManifestValidationError(f"Unknown fields: {', '.join(map(repr, sorted(unknown)))}")
    _integer(data, "schema_version", 1, 1)
    challenge_id = _string(data, "id", 6)
    if not is_challenge_id(challenge_id):
        raise ManifestValidationError("id must match PY- followed by three digits")
    language = _string(data, "language", 20)
    if language != "python":
        raise ManifestValidationError("language must be python")
    difficulty = _string(data, "difficulty", 20)
    if difficulty not in DIFFICULTIES:
        raise ManifestValidationError("difficulty must be beginner, intermediate or advanced")
    runner = _string(data, "runner", 40)
    if runner != "python-pytest":
        raise ManifestValidationError("runner must be python-pytest")
    tags = data["tags"]
    if (
        not isinstance(tags, list)
        or len(tags) > 16
        or any(
            not isinstance(tag, str) or not tag.strip() or len(tag) > 40 or not tag.isprintable()
            for tag in tags
        )
    ):
        raise ManifestValidationError(
            "tags must be a list of at most 16 non-empty strings of up to 40 characters"
        )
    return Challenge(
        id=challenge_id,
        title=_string(data, "title", 120),
        language=language,
        difficulty=difficulty,
        description=_string(data, "description", 2000),
        estimated_minutes=_integer(data, "estimated_minutes", 1, 480),
        tags=tuple(tags),
        runner=runner,
        timeout_seconds=_integer(data, "timeout_seconds", 1, 30),
    )


def read_manifest(path: Traversable) -> Challenge:
    """Read a bounded TOML file from a package resource or filesystem path."""
    try:
        with path.open("rb") as manifest:
            content = manifest.read(MAX_MANIFEST_BYTES + 1)
    except OSError as exc:
        raise ManifestValidationError("Cannot read valid UTF-8 TOML manifest") from exc
    if len(content) > MAX_MANIFEST_BYTES:
        raise ManifestValidationError("Manifest exceeds the 16384-byte limit")
    try:
        data = tomllib.loads(content.decode("utf-8"))
    except (ValueError, RecursionError) as exc:
        raise ManifestValidationError("Cannot read valid UTF-8 TOML manifest") from exc
    return validate_manifest(data)
