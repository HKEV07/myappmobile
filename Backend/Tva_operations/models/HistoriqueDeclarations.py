from django.db import models

class HistoriqueDeclarations(models.Model):
    tva_declaration_id = models.IntegerField(blank=True, null=True)
    date_action = models.DateTimeField()
    utilisateur_id = models.IntegerField()
    action = models.CharField(max_length=100, blank=True, null=True)
    commentaire = models.TextField(blank=True, null=True)
    periode = models.CharField(max_length=50, blank=True, null=True)
    annee = models.IntegerField(blank=True, null=True)
    regime = models.CharField(max_length=50, blank=True, null=True)
    nom = models.CharField(max_length=250, blank=True, null=True)
    societe_id = models.IntegerField(blank=True, null=True)

    class Meta:
        managed = True
        db_table = 'historique_declarations'