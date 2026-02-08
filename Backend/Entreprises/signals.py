"""
Signaux Django pour l'application Entreprises
Créent automatiquement les journaux comptables par défaut lors de la création d'une entreprise
"""
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.apps import apps

from .models import Entreprises


@receiver(post_save, sender=Entreprises)
def create_default_journals(sender, instance, created, **kwargs):
    """
    Signal: Crée automatiquement les journaux comptables (VEN, ACH, BAN)
    quand une nouvelle entreprise est créée
    
    Args:
        sender: Modèle Entreprises
        instance: L'instance d'entreprise créée/modifiée
        created: Boolean, True si création (False si modification)
        **kwargs: Arguments optionnels du signal
    """
    if not created:
        # On ne crée les journaux que pour les NOUVELLES entreprises
        return
    
    try:
        # Import lazy pour éviter les imports circulaires
        JournauxComptables = apps.get_model('core', 'JournauxComptables')
        
        # Liste des journaux par défaut à créer
        default_journals = [
            {
                'code': 'VTE',
                'libelle': 'Ventes',
                'type_journal': 'Ventes',
            },
            {
                'code': 'ACH',
                'libelle': 'Achats',
                'type_journal': 'Achats',
            },
            {
                'code': 'BAN',
                'libelle': 'Banque',
                'type_journal': 'Banque',
            },
            {
                'code': 'OD',
                'libelle': 'Opérations Divers',
                'type_journal': 'Opérations Divers',
            },
            {
                'code': 'CAI',
                'libelle': 'Caisses',
                'type_journal': 'Caisses',
            },
        ]
        
        # Créer les journaux pour cette entreprise
        for journal_data in default_journals:
            # Vérifier que le journal n'existe pas déjà
            exists = JournauxComptables.objects.filter(
                code=journal_data['code'],
                entreprise_id=instance.id
            ).exists()
            
            if not exists:
                JournauxComptables.objects.create(
                    code=journal_data['code'],
                    libelle=journal_data['libelle'],
                    type_journal=journal_data['type_journal'],
                    entreprise_id=instance.id
                )
        
        print(f"✅ Journaux créés pour entreprise: {instance.nom} (ID={instance.id})")
        
    except Exception as e:
        # Log l'erreur mais ne bloque pas la création d'entreprise
        print(f"⚠️ Erreur lors de la création des journaux pour {instance.nom}: {e}")
