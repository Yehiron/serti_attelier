"""Search, clients, inventory and reports: real data, limited by role, read-only."""

from uuid import uuid4

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.roles import CONTENIDO, OPERACIONES, PROPIETARIO
from apps.catalog.models import Category, Piece
from apps.core.models import Department, Municipality
from apps.core.tests.test_dashboard_client import staff
from apps.inquiries.models import ContactInquiry
from apps.orders.models import Order

pytestmark = pytest.mark.django_db
SCREENS = ("panel-clients", "panel-inventory", "panel-reports")


def make_order(number: str = "SRT-1", **values) -> Order:
    department = Department.objects.first() or Department.objects.create(code="99", name="Prueba")
    town = Municipality.objects.first() or Municipality.objects.create(
        code="99001", name="Prueba", department=department
    )
    return Order.objects.create(
        number=number,
        **{
            "idempotency_key": uuid4(),
            "request_hash": "x",
            "customer_name": "Ana",
            "customer_email": "ana@example.com",
            "customer_phone": "+573001234567",
            "email_hash": "x",
            "shipping_address_line": "Calle 1",
            "shipping_municipality": town,
            "subtotal_cents": 100000,
            "total_cents": 100000,
            "payment_channel": "wompi",
            "terms_version": 1,
            "privacy_version": 1,
            "privacy_consent_at": timezone.now(),
            **values,
        },
    )


def piece(name="Anillo Corazón", **values) -> Piece:
    category, _ = Category.objects.get_or_create(name_es="Anillos", slug_es="anillos")
    return Piece.objects.create(
        sku=values.pop("sku", "SRT-ANI-0001"),
        name_es=name,
        price_cents=100000000,
        category=category,
        **values,
    )


@pytest.mark.parametrize("role", [PROPIETARIO, OPERACIONES])
@pytest.mark.parametrize("name", SCREENS)
def test_screens_open_empty(role, name):
    browser, _ = staff(role)
    response = browser.get(reverse(name))
    assert response.status_code == 200
    assert "<h1" in response.content.decode()


@pytest.mark.parametrize("name", SCREENS)
def test_content_role_cannot_open_them(name):
    browser, _ = staff(CONTENIDO)
    assert browser.get(reverse(name)).status_code == 403


@pytest.mark.parametrize("name", [*SCREENS, "panel-search"])
def test_they_need_a_session(client, name):
    response = client.get(reverse(name))
    assert response.status_code == 302
    assert "login" in response["Location"]


def test_search_ignores_accents_and_respects_roles():
    piece()
    ContactInquiry.objects.create(
        name="Marta Corazon",
        email="marta@example.com",
        message="Hola",
        topic="other",
        privacy_version=1,
    )
    owner, _ = staff(PROPIETARIO)
    html = owner.get(reverse("panel-search"), {"q": "corazon", "fragment": "1"}).content.decode()
    assert "Anillo Corazón" in html
    assert "Marta Corazon" in html
    assert "<html" not in html
    content, _ = staff(CONTENIDO)
    html = content.get(reverse("panel-search"), {"q": "corazon"}).content.decode()
    assert "Anillo Corazón" in html
    assert "Marta Corazon" not in html


def test_search_finds_screens_by_everyday_words():
    owner, _ = staff(PROPIETARIO)
    html = owner.get(reverse("panel-search"), {"q": "auditoría", "fragment": "1"}).content.decode()
    assert "Quién cambió qué" in html
    html = owner.get(reverse("panel-search"), {"q": "zzz", "fragment": "1"}).content.decode()
    assert "No encontramos nada" in html
    html = owner.get(
        reverse("panel-search"), {"q": "<script>x</script>", "fragment": "1"}
    ).content.decode()
    assert "<script>x" not in html


def test_clients_group_orders_and_messages_by_email():
    make_order("SRT-1", customer_email="Ana@Example.com", payment_status="approved")
    make_order("SRT-2", customer_email="ana@example.com")
    ContactInquiry.objects.create(
        name="Ana",
        email="ana@example.com",
        message="Una pregunta",
        topic="other",
        privacy_version=1,
    )
    owner, _ = staff(PROPIETARIO)
    response = owner.get(reverse("panel-clients"))
    (person,) = response.context["page"].object_list
    assert (person["orders"], person["paid"], person["messages"]) == (2, 1, 1)
    assert "ana@example.com" not in reverse("panel-client", args=[person["key"]])
    detail = owner.get(reverse("panel-client", args=[person["key"]]))
    html = detail.content.decode()
    assert "SRT-1" in html and "SRT-2" in html and "Una pregunta" in html
    assert owner.get(reverse("panel-client", args=["nadie"])).status_code == 404
    assert not owner.get(reverse("panel-clients"), {"q": "otro"}).context["page"].object_list


def test_inventory_counts_and_history():
    from apps.inventory.services import set_preorder

    first = piece()
    piece("Dije", sku="SRT-ANI-0002")
    owner, user = staff(PROPIETARIO)
    set_preorder(first, True, user)
    response = owner.get(reverse("panel-inventory"))
    counts = {tile["label"]: tile["count"] for tile in response.context["tiles"]}
    assert counts == {"Disponibles": 1, "Reservadas": 0, "Vendidas": 0, "En preventa": 1}
    assert "Anillo Corazón" in response.content.decode()
    assert not owner.get(reverse("panel-inventory"), {"q": "dije"}).context["page"].object_list


def test_menu_counts_only_show_when_there_is_something():
    owner, _ = staff(PROPIETARIO)
    assert "sp-count" not in owner.get(reverse("admin:index")).content.decode()
    ContactInquiry.objects.create(
        name="Eva",
        email="eva@example.com",
        message="Un anillo a la medida",
        topic="custom",
        privacy_version=1,
    )
    make_order("SRT-9", payment_status="approved")
    html = owner.get(reverse("admin:index")).content.decode()
    assert html.count("sp-count") == 2
