from django.db import models
from core.models.models_tables import Factures
class TvaOperations(models.Model):
    facture = models.ForeignKey(Factures, models.DO_NOTHING, blank=True, null=True)
    societe_id = models.IntegerField(null=True,blank=True)
    type_op = models.CharField(max_length=50, blank=True, null=True)
    montant_ht = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    tva = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    taux = models.DecimalField(max_digits=5, decimal_places=2, blank=True, null=True)
    compte_comptable = models.IntegerField(blank=True, null=True)
    date_op = models.DateField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'tva_operations'