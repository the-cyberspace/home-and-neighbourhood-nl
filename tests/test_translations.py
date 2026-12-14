"""Translation completeness: every language has exactly the keys of en.json."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

import pytest

from custom_components.huis_en_buurt.sensor import INTENDED_USE_OPTIONS

COMP = Path(__file__).resolve().parent.parent / "custom_components" / "huis_en_buurt"
TRANSLATIONS = COMP / "translations"
LANGUAGES = ("en", "nl", "fr", "de")
PLACEHOLDER = re.compile(r"\{(\w+)\}")


def _flat(data: dict[str, Any], prefix: str = "") -> dict[str, str]:
    """Flatten nested translation dicts to dotted keys."""
    out: dict[str, str] = {}
    for key, value in data.items():
        path = f"{prefix}{key}"
        if isinstance(value, dict):
            out.update(_flat(value, f"{path}."))
        else:
            out[path] = value
    return out


def _load(name: str) -> dict[str, str]:
    path = COMP / name if name == "strings.json" else TRANSLATIONS / f"{name}.json"
    return _flat(json.loads(path.read_text(encoding="utf-8")))


def test_strings_equals_en() -> None:
    """strings.json and translations/en.json are identical."""
    assert _load("strings.json") == _load("en")


def test_no_unexpected_languages() -> None:
    """Only the supported languages ship."""
    assert sorted(p.stem for p in TRANSLATIONS.glob("*.json")) == sorted(LANGUAGES)


@pytest.mark.parametrize("lang", LANGUAGES[1:])
def test_same_keys_as_en(lang: str) -> None:
    """No missing or extra keys compared with English."""
    en, other = _load("en"), _load(lang)
    assert sorted(set(en) - set(other)) == [], "missing"
    assert sorted(set(other) - set(en)) == [], "extra"


@pytest.mark.parametrize("lang", LANGUAGES[1:])
def test_placeholders_and_values(lang: str) -> None:
    """Placeholders match English and no value is empty."""
    en, other = _load("en"), _load(lang)
    for key, text in other.items():
        assert text.strip(), key
        assert sorted(PLACEHOLDER.findall(text)) == sorted(
            PLACEHOLDER.findall(en[key])
        ), key


def test_intended_use_states_translated() -> None:
    """Every option of the intended use enum has a translated state."""
    for lang in LANGUAGES:
        flat = _load(lang)
        states = {
            key.rsplit(".", 1)[1]
            for key in flat
            if key.startswith("entity.sensor.intended_use.state.")
        }
        assert states == set(INTENDED_USE_OPTIONS), lang
