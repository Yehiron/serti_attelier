"""Sidebar section selection needs no database or CMS publication."""

from types import SimpleNamespace

import pytest
from django.test import RequestFactory
from django.urls import reverse

from apps.core.dashboard import NAVIGATION


@pytest.mark.parametrize(
    ("route", "document", "expected"),
    [
        ("visual-editor", "", "Textos y fotos"),
        ("visual-editor", "home:home", "Textos y fotos"),
        ("visual-editor", "page:story", "Textos y fotos"),
        ("visual-editor", "menu:main", "Menús de la página"),
        ("visual-editor", "menu:footer", "Menús de la página"),
        ("visual-editor", "brand:identity", "Logo y colores"),
        ("cms-redirect-management", "", "Enlaces que cambiaron"),
        ("cms-translations", "", "Textos por traducir"),
    ],
)
def test_web_navigation_selects_only_current_section(route, document, expected):
    request = RequestFactory().get(reverse(route), {"document": document})
    web = next(group for group in NAVIGATION if str(group.get("title")) == "Mi página web")
    entries = [entry for entry in web["items"] if "active" in entry]
    assert [str(entry["title"]) for entry in entries if entry["active"](request)] == [expected]


@pytest.mark.parametrize("can_edit", [True, False])
def test_identity_navigation_requires_content_permission(can_edit):
    identity = next(
        entry
        for group in NAVIGATION
        for entry in group["items"]
        if str(entry["title"]) == "Logo y colores"
    )
    request = RequestFactory().get("/")
    request.user = SimpleNamespace(has_perm=lambda name: can_edit and name == "cms.edit_content")
    assert identity["permission"](request) is can_edit
    assert str(identity["link"]) == f"{reverse('visual-editor')}?document=brand:identity"
