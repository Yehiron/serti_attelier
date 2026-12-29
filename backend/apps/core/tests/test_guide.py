from __future__ import annotations

import re

import pytest
from django.contrib.staticfiles import finders
from django.urls import reverse

from apps.accounts.roles import CONTENIDO, OPERACIONES, PROPIETARIO
from apps.core.dashboard import NAVIGATION
from apps.core.guide import CHAPTERS, rich
from apps.core.tests.test_dashboard_client import staff

TOPICS = [topic for chapter in CHAPTERS for topic in chapter.topics]


def slugs(html: str) -> set[str]:
    return set(re.findall(r'<details class="gu-topic" id="([^"]+)"', html))


@pytest.mark.django_db
def test_owner_sees_every_topic_and_every_link_opens():
    browser, _ = staff(PROPIETARIO)
    html = browser.get(reverse("admin-guide")).content.decode()
    assert slugs(html) == {topic.slug for topic in TOPICS}
    links = set(re.findall(r'class="gu-button gu-go" href="([^"]+)"', html))
    assert len(links) > 10
    for link in links:
        assert browser.get(link, follow=True).status_code == 200, link


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("role", "visible", "hidden"),
    [
        (OPERACIONES, {"preparar-enviar", "cupones", "precio"}, {"publicar", "equipo", "cancelar"}),
        (CONTENIDO, {"editar-inicio", "tamanos"}, {"publicar", "preparar-enviar", "precio"}),
    ],
)
def test_each_role_sees_only_its_topics(role, visible, hidden):
    browser, _ = staff(role)
    html = browser.get(reverse("admin-guide")).content.decode()
    assert visible <= slugs(html)
    assert not hidden & slugs(html)
    for link in set(re.findall(r'class="gu-button gu-go" href="([^"]+)"', html)):
        assert browser.get(link, follow=True).status_code == 200, link


@pytest.mark.django_db
def test_guide_requires_login(client):
    response = client.get(reverse("admin-guide"))
    assert response.status_code == 302
    assert "login" in response["Location"]


def test_topics_are_unique_and_their_images_exist():
    assert len({topic.slug for topic in TOPICS}) == len(TOPICS)
    for topic in TOPICS:
        assert topic.steps or topic.table, topic.slug
        if topic.image:
            assert topic.image_alt
            assert finders.find(f"core/guide/{topic.image}.webp"), topic.image


def test_rich_text_is_escaped():
    assert rich("<b>x</b> **ok**") == "&lt;b&gt;x&lt;/b&gt; <strong>ok</strong>"


def test_menu_has_the_guide_and_a_single_home_editor():
    titles = [str(entry["title"]) for group in NAVIGATION for entry in group["items"]]
    assert "Guía de uso" in titles
    assert "Editor visual" in titles
    assert "Página de inicio" not in titles
