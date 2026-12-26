"""Names of colours and buttons in options and settings, and how Beer CSS writes them."""

from collections.abc import Mapping
from typing import NamedTuple

TONES = {
    "success": "success",
    "info": "info",
    "warning": "warning",
    "danger": "danger",
    "destructive": "danger",
    "error": "danger",
    "primary": "primary",
    "secondary": "secondary",
    "default": "secondary",
    "outline": "outline",
}
DEFAULT_TONE = "secondary"

# For buttons, where the default is a plain button with a border.
BUTTONS = {**TONES, "default": "outline", "ghost": "ghost", "link": "link"}
SIZES = {
    "sm": "small",
    "small": "small",
    "lg": "large",
    "large": "large",
    "icon": "circle",
    "icon-sm": "circle small",
    "icon-lg": "circle large",
}


class Look(NamedTuple):
    """A class of Beer CSS for the shape of an element, and `data-variant` for a colour of the theme."""

    css_class: str = ""
    variant: str = ""


def tone(name: str | None) -> str:
    return TONES.get(str(name).lower(), DEFAULT_TONE) if name else DEFAULT_TONE


def button_variant(name: str | None) -> str:
    return BUTTONS.get(str(name).lower(), "primary")


# Beer CSS calls a button by what it looks like: outlined, tonal, or text only. Without a class it is filled.
_SHAPES = {"outline": "border", "secondary": "fill", "ghost": "transparent", "link": "link", "primary": ""}


def button_look(name: str | None, size: str | None = None) -> Look:
    variant = button_variant(name)
    shape = _SHAPES.get(variant, "")
    return Look(
        " ".join(part for part in (shape, SIZES.get(str(size), "")) if part),
        "" if variant in _SHAPES else variant,
    )


def label_tone(value: object, label: object) -> str:
    """The tone for `value`, given the `label` argument of the display decorator.

    A mapping gives a tone per value, a string gives one tone for all, and `True` means the default.
    """
    if isinstance(label, Mapping):
        return tone(label.get(value))
    if isinstance(label, str):
        return tone(label)
    return DEFAULT_TONE
