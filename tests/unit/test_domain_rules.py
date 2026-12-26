import pytest

from beercss_admin.domain.actions import ActionMenu, ActionSpec, ActionVariant, action_names, arrange
from beercss_admin.domain.labels import Look, button_look, label_tone, tone
from beercss_admin.domain.search import match_models

DECLARED = [
    "publish",
    {"title": "More", "items": ["archive", "publish", "purge"], "icon": "close", "variant": "danger"},
]


def test_action_names_are_unique_and_flat():
    assert action_names(DECLARED) == ["publish", "archive", "purge"]
    assert action_names(None) == []


def test_only_permitted_actions_are_arranged():
    permitted = {name: ActionSpec(name, name.title()) for name in ("publish", "purge")}
    first, menu = arrange(DECLARED, permitted)
    assert first is permitted["publish"]
    assert isinstance(menu, ActionMenu)
    assert [item.name for item in menu.items] == ["publish", "purge"]
    assert menu.variant is ActionVariant.DANGER
    assert menu.variant.button == "danger"
    assert arrange([{"title": "More", "items": ["archive"]}], permitted) == []


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("success", "success"),
        ("danger", "danger"),
        ("INFO", "info"),
        (None, "secondary"),
        ("?", "secondary"),
    ],
)
def test_tone(name, expected):
    assert tone(name) == expected


def test_label_tone_per_value():
    assert label_tone("paid", {"paid": "success"}) == "success"
    assert label_tone("open", {"paid": "success"}) == "secondary"
    assert label_tone("open", "warning") == "warning"
    assert label_tone("open", True) == "secondary"


@pytest.mark.parametrize(
    ("name", "size", "expected"),
    [
        ("primary", None, Look()),
        ("default", None, Look("border")),
        ("secondary", "sm", Look("fill small")),
        ("ghost", "icon", Look("transparent circle")),
        ("destructive", "lg", Look("large", "danger")),
        (None, "?", Look()),
    ],
)
def test_buttons_have_the_classes_of_beer_css(name, size, expected):
    assert button_look(name, size) == expected


def test_matching_models():
    apps = [
        {
            "name": "Shop",
            "models": [{"name": "Orders", "admin_url": "/o/"}, {"name": "Shops", "admin_url": "/s/"}],
        },
        {"name": "Users", "models": [{"name": "Shoppers", "admin_url": None}]},
    ]
    assert [result.link for result in match_models(apps, "SHOP")] == ["/s/", "/o/"]
