"""Material Symbols: the font turns the name of an icon into its picture."""

import json
from functools import cache
from pathlib import Path

from django.utils.html import format_html
from django.utils.safestring import SafeString, mark_safe

_DATA = Path(__file__).resolve().parent.parent / "data" / "symbols.json"
FALLBACK = "circle"


@cache
def _names() -> frozenset[str]:
    return frozenset(json.loads(_DATA.read_text(encoding="utf-8")))


def exists(name: str) -> bool:
    return name in _names()


def render_icon(name: object, css_class: str = "") -> SafeString:
    """The icon, or a neutral circle if the name is unknown. Without a name there is no icon."""
    if not name:
        return mark_safe("")
    return format_html(
        # A translated name would no longer be one.
        '<i{} aria-hidden="true" translate="no">{}</i>',
        format_html(' class="{}"', css_class) if css_class else "",
        name if exists(str(name)) else FALLBACK,
    )
