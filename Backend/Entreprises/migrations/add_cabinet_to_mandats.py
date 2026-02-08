"""
Migration manuelle pour ajouter la colonne cabinet_id à mandats_comptables
"""
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('Entreprises', '0001_initial'),  # Adapter si nécessaire
        ('cabinet', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='mandatcomptable',
            name='cabinet',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='mandats',
                to='cabinet.cabinet'
            ),
        ),
    ]
