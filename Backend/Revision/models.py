"""
Modèles pour le rapprochement bancaire
"""
from django.db import models
from django.utils import timezone
from Entreprises.models import Entreprises
from core.models.models_tables import MouvementsBancaires, ComptesBancaires
from django.db.models import Case, When, Sum, F, DecimalField
from decimal import Decimal



class RapprochementBancaire(models.Model):
    """Représente une session de rapprochement bancaire"""
    
    STATUS_CHOICES = [
        ('en_cours', 'En cours'),
        ('validee', 'Validée'),
    ]
    
    id = models.AutoField(primary_key=True)
    entreprise = models.ForeignKey(
        Entreprises,
        on_delete=models.CASCADE,
        related_name='rapprochements_bancaires'
    )
    compte_bancaire = models.ForeignKey(
        ComptesBancaires,
        on_delete=models.CASCADE,
        related_name='rapprochements',
        help_text="Le compte bancaire à rapprocher",
        null=True,
        blank=True
    )
    
    # Période du rapprochement
    date_debut = models.DateField(help_text="Date de début de la période")
    date_fin = models.DateField(help_text="Date de fin de la période")
    
    # Soldes
    solde_debut = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        help_text="Solde au début de la période (depuis dernier rapprochement validé)"
    )
    solde_fin_saisi = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Solde figurant sur le relevé bancaire"
    )
    solde_fin_calcule = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        help_text="Solde calculé = solde_debut + total mouvements cochés"
    )
    
    # Écart
    ecart = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        help_text="Différence entre solde relevé et solde calculé"
    )
    
    # Statut
    statut = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='en_cours'
    )
    
    # Comptage des mouvements
    mouvements_rapproches_count = models.IntegerField(default=0)
    mouvements_non_rapproches_count = models.IntegerField(default=0)
    total_mouvements_rapproches = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0,
        help_text="Somme des montants des mouvements rapprochés"
    )
    
    # Timestamps
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)
    date_validation = models.DateTimeField(null=True, blank=True)
    
    # Utilisateur
    utilisateur_creation = models.CharField(max_length=255, null=True, blank=True)
    utilisateur_validation = models.CharField(max_length=255, null=True, blank=True)
    
    class Meta:
        db_table = 'rapprochement_bancaire'
        ordering = ['-date_fin', '-date_creation']
        verbose_name = 'Rapprochement Bancaire'
        verbose_name_plural = 'Rapprochements Bancaires'
        indexes = [
            models.Index(fields=['entreprise', 'date_fin']),
            models.Index(fields=['statut']),
        ]
    
    def __str__(self):
        return f"Rapprochement {self.date_debut} - {self.date_fin} ({self.get_statut_display()})"
    

    def calculer_solde_fin(self):
        """Calcule le solde de fin basé sur les mouvements rapprochés (DEBIT / CREDIT)"""

        total = RapprochementMouvement.objects.filter(
            rapprochement=self,
            rapproché=True
        ).aggregate(
            total=Sum(
                Case(
                    When(type_operation='CREDIT', then=F('montant')),
                    When(type_operation='DEBIT', then=-F('montant')),
                    output_field=DecimalField(max_digits=15, decimal_places=2)
                )
            )
        )['total'] or Decimal('0')

        self.total_mouvements_rapproches = total
        self.solde_fin_calcule = self.solde_debut + total
        self.ecart = (self.solde_fin_saisi or Decimal('0')) - self.solde_fin_calcule
        self.save()

    
    def can_validate(self):
        """Vérifie si le rapprochement peut être validé (écart = 0)"""
        return self.ecart == 0 and self.solde_fin_saisi is not None
    
    def validate(self, user=None):
        """Valide le rapprochement et met à jour tous les compteurs"""
        if not self.can_validate():
            raise ValueError(f"Impossible de valider: écart = {self.ecart}, solde_fin_saisi = {self.solde_fin_saisi}")

        # Recalculer tous les compteurs et soldes
        self.calculer_solde_fin()
        self.mouvements_rapproches_count = RapprochementMouvement.objects.filter(rapprochement=self, rapproché=True).count()
        self.mouvements_non_rapproches_count = RapprochementMouvement.objects.filter(rapprochement=self, rapproché=False).count()
        # total_mouvements_rapproches déjà mis à jour dans calculer_solde_fin

        self.statut = 'validee'
        self.date_validation = timezone.now()
        if user:
            self.utilisateur_validation = str(user)
        self.save()


class RapprochementMouvement(models.Model):
    """Liaison entre un rapprochement et les mouvements bancaires"""
    
    id = models.AutoField(primary_key=True)
    rapprochement = models.ForeignKey(
        RapprochementBancaire,
        on_delete=models.CASCADE,
        related_name='mouvements'
    )
    mouvement = models.ForeignKey(
        MouvementsBancaires,
        on_delete=models.CASCADE,
        related_name='rapprochements'
    )
    
    # État du rapprochement
    rapproché = models.BooleanField(default=False)
    date_rapprochement = models.DateTimeField(null=True, blank=True)
    
    # Dénormalisation pour performance
    montant = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    type_operation = models.CharField(max_length=10, choices=[('DEBIT', 'Débit'), ('CREDIT', 'Crédit')])
    
    class Meta:
        db_table = 'rapprochement_mouvement'
        unique_together = ['rapprochement', 'mouvement']
        indexes = [
            models.Index(fields=['rapprochement', 'rapproché']),
        ]
    
    def __str__(self):
        return f"Mouvement {self.mouvement.id} - Rapprochement {self.rapprochement.id}"
