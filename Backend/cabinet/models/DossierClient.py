# from django.db import models
# from models import Cabinet
# from Entreprises.models.Entreprises import Entreprise
# from Utilisateurs.models.Users import User

# class DossierClient(models.Model):
#     """Table dossiers_clients - Nouvelle table pour gérer les dossiers"""
#     IMPOT_CHOICES = [
#         ('IS', 'IS'),
#         ('IR', 'IR'),
#     ]
    
#     TVA_CHOICES = [
#         ('mensuelle', 'Mensuelle'),
#         ('trimestrielle', 'Trimestrielle'),
#     ]
    
#     cabinet = models.ForeignKey(
#         Cabinet,
#         on_delete=models.CASCADE,
#         related_name='dossiers',
#         db_column='cabinet_id'
#     )
#     entreprise = models.ForeignKey(
#         Entreprise,
#         on_delete=models.CASCADE,
#         related_name='dossiers',
#         db_column='entreprise_id'
#     )
#     responsable = models.ForeignKey(
#         User,
#         on_delete=models.SET_NULL,
#         null=True,
#         blank=True,
#         db_column='responsable_id'
#     )
#     periode = models.CharField(max_length=100)
#     exercice_debut = models.DateField()
#     exercice_fin = models.DateField()
#     type_impot = models.CharField(max_length=10, choices=IMPOT_CHOICES)
#     periodicite_tva = models.CharField(max_length=20, choices=TVA_CHOICES)
#     date_creation = models.DateTimeField(auto_now_add=True)
#     date_modification = models.DateTimeField(auto_now=True)
    
#     class Meta:
#         db_table = 'dossiers_clients'
#         verbose_name = 'Dossier Client'
#         verbose_name_plural = 'Dossiers Clients'
#         unique_together = ('cabinet', 'entreprise', 'periode')
#         ordering = ['-date_creation']
    
#     def __str__(self):
#         return f"{self.entreprise.nom} - {self.periode}"
