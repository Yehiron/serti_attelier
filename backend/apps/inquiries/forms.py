"""Follow-up of made-to-order requests."""

from typing import TYPE_CHECKING, Any

from django import forms

from apps.catalog.forms import PesosField

from .models import CustomRequest

if TYPE_CHECKING:
    _Form = forms.ModelForm[CustomRequest]
else:
    _Form = forms.ModelForm


class CustomRequestForm(_Form):
    budget_cents = PesosField(label="Presupuesto del cliente", required=False, min_value=1)
    quote_cents = PesosField(label="Valor cotizado", required=False, min_value=1)
    deposit_cents = PesosField(label="Anticipo recibido", required=False, min_value=0)

    class Meta:
        model = CustomRequest
        fields = ("stage", "budget_cents", "quote_cents", "deposit_cents", "due_date", "notes")

    def clean(self) -> dict[str, Any]:
        data = super().clean() or {}
        quote, deposit = data.get("quote_cents"), data.get("deposit_cents")
        if "quote_cents" not in self.errors and quote is None:
            if data.get("stage") in {"quoted", "making", "delivered"}:
                self.add_error("quote_cents", "Escribe el valor cotizado para pasar a esta etapa.")
            elif deposit:
                self.add_error("quote_cents", "Escribe el valor cotizado antes del anticipo.")
        if deposit is not None and quote is not None and deposit > quote:
            self.add_error("deposit_cents", "El anticipo no puede ser mayor que el valor cotizado.")
        return data
