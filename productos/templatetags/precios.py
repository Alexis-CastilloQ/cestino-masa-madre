from django import template

register = template.Library()


@register.filter(name="clp")
def clp(valor):
    """Formatea un número como precio en pesos chilenos: sin decimales,
    con punto como separador de miles. Ej: 3200 -> '3.200'."""
    try:
        entero = int(round(float(valor)))
    except (TypeError, ValueError):
        return valor
    return f"{entero:,}".replace(",", ".")
