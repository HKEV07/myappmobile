from django.db import models
from core.models.models_tables import JournauxComptables, PlanComptable, Entreprises


class JournalComptesDefaut(models.Model):
    """
    Modèle pour stocker les comptes par défaut pour chaque journal comptable.
    Permet de définir quels comptes utiliser par défaut pour chaque journal (BAN, ACH, VEN, etc.)
    """
    id_journal = models.ForeignKey(JournauxComptables, on_delete=models.CASCADE, related_name='comptes_defaut')
    compte_debit = models.ForeignKey(
        PlanComptable, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='journaux_debit'
    )
    compte_credit = models.ForeignKey(
        PlanComptable, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        related_name='journaux_credit'
    )
    entreprise = models.ForeignKey(Entreprises, on_delete=models.CASCADE)
    date_creation = models.DateTimeField(auto_now_add=True)
    date_modification = models.DateTimeField(auto_now=True)

    class Meta:
        managed = True
        db_table = 'journal_comptes_defaut'
        unique_together = ['id_journal', 'entreprise']

    def __str__(self):
        return f"{self.id_journal.code} - Débit: {self.compte_debit.compte_principal if self.compte_debit else 'N/A'} / Crédit: {self.compte_credit.compte_principal if self.compte_credit else 'N/A'}"

    def to_dict(self):
        return {
            'id_journal': self.id_journal.id_journal,
            'journal_code': self.id_journal.code,
            'journal_libelle': self.id_journal.libelle,
            'compte_debit_id': self.compte_debit.id_categorie if self.compte_debit else None,
            'compte_debit_numero': self.compte_debit.compte_principal if self.compte_debit else None,
            'compte_debit_intitule': self.compte_debit.libelle_affiche if self.compte_debit else None,
            'compte_credit_id': self.compte_credit.id_categorie if self.compte_credit else None,
            'compte_credit_numero': self.compte_credit.compte_principal if self.compte_credit else None,
            'compte_credit_intitule': self.compte_credit.libelle_affiche if self.compte_credit else None,
            'entreprise_id': self.entreprise.id,
        }
