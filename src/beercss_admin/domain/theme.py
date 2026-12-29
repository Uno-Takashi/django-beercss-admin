"""From theme settings to Beer CSS's tokens and the stylesheet that sets them."""

import hashlib
import re
from collections.abc import Mapping
from dataclasses import dataclass, field

from ._palettes import PALETTES
from .errors import ThemeError
from .material import NUMBER, Colour, colour, scheme

_TOKEN = re.compile(r"[a-z][a-z0-9-]*\Z")
_FUNCTION_COLOR = re.compile(
    r"(?:oklch|oklab|lch|lab|hsl|hsla|hwb|rgb|rgba|color)\([a-z0-9.,%/+\s-]+\)\Z", re.IGNORECASE
)
_HEX_COLOR = re.compile(r"#(?:[0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})\Z", re.IGNORECASE)
_CHANNELS = re.compile(r"\d{1,3}[\s,]+\d{1,3}[\s,]+\d{1,3}\Z")
_REFERENCE = re.compile(r"var\(--[a-z0-9-]+\)\Z", re.IGNORECASE)
_NAME = re.compile(r"[a-z]+\Z", re.IGNORECASE)
_LENGTH = re.compile(rf"(?:0|{NUMBER}(?:px|rem|em))\Z")

# The steps of a scale that say best which colour it is
_STEPS = ("600", "500", "700", "400")
PARTS = ("primary", "secondary", "tertiary", "base")


@dataclass(frozen=True, slots=True)
class Theme:
    light: Mapping[str, str] = field(default_factory=dict)
    dark: Mapping[str, str] = field(default_factory=dict)
    radius: str | None = None

    def __bool__(self) -> bool:
        return bool(self.light or self.dark or self.radius)


def css_color(value: object) -> str:
    """A colour that is safe to write into a stylesheet. `R G B` channels are accepted as well."""
    text = str(value).strip()
    if _CHANNELS.match(text):
        return f"rgb({' '.join(re.split(r'[ ,]+', text))})"
    if any(p.match(text) for p in (_FUNCTION_COLOR, _HEX_COLOR, _REFERENCE, _NAME)):
        return text
    raise ThemeError(f"{text!r} is not a CSS colour.")


def seed(value: object) -> Colour:
    """What a scheme starts from: a colour, the name of a scale, or a scale of one's own."""
    if isinstance(value, Mapping):
        scale = {str(step): text for step, text in value.items()}
        step = next((step for step in _STEPS if step in scale), None)
        if step is None:
            raise ThemeError(f"A scale needs one of the steps {', '.join(_STEPS)}.")
        return colour(str(scale[step]))
    text = str(value).strip()
    if not _NAME.match(text):
        return colour(text)
    try:
        return colour(PALETTES[text.lower()]["600"])
    except KeyError:
        raise ThemeError(f"{text!r} is not a known colour. Known: {', '.join(sorted(PALETTES))}.") from None


def build_theme(
    *,
    accent: str | None = None,
    base: str | None = None,
    colors: Mapping[str, object] | None = None,
    tokens: Mapping[str, Mapping[str, object]] | None = None,
    radius: str | None = None,
) -> Theme:
    """Combine the settings. Names win over `colors`, and single tokens over everything."""
    given = {**(colors or {}), **({"primary": accent} if accent else {}), **({"base": base} if base else {})}
    computed = scheme(*(seed(given[part]) if given.get(part) else None for part in PARTS))
    single = tokens or {}
    return Theme(
        light={**computed.light, **_clean_tokens(single.get("light"))},
        dark={**computed.dark, **_clean_tokens(single.get("dark"))},
        radius=None if radius is None else _clean_length(radius),
    )


def _clean_tokens(tokens: Mapping[str, object] | None) -> dict[str, str]:
    if not isinstance(tokens or {}, Mapping):
        raise ThemeError(f"TOKENS needs a dictionary for each mode, not {tokens!r}.")
    clean = {}
    for name, value in (tokens or {}).items():
        token = name.removeprefix("--")
        if not _TOKEN.match(token):
            raise ThemeError(f"{name!r} is not a token name.")
        clean[token] = css_color(value)
    return clean


def _clean_length(value: object) -> str:
    length = str(value).strip()
    if not _LENGTH.match(length):
        raise ThemeError(f"BORDER_RADIUS must be a length such as '0.5rem', not {length!r}.")
    return length


def render_css(theme: Theme) -> str:
    """The stylesheet for a theme. A token for one mode only keeps Beer CSS's value in the other."""

    def block(selector: str, declarations: Mapping[str, str]) -> str:
        body = "".join(f"--{name}:{value};" for name, value in declarations.items())
        return f"{selector}{{{body}}}" if body else ""

    radius = {}
    if theme.radius:
        radius = {
            "radius-small": f"calc({theme.radius} / 2)",
            "radius-medium": theme.radius,
            "radius-large": f"calc({theme.radius} * 1.5)",
        }
    return block(":root", radius) + block(":root:not(.dark)", theme.light) + block(":root.dark", theme.dark)


def css_version(css: str) -> str:
    """A short name for the content, so that browsers can cache it for ever."""
    return hashlib.sha256(css.encode()).hexdigest()[:12]
