from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("productos", "0001_initial"),
    ]

    operations = [
        migrations.AlterField(
            model_name="pedido",
            name="direccion",
            field=models.CharField(blank=True, max_length=200),
        ),
        migrations.AddField(
            model_name="pedido",
            name="tipo_entrega",
            field=models.CharField(
                choices=[("retiro", "Retiro"), ("despacho", "Despacho")],
                default="retiro",
                max_length=10,
            ),
        ),
        migrations.AddField(
            model_name="pedido",
            name="zona_despacho",
            field=models.CharField(
                blank=True,
                choices=[
                    ("san_miguel", "San Miguel"),
                    ("nunoa", "Ñuñoa"),
                    ("la_reina", "La Reina"),
                ],
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="pedido",
            name="costo_despacho",
            field=models.DecimalField(decimal_places=2, default=0, max_digits=10),
        ),
    ]
