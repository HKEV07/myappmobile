from django.db import models


class AmortissementsPrevisionnels(models.Model):
    immobilisation = models.ForeignKey('Immobilisations', models.DO_NOTHING, blank=True, null=True)
    date_echeance = models.DateField(blank=True, null=True)
    montant = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    cumule = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    valeur_nette = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    exercice = models.ForeignKey('Exercices', models.DO_NOTHING, blank=True, null=True)
    statut = models.CharField(max_length=50, blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'amortissements_previsionnels'
