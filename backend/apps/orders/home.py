"""«Inicio»: what needs the owner today, with a link to the screen that solves each thing."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from django.conf import settings
from django.db.models import Count, Prefetch, Q
from django.http import HttpRequest
from django.urls import reverse
from django.utils import timezone
from django.utils.timesince import timesince

from apps.catalog.models import Category, Collection, Piece, Stone
from apps.core.formatting import format_admin_cop
from apps.inquiries.models import ContactInquiry

from .metrics import admin_link, order_center_metrics
from .models import Order, OrderItem


def ago(moment: datetime) -> str:
    """«hace 3 horas»: one unit is enough to know if something is waiting."""
    if timezone.now() - moment < timedelta(minutes=1):
        return "hace un momento"
    return f"hace {timesince(moment, depth=1)}"


def plural(count: int, one: str, many: str) -> str:
    return f"{count} {one if count == 1 else many}"


def quick_links(request: HttpRequest) -> list[dict[str, str]]:
    pieces = reverse("admin:catalog_piece_changelist")
    links = (
        ("Agregar una joya", "add_circle", "catalog.add_piece", reverse("admin:catalog_piece_add")),
        (
            "Revisar pedidos",
            "shopping_bag",
            "orders.view_order",
            reverse("admin:orders_order_changelist"),
        ),
        ("Registrar una venta física", "sell", "catalog.publish_piece", f"{pieces}?tarea=vender"),
        (
            "Cambiar una fotografía",
            "photo_camera",
            "catalog.change_pieceimage",
            f"{pieces}?tarea=foto",
        ),
        (
            "Editar mi página",
            "edit_document",
            "cms.edit_content",
            reverse("visual-editor") + "?document=home",
        ),
    )
    return [
        {"label": label, "icon": icon, "url": url}
        for label, icon, permission, url in links
        if request.user.has_perm(permission)
    ]


def message_tasks(request: HttpRequest, data: dict[str, Any]) -> list[dict[str, str]]:
    inbox = reverse("admin:inquiries_contactinquiry_changelist")
    new = ContactInquiry.objects.filter(status="new").order_by("created_at")
    counts = new.aggregate(all=Count("pk"), custom=Count("pk", filter=Q(topic="custom")))
    first = list(new[:3])
    data["messages"] = {
        "count": counts["all"] - counts["custom"],
        "url": f"{inbox}?bandeja=new",
    }
    data["custom"] = {"count": counts["custom"], "url": f"{inbox}?bandeja=custom"}
    tasks = []
    for message in first:
        custom = message.topic == "custom"
        tasks.append(
            {
                "icon": "draw" if custom else "mail",
                "title": f"Responder a {message.name}",
                "subtitle": f"{message.get_topic_display()} · {ago(message.created_at)}"
                f" · prefiere {message.get_preferred_channel_display().lower()}",
                "action": "Responder",
                "url": f"{inbox}?bandeja={'custom' if custom else 'new'}&mensaje={message.pk}",
            }
        )
    if counts["all"] > len(first):
        tasks.append(
            {
                "icon": "mail",
                "title": plural(counts["all"] - len(first), "mensaje más", "mensajes más"),
                "subtitle": "Sin responder",
                "action": "Ver",
                "url": f"{inbox}?bandeja=new",
            }
        )
    return tasks


def order_tasks(metrics: dict[str, Any]) -> list[dict[str, str]]:
    _paid, prepare, manual, _incidents = order_center_metrics()
    tasks = []
    if metrics["attention"]:
        tasks.append(
            {
                "icon": "error",
                "tone": "bad",
                "title": plural(metrics["attention"], "pedido", "pedidos") + " con un problema",
                "subtitle": "Míralo antes de enviarlo",
                "action": "Revisar",
                "url": metrics["attention_url"],
            }
        )
    if prepare["count"]:
        tasks.append(
            {
                "icon": "package_2",
                "tone": "warn",
                "title": plural(prepare["count"], "pedido pagado", "pedidos pagados")
                + " por preparar",
                "subtitle": "El pago ya se aprobó: falta empacar y enviar",
                "action": "Preparar",
                "url": prepare["url"],
            }
        )
    if manual["count"]:
        tasks.append(
            {
                "icon": "account_balance",
                "tone": "warn",
                "title": plural(manual["count"], "pago", "pagos") + " por confirmar",
                "subtitle": "Dijeron que pagan por transferencia: revisa si ya llegó el dinero",
                "action": "Revisar",
                "url": manual["url"],
            }
        )
    return tasks


def piece_tasks(data: dict[str, Any]) -> list[dict[str, str]]:
    from apps.catalog.admin import piece_image_count

    on_sale = Q(status="published", sale_state="available")
    counts = (
        Piece.objects.exclude(status="archived")
        .annotate(photo_count=piece_image_count())
        .aggregate(
            drafts=Count("pk", filter=Q(status="draft")),
            available=Count("pk", filter=on_sale),
            reserved=Count("pk", filter=Q(sale_state="reserved")),
            no_photos=Count("pk", filter=Q(photo_count=0)),
            few=Count("pk", filter=on_sale & Q(photo_count__lt=2)),
            no_price=Count("pk", filter=Q(price_cents=None)),
        )
    )
    data["pieces"] = {
        "count": counts["available"],
        "reserved": counts["reserved"],
        "url": admin_link(
            "catalog_piece", {"status__exact": "published", "sale_state__exact": "available"}
        ),
    }
    rows = (
        ("no_photos", "add_a_photo", "sin fotografías", "Sin foto no se puede publicar", "Subir"),
        ("no_price", "payments", "sin precio", "Falta el precio para publicar", "Poner precio"),
        ("few", "photo_library", "con menos de 2 fotos", "Con más fotos se vende mejor", "Agregar"),
        ("drafts", "edit_note", "en borrador", "Todavía no se ve en la tienda", "Terminar"),
    )
    filters = {
        "no_photos": {"health": "no_photos"},
        "no_price": {"health": "no_price"},
        "few": {
            "health": "few_photos",
            "status__exact": "published",
            "sale_state__exact": "available",
        },
        "drafts": {"status__exact": "draft"},
    }
    return [
        {
            "icon": icon,
            "title": f"{plural(counts[key], 'joya', 'joyas')} {text}",
            "subtitle": why,
            "action": action,
            "url": admin_link("catalog_piece", filters[key]),
        }
        for key, icon, text, why, action in rows
        if counts[key]
    ]


def content_tasks(request: HttpRequest) -> list[dict[str, str]]:
    from apps.catalog.admin import stone_test_phrase

    tasks = []
    for model in (Stone, Category, Collection):
        name = model._meta.model_name
        if not request.user.has_perm(f"catalog.view_{name}"):
            continue
        for obj in model.objects.all().only("pk", "name_es", "description_es", "description_en"):
            texts = (getattr(obj, "description_es", ""), getattr(obj, "description_en", ""))
            if any(stone_test_phrase(text) for text in texts):
                tasks.append(
                    {
                        "icon": "edit",
                        "title": f"{obj.name_es} tiene texto de prueba",
                        "subtitle": "Se ve en la tienda: cámbialo por el definitivo",
                        "action": "Corregir",
                        "url": reverse(f"admin:catalog_{name}_change", args=[obj.pk]),
                    }
                )
    if request.user.has_perm("catalog.view_category"):
        empty = Category.objects.filter(is_active=True, pieces=None, children=None)
        for category in empty.only("pk", "name_es")[:3]:
            tasks.append(
                {
                    "icon": "category",
                    "title": f"La categoría «{category.name_es}» está vacía",
                    "subtitle": "Agrégale una joya o escóndela mientras tanto",
                    "action": "Ver",
                    "url": admin_link("catalog_category", {"category": category.pk}),
                }
            )
    if request.user.has_perm("cms.edit_content"):
        from apps.cms.phase6_views import pending_translations

        count = sum(len(group["items"]) for group in pending_translations())
        if count:
            tasks.append(
                {
                    "icon": "translate",
                    "title": plural(count, "texto", "textos") + " por traducir al inglés",
                    "subtitle": "Mientras tanto la tienda en inglés los muestra en español",
                    "action": "Traducir",
                    "url": reverse("cms-translations"),
                }
            )
    return tasks


def recent_orders() -> list[dict[str, Any]]:
    orders = Order.objects.prefetch_related(
        Prefetch("items", queryset=OrderItem.objects.order_by("pk"))
    ).order_by("-created_at")[:5]
    rows = []
    for order in orders:
        items = list(order.items.all())
        rows.append(
            {
                "number": order.number,
                "customer": order.customer_name,
                "name": items[0].name_es if items else "",
                "more": len(items) - 1,
                "image": items[0].image_path if items else "",
                "total": format_admin_cop(order.total_cents),
                "paid": order.payment_status == "approved",
                "status": order.get_fulfillment_status_display()
                if order.payment_status == "approved"
                else order.get_payment_status_display(),
                "when": ago(order.created_at),
                "url": admin_link("orders_order", {"order": order.pk}),
            }
        )
    return rows


def recent_activity() -> list[dict[str, str]]:
    from apps.audit.models import AuditLog
    from apps.audit.presentation import ACTIONS, describe

    entries = AuditLog.objects.filter(action__in=ACTIONS).select_related("actor").order_by("-at")
    return [{"text": describe(entry), "when": ago(entry.at)} for entry in entries[:6]]


def home_data(request: HttpRequest, metrics: dict[str, Any] | None) -> dict[str, Any]:
    user = request.user
    todos: list[dict[str, str]] = []
    data: dict[str, Any] = {"todos": todos, "public_url": settings.PUBLIC_SITE_URL}
    if metrics:
        todos += order_tasks(metrics)
        today, month = metrics["sales"][0], metrics["sales"][3]
        data["today"] = {
            **today,
            "url": admin_link("orders_order", {"center": "paid", "period": "today"}),
        }
        data["month"] = {**month, "url": reverse("panel-reports")}
        data["recent"] = recent_orders()
    if user.has_perm("inquiries.view_contactinquiry"):
        todos += message_tasks(request, data)
    if user.has_perm("catalog.view_piece"):
        todos += piece_tasks(data)
    todos += content_tasks(request)
    if user.has_perm("audit.view_auditlog"):
        data["activity"] = recent_activity()
    data["first_time"] = user.has_perm("catalog.add_piece") and not Piece.objects.exists()
    return data
