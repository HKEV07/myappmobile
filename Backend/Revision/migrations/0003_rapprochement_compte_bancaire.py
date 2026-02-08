# Generated manually to add compte_bancaire FK

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('Revision', '0002_rapprochement_initial'),
        ('core', '0008_ajouter_fk_comptes_bancaires'),
    ]

    operations = [
        migrations.AddField(
            model_name='rapprochementbancaire',
            name='compte_bancaire',
            field=models.ForeignKey(blank=True, help_text='Le compte bancaire à rapprocher', null=True, on_delete=django.db.models.deletion.CASCADE, related_name='rapprochements', to='core.comptesbancaires'),
        ),
    ]
