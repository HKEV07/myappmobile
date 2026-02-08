"""
Service pour gérer les comptes par défaut des journaux comptables
"""
from Revision.Journaux.models import JournalComptesDefaut, JournauxComptables
from core.models.models_tables import PlanComptable, EcrituresComptables, LignesEcritures
import logging

logger = logging.getLogger(__name__)


def get_comptes_defaut_journal(journal_id, entreprise_id):
    """
    Récupère les comptes par défaut pour un journal
    """
    try:
        config = JournalComptesDefaut.objects.get(
            id_journal_id=journal_id,
            entreprise_id=entreprise_id
        )
        return config.to_dict(), 200
    except JournalComptesDefaut.DoesNotExist:
        return None, 404
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des comptes défaut: {str(e)}")
        return {"error": str(e)}, 500


def get_all_comptes_defaut(entreprise_id):
    """
    Récupère les comptes par défaut pour tous les journaux d'une entreprise
    """
    try:
        configs = JournalComptesDefaut.objects.filter(
            entreprise_id=entreprise_id
        ).select_related('id_journal', 'compte_debit', 'compte_credit')
        
        return [config.to_dict() for config in configs], 200
    except Exception as e:
        logger.error(f"Erreur lors de la récupération des comptes défaut: {str(e)}")
        return {"error": str(e)}, 500


def set_comptes_defaut(journal_id, entreprise_id, compte_debit_id=None, compte_credit_id=None):
    """
    Défini ou met à jour les comptes par défaut pour un journal
    """
    try:
        journal = JournauxComptables.objects.get(id_journal=journal_id)
        
        # Valider les comptes s'ils sont fournis
        compte_debit = None
        compte_credit = None
        
        if compte_debit_id:
            compte_debit = PlanComptable.objects.get(id_categorie=compte_debit_id)
        
        if compte_credit_id:
            compte_credit = PlanComptable.objects.get(id_categorie=compte_credit_id)
        
        # Créer ou mettre à jour la configuration
        config, created = JournalComptesDefaut.objects.update_or_create(
            id_journal_id=journal_id,
            entreprise_id=entreprise_id,
            defaults={
                'compte_debit': compte_debit,
                'compte_credit': compte_credit,
            }
        )
        
        message = "Comptes par défaut créés" if created else "Comptes par défaut mis à jour"
        return {
            "message": message,
            "data": config.to_dict()
        }, 201 if created else 200
        
    except JournauxComptables.DoesNotExist:
        return {"error": "Journal non trouvé"}, 404
    except PlanComptable.DoesNotExist:
        return {"error": "Un ou plusieurs comptes n'existent pas"}, 404
    except Exception as e:
        logger.error(f"Erreur lors de la mise à jour des comptes défaut: {str(e)}")
        return {"error": str(e)}, 500


def delete_comptes_defaut(journal_id, entreprise_id):
    """
    Supprime les comptes par défaut pour un journal
    """
    try:
        config = JournalComptesDefaut.objects.get(
            id_journal_id=journal_id,
            entreprise_id=entreprise_id
        )
        config.delete()
        return {"message": "Comptes par défaut supprimés"}, 200
    except JournalComptesDefaut.DoesNotExist:
        return {"error": "Configuration non trouvée"}, 404
    except Exception as e:
        logger.error(f"Erreur lors de la suppression des comptes défaut: {str(e)}")
        return {"error": str(e)}, 500


def reinitialize_ecritures_for_journal(journal_id, entreprise_id):
    """
    Réinitialise les écritures d'un journal pour utiliser les comptes par défaut configurés
    
    Cette fonction :
    1. Récupère les comptes par défaut du journal
    2. Récupère toutes les écritures du journal
    3. Pour chaque écriture, remplace le compte par le compte par défaut correspondant (débit ou crédit)
    """
    try:
        # Récupérer les comptes par défaut du journal
        config = JournalComptesDefaut.objects.get(
            id_journal_id=journal_id,
            entreprise_id=entreprise_id
        )
        
        # Récupérer toutes les écritures du journal (pas de filtre entreprise_id car ce n'est pas un champ direct)
        ecritures = EcrituresComptables.objects.filter(
            journal_id=journal_id
        )
        
        debit_account = config.compte_debit
        credit_account = config.compte_credit
        
        updated_count = 0
        
        # Réinitialiser chaque écriture
        for ecriture in ecritures:
            # Récupérer les lignes d'écriture (débit/crédit)
            lignes = LignesEcritures.objects.filter(id_ecriture=ecriture.id)
            
            for ligne in lignes:
                # Déterminer si c'est un débit ou crédit basé sur le montant
                if ligne.debit and float(ligne.debit) > 0:
                    # C'est un débit
                    if debit_account:
                        ligne.compte_comptable = debit_account.id_categorie if hasattr(debit_account, 'id_categorie') else debit_account.id
                        ligne.save()
                        updated_count += 1
                elif ligne.credit and float(ligne.credit) > 0:
                    # C'est un crédit
                    if credit_account:
                        ligne.compte_comptable = credit_account.id_categorie if hasattr(credit_account, 'id_categorie') else credit_account.id
                        ligne.save()
                        updated_count += 1
        
        return {
            "message": f"{updated_count} lignes d'écriture réinitialisées avec les comptes par défaut",
            "updated_count": updated_count
        }, 200
        
    except JournalComptesDefaut.DoesNotExist:
        return {"error": "Aucun compte par défaut configuré pour ce journal"}, 404
    except Exception as e:
        logger.error(f"Erreur lors de la réinitialisation des écritures: {str(e)}")
        return {"error": str(e)}, 500
