import re

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Producto, Categoria, Pedido


class RegistroForm(UserCreationForm):
    """Registro de cliente (HU04): pide email y valida que no esté repetido."""

    email = forms.EmailField(
        required=True, label="Correo electrónico", widget=forms.EmailInput(attrs={"class": "form-control"})
    )

    class Meta:
        model = User
        fields = ["username", "email", "password1", "password2"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for nombre_campo in ["username", "password1", "password2"]:
            self.fields[nombre_campo].widget.attrs["class"] = "form-control"

    def clean_email(self):
        email = self.cleaned_data["email"]
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Ya existe una cuenta registrada con ese correo electrónico.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
        return user


class CheckoutForm(forms.Form):
    """Datos de contacto y entrega (HU03). No pide datos de tarjeta: el pago
    se simula, así que no se recolecta ni almacena información financiera."""

    nombre_cliente = forms.CharField(
        max_length=120, label="Nombre completo", widget=forms.TextInput(attrs={"class": "form-control"})
    )
    email_cliente = forms.EmailField(
        required=False,
        label="Correo electrónico (opcional)",
        widget=forms.EmailInput(attrs={"class": "form-control"}),
    )
    telefono = forms.CharField(
        max_length=20, label="Teléfono de contacto", widget=forms.TextInput(attrs={"class": "form-control"})
    )
    tipo_entrega = forms.ChoiceField(
        choices=Pedido.TIPO_ENTREGA_CHOICES,
        widget=forms.RadioSelect,
        initial="retiro",
        label="Forma de entrega",
    )
    zona_despacho = forms.ChoiceField(
        choices=[("", "Selecciona tu comuna")] + Pedido.ZONA_DESPACHO_CHOICES,
        required=False,
        label="Comuna de despacho",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    direccion = forms.CharField(
        max_length=200,
        required=False,
        label="Dirección de despacho",
        widget=forms.TextInput(attrs={"class": "form-control"}),
    )

    def clean_telefono(self):
        telefono = self.cleaned_data["telefono"]
        if not re.fullmatch(r"[0-9+\s-]{6,20}", telefono):
            raise forms.ValidationError("Ingresa un teléfono válido (solo números, espacios, + o -).")
        return telefono

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("tipo_entrega") == "despacho":
            if not cleaned_data.get("zona_despacho"):
                self.add_error("zona_despacho", "Selecciona la comuna para el despacho.")
            if not cleaned_data.get("direccion"):
                self.add_error("direccion", "Ingresa la dirección de despacho.")
        return cleaned_data


class ProductoForm(forms.ModelForm):
    """Alta/edición de productos desde el panel de administración (HU06)."""

    class Meta:
        model = Producto
        fields = ["nombre", "descripcion", "precio", "stock", "categoria", "imagen", "activo"]
        widgets = {
            "descripcion": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_precio(self):
        precio = self.cleaned_data["precio"]
        if precio < 0:
            raise forms.ValidationError("El precio no puede ser negativo.")
        return precio

    def clean_stock(self):
        stock = self.cleaned_data["stock"]
        if stock < 0:
            raise forms.ValidationError("El stock no puede ser negativo.")
        return stock


class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ["nombre"]
