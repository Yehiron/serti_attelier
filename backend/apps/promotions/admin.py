from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, Any, cast

from django import forms
from django.contrib import admin
from django.db.models import Count, QuerySet
from django.http import HttpRequest
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin
from unfold.widgets import UnfoldAdminTextInputWidget

from apps.catalog.forms import PesosField, pesos_text, plain_number
from apps.core.admin_presentation import ClientPresentationMixin, page_links
from apps.core.formatting import format_admin_cop

from .models import Coupon
from .services import delete_coupon, save_coupon

if TYPE_CHECKING:
    BaseCouponForm = forms.ModelForm[Coupon]
else:
    BaseCouponForm = forms.ModelForm


class AmountField(forms.DecimalField):
    """A percentage or pesos, written as people write them: «50.000» is fifty thousand."""

    widget = UnfoldAdminTextInputWidget(attrs={"inputmode": "decimal", "autocomplete": "off"})

    def to_python(self, value: Any) -> Any:
        return super().to_python(plain_number(value))

    def widget_attrs(self, widget: forms.Widget) -> dict[str, Any]:
        return {}


def moment(label: Any) -> forms.DateTimeField:
    """The browser's own date and time picker, instead of two loose text boxes."""
    return forms.DateTimeField(
        label=label,
        required=False,
        widget=UnfoldAdminTextInputWidget(attrs={"type": "datetime-local"}),
    )


class CouponForm(BaseCouponForm):
    starts_at = moment(_("Empieza"))
    ends_at = moment(_("Termina"))
    min_subtotal_cents = PesosField(
        label=_("Compra mínima (COP)"),
        min_value=0,
        required=False,
        widget=UnfoldAdminTextInputWidget(attrs={"inputmode": "decimal", "autocomplete": "off"}),
    )
    amount = AmountField(label=_("Valor (% o pesos)"), min_value=Decimal("0.01"), decimal_places=2)

    class Meta:
        model = Coupon
        fields = (
            "code",
            "kind",
            "amount",
            "starts_at",
            "ends_at",
            "max_uses",
            "max_uses_per_email",
            "min_subtotal_cents",
            "applies_to_sale_items",
            "categories",
            "collections",
            "is_active",
        )

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        for name in ("categories", "collections"):
            if name in self.fields:
                cast(Any, self.fields[name]).empty_label = None
                choices = cast(Any, self.fields[name]).choices
                self.fields[name].widget = forms.CheckboxSelectMultiple(choices=choices)
        for name in ("starts_at", "ends_at"):
            value = getattr(self.instance, name)
            if value:
                self.initial[name] = timezone.localtime(value).strftime("%Y-%m-%dT%H:%M")
        if self.instance.pk:
            self.fields["amount"].initial = (
                self.instance.value
                if self.instance.kind == "percent"
                else pesos_text(Decimal(self.instance.value) / 100)
            )
            self.initial["min_subtotal_cents"] = pesos_text(
                Decimal(self.instance.min_subtotal_cents) / 100
            )

    def clean_min_subtotal_cents(self) -> int:
        # Left empty means «sin mínimo».
        return self.cleaned_data.get("min_subtotal_cents") or 0

    def clean(self) -> dict[str, Any]:
        data = super().clean() or {}
        amount = data.get("amount")
        if amount is not None:
            if data.get("kind") == "percent":
                if amount != int(amount) or not 1 <= amount <= 90:
                    self.add_error("amount", _("Usa un porcentaje entero entre 1 y 90."))
                self.instance.value = int(amount)
            else:
                self.instance.value = int(amount * 100)
        self.instance.code = str(data.get("code", "")).strip().upper()
        data["code"] = self.instance.code
        return data


def describe(coupon: Any) -> None:
    """Plain words for the list: what it gives, when it works and whether it works today."""
    now = timezone.now()
    amount = f"{coupon.value} %" if coupon.kind == "percent" else format_admin_cop(coupon.value)
    coupon.discount_text = f"{amount} de descuento"
    start, end = (
        timezone.localtime(value).strftime("%d/%m/%Y") if value else ""
        for value in (coupon.starts_at, coupon.ends_at)
    )
    coupon.when_text = (
        f"del {start} al {end}"
        if start and end
        else f"desde el {start}"
        if start
        else f"hasta el {end}"
        if end
        else "sin fecha de fin"
    )
    limit = f" de {coupon.max_uses}" if coupon.max_uses else ""
    times = "vez" if coupon.used == 1 and not limit else "veces"
    coupon.uses_text = f"Usado {coupon.used}{limit} {times}" if coupon.used else "Nadie lo ha usado"
    if not coupon.is_active:
        coupon.state_text, coupon.state_tone = "Apagado", ""
    elif coupon.ends_at and coupon.ends_at <= now:
        coupon.state_text, coupon.state_tone = "Ya terminó", "bad"
    elif coupon.max_uses and coupon.used >= coupon.max_uses:
        coupon.state_text, coupon.state_tone = "Se agotó", "bad"
    elif coupon.starts_at and coupon.starts_at > now:
        coupon.state_text, coupon.state_tone = "Aún no empieza", "warn"
    else:
        coupon.state_text, coupon.state_tone = "Funcionando", "ok"


@admin.register(Coupon)
class CouponAdmin(ClientPresentationMixin, ModelAdmin):  # type: ignore[misc]
    form = CouponForm
    list_display = ("code", "kind", "formatted_value", "is_active", "starts_at", "ends_at")
    list_filter = ("kind", "is_active")
    search_fields = ("code",)

    def get_queryset(self, request: HttpRequest) -> QuerySet[Coupon]:
        return super().get_queryset(request).annotate(used=Count("couponredemption"))  # type: ignore[no-any-return]

    def changelist_view(
        self, request: HttpRequest, extra_context: dict[str, Any] | None = None
    ) -> Any:
        response = super().changelist_view(
            request,
            {**(extra_context or {}), "coupon_filter": request.GET.get("is_active__exact", "")},
        )
        context = getattr(response, "context_data", None) or {}
        if changelist := context.get("cl"):
            context["sp_page"] = page_links(changelist)
            for coupon in changelist.result_list:
                describe(coupon)
        return response

    def change_view(
        self,
        request: HttpRequest,
        object_id: str,
        form_url: str = "",
        extra_context: dict[str, Any] | None = None,
    ) -> Any:
        coupon = self.get_object(request, object_id)
        conditions = coupon is not None and bool(
            coupon.max_uses_per_email
            or coupon.min_subtotal_cents
            or coupon.applies_to_sale_items
            or coupon.categories.exists()
            or coupon.collections.exists()
        )
        return super().change_view(
            request,
            object_id,
            form_url,
            {**(extra_context or {}), "coupon_has_conditions": conditions},
        )

    @admin.display(description=_("Valor"))
    def formatted_value(self, obj: Coupon) -> str:
        return f"{obj.value}%" if obj.kind == "percent" else format_admin_cop(obj.value)

    def save_model(self, request: HttpRequest, obj: Coupon, form: Any, change: bool) -> None:
        save_coupon(
            obj,
            request=request,
            relations={name: form.cleaned_data[name] for name in ("categories", "collections")},
        )

    def save_related(self, request: HttpRequest, form: Any, formsets: Any, change: bool) -> None:
        # All fields and M2M relations are persisted by the atomic service above.
        pass

    def delete_model(self, request: HttpRequest, obj: Coupon) -> None:
        delete_coupon(obj, request=request)

    def delete_queryset(self, request: HttpRequest, queryset: QuerySet[Coupon]) -> None:
        for coupon in queryset.order_by("pk"):
            delete_coupon(coupon, request=request)
