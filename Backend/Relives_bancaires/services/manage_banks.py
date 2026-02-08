"""
Service pour gérer les banques (ComptesBancaires): création automatique si IBAN inconnu
"""
from django.db import transaction
from core.models.models_tables import ComptesBancaires, JournauxComptables, PlanComptable, Entreprises
from Relives_bancaires.services.find_next_journal import find_next_journal_numero
from Relives_bancaires.services.find_next_compte import find_next_compte_numero
import logging

logger = logging.getLogger(__name__)


def get_or_create_bank_config(iban, entreprise_id, bank_name=None):
    """
    Récupère ou crée automatiquement la configuration banque (ComptesBancaires).
    
    Si l'IBAN est connu:
        - Retourne la config existante
    
    Si l'IBAN est inconnu:
        - Crée un journal BAN01, BAN02, etc.
        - Crée un compte 514001, 514002, etc.
        - Crée le ComptesBancaires avec ces liens
    
    Args:
        iban: IBAN de la banque
        entreprise_id: ID de l'entreprise
        bank_name: Nom de la banque (optionnel)
    
    Returns:
        ComptesBancaires: L'objet ComptesBancaires configuré
    """
    
    # 1. Vérifier si l'IBAN existe déjà
    try:
        compte = ComptesBancaires.objects.filter(iban=iban, entreprise_id=entreprise_id).first()
        if compte:
            logger.info(f"✅ Compte bancaire trouvé pour IBAN {iban}: {compte.id}")
            return compte
    except:
        pass
    
    # 2. IBAN INCONNU → Créer automatiquement
    logger.info(f"📍 IBAN {iban} inconnu → Création auto de la config bancaire")
    
    try:
        with transaction.atomic():
            # 2a. Créer le journal bancaire (BAN01, BAN02, etc.)
            prochain_journal_code = find_next_journal_numero("BAN", entreprise_id)
            
            journal = JournauxComptables.objects.create(
                code=prochain_journal_code,
                libelle=f"Journal bancaire {prochain_journal_code} ({bank_name or 'N/A'})",
                type_journal="Banque",
                entreprise_id=entreprise_id
            )
            logger.info(f"✅ Journal créé: {prochain_journal_code}")
            
            # 2b. Créer le compte bancaire (514001, 514002, etc.)
            prochain_compte_numero = find_next_compte_numero(5, entreprise_id)
            
            # Créer d'abord dans PlanComptable
            compte_plan = PlanComptable.objects.create(
                compte_principal=prochain_compte_numero,
                libelle_affiche=f"Compte bancaire {prochain_journal_code}",
                classe="5",
                entreprise_id=entreprise_id
            )
            logger.info(f"✅ Compte créé en PlanComptable: {prochain_compte_numero}")
            
            # 2c. Créer le ComptesBancaires avec tous les champs enrichis
            compte = ComptesBancaires.objects.create(
                iban=iban,
                nom_banque=bank_name or f"Banque {prochain_journal_code}",
                devise="MAD",
                actif=True,
                entreprise_id=entreprise_id,
                journal=journal,  # FK vers JournauxComptables
                compte_banque=compte_plan  # FK vers PlanComptable
            )
            logger.info(f"✅ Compte bancaire créé: {compte.id}")
            
            return compte
            
    except Exception as e:
        logger.error(f"❌ Erreur création compte: {e}")
        raise


def create_journal(code, libelle, type_journal, entreprise_id):
    """
    Crée un journal comptable.
    """
    try:
        journal = JournauxComptables.objects.create(
            code=code,
            libelle=libelle,
            type_journal=type_journal,
            entreprise_id=entreprise_id
        )
        logger.info(f"✅ Journal créé: {code}")
        return journal
    except Exception as e:
        logger.error(f"❌ Erreur create_journal: {e}")
        raise


def create_compte(numero, libelle, classe, entreprise_id):
    """
    Crée un compte dans le plan comptable.
    """
    try:
        compte = PlanComptable.objects.create(
            compte_principal=numero,
            libelle_affiche=libelle,
            classe=str(classe),
            entreprise_id=entreprise_id
        )
        logger.info(f"✅ Compte créé: {numero}")
        return compte
    except Exception as e:
        logger.error(f"❌ Erreur create_compte: {e}")
        raise
