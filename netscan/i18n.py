"""Small i18n layer for the bot.

The installer writes BOT_LANG=en|de|es|fr into /opt/netscan/.env. English is the
source language and the fallback: a missing key logs the key name instead of
crashing a job. Translations live in locales/<lang>.json (flat key -> string).

Usage:
    from i18n import t, lang_name, language_directive
    await channel.send(t("mode.smart_on", model=model))
    prompt += "\n" + language_directive()   # for LLM-generated reports

Keep keys stable: they are referenced from queue-runner and the job scripts.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

SUPPORTED = ("en", "de", "es", "fr")
LANG_NAMES = {
    "en": "English",
    "de": "German",
    "es": "Spanish",
    "fr": "French",
}
LOCALE_DIR = Path(__file__).resolve().parent / "locales"


def normalize(code: str | None) -> str:
    """'es-ES', 'ES', ' españOL ' -> 'es'; anything unknown -> 'en'."""
    raw = (code or "").strip().lower().replace("_", "-")
    base = raw.split("-")[0]
    return base if base in SUPPORTED else "en"


LANG = normalize(os.environ.get("BOT_LANG", "en"))

_cache: dict[str, dict[str, str]] = {}


def _load(lang: str) -> dict[str, str]:
    if lang in _cache:
        return _cache[lang]
    path = LOCALE_DIR / f"{lang}.json"
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        if not isinstance(data, dict):
            raise ValueError("catalog is not an object")
    except (OSError, ValueError):
        data = {}
    _cache[lang] = data
    return data


def lang_name(code: str | None = None) -> str:
    return LANG_NAMES.get(normalize(code or LANG), "English")


def t(_key: str, **fmt) -> str:
    """Translate `_key`, falling back to English and then to the key itself.

    The parameter is `_key` (not `key`) so messages can format a {key} field:
    t("forget.done", key="theme") must not collide with the lookup argument.
    """
    catalog = _load(LANG)
    text = catalog.get(_key)
    if text is None:
        text = _load("en").get(_key, _key)
    if fmt:
        try:
            return text.format(**fmt)
        except (KeyError, IndexError, ValueError):
            return text
    return text


def language_directive() -> str:
    """Append to an LLM prompt so generated prose follows BOT_LANG.

    Scripts that build their own prompts should call this; the chat system
    prompt already includes the same instruction.
    """
    return (
        f"Write the entire user-facing answer in {lang_name()}, regardless of "
        f"the language of these instructions. Keep code, commands, paths and "
        f"technical identifiers unchanged."
    )
