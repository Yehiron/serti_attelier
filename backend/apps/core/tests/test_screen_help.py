import re

import pytest
from django.test import Client
from django.urls import reverse

from apps.accounts.roles import CONTENIDO, PROPIETARIO
from apps.core.guide import CHAPTERS, SCREEN_TOPICS
from apps.core.tests.test_one_page_actions import staff

pytestmark = pytest.mark.django_db


def test_every_screen_points_to_a_real_topic() -> None:
    slugs = {topic.slug for chapter in CHAPTERS for topic in chapter.topics}
    assert set(SCREEN_TOPICS.values()) <= slugs


def test_screens_link_their_topic_and_respect_the_role() -> None:
    owner, _ = staff(PROPIETARIO)
    inbox = reverse("admin:inquiries_contactinquiry_changelist")
    for url, slug in (
        (reverse("admin:promotions_coupon_changelist"), "cupones"),
        (inbox, "mensajes"),
        (inbox + "?bandeja=custom", "personalizaciones"),
    ):
        html = owner.get(url, follow=True).content.decode()
        assert re.search(rf'sp-screen-help.*#{slug}"', html, re.S), url
    editor, _ = staff(CONTENIDO)
    html = editor.get(reverse("cms-media"), follow=True).content.decode()
    assert '#tamanos"' in html


def test_session_token_only_for_people_signed_in() -> None:
    url = reverse("panel-session")
    owner, _ = staff(PROPIETARIO)
    response = owner.get(url)
    assert response.status_code == 200 and response.json()["token"]
    assert "no-store" in response["Cache-Control"]
    assert Client().get(url).status_code == 302
