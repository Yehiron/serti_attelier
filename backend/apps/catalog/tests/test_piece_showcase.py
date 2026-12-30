import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from apps.accounts.roles import CONTENIDO, PROPIETARIO
from apps.catalog.models import Category, Piece, Stone
from apps.catalog.tests.test_photo_management import photos_for
from apps.core.tests.test_dashboard_client import staff

pytestmark = pytest.mark.django_db


def piece(index, **kwargs):
    return Piece.objects.create(
        sku=f"V{index}",
        name_es=f"Pieza {index}",
        slug_es=f"v{index}",
        price_cents=index * 100000,
        **kwargs,
    )


def test_cards_chips_and_filters():
    browser, _ = staff(PROPIETARIO)
    root = Category.objects.create(name_es="Anillos", slug_es="anillos")
    child = Category.objects.create(name_es="Solitaire", slug_es="solitaire", parent=root)
    sold = piece(1, category=child, sale_state="sold")
    sold.stones.add(Stone.objects.create(name_es="Rubí", slug_es="rubi", color="#aa1234"))
    photos_for(sold, 1)
    other = piece(2, status="hidden")
    photos_for(other, 2)
    url = reverse("admin:catalog_piece_changelist")
    response = browser.get(url, {"q": "Pieza"})
    assert response.status_code == 200
    html = response.content.decode()
    for text in ("Pieza 1", "V1", "Solitaire", "Rubí", "Vendida", "Oculta"):
        assert text in html
    chips = {chip["label"]: chip for chip in response.context["showcase_chips"]}
    assert chips["Todas"]["count"] == 2
    assert chips["En la tienda"]["count"] == 0
    assert chips["Ocultas"]["count"] == 1
    assert chips["Vendidas"]["count"] == 1
    assert chips["Por completar"]["count"] == 1  # the sold piece no longer needs work
    assert "q=Pieza" in chips["Vendidas"]["url"]
    assert list(browser.get(url, {"category_root": root.pk}).context["cl"].result_list) == [sold]
    assert list(browser.get(url, {"health": "few_photos"}).context["cl"].result_list) == [sold]


def test_order_and_permissions():
    browser, _ = staff(PROPIETARIO)
    piece(1)
    piece(2)
    url = reverse("admin:catalog_piece_changelist")
    response = browser.get(url)
    options = dict(response.context["showcase_orders"])
    for label, expected in (
        ("Menor precio", ["V1", "V2"]),
        ("Mayor precio", ["V2", "V1"]),
        ("Nombre, de la A a la Z", ["V1", "V2"]),
    ):
        value = next(k for k, v in options.items() if v == label)
        result = browser.get(url, {"o": value})
        assert result.status_code == 200
        assert [p.sku for p in result.context["cl"].result_list] == expected
    content_browser, _ = staff(CONTENIDO)
    cards = content_browser.get(url).context["showcase_cards"]
    for card in cards:
        assert not any(card[key] for key in ("delete", "operations", "price_url", "sell_url"))


def test_archived_pieces_stay_out_of_the_way_until_asked():
    browser, _ = staff(PROPIETARIO)
    piece(1)
    archived = piece(2, status="archived")
    url = reverse("admin:catalog_piece_changelist")
    response = browser.get(url)
    assert [p.sku for p in response.context["cl"].result_list] == ["V1"]
    chips = {chip["label"]: chip["count"] for chip in response.context["showcase_chips"]}
    assert chips["Todas"] == 1 and chips["Archivadas"] == 1
    response = browser.get(url, {"status__exact": "archived"})
    assert list(response.context["cl"].result_list) == [archived]
    assert "Recuperar" in response.content.decode()


@pytest.mark.parametrize(
    ("task", "text"),
    [("vender", "La vendí"), ("foto", "#fotos"), ("precio", "Cambiar precio")],
)
def test_a_task_gives_every_card_its_button(task, text):
    browser, _ = staff(PROPIETARIO)
    piece(1)
    response = browser.get(reverse("admin:catalog_piece_changelist"), {"tarea": task})
    assert response.status_code == 200
    assert response.context["task_title"] in response.content.decode()
    assert text in response.content.decode()


def test_several_pieces_at_once():
    browser, _ = staff(PROPIETARIO)
    rows = [piece(i) for i in (1, 2)]
    url = reverse("admin:catalog_piece_changelist")
    actions = dict(browser.get(url).context["bulk_actions"])
    assert "archive" in actions and "restore" in actions
    data = {"action": "archive", "index": "0", "_selected_action": [p.pk for p in rows]}
    response = browser.post(url, data, follow=True)
    assert response.status_code == 200
    if Piece.objects.filter(status="archived").count() == 0:  # the confirmation page
        response = browser.post(url, data | {"confirm": "yes", "apply": "1"}, follow=True)
    assert Piece.objects.filter(status="archived").count() == 2


def test_no_panel_page_can_be_framed():
    """The web server has the last word over the headers the panel library sends."""
    from pathlib import Path

    for name in ("Caddyfile", "Caddyfile.dev"):
        source = (Path(__file__).resolve().parents[4] / "infra" / name).read_text()
        assert "_modal" not in source and "SAMEORIGIN" not in source
        assert 'header @deny_framing >X-Frame-Options "DENY"' in source


def test_queries_do_not_grow_per_piece():
    browser, _ = staff(PROPIETARIO)
    url = reverse("admin:catalog_piece_changelist")
    for i in range(1, 4):
        piece(i)
    browser.get(url)
    with CaptureQueriesContext(connection) as small:
        assert browser.get(url).status_code == 200
    for i in range(4, 11):
        piece(i)
    with CaptureQueriesContext(connection) as large:
        assert browser.get(url).status_code == 200
    assert len(small) == len(large)
