"""«Nuestra historia» was retired from the store and the panel; its record is kept."""

from importlib import import_module

import pytest
from django.apps import apps
from django.core.exceptions import ValidationError
from django.db import connection
from django.test import Client

from apps.cms.documents import get_document
from apps.cms.menus import public_menu, restore_menu, validate_items
from apps.cms.models import MenuPublication, Page
from apps.cms.page_options import RESERVED

pytestmark = pytest.mark.django_db


def row(kind, es):
    return {"link": {"kind": kind, "label": {"es": es, "en": es}}, "visible": True}


CONTACT, STORY = row("contact", "Contacto"), row("story", "Nuestra historia")


def retire():
    migration = import_module("apps.cms.migrations.0029_retire_story")
    migration.retire(apps, type("Editor", (), {"connection": connection}))


def test_page_is_hidden_but_kept(client: Client) -> None:
    assert not Page.objects.filter(kind="manufacturer").exists()
    assert Page.all_objects.filter(kind="manufacturer").exists()
    for path in ("kind/manufacturer", "historia"):
        assert client.get(f"/api/v1/cms/pages/{path}").status_code == 404
    assert {"historia", "story"} <= RESERVED


def test_migration_cleans_draft_and_publication() -> None:
    old = MenuPublication.objects.create(menu="main", snapshot=[CONTACT, STORY])
    document = get_document("menu:main")
    document.menu_items, document.menu_publication = [CONTACT, STORY], old
    document.draft_version = document.published_version = 4
    document.save()
    retire()
    document.refresh_from_db()
    assert document.menu_items == document.menu_publication.snapshot == [CONTACT]
    assert document.draft_version == document.published_version == 5
    old.refresh_from_db()
    assert old.snapshot == [CONTACT, STORY]
    count = MenuPublication.objects.count()
    retire()
    assert MenuPublication.objects.count() == count


def test_old_menus_never_bring_it_back(admin_user) -> None:
    old = MenuPublication.objects.create(menu="main", snapshot=[CONTACT, STORY])
    document = get_document("menu:main")
    document.menu_publication = old
    document.save()
    assert [item["label"] for item in public_menu("menu:main", "es")["items"]] == ["Contacto"]
    restore_menu(old, admin_user, expected_version=document.draft_version)
    document.refresh_from_db()
    assert document.menu_items == [CONTACT]
    with pytest.raises(ValidationError, match="ya no existe"):
        validate_items("menu:main", [STORY])
