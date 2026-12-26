"""What frontend/build.mjs puts into the package."""

import json
import re
from importlib.resources import files
from pathlib import Path

PACKAGE = files("beercss_admin")
STATIC = PACKAGE / "static/beercss_admin"


def test_stylesheet_has_beer_css_and_the_theme():
    css = (STATIC / "css/beercss-admin.css").read_text(encoding="utf-8")
    assert "--on-secondary-container:" in css
    assert "body.dark" not in css
    assert "#changelist-form" in css
    # A project's own stylesheet is in no layer, so it wins without `!important`.
    layers = re.search(r"@layer ([a-z., ]+);", css)[1].replace(" ", "").split(",")
    assert layers == ["beercss.settings", "beercss.adapt", "beercss.rest", "admin"]


def test_stylesheet_only_refers_to_files_of_the_package():
    css = (STATIC / "css/beercss-admin.css").read_text(encoding="utf-8")
    links = {match for match in re.findall(r"url\(([^)]*)\)", css) if "data:" not in match}
    assert "../fonts/material-symbols-outlined.woff2" in links
    for link in links:
        assert (STATIC / "css" / link.strip("\"'")).is_file(), link


def test_names_of_the_icons_come_from_the_font():
    names = json.loads((PACKAGE / "data/symbols.json").read_text(encoding="utf-8"))
    assert {"home", "expand_more", "shopping_cart", "10k"} <= set(names)
    assert not [name for name in names if not re.fullmatch(r"[a-z0-9_]+", name)]


def test_templates_use_only_icons_of_the_font():
    names = set(json.loads((PACKAGE / "data/symbols.json").read_text(encoding="utf-8")))
    templates = [path.read_text(encoding="utf-8") for path in Path(str(PACKAGE)).rglob("*.html")]
    used = {name for text in templates for name in re.findall(r'\{% icon "([^"]+)"', text)}
    assert used
    assert used <= names


def test_scripts_do_not_refer_to_a_missing_source_map():
    assert "sourceMappingURL" not in (STATIC / "js/chart.umd.min.js").read_text(encoding="utf-8")
