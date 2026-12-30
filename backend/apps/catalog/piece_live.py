"""JSON endpoints behind «Agregar joya»: drafts that save themselves, photos, video and price.

The normal Django form keeps working on its own; these endpoints only make each step immediate.
Rules (permissions, prices, publication, photo state) stay in ``services``.
"""

from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING, Any, cast

from django.contrib import admin
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.storage import default_storage
from django.db import transaction
from django.http import HttpRequest, JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import path, reverse
from django.utils.decorators import method_decorator
from django.utils.text import slugify
from django.views.decorators.http import require_GET, require_POST

from apps.core.exceptions import DomainError
from apps.core.formatting import format_admin_cop

from . import services
from .models import Collection, Material, Piece, PieceVideo, Stone

if TYPE_CHECKING:
    _Base = admin.ModelAdmin[Piece]
else:
    _Base = object

STALE = "Otra persona cambió esta joya mientras la editabas. Recarga la página para ver lo último."


def messages_of(error: Exception) -> list[str]:
    return list(error.messages) if isinstance(error, ValidationError) else [str(error)]


def failure(error: Exception, status: int = 400) -> JsonResponse:
    return JsonResponse({"error": " ".join(messages_of(error))}, status=status)


def is_automatic_slug(slug: str, name: str) -> bool:
    base = (slugify(name or "") or "pieza")[:210]
    return not slug or bool(re.fullmatch(rf"{re.escape(base)}(-\d+)?", slug))


def photo_rows(piece: Piece) -> list[dict[str, Any]]:
    rows = []
    for photo in piece.images.order_by("position", "pk"):
        paths = (
            (photo.renditions or {}).get("webp", {}) if photo.processing_status == "ready" else {}
        )
        near = min(paths, key=lambda size: abs(int(size) - 480)) if paths else None
        rows.append(
            {
                "id": photo.pk,
                "url": default_storage.url(paths[near])
                if near
                else (photo.original.url if photo.original else ""),
                "status": photo.processing_status,
                "is_primary": photo.is_primary,
                "is_hover": photo.is_hover,
                "alt_es": photo.alt_es or "",
                "alt_en": photo.alt_en or "",
            }
        )
    return rows


def video_row(piece: Piece) -> dict[str, Any] | None:
    # modeltranslation adds alt_es and alt_en.
    video: Any = PieceVideo.objects.filter(piece=piece).first()
    if video is None:
        return None
    return {
        "status": video.processing_status,
        "poster": video.poster.url if video.poster else "",
        "alt_es": video.alt_es or "",
        "alt_en": video.alt_en or "",
    }


def live_state(piece: Piece) -> dict[str, Any]:
    piece = Piece.objects.prefetch_related("images").get(pk=piece.pk)
    return {
        "version": piece.updated_at.isoformat() if piece.updated_at else "",
        "photos": photo_rows(piece),
        "video": video_row(piece),
        "missing": services.publication_missing(piece),
        "sku": piece.sku,
        "slug_es": piece.slug_es,
        "slug_en": piece.slug_en,
    }


class PieceLiveMixin(_Base):
    if TYPE_CHECKING:
        has_commercial_permission: Any
        detail_allowed: Any

    def live_urls(self) -> list[Any]:
        views = (
            ("nueva/borrador/", self.live_start, "start"),
            ("<int:pk>/autoguardar/", self.live_autosave, "autosave"),
            ("<int:pk>/estado/", self.live_status, "status"),
            ("<int:pk>/fotos/subir/", self.live_photo_upload, "photo_upload"),
            ("<int:pk>/fotos/estado/", self.live_photo_state, "photo_state"),
            ("<int:pk>/fotos/<int:image>/reemplazar/", self.live_photo_replace, "photo_replace"),
            ("<int:pk>/video/", self.live_video, "video"),
            ("<int:pk>/precio/", self.live_price, "price"),
            ("<int:pk>/vender/", self.live_sell, "sell"),
            ("<int:pk>/vender/deshacer/", self.live_unsell, "unsell"),
        )
        return [
            path(route, self.admin_site.admin_view(view), name=f"catalog_piece_live_{name}")
            for route, view, name in views
        ]

    def live_piece(self, request: HttpRequest, pk: int, *, commercial: bool = False) -> Piece:
        piece = get_object_or_404(Piece, pk=pk)
        allowed = (
            self.has_commercial_permission(request, piece)
            if commercial
            else self.has_change_permission(request, piece)
        )
        if not allowed:
            raise PermissionDenied
        return piece

    # ---- Draft ----

    @method_decorator(require_POST)
    def live_start(self, request: HttpRequest) -> JsonResponse:
        """Create the draft with the first photo or text, never by just opening the page."""
        if not self.has_add_permission(request) or not self.has_change_permission(request):
            raise PermissionDenied
        piece = services.save_piece(
            Piece(name_es="", price_cents=None), actor=request.user, request=request
        )
        return JsonResponse(
            {
                "id": piece.pk,
                "change_url": reverse("admin:catalog_piece_change", args=[piece.pk]),
                **live_state(piece),
            },
            status=201,
        )

    @method_decorator(require_POST)
    def live_autosave(self, request: HttpRequest, pk: int) -> JsonResponse:
        """Save every valid field of a draft and report the others without losing them."""
        with transaction.atomic():
            piece = get_object_or_404(Piece.objects.select_for_update(of=("self",)), pk=pk)
            if not self.has_change_permission(request, piece):
                raise PermissionDenied
            if piece.status != Piece.Status.DRAFT:
                return JsonResponse(
                    {"error": "Esta joya ya no es un borrador. Guarda con el botón."}, status=409
                )
            version = request.POST.get("version", "")
            if version and piece.updated_at and version != piece.updated_at.isoformat():
                return JsonResponse({"error": STALE, "stale": True}, status=409)
            stored = Piece.objects.get(pk=pk)
            data = request.POST.copy()
            form_class = self.get_form(request, piece, change=True)
            for lang in ("es", "en"):
                # The web address follows the name until someone writes one by hand.
                if data.get(f"slug_{lang}") == getattr(stored, f"slug_{lang}") and (
                    is_automatic_slug(
                        getattr(stored, f"slug_{lang}"),
                        getattr(stored, f"name_{lang}") or stored.name_es,
                    )
                ):
                    data[f"slug_{lang}"] = ""
            provisional = re.fullmatch(r"SRT-GEN-\d{4,}", stored.sku) is not None
            if provisional and data.get("sku") == stored.sku and data.get("category"):
                data["sku"] = ""
            form = form_class(data, instance=piece)
            for name in ("name_es", "price_cents"):
                if name in form.fields:
                    form.fields[name].required = False
            form.is_valid()
            errors = {name: [str(e) for e in rows] for name, rows in form.errors.items()}
            for name in form.errors:
                if (
                    name in form.fields
                    and hasattr(stored, name)
                    and name
                    not in (
                        "stones",
                        "materials",
                        "related",
                    )
                ):
                    setattr(piece, name, getattr(stored, name))
            if "__all__" in errors:
                # A rule between fields (for instance offer < price): keep the previous prices.
                piece.price_cents = stored.price_cents
                piece.sale_price_cents = stored.sale_price_cents
            try:
                with transaction.atomic():
                    services.save_piece(piece, actor=request.user, request=request)
                    relations = {
                        name: form.cleaned_data[name]
                        for name in ("stones", "materials", "related")
                        if name in getattr(form, "cleaned_data", {})
                    }
                    services.save_piece_relations(
                        piece, relations, actor=request.user, request=request
                    )
                    self.save_collections(request, piece)
                    services.rename_photo_descriptions(piece, stored.name_es or "")
            except PermissionDenied as exc:
                return failure(exc, 403)
            except ValidationError as exc:
                fields = getattr(exc, "message_dict", {"__all__": exc.messages})
                return JsonResponse({"errors": {**errors, **fields}, "saved": False}, status=400)
        return JsonResponse({"saved": True, "errors": errors, **live_state(piece)})

    @method_decorator(require_GET)
    def live_status(self, request: HttpRequest, pk: int) -> JsonResponse:
        """What the page needs to know while photos and video are being prepared."""
        return JsonResponse(live_state(self.live_piece(request, pk)))

    def save_collections(self, request: HttpRequest, piece: Piece) -> None:
        if request.POST.get("collections_present") != "1":
            return
        ids = {int(pk) for pk in request.POST.getlist("collections") if pk.isdigit()}
        services.set_piece_collections(piece, ids, actor=request.user, request=request)

    # ---- The page ----

    def assistant_context(self, request: HttpRequest, piece: Piece, form: Any) -> dict[str, Any]:
        """Everything «Agregar joya» shows besides the form fields."""
        from apps.core.routes import href
        from apps.inventory.services import can_undo_sale_in_person

        from .forms import pesos_text

        def chosen(name: str) -> set[str]:
            value = form[name].value() if name in form.fields else []
            return {str(getattr(item, "pk", item)) for item in (value or [])}

        def options(rows: Any, selected: set[str]) -> list[dict[str, Any]]:
            return [
                {
                    "id": row.pk,
                    "name": row.name_es or "Joya sin nombre",
                    "color": getattr(row, "color", ""),
                    "selected": str(row.pk) in selected,
                }
                for row in rows
            ]

        collections = (
            set(request.POST.getlist("collections"))
            if request.method == "POST"
            else {str(pk) for pk in piece.collections.values_list("pk", flat=True)}
            if piece.pk
            else set()
        )
        draft = piece.status == Piece.Status.DRAFT
        commercial = bool(self.has_commercial_permission(request, piece if piece.pk else None))
        operations = []
        if piece.pk:
            for name, label, icon in (
                ("hide", "Ocultar de la tienda", "visibility_off"),
                ("unhide", "Volver a publicar", "publish"),
                ("preorder_on", "Ofrecer en preventa", "schedule"),
                ("preorder_off", "Quitar de preventa", "event_available"),
                ("release_cancelled", "Volver a poner a la venta", "restart_alt"),
                ("duplicate", "Duplicar como borrador", "content_copy"),
                ("restore", "Recuperar", "unarchive"),
                ("archive", "Archivar", "archive"),
            ):
                if self.detail_allowed(request, piece.pk, name):
                    operations.append(
                        {
                            "label": label,
                            "icon": icon,
                            "url": reverse(f"admin:catalog_piece_detail_{name}", args=[piece.pk]),
                        }
                    )
        try:
            store = href("piece", "es", piece) if piece.status == Piece.Status.PUBLISHED else ""
        except ValueError:
            store = ""
        placeholder = 987654321
        names = ("autosave", "status", "photo_upload", "photo_state", "video", "sell", "unsell")
        config = {
            "id": piece.pk,
            "status": piece.status,
            "live": bool(piece.pk) or bool(self.has_add_permission(request)),
            "start": reverse("admin:catalog_piece_live_start"),
            "placeholder": str(placeholder),
            "urls": {
                **{
                    name: reverse(f"admin:catalog_piece_live_{name}", args=[placeholder])
                    for name in names
                },
                "photo_replace": reverse(
                    "admin:catalog_piece_live_photo_replace", args=[placeholder, 0]
                ),
                "photo_retry": reverse("admin:catalog_piece_photo_retry", args=[placeholder, 0]),
                "publish": reverse("admin:catalog_piece_detail_publish", args=[placeholder]),
            },
            "list": reverse("admin:catalog_piece_changelist"),
            "add": reverse("admin:catalog_piece_add"),
            "can_publish": commercial and draft,
            "can_delete_photos": request.user.has_perm("catalog.delete_pieceimage"),
            "can_delete_video": request.user.has_perm("catalog.delete_piecevideo"),
            "state": live_state(piece)
            if piece.pk
            else {"photos": [], "video": None, "missing": services.publication_missing(piece)},
        }
        related = Piece.objects.exclude(pk=piece.pk).exclude(status="archived")
        return {
            "is_draft": draft,
            "steps": (
                ("fotos", "Fotografías", "Fotos"),
                ("informacion", "Información", "Datos"),
                ("caracteristicas", "Características", "Detalles"),
                ("precio", "Precio y publicación", "Precio"),
            ),
            "price_readonly": format_admin_cop(piece.price_cents)
            if piece.price_cents
            else "Sin precio",
            "assistant": config,
            "store_link": store,
            "piece_operations": operations,
            "can_sell": commercial
            and bool(piece.pk)
            and piece.status != Piece.Status.ARCHIVED
            and piece.sale_state in (Piece.SaleState.AVAILABLE, Piece.SaleState.PREORDER),
            "can_unsell": commercial and bool(piece.pk) and can_undo_sale_in_person(piece),
            "can_edit_price": "price_cents" in form.fields,
            "price_text": pesos_text(form["price_cents"].value())
            if "price_cents" in form.fields
            else "",
            "sale_price_text": pesos_text(form["sale_price_cents"].value())
            if "sale_price_cents" in form.fields
            else "",
            "choices": {
                "stones": options(Stone.objects.all(), chosen("stones")),
                "materials": options(Material.objects.all(), chosen("materials")),
                "collections": options(Collection.objects.all(), collections),
                "related": options(related.order_by("name_es", "pk"), chosen("related")),
            },
        }

    # ---- Photos and video ----

    @method_decorator(require_POST)
    def live_photo_upload(self, request: HttpRequest, pk: int) -> JsonResponse:
        piece = self.live_piece(request, pk)
        upload = request.FILES.get("photo")
        if upload is None:
            return JsonResponse({"error": "Elige una fotografía."}, status=400)
        errors = services.append_piece_photos(piece, [upload], actor=request.user, request=request)
        if errors:
            return JsonResponse({"error": errors[0]}, status=400)
        return JsonResponse(live_state(piece), status=201)

    @method_decorator(require_POST)
    def live_photo_state(self, request: HttpRequest, pk: int) -> JsonResponse:
        """Receive the complete gallery: order, cover, second photo, descriptions, removals."""
        piece = self.live_piece(request, pk)
        try:
            data = json.loads(request.body)
            rows = data["photos"]
            ids = [row["id"] for row in rows]
            if not isinstance(rows, list) or any(type(pk_) is not int for pk_ in ids):
                raise ValueError
        except (ValueError, TypeError, KeyError):
            return JsonResponse({"error": "No entendimos el cambio."}, status=400)
        try:
            with transaction.atomic():
                Piece.objects.select_for_update(of=("self",)).get(pk=piece.pk)
                current = {photo.pk: photo for photo in piece.images.all()}
                expected = data.get("known")
                if (isinstance(expected, list) and set(expected) != set(current)) or (
                    not set(ids) <= set(current)
                ):
                    return JsonResponse({"error": STALE, **live_state(piece)}, status=409)
                photos = []
                for position, row in enumerate(rows):
                    photo = current[row["id"]]
                    photo.position = position
                    photo.is_primary = row["id"] == data.get("primary")
                    photo.is_hover = row["id"] == data.get("hover")
                    # A photo always needs a description; the jewel's name is the fallback.
                    photo.alt_es = str(row.get("alt_es") or "").strip()[:300] or (
                        piece.name_es or services.DEFAULT_ALT
                    )
                    photo.alt_en = str(row.get("alt_en") or "").strip()[:300] or None
                    photos.append(photo)
                if photos and not any(photo.is_primary for photo in photos):
                    photos[0].is_primary, photos[0].is_hover = True, False
                services.apply_photo_changes(piece, photos, actor=request.user, request=request)
        except (ValidationError, DomainError) as exc:
            return JsonResponse(
                {"error": " ".join(messages_of(exc)), **live_state(piece)}, status=400
            )
        return JsonResponse(live_state(piece))

    @method_decorator(require_POST)
    def live_photo_replace(self, request: HttpRequest, pk: int, image: int) -> JsonResponse:
        piece = self.live_piece(request, pk)
        upload = request.FILES.get("photo")
        if upload is None:
            return JsonResponse({"error": "Elige una fotografía."}, status=400)
        photos = list(piece.images.all())
        target = next((photo for photo in photos if photo.pk == image), None)
        if target is None:
            return JsonResponse({"error": STALE, **live_state(piece)}, status=409)
        target.original = upload
        try:
            services.apply_photo_changes(piece, photos, actor=request.user, request=request)
        except (ValidationError, DomainError) as exc:
            return failure(exc)
        return JsonResponse(live_state(piece))

    @method_decorator(require_POST)
    def live_video(self, request: HttpRequest, pk: int) -> JsonResponse:
        piece = self.live_piece(request, pk)
        video: Any = PieceVideo.objects.filter(piece=piece).first()
        try:
            if request.POST.get("action") == "delete":
                if not request.user.has_perm("catalog.delete_piecevideo"):
                    raise PermissionDenied
                if video:
                    services.delete_catalog_object(video, actor=request.user, request=request)
            else:
                video = video or PieceVideo(piece=piece)
                if request.FILES.get("video"):
                    video.original = request.FILES["video"]
                video.alt_es = (
                    request.POST.get("alt_es", "").strip()[:300]
                    or video.alt_es
                    or piece.name_es
                    or "Video de la joya"
                )
                services.save_piece_video(video)
        except (ValidationError, DomainError) as exc:
            return failure(exc)
        return JsonResponse(live_state(piece))

    # ---- Quick commercial actions ----

    @method_decorator(require_POST)
    def live_price(self, request: HttpRequest, pk: int) -> JsonResponse:
        from .forms import PesosField

        piece = self.live_piece(request, pk)
        if not request.user.has_perm("catalog.change_piece_price"):
            raise PermissionDenied
        errors: dict[str, list[str]] = {}
        values: dict[str, int | None] = {}
        for name, required in (("price_cents", True), ("sale_price_cents", False)):
            try:
                values[name] = PesosField(min_value=1, required=required).clean(
                    request.POST.get(name, "")
                )
            except ValidationError as exc:
                errors[name] = list(exc.messages)
        price, offer = values.get("price_cents"), values.get("sale_price_cents")
        if price and offer and offer >= price:
            errors["sale_price_cents"] = ["El precio rebajado debe ser menor que el precio normal."]
        if errors:
            return JsonResponse({"errors": errors}, status=400)
        with transaction.atomic():
            piece = Piece.objects.select_for_update(of=("self",)).get(pk=pk)
            piece.price_cents, piece.sale_price_cents = price, offer
            services.save_piece(piece, actor=request.user, request=request)
        return JsonResponse(
            {
                "price": format_admin_cop(cast(int, price)),
                "sale_price": format_admin_cop(offer) if offer else "",
            }
        )

    @method_decorator(require_POST)
    def live_sell(self, request: HttpRequest, pk: int) -> JsonResponse:
        from apps.inventory.services import sell_in_person

        piece = self.live_piece(request, pk, commercial=True)
        try:
            sell_in_person(piece.pk, actor=request.user, note=request.POST.get("note", ""))
        except (ValidationError, DomainError) as exc:
            return failure(exc, 409)
        return JsonResponse({"sale_state": "sold", "can_undo": True})

    @method_decorator(require_POST)
    def live_unsell(self, request: HttpRequest, pk: int) -> JsonResponse:
        from apps.inventory.services import undo_sale_in_person

        piece = self.live_piece(request, pk, commercial=True)
        try:
            undo_sale_in_person(piece.pk, actor=request.user)
        except (ValidationError, DomainError) as exc:
            return failure(exc, 409)
        return JsonResponse({"sale_state": "available"})
