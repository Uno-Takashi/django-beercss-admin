import time

import pytest

from beercss_admin.domain._palettes import PALETTES
from beercss_admin.domain.errors import ThemeError
from beercss_admin.domain.material import channels_of, colour, luminance, tone
from beercss_admin.domain.theme import build_theme, css_color, css_version, render_css


def contrast(first, second):
    a, b = (luminance(channels_of(color)) for color in (first, second))
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("#1e40af", "#1e40af"),
        ("oklch(62.3% 0.214 259.815)", "oklch(62.3% 0.214 259.815)"),
        ("rgb(1 2 3 / 50%)", "rgb(1 2 3 / 50%)"),
        ("168 85 247", "rgb(168 85 247)"),
        ("168, 85, 247", "rgb(168 85 247)"),
        ("var(--chart-1)", "var(--chart-1)"),
        (" rebeccapurple ", "rebeccapurple"),
    ],
)
def test_colours_are_accepted(value, expected):
    assert css_color(value) == expected


@pytest.mark.parametrize(
    "value",
    [
        "red;}body{display:none",
        "url(https://example.com)",
        "#12",
        "</style>",
        "",
        "expression(1)",
        "red;",
    ],
)
def test_anything_else_is_refused(value):
    with pytest.raises(ThemeError):
        css_color(value)


@pytest.mark.parametrize("start", ["hsl(", "oklch(", ""])
def test_a_long_text_is_refused_at_once(start):
    started = time.perf_counter()
    with pytest.raises(ThemeError):
        build_theme(**({"accent": start + "1" * 20_000} if start else {"radius": "1" * 20_000}))
    assert time.perf_counter() - started < 0.3


@pytest.mark.parametrize("value", ["hsl(.5 100% 50.5%)", "oklch(.6 0.2 29.)", "oklch(1.2.3 0 0)"])
def test_numbers_in_colours(value):
    if value.startswith("hsl"):
        assert build_theme(accent=value)
    else:
        with pytest.raises(ThemeError):
            build_theme(accent=value)


def test_no_settings_give_no_stylesheet():
    theme = build_theme()
    assert not theme
    assert render_css(theme) == ""


PAIRS = [
    ("on-primary", "primary"),
    ("on-primary-container", "primary-container"),
    ("on-secondary-container", "secondary-container"),
    ("on-tertiary-container", "tertiary-container"),
    ("on-surface", "surface-container-highest"),
    ("on-surface-variant", "surface-container-highest"),
    ("primary", "surface-container-low"),
    ("inverse-on-surface", "inverse-surface"),
]


@pytest.mark.parametrize("accent", [*sorted(PALETTES), "#ffff00", "#000000", "rgb(255 0 255)"])
def test_text_is_readable_whatever_the_colour(accent):
    theme = build_theme(accent=accent)
    for mode in (theme.light, theme.dark):
        for text, surface in PAIRS:
            assert contrast(mode[text], mode[surface]) >= 4.5, (text, surface)
        # The frame of a field
        assert contrast(mode["outline"], mode["surface-container-low"]) >= 3


def test_accent_gives_the_whole_scheme():
    theme = build_theme(accent="blue")
    assert theme.light.keys() == theme.dark.keys()
    assert {"primary", "secondary", "tertiary", "surface", "outline-variant"} <= theme.light.keys()
    assert "error" not in theme.light
    assert abs(colour(theme.light["primary"]).hue - colour(PALETTES["blue"]["600"]).hue) < 3


def test_base_sets_the_surfaces_only():
    theme = build_theme(base="slate")
    assert "surface" in theme.light
    assert "primary" not in theme.light
    both = build_theme(base="slate", accent="red")
    assert both.light["surface"] == theme.light["surface"]
    assert both.light["primary"] == build_theme(accent="red").light["primary"]


def test_own_colours():
    scale = build_theme(colors={"primary": {600: "10 20 30", "500": "#abcdef"}})
    assert scale == build_theme(accent="rgb(10 20 30)")
    theme = build_theme(colors={"primary": "#0f766e", "tertiary": "#b45309"})
    assert theme.light["primary"] == build_theme(accent="#0f766e").light["primary"]
    assert abs(colour(theme.light["tertiary"]).hue - colour("#b45309").hue) < 3
    # The name wins over the dictionary.
    assert build_theme(accent="teal", colors={"primary": "#b45309"}) == build_theme(accent="teal")


def test_grey_stays_grey():
    theme = build_theme(accent="#808080")
    assert all(colour(value).chroma < 0.002 for value in theme.light.values())


def test_single_tokens_win():
    theme = build_theme(accent="blue", tokens={"light": {"--primary": "#111111", "chart-1": "red"}})
    assert theme.light["primary"] == "#111111"
    assert theme.light["chart-1"] == "red"
    assert theme.dark["primary"] == build_theme(accent="blue").dark["primary"]


@pytest.mark.parametrize("level", [0, 4, 10, 40, 50, 80, 98, 100])
def test_a_tone_has_the_same_luminance_for_every_hue(level):
    wanted = luminance(channels_of(tone(0, 0, level)))
    for hue in range(0, 360, 30):
        assert luminance(channels_of(tone(0.2, hue, level))) == pytest.approx(wanted, abs=0.006)


def test_stylesheet():
    css = render_css(
        build_theme(tokens={"light": {"primary": "#111111"}, "dark": {"primary": "#eeeeee"}}, radius="0")
    )
    assert css == (
        ":root{--radius-small:calc(0 / 2);--radius-medium:0;--radius-large:calc(0 * 1.5);}"
        ":root:not(.dark){--primary:#111111;}:root.dark{--primary:#eeeeee;}"
    )
    # The same in every process, because one may answer for the page and another one for the stylesheet.
    assert css_version(css) == "02e1fda3b8f0"
    assert css_version(css) != css_version("")


@pytest.mark.parametrize(
    "settings",
    [
        {"accent": "bleu"},
        {"accent": "color(srgb 1 0 0)"},
        {"colors": {"primary": {"50": "#ffffff"}}},
        {"base": "nope"},
        {"radius": "1rem;}"},
        {"tokens": {"light": {"bad name": "red"}}},
        {"tokens": {"light": {"x{}": "red"}}},
        {"tokens": {"light": {"x\n": "red"}}},
    ],
)
def test_mistakes_are_reported(settings):
    with pytest.raises(ThemeError):
        build_theme(**settings)


@pytest.mark.parametrize(
    ("same", "expected"),
    [
        # Red, green and blue of sRGB, with the contrast that WCAG gives them on white
        (["#ff0000", "#f00", "rgb(255, 0, 0)", "hsl(0 100% 50%)", "oklch(62.8% 0.2577 29.23)"], 4.0),
        (["#00ff00", "#0F0", "0 255 0", "hsl(120deg, 100%, 50%)", "oklch(86.64% 0.2948 142.5)"], 1.37),
        (["#0000ff", "#00f", "hsl(240 100% 50%)", "oklch(45.2% 0.3132 264.05)"], 8.59),
        (["#000", "oklch(0 0 none)"], 21),
    ],
)
def test_colours_in_every_notation(same, expected):
    for color in same:
        assert contrast(color, "#ffffff") == pytest.approx(expected, abs=0.02), color
