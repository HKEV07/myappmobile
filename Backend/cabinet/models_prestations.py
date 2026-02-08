"""
Modèles pour les prestations du Cabinet
"""
from django.db import models
from django.core.validators import MinValueValidator
from .models import Cabinet


class PrestationCabinet(models.Model):
    """
    Prestations disponibles au niveau du cabinet
    Partagées par tous les utilisateurs/entreprises du cabinet
    """
    cabinet = models.ForeignKey(
        Cabinet,
        on_delete=models.CASCADE,
        related_name='prestations',
        db_column='cabinet_id'
    )
    nom = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    prix = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    duree = models.CharField(max_length=100, blank=True, null=True)  # ex: "1 mois", "Trimestre", "4 heures"
    inclus = models.JSONField(default=list, blank=True)  # Liste des services inclus
    icon = models.CharField(max_length=10, blank=True, null=True)  # emoji ou icône
    actif = models.BooleanField(default=True)
    ordre = models.IntegerField(default=0)  # Pour trier l'affichage
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'prestations_cabinet'
        managed = True
        verbose_name = 'Prestation Cabinet'
        verbose_name_plural = 'Prestations Cabinet'
        unique_together = ('cabinet', 'nom')
        ordering = ['ordre', 'nom']
    
    def __str__(self):
        return f"{self.nom} - {self.prix}€ ({self.cabinet.nom})"


class PrestationEntreprise(models.Model):
    """
    Prestations spécifiques à une entreprise (custom)
    Héritent optionnellement des prestations du cabinet mais peuvent être modifiées
    """
    entreprise = models.ForeignKey(
        'Entreprises.Entreprises',
        on_delete=models.CASCADE,
        related_name='prestations_custom',
        db_column='entreprise_id'
    )
    prestation_cabinet = models.ForeignKey(
        PrestationCabinet,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='utilisations_entreprise',
        db_column='prestation_cabinet_id'
    )
    # Copie des champs pour permettre la customisation
    nom = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True)
    prix = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)]
    )
    duree = models.CharField(max_length=100, blank=True, null=True)
    inclus = models.JSONField(default=list, blank=True)
    icon = models.CharField(max_length=10, blank=True, null=True)
    actif = models.BooleanField(default=True)
    est_custom = models.BooleanField(default=False)  # True si créée depuis 0 par l'entreprise
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'prestations_entreprise'
        managed = True
        verbose_name = 'Prestation Entreprise'
        verbose_name_plural = 'Prestations Entreprise'
        unique_together = ('entreprise', 'nom')
        ordering = ['-date_modification']
    
    def __str__(self):
        return f"{self.nom} - {self.prix}€ ({self.entreprise.nom})"
