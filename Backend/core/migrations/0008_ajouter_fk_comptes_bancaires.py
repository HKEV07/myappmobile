# Generated migration for adding FK to ComptesBancaires model

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0007_enrichir_comptes_bancaires'),
    ]

    operations = [
        # Ajouter les FK journal et compte_banque à ComptesBancaires
        migrations.AddField(
            model_name='comptesbancaires',
            name='journal',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='core.journauxcomptables'),
        ),
        migrations.AddField(
            model_name='comptesbancaires',
            name='compte_banque',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='core.plancomptable'),
        ),
    ]
