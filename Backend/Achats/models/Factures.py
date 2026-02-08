# from django.db import models
# from Entreprises.models import Entreprises
# from ClientsFournisseurs.models import ClientFournisseur
# from Exercices.models import Exercices


# class Factures(models.Model):
#     entreprise = models.ForeignKey(Entreprises, models.DO_NOTHING, blank=True, null=True)
#     tiers = models.ForeignKey(ClientFournisseur, models.DO_NOTHING, blank=True, null=True)
#     categorie_id = models.IntegerField(blank=True, null=True)
#     exercice = models.ForeignKey(Exercices, models.DO_NOTHING, blank=True, null=True)
#     justificatif_document_id = models.IntegerField(blank=True, null=True)
#     type = models.CharField(max_length=50, blank=True, null=True)
#     montant_ht = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
#     montant_tva = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
#     montant_ttc = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
#     statut = models.CharField(max_length=50, blank=True, null=True)
#     statut_paiement = models.CharField(max_length=50, blank=True, null=True)
#     date_facture = models.DateField(blank=True, null=True)
#     type_facture = models.TextField(blank=True, null=True)  # This field type is a guess.
#     numero_facture = models.CharField(blank=True, null=True)
#     client = models.ForeignKey('Users', models.DO_NOTHING, blank=True, null=True)
#     date_paiement = models.DateField(blank=True, null=True)
#     date_import = models.DateTimeField(blank=True, null=True)
#     document_source = models.CharField(blank=True, null=True)
#     id_journal = models.IntegerField(blank=True, null=True)
#     doc = models.ForeignKey(DocumentsImportes, models.DO_NOTHING, blank=True, null=True)

#     class Meta:
#         managed = True
#         db_table = 'factures'