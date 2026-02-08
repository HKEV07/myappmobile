# Generated migration for PrestationCabinet and PrestationEntreprise models

from django.db import migrations, models
import django.db.models.deletion
import django.core.validators


class Migration(migrations.Migration):

    dependencies = [
        ('cabinet', '0001_initial'),
        ('Entreprises', '__first__'),
    ]

    operations = [
        migrations.CreateModel(
            name='PrestationCabinet',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nom', models.CharField(max_length=255)),
                ('description', models.TextField(blank=True, null=True)),
                ('prix', models.DecimalField(decimal_places=2, max_digits=10, validators=[django.core.validators.MinValueValidator(0)])),
                ('duree', models.CharField(blank=True, max_length=100, null=True)),
                ('inclus', models.JSONField(blank=True, default=list)),
                ('icon', models.CharField(blank=True, max_length=10, null=True)),
                ('actif', models.BooleanField(default=True)),
                ('ordre', models.IntegerField(default=0)),
                ('date_creation', models.DateTimeField(auto_now_add=True)),
                ('date_modification', models.DateTimeField(auto_now=True)),
                ('cabinet', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='prestations', to='cabinet.cabinet')),
            ],
            options={
                'verbose_name': 'Prestation Cabinet',
                'verbose_name_plural': 'Prestations Cabinet',
                'db_table': 'prestations_cabinet',
                'managed': True,
                'ordering': ['ordre', 'nom'],
            },
        ),
        migrations.CreateModel(
            name='PrestationEntreprise',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nom', models.CharField(max_length=255)),
                ('description', models.TextField(blank=True, null=True)),
                ('prix', models.DecimalField(decimal_places=2, max_digits=10, validators=[django.core.validators.MinValueValidator(0)])),
                ('duree', models.CharField(blank=True, max_length=100, null=True)),
                ('inclus', models.JSONField(blank=True, default=list)),
                ('icon', models.CharField(blank=True, max_length=10, null=True)),
                ('actif', models.BooleanField(default=True)),
                ('est_custom', models.BooleanField(default=False)),
                ('date_creation', models.DateTimeField(auto_now_add=True)),
                ('date_modification', models.DateTimeField(auto_now=True)),
                ('entreprise', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='prestations_custom', to='Entreprises.entreprises')),
                ('prestation_cabinet', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='utilisations_entreprise', to='cabinet.prestationcabinet')),
            ],
            options={
                'verbose_name': 'Prestation Entreprise',
                'verbose_name_plural': 'Prestations Entreprise',
                'db_table': 'prestations_entreprise',
                'managed': True,
                'ordering': ['-date_modification'],
            },
        ),
        migrations.AddConstraint(
            model_name='prestationcabinet',
            constraint=models.UniqueConstraint(fields=('cabinet', 'nom'), name='prestationcabinet_cabinet_nom_unique'),
        ),
        migrations.AddConstraint(
            model_name='prestationentreprise',
            constraint=models.UniqueConstraint(fields=('entreprise', 'nom'), name='prestationentreprise_entreprise_nom_unique'),
        ),
    ]
