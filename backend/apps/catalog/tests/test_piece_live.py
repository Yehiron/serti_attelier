"""«Agregar joya»: drafts that save themselves, single photos, quick price, sales in person."""

import io
import json

import pytest
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError, transaction
from django.urls import reverse
from PIL import Image

from apps.accounts.roles import CONTENIDO, OPERACIONES, PROPIETARIO
from apps.audit.models import AuditLog
from apps.catalog import services
from apps.catalog.models import Category, Collection, Piece, PieceImage, Stone
from apps.core.tests.test_dashboard_client import staff
from apps.inventory.models import PieceStatusChange
from apps.inventory.services import reserve_piece, sell_in_person, undo_sale_in_person

pytestmark = pytest.mark.django_db


def url(name, *args):
    return reverse(f"admin:catalog_piece_live_{name}", args=args)


def photo(name="foto.png", color="green", size=(1200, 1200)):
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, "PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), "image/png")


def start(browser):
    response = browser.post(url("start"))
    assert response.status_code == 201
    return Piece.objects.get(pk=response.json()["id"])


def autosave(browser, piece, **data):
    piece.refresh_from_db()
    base = {
        "sku": piece.sku,
        "slug_es": piece.slug_es,
        "slug_en": piece.slug_en or "",
        "position": piece.position,
        "version": piece.updated_at.isoformat(),
    }
    return browser.post(url("autosave", piece.pk), {**base, **data})


def test_opening_the_page_creates_nothing_and_start_creates_one_draft():
    browser, _ = staff(PROPIETARIO)
    assert browser.get(reverse("admin:catalog_piece_add")).status_code == 200
    assert not Piece.objects.exists()
    piece = start(browser)
    assert (piece.status, piece.price_cents, piece.name_es) == ("draft", None, "")
    assert "precio" in services.publication_missing(piece)
    assert browser.get(url("start")).status_code == 405


@pytest.mark.parametrize("role", [CONTENIDO, OPERACIONES])
def test_start_follows_the_add_permission(role):
    browser, user = staff(role)
    expected = 201 if user.has_perm("catalog.add_piece") else 403
    assert browser.post(url("start")).status_code == expected


def test_autosave_keeps_valid_fields_and_reports_the_rest():
    browser, _ = staff(PROPIETARIO)
    rings = Category.objects.create(name_es="Anillos", slug_es="anillos")
    emerald = Stone.objects.create(name_es="Esmeralda", slug_es="esmeralda")
    group = Collection.objects.create(name_es="Boda", slug_es="boda")
    piece = start(browser)
    response = autosave(
        browser,
        piece,
        name_es="Anillo Luna",
        category=rings.pk,
        price_cents="1500000",
        weight_g="-3",
        stones=[emerald.pk],
        stone_cut="Gota",
        collections=[group.pk],
        collections_present="1",
    )
    assert response.status_code == 200, response.content
    data = response.json()
    assert data["saved"] and set(data["errors"]) == {"weight_g"}
    piece.refresh_from_db()
    assert piece.name_es == "Anillo Luna"
    assert piece.price_cents == 150000000
    assert piece.attributes == {"stone_cut": "Gota"}
    # The reference and the address follow the category and the name while it is a draft.
    assert piece.sku == data["sku"] == "SRT-ANI-0001"
    assert piece.slug_es == "anillo-luna"
    assert list(piece.stones.all()) == [emerald]
    assert list(piece.collections.all()) == [group]


def test_autosave_rejects_impossible_offer_without_losing_the_name():
    browser, _ = staff(PROPIETARIO)
    piece = start(browser)
    response = autosave(
        browser, piece, name_es="Dije", price_cents="100000", sale_price_cents="200000"
    )
    assert "menor que el precio normal" in " ".join(response.json()["errors"]["sale_price_cents"])
    piece.refresh_from_db()
    assert (piece.name_es, piece.price_cents, piece.sale_price_cents) == ("Dije", 10000000, None)


def test_autosave_does_not_overwrite_someone_elses_change_nor_published_pieces():
    browser, _ = staff(PROPIETARIO)
    piece = start(browser)
    response = autosave(browser, piece, name_es="Uno", version="2020-01-01T00:00:00+00:00")
    assert response.status_code == 409 and response.json()["stale"]
    Piece.objects.filter(pk=piece.pk).update(status="hidden", price_cents=100)
    assert autosave(browser, piece, name_es="Uno").status_code == 409
    piece.refresh_from_db()
    assert piece.name_es == ""


def test_database_refuses_a_public_piece_without_price():
    piece = Piece.objects.create(sku="X", name_es="X", price_cents=None)
    with pytest.raises(IntegrityError), transaction.atomic():
        Piece.objects.filter(pk=piece.pk).update(status="published")


def test_photos_upload_order_cover_replace_and_delete(django_capture_on_commit_callbacks):
    browser, _ = staff(PROPIETARIO)
    piece = start(browser)
    with django_capture_on_commit_callbacks(execute=True):
        for color in ("red", "blue", "white"):
            response = browser.post(
                url("photo_upload", piece.pk), {"photo": photo(f"{color}.png", color)}
            )
            assert response.status_code == 201, response.content
    first, second, third = (row["id"] for row in response.json()["photos"])
    order = {
        "known": [first, second, third],
        "photos": [{"id": third, "alt_es": "De frente"}, {"id": first}],
        "primary": third,
        "hover": first,
    }
    response = browser.post(
        url("photo_state", piece.pk), json.dumps(order), content_type="application/json"
    )
    assert response.status_code == 200, response.content
    rows = response.json()["photos"]
    assert [row["id"] for row in rows] == [third, first]
    assert rows[0]["is_primary"] and rows[1]["is_hover"]
    assert rows[0]["alt_es"] == "De frente"
    assert not PieceImage.objects.filter(pk=second).exists()
    before = PieceImage.objects.get(pk=first).original.name
    response = browser.post(
        url("photo_replace", piece.pk, first), {"photo": photo("otra.png", "black")}
    )
    assert response.status_code == 200
    assert PieceImage.objects.get(pk=first).original.name != before
    # A stale tab can't undo what another one did.
    assert (
        browser.post(
            url("photo_state", piece.pk), json.dumps(order), content_type="application/json"
        ).status_code
        == 409
    )


@pytest.mark.parametrize(
    "upload",
    [
        SimpleUploadedFile("nota.txt", b"hola", "text/plain"),
        SimpleUploadedFile("falsa.jpg", b"no es una foto", "image/jpeg"),
    ],
)
def test_bad_photos_explain_the_problem(upload):
    browser, _ = staff(PROPIETARIO)
    piece = start(browser)
    response = browser.post(url("photo_upload", piece.pk), {"photo": upload})
    assert response.status_code == 400
    assert response.json()["error"]
    assert not piece.images.exists()
    assert browser.post(url("photo_upload", piece.pk)).status_code == 400
    assert (
        browser.post(
            url("photo_state", piece.pk), "nada", content_type="application/json"
        ).status_code
        == 400
    )


def test_quick_price():
    browser, _ = staff(PROPIETARIO)
    piece = Piece.objects.create(sku="P", name_es="P", price_cents=100)
    good = browser.post(url("price", piece.pk), {"price_cents": "2500000", "sale_price_cents": ""})
    assert good.status_code == 200 and "2.500.000" in good.json()["price"]
    for bad in ("", "0", "abc", "-5"):
        assert browser.post(url("price", piece.pk), {"price_cents": bad}).status_code == 400
    assert (
        browser.post(
            url("price", piece.pk), {"price_cents": "100", "sale_price_cents": "100"}
        ).status_code
        == 400
    )
    piece.refresh_from_db()
    assert piece.price_cents == 250000000
    content, _ = staff(CONTENIDO)
    assert content.post(url("price", piece.pk), {"price_cents": "1"}).status_code == 403


def test_sale_in_person_and_its_correction():
    browser, user = staff(PROPIETARIO)
    piece = Piece.objects.create(sku="V", name_es="V", price_cents=100, status="published")
    assert browser.post(url("sell", piece.pk), {"note": "Feria"}).status_code == 200
    piece.refresh_from_db()
    assert piece.sale_state == "sold" and piece.sold_at
    assert browser.post(url("sell", piece.pk)).status_code == 409
    assert browser.post(url("unsell", piece.pk)).status_code == 200
    piece.refresh_from_db()
    assert piece.sale_state == "available" and piece.sold_at is None
    assert browser.post(url("unsell", piece.pk)).status_code == 409
    changes = list(PieceStatusChange.objects.order_by("pk").values_list("reason", "actor"))
    assert changes == [("physical_sale", user.pk), ("physical_sale_undone", user.pk)]
    assert AuditLog.objects.filter(action="inventory.sold_in_person").count() == 1


def test_sale_in_person_respects_reservations_online_sales_and_roles():
    from datetime import timedelta

    from django.utils import timezone

    _, owner = staff(PROPIETARIO)
    piece = Piece.objects.create(sku="V", name_es="V", price_cents=100, status="published")
    reserve_piece(
        piece.pk, kind="online", reference="R", expires_at=timezone.now() + timedelta(minutes=5)
    )
    with pytest.raises(ValidationError, match="pagando esta joya"):
        sell_in_person(piece.pk, actor=owner)
    # A piece sold by the shop is never reopened by this correction.
    online = Piece.objects.create(sku="W", name_es="W", price_cents=100, sale_state="sold")
    PieceStatusChange.objects.create(
        piece=online, from_state="reserved", to_state="sold", reason="payment_approved"
    )
    with pytest.raises(ValidationError):
        undo_sale_in_person(online.pk, actor=owner)
    content, editor = staff(CONTENIDO)
    assert content.post(url("sell", piece.pk)).status_code == 403
    with pytest.raises(PermissionDenied):
        sell_in_person(online.pk, actor=editor)
    with pytest.raises(PermissionDenied):
        sell_in_person(online.pk, actor=None)


def test_archived_piece_comes_back_as_draft():
    browser, _ = staff(PROPIETARIO)
    piece = Piece.objects.create(sku="A", name_es="A", price_cents=100, status="hidden")
    services.archive_piece(piece, None)
    page = browser.get(reverse("admin:catalog_piece_detail_archive", args=[piece.pk]))
    assert page.status_code == 403
    restore = reverse("admin:catalog_piece_detail_restore", args=[piece.pk])
    assert "como borrador" in browser.get(restore).content.decode()
    assert browser.post(restore).status_code == 302
    piece.refresh_from_db()
    assert piece.status == "draft"
    assert AuditLog.objects.filter(action="catalog.piece_restored").exists()
    with pytest.raises(ValidationError):
        services.restore_piece(piece, None)


@pytest.mark.postgres
@pytest.mark.django_db(transaction=True)
def test_sale_in_person_and_online_checkout_at_the_same_time_have_one_winner():
    from concurrent.futures import ThreadPoolExecutor
    from datetime import timedelta
    from threading import Barrier

    from django.db import close_old_connections, connection
    from django.utils import timezone

    from apps.inventory.services import PieceNotAvailable

    _, owner = staff(PROPIETARIO)
    for number in range(5):
        piece = Piece.objects.create(
            sku=f"R{number}", name_es="R", price_cents=100, status="published"
        )
        barrier = Barrier(2)

        def attempt(way, pk=piece.pk, gate=barrier):
            close_old_connections()
            try:
                gate.wait(timeout=10)
                if way == "shop":
                    sell_in_person(pk, actor=owner)
                else:
                    until = timezone.now() + timedelta(minutes=5)
                    reserve_piece(pk, kind="online", reference=f"R{pk}", expires_at=until)
                return way
            except (ValidationError, PieceNotAvailable):
                return "refused"
            finally:
                connection.close()

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(attempt, ["shop", "online"]))
        assert results.count("refused") == 1, results
        piece.refresh_from_db()
        assert piece.sale_state == ("sold" if "shop" in results else "reserved")
        assert PieceStatusChange.objects.filter(piece=piece).count() == 1
