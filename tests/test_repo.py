"""Repository hygiene: every text file is plain ASCII.

Keeps out emoji, curly quotes, non-breaking spaces, and mojibake, so every
file reads the same in any terminal or editor.
"""

from __future__ import annotations

import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
TEXT = {".py", ".md", ".toml", ".yml", ".yaml", ".cff", ".txt", ".cfg"}
SKIP = {".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache",
        ".mypy_cache", "dist", "build"}  # fmt: skip


def _text_files() -> list[pathlib.Path]:
    return sorted(
        p
        for p in ROOT.rglob("*")
        if p.is_file()
        and (p.suffix in TEXT or p.name in {"LICENSE", ".python-version"})
        and not SKIP.intersection(p.relative_to(ROOT).parts)
    )


@pytest.mark.parametrize(
    "path", _text_files(), ids=lambda p: str(p.relative_to(ROOT))
)
def test_ascii_only(path: pathlib.Path) -> None:
    data = path.read_bytes()
    bad = [
        i
        for i, b in enumerate(data)
        if b > 127 or (b < 32 and b not in b"\n\t")
    ]
    assert not bad, f"non-ASCII or control byte at offset {bad[0]}"
