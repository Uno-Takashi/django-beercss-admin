"""The theme stylesheet that follows from the settings."""

from collections.abc import Mapping
from typing import Any

from django.core.exceptions import ImproperlyConfigured

from ..domain.errors import ThemeError
from ..domain.theme import Theme, build_theme
from .settings import get_config
from .values import RequestValues


def request_theme(settings_name: str, values: RequestValues) -> Theme:
    config = get_config(settings_name)

    def parts(setting: Any) -> dict[str, Any]:
        resolved: Mapping[str, Any] = values.resolve(setting) or {}
        return {name: values.resolve(part) for name, part in resolved.items()}

    try:
        return build_theme(
            accent=values.resolve(config["THEME_ACCENT"]),
            base=values.resolve(config["THEME_BASE"]),
            colors=parts(config["COLORS"]),
            tokens=parts(config["TOKENS"]),
            radius=values.resolve(config["BORDER_RADIUS"]),
        )
    except ThemeError as error:
        raise ImproperlyConfigured(f"{settings_name}: {error}") from error
