# from datetime import timezone
from django.db import models
from Entreprises.models import Entreprises
from django.utils import timezone

# class TvaDeclarations(models.Model):
#     societe = models.ForeignKey(Entreprises, models.DO_NOTHING, blank=True, null=True)
#     periode = models.CharField(max_length=2)
#     annee = models.IntegerField()
#     total_ht_collecte = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
#     total_tva_collecte = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
#     total_ht_deductible = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
#     total_tva_deductible = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
#     tva_due = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
#     locked = models.BooleanField(blank=True, null=True)
#     date_creation = models.DateField(blank=True, null=True)

#     class Meta:
#         managed = True
#         db_table = 'tva_declarations'

class TvaDeclarations(models.Model):
    """Table tva_declarations - Lecture seule"""
    societe_id = models.IntegerField(null=True,       # 👈 IMPORTANT
    blank=True)
    periode = models.CharField(max_length=10, default="01")           # valeur par défaut pour la période
    annee = models.IntegerField(default=2025)                          # valeur par défaut pour l'année
    total_ht_collecte = models.DecimalField(max_digits=15, decimal_places=2, default=0.0)
    total_tva_collecte = models.DecimalField(max_digits=15, decimal_places=2, default=0.0)
    total_ht_deductible = models.DecimalField(max_digits=15, decimal_places=2, default=0.0)
    total_tva_deductible = models.DecimalField(max_digits=15, decimal_places=2, default=0.0)
    tva_due = models.DecimalField(max_digits=15, decimal_places=2, default=0.0)
    locked = models.BooleanField(default=False)
    date_creation = models.DateTimeField(default=timezone.now)
    
    class Meta:
        db_table = 'tva_declarations'
        managed = True  # Django ne gère pas cette table
        # verbose_name = 'Déclaration TVA'
        # verbose_name_plural = 'Déclarations TVA'
