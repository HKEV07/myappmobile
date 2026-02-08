# Generated migration for RapprochementBancaire models

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = False

    dependencies = [
        ('Revision', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='RapprochementBancaire',
            fields=[
                ('id', models.AutoField(primary_key=True, serialize=False)),
                ('date_debut', models.DateField(help_text='Date de début de la période')),
                ('date_fin', models.DateField(help_text='Date de fin de la période')),
                ('solde_debut', models.DecimalField(decimal_places=2, default=0, help_text='Solde au début de la période (depuis dernier rapprochement validé)', max_digits=15)),
                ('solde_fin_saisi', models.DecimalField(blank=True, decimal_places=2, help_text='Solde figurant sur le relevé bancaire', max_digits=15, null=True)),
                ('solde_fin_calcule', models.DecimalField(decimal_places=2, default=0, help_text='Solde calculé = solde_debut + total mouvements cochés', max_digits=15)),
                ('ecart', models.DecimalField(decimal_places=2, default=0, help_text='Différence entre solde relevé et solde calculé', max_digits=15)),
                ('statut', models.CharField(choices=[('en_cours', 'En cours'), ('validee', 'Validée')], default='en_cours', max_length=20)),
                ('mouvements_rapproches_count', models.IntegerField(default=0)),
                ('mouvements_non_rapproches_count', models.IntegerField(default=0)),
                ('total_mouvements_rapproches', models.DecimalField(decimal_places=2, default=0, help_text='Somme des montants des mouvements rapprochés', max_digits=15)),
                ('date_creation', models.DateTimeField(auto_now_add=True)),
                ('date_modification', models.DateTimeField(auto_now=True)),
                ('date_validation', models.DateTimeField(blank=True, null=True)),
                ('utilisateur_creation', models.CharField(blank=True, max_length=255, null=True)),
                ('utilisateur_validation', models.CharField(blank=True, max_length=255, null=True)),
                ('entreprise', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='rapprochements_bancaires', to='Entreprises.entreprises')),
            ],
            options={
                'verbose_name': 'Rapprochement Bancaire',
                'verbose_name_plural': 'Rapprochements Bancaires',
                'db_table': 'rapprochement_bancaire',
                'ordering': ['-date_fin', '-date_creation'],
            },
        ),
        migrations.CreateModel(
            name='RapprochementMouvement',
            fields=[
                ('id', models.AutoField(primary_key=True, serialize=False)),
                ('rapproché', models.BooleanField(default=False)),
                ('date_rapprochement', models.DateTimeField(blank=True, null=True)),
                ('montant', models.DecimalField(decimal_places=2, default=0, max_digits=15)),
                ('type_operation', models.CharField(choices=[('DEBIT', 'Débit'), ('CREDIT', 'Crédit')], max_length=10)),
                ('mouvement', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='rapprochements', to='core.mouvementsbancaires')),
                ('rapprochement', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='mouvements', to='Revision.rapprochementbancaire')),
            ],
            options={
                'db_table': 'rapprochement_mouvement',
                'unique_together': {('rapprochement', 'mouvement')},
            },
        ),
        migrations.AddIndex(
            model_name='rapprochementbancaire',
            index=models.Index(fields=['entreprise', 'date_fin'], name='rapprocheme_entrepri_idx'),
        ),
        migrations.AddIndex(
            model_name='rapprochementbancaire',
            index=models.Index(fields=['statut'], name='rapprocheme_statut_idx'),
        ),
        migrations.AddIndex(
            model_name='rapprochementmouvement',
            index=models.Index(fields=['rapprochement', 'rapproché'], name='rapprocheme_rapproch_idx'),
        ),
    ]
