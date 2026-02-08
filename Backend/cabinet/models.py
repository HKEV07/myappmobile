# """
# Modèles Django adaptés à votre structure de base de données
# Réutilise vos tables existantes avec des extensions pour le module Cabinet
# """
from django.db import models
from django.core.validators import EmailValidator
# from Entreprises.models.Entreprises import Entreprises
from Utilisateurs.models.Users import Users

class Cabinet(models.Model):
    """Table cabinets - Nouveaux cabinets comptables"""
    nom = models.CharField(max_length=255, blank=True, null=True)
    email = models.EmailField(unique=True, validators=[EmailValidator()], blank=True, null=True)
    telephone = models.CharField(max_length=20, blank=True, null=True)
    adresse = models.TextField(blank=True, null=True)
    ville = models.CharField(max_length=100, blank=True, null=True)
    code_postal = models.CharField(max_length=10, blank=True, null=True)
    pays = models.CharField(max_length=100, default='Maroc',  blank=True, null=True)
    logo = models.CharField(max_length=500, blank=True, null=True)
    actif = models.BooleanField(default=True,  blank=True, null=True)
    date_creation = models.DateTimeField(auto_now_add=True,  blank=True, null=True)
    date_modification = models.DateTimeField(auto_now=True,  blank=True, null=True)
    
    class Meta:
        db_table = 'cabinets'
        managed = False
        verbose_name = 'Cabinet'
        verbose_name_plural = 'Cabinets'
    
    def __str__(self):
        return self.nom


class DossierClient(models.Model):
    """Table dossiers_clients - Nouvelle table pour gérer les dossiers"""
    IMPOT_CHOICES = [
        ('IS', 'IS'),
        ('IR', 'IR'),
    ]
    
    TVA_CHOICES = [
        ('mensuelle', 'Mensuelle'),
        ('trimestrielle', 'Trimestrielle'),
    ]
    
    cabinet = models.ForeignKey(
        Cabinet,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='dossiers',
        db_column='cabinet_id'
    )
    entreprise = models.ForeignKey(
        'Entreprises.Entreprises',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='dossiers',
        db_column='entreprise_id'
    )
    responsable = models.ForeignKey(
        Users,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        db_column='responsable_id',
        related_name='dossiers_responsable'  # Ajout pour éviter les conflits
    )
    periode = models.CharField(max_length=100, null=True, blank=True)
    exercice_debut = models.DateField(null=True, blank=True)
    exercice_fin = models.DateField(null=True, blank=True)
    type_impot = models.CharField(max_length=10, choices=IMPOT_CHOICES, null=True, blank=True)
    periodicite_tva = models.CharField(max_length=20, choices=TVA_CHOICES, null=True, blank=True)
    date_creation = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    date_modification = models.DateTimeField(auto_now=True, null=True, blank=True)
    
    class Meta:
        db_table = 'dossiers_clients'
        managed = False
        verbose_name = 'Dossier Client'
        verbose_name_plural = 'Dossiers Clients'
        unique_together = ('cabinet', 'entreprise', 'periode')
        ordering = ['-date_creation']
    
    def __str__(self):
        return f"{self.entreprise.nom} - {self.periode}"
