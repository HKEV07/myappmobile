"""
Service pour créer ou mettre à jour les enregistrements de Banque (ComptesBancaires)
à partir des données extraites par OCR.

Automatise:
- Création du journal bancaire (BAN001, BAN002, etc.)
- Création du compte bancaire (514001, 514002, etc.)
- Matching par IBAN (pas par nom, pour éviter les doublons)
"""
from core.models.models_tables import ComptesBancaires, JournauxComptables, PlanComptable
from Entreprises.models import Entreprises
import logging
import re

logger = logging.getLogger(__name__)


def generate_next_journal_number(entreprise_id: int) -> str:
    """
    Génère le prochain numéro de journal BAN (BAN001, BAN002, etc.)
    
    Args:
        entreprise_id: ID de l'entreprise
    
    Returns:
        str: Code du journal (e.g., "BAN001")
    """
    try:
        # Chercher tous les journaux de cette entreprise commençant par "BAN"
        ban_journals = JournauxComptables.objects.filter(
            entreprise_id=entreprise_id,
            code__istartswith="BAN"
        ).order_by('-code')
        
        if not ban_journals.exists():
            # Aucun journal BAN* trouvé, commencer par BAN001
            return "BAN001"
        
        # Extraire le nombre du dernier journal
        last_code = ban_journals.first().code  # ex: "BAN003"
        match = re.search(r'BAN(\d+)', last_code, re.IGNORECASE)
        
        if match:
            last_num = int(match.group(1))
            next_num = last_num + 1
            return f"BAN{next_num:03d}"  # Format: BAN001, BAN002, etc.
        else:
            return "BAN001"
    
    except Exception as e:
        logger.error(f"❌ Erreur lors de la génération du journal: {e}")
        return "BAN001"


def generate_next_account_number(entreprise_id: int) -> str:
    """
    Génère le prochain numéro de compte bancaire (514001, 514002, etc.)
    
    Args:
        entreprise_id: ID de l'entreprise
    
    Returns:
        str: Numéro du compte (e.g., "514001")
    """
    try:
        # Chercher tous les comptes de cette entreprise commençant par "514"
        bank_accounts = PlanComptable.objects.filter(
            entreprise_id=entreprise_id,
            compte_principal__startswith="514"
        ).order_by('-compte_principal')
        
        if not bank_accounts.exists():
            # Aucun compte 514* trouvé, commencer par 514001
            return "514001"
        
        # Extraire le nombre du dernier compte
        last_account = bank_accounts.first().compte_principal  # ex: "514003"
        match = re.search(r'514(\d+)', last_account)
        
        if match:
            last_num = int(match.group(1))
            next_num = last_num + 1
            return f"514{next_num:03d}"  # Format: 514001, 514002, etc.
        else:
            return "514001"
    
    except Exception as e:
        logger.error(f"❌ Erreur lors de la génération du compte: {e}")
        return "514001"


def create_or_update_bank_from_ocr(bank_name: str, iban: str, entreprise_id: int) -> ComptesBancaires:
    """
    Crée ou met à jour une entrée ComptesBancaires (banque) basée sur les données extraites par OCR.
    
    **Logique:**
    1. Matcher par IBAN (clé unique)
    2. Si IBAN inconnu:
       - Créer un journal BAN001, BAN002, etc.
       - Créer un compte bancaire 514001, 514002, etc.
       - Créer le ComptesBancaires avec ces liens
    3. Si IBAN connu:
       - Retourner le ComptesBancaires existant
       - Mettre à jour le nom si différent
    
    Args:
        bank_name: Nom de la banque extrait par OCR (e.g., "Attijariwafa Bank")
        iban: IBAN extrait par OCR (CLE DE MATCHING)
        entreprise_id: ID de l'entreprise
    
    Returns:
        ComptesBancaires: L'objet banque créé ou mis à jour
    
    Raises:
        Entreprises.DoesNotExist: Si l'entreprise n'existe pas
    """
    try:
        entreprise = Entreprises.objects.get(id=entreprise_id)
    except Entreprises.DoesNotExist:
        logger.error(f"❌ Entreprise {entreprise_id} non trouvée")
        raise
    
    # ✅ MATCHER PAR IBAN (pas par nom!)
    compte_bancaire = ComptesBancaires.objects.filter(iban=iban, entreprise=entreprise).first()
    
    if compte_bancaire:
        # 🔄 Compte existant: mettre à jour le nom si différent
        if compte_bancaire.nom_banque != bank_name:
            logger.info(f"📝 Mise à jour du nom: '{compte_bancaire.nom_banque}' → '{bank_name}'")
            compte_bancaire.nom_banque = bank_name
            compte_bancaire.save(update_fields=["nom_banque", "date_modification"])
        
        logger.info(f"✅ Compte existant utilisé: {compte_bancaire.id} - {bank_name} (IBAN: {iban[:10]}...)")
        return compte_bancaire
    
    # ✨ NOUVEAU COMPTE: Créer journal + compte + ComptesBancaires
    logger.info(f"📝 Création d'un nouveau compte pour IBAN: {iban[:10]}...")
    
    # 1️⃣ Créer le journal BAN001, BAN002, etc.
    journal_code = generate_next_journal_number(entreprise_id)
    journal, journal_created = JournauxComptables.objects.get_or_create(
        code=journal_code,
        entreprise=entreprise,
        defaults={
            "libelle": f"Journal Bancaire - {bank_name}",
            "type_journal": "Banque"
        }
    )
    
    if journal_created:
        logger.info(f"✅ Journal créé: {journal_code} - {bank_name}")
    else:
        logger.info(f"✅ Journal existant utilisé: {journal_code}")
    
    # 2️⃣ Créer le compte 514001, 514002, etc.
    account_number = generate_next_account_number(entreprise_id)
    account, account_created = PlanComptable.objects.get_or_create(
        compte_principal=account_number,
        entreprise=entreprise,
        defaults={
            "libelle_affiche": f"Compte Bancaire {bank_name} ({iban[-4:]})",
            "classe": "5",  # Classe 5 = Comptes de trésorerie
            "affichage_interface": 1
        }
    )
    
    if account_created:
        logger.info(f"✅ Compte bancaire créé: {account_number}")
    else:
        logger.info(f"✅ Compte bancaire existant utilisé: {account_number}")
    
    # 3️⃣ Créer le ComptesBancaires avec les liens
    compte_bancaire = ComptesBancaires.objects.create(
        nom_banque=bank_name,
        iban=iban,
        devise="MAD",
        actif=True,
        entreprise=entreprise,
        journal=journal,
        compte_banque=account
    )
    
    logger.info(
        f"✅ Nouveau compte bancaire créé: {compte_bancaire.id}\n"
        f"   Nom: {bank_name}\n"
        f"   IBAN: {iban}\n"
        f"   Journal: {journal_code}\n"
        f"   Compte: {account_number}\n"
        f"   Entreprise: {entreprise.nom}"
    )
    
    return compte_bancaire
