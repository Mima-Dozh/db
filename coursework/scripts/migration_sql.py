"""Expand versioned function definitions before hashing and executing migrations."""

import hashlib
import json
import re
from pathlib import Path

FUNCTION_BLOCK = re.compile(
    rb"^-- function: ([a-z0-9_]+\.[a-z0-9_]+)\n(.*?)\n-- end-function$",
    re.MULTILINE | re.DOTALL,
)
FUNCTION_INCLUDE = re.compile(
    rb"^-- include-function: ([a-z0-9_]+\.[a-z0-9_]+)$", re.MULTILINE
)


def load_functions(path: Path) -> dict[bytes, bytes]:
    """Read semantic groups; block names must be unique across all files."""
    if not path.is_dir():
        raise NotADirectoryError(f"SQL functions directory not found: {path}")
    paths = sorted(path.glob("*.sql"))
    if not paths:
        raise ValueError(f"No SQL function files in {path}")
    functions = {}
    for source_path in paths:
        for name, body in _load_function_file(source_path).items():
            if name in functions:
                raise ValueError(f"Duplicate SQL function block: {name.decode()}")
            functions[name] = body
    return functions


def _load_function_file(path: Path) -> dict[bytes, bytes]:
    source = path.read_bytes()
    functions = {}
    for match in FUNCTION_BLOCK.finditer(source):
        name, body = match.groups()
        if name in functions:
            raise ValueError(f"Duplicate SQL function block: {name.decode()}")
        if b"-- function:" in body or b"-- include-function:" in body:
            raise ValueError(f"Nested SQL function block: {name.decode()}")
        functions[name] = body
    remaining = FUNCTION_BLOCK.sub(b"", source)
    if b"-- function:" in remaining or b"-- end-function" in remaining:
        raise ValueError("Malformed SQL function block")
    return functions


def load_migration(path: Path, functions: dict[bytes, bytes]) -> bytes:
    """Keep the original SQL bytes, including whitespace, for existing checksums."""
    source = path.read_bytes()

    def expand(match):
        name = match[1]
        if name not in functions:
            raise ValueError(f"Unknown SQL function block: {name.decode()}")
        return functions[name]

    result = FUNCTION_INCLUDE.sub(expand, source)
    if b"-- include-function:" in result:
        raise ValueError(f"Malformed function include in {path.name}")
    return result


def compatible_checksums(path: Path, source: bytes) -> set[str]:
    """Accept reviewed formatting aliases only for the exact formatted SQL."""
    digest = hashlib.sha256(source).hexdigest()
    accepted = {digest}
    manifest_path = path.parent / "formatting_checksums.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        entry = manifest.get(path.name)
        if entry and entry["formatted_sha256"] == digest:
            accepted.update(entry["previous_sha256"])
    return accepted
