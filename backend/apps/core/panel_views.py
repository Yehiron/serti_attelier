"""Everyday panel screens built on existing data: search, clients, inventory and reports.

They only read. Every query is limited to what the person's role can already see.
"""

from __future__ import annotations

import hashlib
import re
from typing import Any

from django.conf import settings
from django.contrib import admin
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Count, F, Max, Prefetch, Q, Sum
from django.db.models.functions import Lower
from django.http import Http404, HttpRequest, HttpResponse, JsonResponse
from django.middleware.csrf import get_token
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from apps.catalog.models import Piece, PieceImage
from apps.core.formatting import format_admin_cop

VIEW_ORDERS = "orders.view_order"
VIEW_MESSAGES = "inquiries.view_contactinquiry"
VIEW_PIECES = "catalog.view_piece"
VIEW_INVENTORY = "inventory.view_piecestatuschange"
SEARCH_LIMIT = 6


def require(request: HttpRequest, *permissions: str) -> None:
    if not any(request.user.has_perm(name) for name in permissions):
        raise PermissionDenied


def page_context(request: HttpRequest, title: str, **extra: Any) -> dict[str, Any]:
    return {**admin.site.each_context(request), "title": title, **extra}


@require_GET
def session_token(request: HttpRequest) -> JsonResponse:
    """A valid form token for a page left open while the person signed in again elsewhere."""
    return JsonResponse({"token": get_token(request)})


def client_key(email: str) -> str:
    """Stable identifier for links, so a client's email never travels in an address."""
    return hashlib.sha256(f"{settings.SECRET_KEY}:{email.lower()}".encode()).hexdigest()[:24]


def piece_photo(piece: Piece | None) -> str:
    from apps.core.admin_presentation import thumbnail_url

    if piece is None:
        return ""
    photo = next(iter(piece.images.all()), None)
    return thumbnail_url(photo) if photo and photo.original else ""


def with_photo(queryset: Any) -> Any:
    return queryset.prefetch_related(
        Prefetch("images", queryset=PieceImage.objects.order_by("-is_primary", "position"))
    )


# ---- Search -----------------------------------------------------------------------------------


def matches(term: str, *fields: str) -> Q:
    """Every word must appear, ignoring accents and capitals."""
    query = Q()
    for word in term.split():
        option = Q()
        for field in fields:
            option |= Q(**{f"{field}__unaccent__icontains": word})
        query &= option
    return query


def search_results(request: HttpRequest, term: str) -> list[dict[str, Any]]:
    from apps.core.dashboard import NAVIGATION
    from apps.core.guide import guide_chapters
    from apps.inquiries.models import ContactInquiry
    from apps.orders.models import Order

    groups: list[dict[str, Any]] = []
    user = request.user

    def add(title: str, rows: list[dict[str, Any]]) -> None:
        if rows:
            groups.append({"title": title, "rows": rows})

    if user.has_perm(VIEW_PIECES):
        pieces = with_photo(
            Piece.objects.filter(
                matches(term, "name_es", "name_en", "sku", "category__name_es")
            ).select_related("category")
        ).order_by("name_es", "pk")[:SEARCH_LIMIT]
        add(
            "Joyas",
            [
                {
                    "title": piece.name_es or "Joya sin nombre",
                    "detail": f"{piece.sku} · {piece.get_status_display()}",
                    "url": reverse("admin:catalog_piece_change", args=[piece.pk]),
                    "image": piece_photo(piece),
                    "icon": "diamond",
                }
                for piece in pieces
            ],
        )
    if user.has_perm(VIEW_ORDERS):
        digits = re.sub(r"\D", "", term)
        lookup = matches(
            term, "number", "customer_name", "customer_email", "items__name_es", "items__sku"
        )
        if len(digits) >= 5:
            lookup |= Q(customer_phone__contains=digits)
        orders = Order.objects.filter(lookup).distinct().order_by("-created_at")[:SEARCH_LIMIT]
        add(
            "Pedidos",
            [
                {
                    "title": f"{order.customer_name} · {format_admin_cop(order.total_cents)}",
                    "detail": f"{order.number} · {order.get_payment_status_display()}",
                    "url": reverse("admin:orders_order_changelist") + f"?order={order.pk}",
                    "icon": "shopping_bag",
                }
                for order in orders
            ],
        )
        add(
            "Clientes",
            [
                {
                    "title": row["name"],
                    "detail": f"{row['orders']} pedido{'' if row['orders'] == 1 else 's'}",
                    "url": reverse("panel-client", args=[row["key"]]),
                    "icon": "person",
                }
                for row in client_rows(term)[:SEARCH_LIMIT]
                if row["orders"]
            ],
        )
    if user.has_perm(VIEW_MESSAGES):
        inquiries = ContactInquiry.objects.filter(matches(term, "name", "email", "message"))[
            :SEARCH_LIMIT
        ]
        add(
            "Mensajes",
            [
                {
                    "title": inquiry.name,
                    "detail": f"{inquiry.get_topic_display()} · {inquiry.get_status_display()}",
                    "url": reverse("admin:inquiries_contactinquiry_changelist")
                    + f"?bandeja=all&mensaje={inquiry.pk}",
                    "icon": "mail",
                }
                for inquiry in inquiries
            ],
        )
    plain = strip_accents(term)
    screens = [
        {"title": str(entry["title"]), "detail": "Pantalla", "url": str(entry["link"])}
        for group in NAVIGATION
        for entry in group["items"]
        if entry["permission"](request)
        and plain in strip_accents(f"{entry['title']} {entry.get('keywords', '')}")
    ]
    guides = [
        {
            "title": topic["title"],
            "detail": "Cómo se hace, paso a paso",
            "url": reverse("admin-guide") + f"#{topic['slug']}",
        }
        for chapter in guide_chapters(request)
        for topic in chapter["topics"]
        if plain in strip_accents(f"{topic['title']} {topic['summary']}")
    ]
    add("Ayuda y pantallas", [{**row, "icon": "arrow_forward"} for row in (screens + guides)[:8]])
    return groups


def strip_accents(text: str) -> str:
    import unicodedata

    return "".join(
        c for c in unicodedata.normalize("NFD", str(text)) if unicodedata.category(c) != "Mn"
    ).lower()


@never_cache
@require_GET
def search(request: HttpRequest) -> HttpResponse:
    term = request.GET.get("q", "").strip()[:100]
    groups = search_results(request, term) if len(term) > 1 else []
    if request.GET.get("fragment") == "1":
        return TemplateResponse(
            request, "admin/core/search_results.html", {"groups": groups, "term": term}
        )
    return TemplateResponse(
        request,
        "admin/core/search.html",
        page_context(request, "Buscar", groups=groups, term=term, panel_query=term),
    )


# ---- Clients ----------------------------------------------------------------------------------


def client_rows(term: str = "") -> list[dict[str, Any]]:
    """People who bought or wrote, grouped by email. There is no separate customer record."""
    from apps.inquiries.models import ContactInquiry
    from apps.orders.models import Order

    orders = Order.objects.annotate(mail=Lower("customer_email")).exclude(mail="").order_by()
    messages = ContactInquiry.objects.annotate(mail=Lower("email")).exclude(mail="").order_by()
    if term:
        orders = orders.filter(
            mail__in=orders.filter(
                matches(term, "customer_name", "customer_email", "customer_phone")
            ).values("mail")
        )
        messages = messages.filter(
            mail__in=messages.filter(matches(term, "name", "email", "phone")).values("mail")
        )
    people: dict[str, dict[str, Any]] = {}
    for row in orders.values("mail").annotate(
        orders=Count("pk"),
        paid=Count("pk", filter=Q(payment_status="approved")),
        total=Sum("total_cents", filter=Q(payment_status="approved"), default=0),
        last=Max("created_at"),
        newest=Max("pk"),
    ):
        people[row["mail"]] = {**row, "messages": 0}
    for written in messages.values("mail").annotate(
        messages=Count("pk"), last=Max("created_at"), newest_message=Max("pk")
    ):
        person = people.setdefault(
            written["mail"],
            {"mail": written["mail"], "orders": 0, "paid": 0, "total": 0, "last": None},
        )
        person.update(messages=written["messages"], newest_message=written["newest_message"])
        person["last"] = max(filter(None, (person["last"], written["last"])))
    names = {
        order.pk: (order.customer_name, order.customer_phone)
        for order in Order.objects.filter(
            pk__in=[p["newest"] for p in people.values() if p.get("newest")]
        ).only("customer_name", "customer_phone")
    }
    senders = {
        inquiry.pk: (inquiry.name, inquiry.phone)
        for inquiry in ContactInquiry.objects.filter(
            pk__in=[p["newest_message"] for p in people.values() if not p.get("newest")]
        ).only("name", "phone")
    }
    for mail, person in people.items():
        name, phone = (
            names.get(person["newest"], ("", ""))
            if person.get("newest")
            else senders.get(person["newest_message"], ("", ""))
        )
        person.update(
            name=name or mail,
            phone=phone,
            key=client_key(mail),
            spent=format_admin_cop(person["total"]),
        )
    return sorted(people.values(), key=lambda person: person["last"], reverse=True)


def whatsapp_link(phone: str) -> str:
    digits = re.sub(r"\D", "", phone or "")
    if len(digits) == 10 and digits.startswith("3"):
        digits = "57" + digits
    return f"https://wa.me/{digits}" if len(digits) >= 10 else ""


@never_cache
@require_GET
def clients(request: HttpRequest) -> HttpResponse:
    require(request, VIEW_ORDERS)
    term = request.GET.get("q", "").strip()[:100]
    page = Paginator(client_rows(term), 30).get_page(request.GET.get("p"))
    return TemplateResponse(
        request, "admin/core/clients.html", page_context(request, "Clientes", page=page, term=term)
    )


@never_cache
@require_GET
def client(request: HttpRequest, key: str) -> HttpResponse:
    from apps.inquiries.models import ContactInquiry
    from apps.orders.models import Order

    require(request, VIEW_ORDERS)
    person = next((row for row in client_rows() if row["key"] == key), None)
    if person is None:
        raise Http404
    orders = [
        {
            "obj": order,
            "total": format_admin_cop(order.total_cents),
            "names": ", ".join(item.name_es for item in order.items.all()),
            "url": reverse("admin:orders_order_changelist") + f"?order={order.pk}",
        }
        for order in Order.objects.filter(customer_email__iexact=person["mail"])
        .prefetch_related("items")
        .order_by("-created_at")[:100]
    ]
    inquiries = (
        ContactInquiry.objects.filter(email__iexact=person["mail"])[:100]
        if request.user.has_perm(VIEW_MESSAGES)
        else []
    )
    return TemplateResponse(
        request,
        "admin/core/client.html",
        page_context(
            request,
            person["name"],
            person=person,
            orders=orders,
            inquiries=inquiries,
            whatsapp=whatsapp_link(person["phone"]),
            last_order=orders[0]["obj"] if orders else None,
        ),
    )


# ---- Inventory --------------------------------------------------------------------------------


@never_cache
@require_GET
def inventory(request: HttpRequest) -> HttpResponse:
    from apps.inventory.models import PieceReservation, PieceStatusChange

    require(request, VIEW_INVENTORY)
    pieces = Piece.objects.exclude(status="archived")
    counts = dict(
        pieces.order_by()
        .values("sale_state")
        .annotate(total=Count("pk"))
        .values_list("sale_state", "total")
    )
    base = reverse("admin:catalog_piece_changelist")
    tiles = [
        {
            "label": label,
            "count": counts.get(state, 0),
            "tone": tone,
            "url": f"{base}?sale_state__exact={state}",
        }
        for state, label, tone in (
            ("available", "Disponibles", "ok"),
            ("reserved", "Reservadas", "warn"),
            ("sold", "Vendidas", "wine"),
            ("preorder", "En preventa", "info"),
        )
    ]
    reservations = list(
        PieceReservation.objects.filter(status="active")
        .select_related("piece", "order")
        .order_by("expires_at")[:50]
    )
    held = list(
        with_photo(
            pieces.filter(sale_state="reserved").exclude(
                reservations__status="active",
            )
        )[:50]
    )
    term = request.GET.get("q", "").strip()[:100]
    moves = PieceStatusChange.objects.select_related("piece", "actor").order_by("-at", "-pk")
    if term:
        moves = moves.filter(matches(term, "piece_sku", "piece_name_es", "ref"))
    page = Paginator(moves, 25).get_page(request.GET.get("p"))
    return TemplateResponse(
        request,
        "admin/core/inventory.html",
        page_context(
            request,
            "Inventario",
            tiles=tiles,
            reservations=reservations,
            held=held,
            page=page,
            term=term,
            now=timezone.now(),
        ),
    )


# ---- Reports ----------------------------------------------------------------------------------


@never_cache
@require_GET
def reports(request: HttpRequest) -> HttpResponse:
    from apps.core.formatting import BOGOTA
    from apps.orders.metrics import compute_metrics
    from apps.orders.models import Order

    require(request, VIEW_ORDERS)
    key = f"orders:dashboard:v2:{timezone.now().astimezone(BOGOTA).date().isoformat()}"
    metrics = cache.get(key)
    if metrics is None:
        metrics = compute_metrics()
        cache.set(key, metrics, 60)
    refunded = Order.objects.filter(
        payment_status="approved", fulfillment_status__in=["cancelled", "returned"]
    ).aggregate(count=Count("pk"), total=Sum(F("total_cents"), default=0))
    return TemplateResponse(
        request,
        "admin/core/reports.html",
        page_context(
            request,
            "Informes",
            metrics=metrics,
            refunded={
                "count": refunded["count"],
                "total": format_admin_cop(refunded["total"]),
            },
            can_export=request.user.has_perm("orders.export_orders"),
        ),
    )
