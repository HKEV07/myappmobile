# Generated migration manually to add activation_token and token_used to Devis model

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0008_ajouter_fk_comptes_bancaires'),
    ]

    operations = [
        migrations.AddField(
            model_name='devis',
            name='activation_token',
            field=models.CharField(blank=True, max_length=255, null=True, unique=True),
        ),
        migrations.AddField(
            model_name='devis',
            name='token_used',
            field=models.BooleanField(default=False),
        ),
    ]
