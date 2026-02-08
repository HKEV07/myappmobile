# Generated migration to add cout_reel field

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0001_initial'),  # Ajustez selon votre dernière migration
    ]

    operations = [
        migrations.AddField(
            model_name='gsmouvementsstock',
            name='cout_reel',
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=10, null=True, help_text='Coût réel CUMP pour les sorties'),
        ),
    ]
