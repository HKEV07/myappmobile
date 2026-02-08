from django.db import models

class TvaDeclarationLignes(models.Model):
    tva_declaration = models.ForeignKey('TvaDeclarations', models.DO_NOTHING)
    type_op = models.CharField(max_length=20)
    taux = models.DecimalField(max_digits=5, decimal_places=2)
    total_ht = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    total_tva = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'tva_declaration_lignes'