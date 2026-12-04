"""Runtime translation (Persian / English). ``tr(key)`` falls back to the key."""
from __future__ import annotations

_lang = "fa"
_strings: dict[str, tuple[str, str]] = {}


def register(table: dict[str, tuple[str, str]]) -> None:
    _strings.update(table)


def set_language(lang: str) -> None:
    global _lang
    _lang = lang if lang in {"fa", "en"} else "fa"


def language() -> str:
    return _lang


def tr(key: str, **fmt) -> str:
    entry = _strings.get(key)
    if entry is None:
        text = key
    else:
        text = entry[0] if _lang == "fa" else entry[1]
    return text.format(**fmt) if fmt else text


def missing_for(keys) -> list[str]:
    return sorted({k for k in keys if k not in _strings})
