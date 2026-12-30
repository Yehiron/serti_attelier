"""Client navigation and admin-only presentation policies."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from django.contrib import admin
from django.http import HttpRequest, QueryDict
from django.templatetags.static import static
from django.urls import reverse_lazy
from django.utils.text import format_lazy
from django.utils.translation import gettext_lazy as _

TECHNICAL_MODELS = {
    "axes.accessattempt",
    "axes.accessfailurelog",
    "axes.accesslog",
    "payments.paymentattempt",
    "payments.paymentevent",
    "notifications.notificationdelivery",
    "cms.homepublication",
    "cms.pagerevision",
    "inventory.piecestatuschange",
    "inventory.piecereservation",
    "catalog.pieceimage",
    "otp_totp.totpdevice",
    "auth.group",
    "core.department",
    "core.municipality",
}


def permission(name: str) -> Callable[[HttpRequest], bool]:
    return lambda request: request.user.has_perm(name)


def superuser(request: HttpRequest) -> bool:
    return request.user.is_active and request.user.is_superuser


def technical_permission(model: str) -> Callable[[HttpRequest], bool]:
    app, name = model.split(".")
    return lambda request: superuser(request) and request.user.has_perm(f"{app}.view_{name}")


def item(title: str, icon: str, model: str) -> dict[str, Any]:
    app, name = model.split(".")
    return {
        "title": _(title),
        "icon": icon,
        "link": reverse_lazy(f"admin:{app}_{name}_changelist"),
        "permission": permission(f"{app}.view_{name}"),
    }


def new_contact_count(request: HttpRequest) -> str:
    """New messages except the made-to-order requests, which have their own entry."""
    from apps.inquiries.models import ContactInquiry

    return str(ContactInquiry.objects.filter(status="new").exclude(topic="custom").count() or "")


def new_custom_count(request: HttpRequest) -> str:
    from apps.inquiries.models import ContactInquiry

    return str(ContactInquiry.objects.filter(status="new", topic="custom").count() or "")


def orders_to_prepare(request: HttpRequest) -> str:
    """Same rule as the «Por preparar» filter of the orders screen."""
    from django.db.models import Exists, OuterRef

    from apps.orders.models import Order, OrderIncident

    blocked = OrderIncident.objects.filter(order_id=OuterRef("pk"), status="open", blocking=True)
    return str(
        Order.objects.filter(payment_status="approved", fulfillment_status="unfulfilled")
        .filter(~Exists(blocked))
        .count()
        or ""
    )


def inbox_active(custom: bool) -> Callable[[HttpRequest], bool]:
    """Messages and made-to-order requests share one screen with different filters."""

    def active(request: HttpRequest) -> bool:
        inbox = str(reverse_lazy("admin:inquiries_contactinquiry_changelist"))
        if not request.path.startswith(inbox):
            return False
        # The inbox view removes its own filters from request.GET, so read the address itself.
        address = QueryDict(request.META.get("QUERY_STRING", ""))
        on_custom = address.get("bandeja") == "custom" or request.path.endswith("/encargo/")
        return on_custom == custom

    return active


def web_active(route: str, section: str = "") -> Callable[[HttpRequest], bool]:
    """Match the editor section explicitly: Unfold otherwise ignores the query string."""

    def active(request: HttpRequest) -> bool:
        if request.path != str(reverse_lazy(route)):
            return False
        if route != "visual-editor":
            return True
        document = request.GET.get("document", "")
        current = (
            "menus"
            if document.startswith("menu:")
            else "brand"
            if document == "brand:identity"
            else "editor"
        )
        return current == section

    return active


def is_staff(request: HttpRequest) -> bool:
    return request.user.is_active and request.user.is_staff


CONTENT = permission("cms.edit_content")


def screen(
    title: str, icon: str, route: str, allowed: Callable[[HttpRequest], bool], **extra: Any
) -> dict[str, Any]:
    return {
        "title": _(title),
        "icon": icon,
        "link": reverse_lazy(route),
        "permission": allowed,
        **extra,
    }


# ``keywords`` lets the search box find a screen by the words people actually use.
NAVIGATION: list[dict[str, Any]] = [
    {
        "items": [
            screen("Inicio", "home", "admin:index", is_staff, keywords="resumen panel"),
            {
                **item("Mis joyas", "diamond", "catalog.piece"),
                "keywords": "piezas productos anillos precio foto publicar catálogo",
            },
            {
                **item("Pedidos", "shopping_bag", "orders.order"),
                "badge": "apps.core.dashboard.orders_to_prepare",
                "keywords": "ventas compras envíos guía despacho",
            },
            {
                **item("Personalizaciones", "draw", "inquiries.contactinquiry"),
                "link": format_lazy(
                    "{}?bandeja=custom", reverse_lazy("admin:inquiries_contactinquiry_changelist")
                ),
                "active": inbox_active(custom=True),
                "badge": "apps.core.dashboard.new_custom_count",
                "keywords": "joya a la medida encargo diseño cotización",
            },
            {
                **item("Mensajes", "mail", "inquiries.contactinquiry"),
                "active": inbox_active(custom=False),
                "badge": "apps.core.dashboard.new_contact_count",
                "keywords": "contacto preguntas citas",
            },
            screen(
                "Clientes",
                "group",
                "panel-clients",
                permission("orders.view_order"),
                keywords="compradores personas celular correo",
            ),
            screen(
                "Inventario",
                "inventory_2",
                "panel-inventory",
                permission("inventory.view_piecestatuschange"),
                keywords="disponibles vendidas reservadas apartadas venta física existencias",
            ),
        ]
    },
    {
        "title": _("Organizar joyas"),
        "icon": "category",
        "collapsible": True,
        "items": [
            {**item("Categorías", "category", "catalog.category"), "keywords": "anillos aretes"},
            {**item("Colecciones", "collections", "catalog.collection"), "keywords": "grupos"},
            {**item("Piedras", "deployed_code", "catalog.stone"), "keywords": "esmeralda diamante"},
            {**item("Materiales", "texture", "catalog.material"), "keywords": "oro plata metal"},
        ],
    },
    {
        "title": _("Mi página web"),
        "icon": "web",
        "collapsible": True,
        "items": [
            screen(
                "Textos y fotos",
                "edit_document",
                "visual-editor",
                CONTENT,
                active=web_active("visual-editor", "editor"),
                keywords="editor visual portada inicio banner cambiar texto frase imagen",
            ),
            screen(
                "Mis fotografías",
                "photo_library",
                "cms-media",
                CONTENT,
                keywords="biblioteca de fotos imágenes galería",
            ),
            screen(
                "Menús de la página",
                "menu",
                "visual-editor",
                CONTENT,
                link=format_lazy("{}?document=menu:main", reverse_lazy("visual-editor")),
                active=web_active("visual-editor", "menus"),
                keywords="navegación pie enlaces",
            ),
            screen(
                "Logo y colores",
                "palette",
                "visual-editor",
                CONTENT,
                link=format_lazy("{}?document=brand:identity", reverse_lazy("visual-editor")),
                active=web_active("visual-editor", "brand"),
                keywords="identidad de marca letra tipografía",
            ),
            # The home page is edited in the visual editor; its old list stays reachable by URL.
            {
                **item("Páginas", "article", "cms.page"),
                "keywords": "políticas envíos devoluciones contacto preguntas frecuentes",
            },
            screen(
                "Textos por traducir",
                "translate",
                "cms-translations",
                CONTENT,
                active=web_active("cms-translations"),
                keywords="traducciones pendientes inglés idioma",
            ),
            screen(
                "Enlaces que cambiaron",
                "alt_route",
                "cms-redirect-management",
                CONTENT,
                active=web_active("cms-redirect-management"),
                keywords="redirecciones direcciones",
            ),
            screen(
                "Versiones anteriores",
                "history",
                "cms-history",
                lambda request: (
                    request.user.has_perm("cms.view_homepublication")
                    or request.user.has_perm("cms.view_pagerevision")
                ),
                keywords="historial publicaciones restaurar recuperar deshacer",
            ),
        ],
    },
    {
        "title": _("Promociones e informes"),
        "icon": "sell",
        "collapsible": True,
        "items": [
            {
                **item("Cupones", "confirmation_number", "promotions.coupon"),
                "keywords": "promociones descuentos rebajas código",
            },
            screen(
                "Informes",
                "bar_chart",
                "panel-reports",
                permission("orders.view_order"),
                keywords="ventas estadísticas mes reporte",
            ),
        ],
    },
    {
        "title": _("Configuración"),
        "icon": "settings",
        "collapsible": True,
        "items": [
            {
                **item("Datos de la tienda", "storefront", "core.sitesettings"),
                "keywords": "whatsapp correo envíos redes datos del sitio teléfono",
            },
            {
                **item("Personas con acceso", "badge", "accounts.user"),
                "keywords": "equipo usuarios roles permisos contraseña",
            },
            {
                **item("Quién cambió qué", "manage_search", "audit.auditlog"),
                "keywords": "auditoría historial actividad cambios",
            },
            screen(
                "Avisos de pedidos",
                "notifications",
                "admin-notifications",
                permission("orders.view_order"),
                keywords="notificaciones campana",
            ),
        ],
    },
    {
        "items": [
            screen("Ayuda", "help", "admin-guide", is_staff, keywords="guía de uso manual tutorial")
        ]
    },
    {
        "title": _("Herramientas técnicas"),
        "icon": "build",
        "collapsible": True,
        "items": [
            {**item(title, "build", model), "permission": technical_permission(model)}
            for title, model in [
                ("Intentos de acceso", "axes.accessattempt"),
                ("Fallos de acceso", "axes.accessfailurelog"),
                ("Accesos", "axes.accesslog"),
                ("Intentos de pago", "payments.paymentattempt"),
                ("Eventos de pago", "payments.paymentevent"),
                ("Entregas de notificaciones", "notifications.notificationdelivery"),
                ("Publicaciones del inicio", "cms.homepublication"),
                ("Revisiones de páginas", "cms.pagerevision"),
                ("Cambios de estado", "inventory.piecestatuschange"),
                ("Reservas de piezas", "inventory.piecereservation"),
                ("Imágenes de piezas", "catalog.pieceimage"),
                ("Dispositivos de verificación (2FA)", "otp_totp.totpdevice"),
                ("Grupos", "auth.group"),
                ("Departamentos", "core.department"),
                ("Municipios", "core.municipality"),
            ]
        ],
    },
]


def navigation(request: HttpRequest) -> list[dict[str, Any]]:
    return [
        group
        for group in NAVIGATION
        if any(entry["permission"](request) for entry in group["items"])
    ]


def logo_light(request: HttpRequest) -> str:
    return static("core/brand/wordmark-wine.webp")


def logo_dark(request: HttpRequest) -> str:
    return static("core/brand/wordmark-gold.webp")


def icon(request: HttpRequest) -> str:
    return static("core/brand/icon-192.png")


def paint_script(request: HttpRequest) -> str:
    """Head script that keeps admin pages from painting before their fonts load."""
    return static("core/admin-paint.js")


def favicon(request: HttpRequest) -> str:
    return static("core/brand/favicon.svg")


class TechnicalAdminMixin:
    """Restrict admin screens without changing domain or role permissions."""

    def has_module_permission(self, request: HttpRequest) -> bool:
        return superuser(request)

    def has_view_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return superuser(request)

    def has_add_permission(self, request: HttpRequest) -> bool:
        return superuser(request) and bool(super().has_add_permission(request))  # type: ignore[misc]

    def has_change_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return superuser(request) and bool(super().has_change_permission(request, obj))  # type: ignore[misc]

    def has_delete_permission(self, request: HttpRequest, obj: Any = None) -> bool:
        return superuser(request) and bool(super().has_delete_permission(request, obj))  # type: ignore[misc]


def configure_technical_admins() -> None:
    # Autodiscovery is complete here; retain each third-party admin's implementation.
    for model, model_admin in list(admin.site._registry.items()):
        if model._meta.label_lower in TECHNICAL_MODELS and not isinstance(
            model_admin, TechnicalAdminMixin
        ):
            restricted = type(
                f"ClientRestricted{type(model_admin).__name__}",
                (TechnicalAdminMixin, type(model_admin)),
                {},
            )
            admin.site.unregister(model)
            admin.site.register(model, restricted)
