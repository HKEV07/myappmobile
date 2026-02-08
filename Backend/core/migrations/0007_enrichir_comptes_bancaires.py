# Generated migration for enriching ComptesBancaires model

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0006_reset_comments_lu_status'),
    ]

    operations = [
        # Ajouter les nouveaux champs à ComptesBancaires
        migrations.AddField(
            model_name='comptesbancaires',
            name='devise',
            field=models.CharField(blank=True, default='MAD', max_length=3, null=True),
        ),
        migrations.AddField(
            model_name='comptesbancaires',
            name='actif',
            field=models.BooleanField(default=True),
        ),
        migrations.AddField(
            model_name='comptesbancaires',
            name='date_creation',
            field=models.DateTimeField(auto_now_add=True, blank=True, null=True),
        ),
        migrations.AddField(
            model_name='comptesbancaires',
            name='date_modification',
            field=models.DateTimeField(auto_now=True, blank=True, null=True),
        ),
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
        # Ajouter unique_together constraint
        migrations.AlterUniqueTogether(
            name='comptesbancaires',
            unique_together={('entreprise', 'iban')},
        ),
    ]
