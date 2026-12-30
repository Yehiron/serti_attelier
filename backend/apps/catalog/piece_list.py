"""«Mis joyas»: what the list shows, its filters and its quick tasks."""

from copy import copy
from typing import TYPE_CHECKING, Any, cast

from django.contrib.admin.templatetags.admin_urls import add_preserved_filters
from django.core.files.storage import default_storage
from django.db.models import Count, Q
from django.http import HttpRequest
from django.urls import reverse

from apps.core.admin_presentation import thumbnail_url
from apps.core.admin_selection import SelectionChangeList
from apps.core.formatting import format_cop

from .forms import pesos_text
from .models import Category, Collection, Piece, Stone

# The person arrived with something to do: the list says it and its main button does it.
TASKS = {
    "vender": "Elige la joya que vendiste",
    "foto": "Elige la joya a la que le quieres cambiar las fotos",
    "precio": "Elige la joya a la que le quieres cambiar el precio",
}
ORDERS = (
    ("", "Como en la tienda"),
    ("formatted_price", "Menor precio"),
    ("-formatted_price", "Mayor precio"),
    ("piece_name", "Nombre, de la A a la Z"),
)
CHIPS = (
    ("Todas", "", ""),
    ("En la tienda", "status__exact", "published"),
    ("Borradores", "status__exact", "draft"),
    ("Ocultas", "status__exact", "hidden"),
    ("Vendidas", "sale_state__exact", "sold"),
    ("Por completar", "health", "incomplete"),
    ("Archivadas", "status__exact", "archived"),
)
CHIP_KEYS = ("status__exact", "sale_state__exact", "health")


def incomplete_piece() -> Q:
    """Something a client would miss: photo, price, category or description."""
    missing = Q(images=None) | Q(price_cents=None) | Q(category=None)
    for field in ("name_es", "short_description_es"):
        missing |= Q(**{field: ""}) | Q(**{f"{field}__isnull": True})
    return missing & ~Q(sale_state="sold")


class PieceChangeList(SelectionChangeList):
    """Archived pieces stay out of the way until someone opens «Archivadas»."""

    show_archived = False
    params: dict[str, Any]

    def get_filters_params(self, params: Any = None) -> Any:
        result = super().get_filters_params(params)
        result.pop("tarea", None)
        return result

    def get_queryset(self, request: HttpRequest, *args: Any, **kwargs: Any) -> Any:
        queryset = super().get_queryset(request, *args, **kwargs)  # type: ignore[misc]
        wanted = self.show_archived or "status__exact" in request.GET or request.method != "GET"
        return queryset if wanted else queryset.exclude(status=Piece.Status.ARCHIVED)


def card_image(piece: Any) -> str:
    image = next((i for i in piece.list_primary_images if i.processing_status == "ready"), None)
    if image is None:
        return ""
    paths = (image.renditions or {}).get("webp", {})
    if not paths:
        return thumbnail_url(image)
    return default_storage.url(paths[min(paths, key=lambda size: abs(int(size) - 400))])


class PieceListMixin:
    if TYPE_CHECKING:
        piece_action_links: Any
        has_delete_permission: Any
        has_change_permission: Any
        has_commercial_permission: Any

    def list_context(self, request: HttpRequest, cl: Any, context: Any) -> dict[str, Any]:
        task = request.GET.get("tarea", "")
        order_values = self.order_values(cl)
        return {
            "title": "Mis joyas",
            "catalog_has_pieces": bool(cl.result_count) or Piece.objects.exists(),
            "showcase_chips": self.list_chips(request, cl),
            "showcase_cards": [self.list_card(request, cl, piece) for piece in cl.result_list],
            "showcase_orders": order_values,
            "showcase_order": request.GET.get("o", ""),
            "task": task if task in TASKS else "",
            "task_title": TASKS.get(task, ""),
            "list_selects": self.list_selects(request),
            # Filters that arrive in a link but have no control of their own here.
            "list_hidden": [
                (key, value)
                for key, value in request.GET.items()
                if key not in {"q", "o", "p", "category_root", *(s[0] for s in SELECTS)}
            ],
            "list_filtered": any(
                value for key, value in request.GET.items() if key not in ("o", "p", "tarea")
            ),
            "list_more": any(request.GET.get(key) for key, *_ in SELECTS),
            "list_pages": self.list_pages(cl),
            "bulk_actions": [
                (name, label)
                for name, label in getattr(context.get("action_form"), "fields", {})
                .get("action", type("Empty", (), {"choices": []}))
                .choices
                if name
            ],
        }

    def order_values(self, cl: Any) -> list[tuple[str, str]]:
        display = list(cl.list_display)
        return [
            (
                name and ("-" if name[0] == "-" else "") + str(display.index(name.lstrip("-"))),
                label,
            )
            for name, label in ORDERS
        ]

    def list_pages(self, cl: Any) -> dict[str, Any] | None:
        total = cl.paginator.num_pages
        if total < 2:
            return None
        return {
            "number": cl.page_num,
            "total": total,
            "previous": cl.get_query_string({"p": cl.page_num - 1}) if cl.page_num > 1 else "",
            "next": cl.get_query_string({"p": cl.page_num + 1}) if cl.page_num < total else "",
        }

    def list_chips(self, request: HttpRequest, cl: Any) -> list[dict[str, Any]]:
        """Counts follow the search and the other filters, never the chips themselves."""
        base = copy(cl)
        base.show_archived = True
        base.filter_params = {k: v for k, v in cl.filter_params.items() if k not in CHIP_KEYS}
        queryset = base.get_queryset(request).order_by()
        rows = list(
            queryset.values("status", "sale_state").annotate(total=Count("pk", distinct=True))
        )
        incomplete = (
            queryset.filter(incomplete_piece()).exclude(status="archived").values("pk").distinct()
        ).count()

        def count(key: str, value: str) -> int:
            if key == "health":
                return cast(int, incomplete)
            return sum(
                row["total"]
                for row in rows
                if (key == "status__exact" and row["status"] == value)
                or (
                    (row["status"] != "archived" and (not key or row["sale_state"] == value))
                    and key != "status__exact"
                )
            )

        chips = []
        for label, key, value in CHIPS:
            query = request.GET.copy()
            for name in (*CHIP_KEYS, "p"):
                query.pop(name, None)
            if key:
                query[key] = value
            active = (
                request.GET.get(key) == value
                if key
                else not any(request.GET.get(name) for name in CHIP_KEYS)
            )
            chips.append(
                {
                    "label": label,
                    "count": count(key, value),
                    "url": "?" + query.urlencode(),
                    "active": active,
                }
            )
        return chips

    def list_selects(self, request: HttpRequest) -> list[dict[str, Any]]:
        def select(key: str, label: str, empty: str, options: Any) -> dict[str, Any]:
            chosen = request.GET.get(key, "")
            return {
                "key": key,
                "label": label,
                "empty": empty,
                "options": [(str(v), text, str(v) == chosen) for v, text in options],
            }

        roots = Category.objects.filter(parent=None).values_list("pk", "name_es")
        return [
            select("category_root", "Categoría", "Todas las categorías", roots),
            *(select(key, label, empty, options()) for key, label, empty, options in SELECTS),
        ]

    def list_card(self, request: HttpRequest, cl: Any, piece: Any) -> dict[str, Any]:
        links = self.piece_action_links(request, piece)
        filters = {"preserved_filters": cl.preserved_filters, "opts": cl.opts}
        commercial = bool(self.has_commercial_permission(request, piece))
        archived = piece.status == Piece.Status.ARCHIVED
        return {
            "obj": piece,
            "edit": add_preserved_filters(filters, links[0][0]),
            "store": next((link[0] for link in links if link[3]), None),
            "operations": [link for link in links if link[2] not in ("edit", "open_in_new")],
            "delete": reverse("admin:catalog_piece_delete", args=[piece.pk])
            if self.has_delete_permission(request)
            else None,
            "image": card_image(piece),
            "price": format_cop(piece.effective_price.amount_cents, "es")
            if piece.price_cents
            else "Sin precio",
            "regular": pesos_text(piece.price_cents and piece.price_cents / 100),
            "offer": pesos_text(piece.sale_price_cents and piece.sale_price_cents / 100),
            "can_edit": self.has_change_permission(request, piece),
            "price_url": reverse("admin:catalog_piece_live_price", args=[piece.pk])
            if request.user.has_perm("catalog.change_piece_price")
            else "",
            "sell_url": reverse("admin:catalog_piece_live_sell", args=[piece.pk])
            if commercial and not archived and piece.sale_state in ("available", "preorder")
            else "",
            "unsell_url": reverse("admin:catalog_piece_live_unsell", args=[piece.pk]),
        }


SELECTS: tuple[tuple[str, str, str, Any], ...] = (
    (
        "stones__id__exact",
        "Piedra",
        "Todas las piedras",
        lambda: Stone.objects.values_list("pk", "name_es"),
    ),
    (
        "collections__id__exact",
        "Colección",
        "Todas las colecciones",
        lambda: Collection.objects.values_list("pk", "name_es"),
    ),
    (
        "is_new__exact",
        "Novedad",
        "Novedades y las demás",
        lambda: (("1", "Solo novedades"), ("0", "Sin las novedades")),
    ),
)
