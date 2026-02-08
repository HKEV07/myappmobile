from django.db import transaction
from django.utils import timezone
from datetime import datetime
import re
from core.models.models_tables import (
    ComptesBancaires, Releve, MouvementsBancaires, DocumentsImportes, Entreprises, Bank
)
import logging

logger = logging.getLogger(__name__)

from Relives_bancaires.services import (
    generate_ecritures_for_insert_by_mouvement,
    get_provisional_ecriture_by_id,
    insert_ecriture_comptable,
    insert_lignes_ecritures
)
from Relives_bancaires.services.create_or_update_bank import create_or_update_bank_from_ocr
from Relives_bancaires.services.manage_banks import get_or_create_bank_config

def parse_date_str(s):
    """
    Convertit divers formats de date vers un objet date valide.
    Supporte :
    - DD/MM/YYYY, DD/MM/YY
    - DD MM YYYY, DD-MM-YYYY, DD.MM.YYYY
    - YYYY-MM-DD, YYYY/MM/DD
    - Mois en lettres (janv, février, march, etc.)
    - Formats textuels (e.g., "19 février 2025")
    
    Normalise d'abord les séparateurs pour accepter espaces, points, tirets, slashes.
    """
    if not s:
        return None
    
    s = str(s).replace("\xa0", " ").strip()
    
    # Dictionnaire des mois en lettres (français et anglais)
    months_fr = {
        'janv': 1, 'janvier': 1, 'jan': 1,
        'févr': 2, 'février': 2, 'feb': 2, 'february': 2,
        'mars': 3, 'march': 3, 'mar': 3,
        'avr': 4, 'avril': 4, 'apr': 4, 'april': 4,
        'mai': 5, 'may': 5,
        'juin': 6, 'jun': 6, 'june': 6,
        'juil': 7, 'juillet': 7, 'jul': 7, 'july': 7,
        'août': 8, 'aout': 8, 'aug': 8, 'august': 8,
        'sept': 9, 'septembre': 9, 'sep': 9, 'september': 9,
        'oct': 10, 'octobre': 10, 'october': 10,
        'nov': 11, 'novembre': 11, 'november': 11,
        'déc': 12, 'décembre': 12, 'dec': 12, 'december': 12,
    }
    
    # Essayer formats numériques d'abord
    formats_to_try = [
        # DD/MM/YYYY variants
        ("%d/%m/%Y", lambda x: re.sub(r'[\s\.-]+', '/', x)),
        ("%d-%m-%Y", lambda x: x),
        ("%d.%m.%Y", lambda x: x),
        ("%d %m %Y", lambda x: x),
        # Formats 2-digit year
        ("%d/%m/%y", lambda x: re.sub(r'[\s\.-]+', '/', x)),
        ("%d-%m-%y", lambda x: x),
        # YYYY-MM-DD variants
        ("%Y-%m-%d", lambda x: x),
        ("%Y/%m/%d", lambda x: x),
        ("%Y.%m.%d", lambda x: x),
        # European format
        ("%d %m %Y", lambda x: re.sub(r'[\s\.-]+', ' ', x)),
    ]
    
    for fmt, normalizer in formats_to_try:
        try:
            normalized = normalizer(s)
            return datetime.strptime(normalized, fmt).date()
        except (ValueError, AttributeError):
            continue
    
    # Essayer formats avec mois en lettres
    # Pattern: DD-MOIS-YYYY ou DD MOIS YYYY ou MOIS DD, YYYY
    s_lower = s.lower()
    
    # Pattern 1: "19 février 2025" ou "19-février-2025" ou "19/02/2025"
    for month_text, month_num in months_fr.items():
        patterns = [
            rf'(\d{{1,2}})\s+{month_text}\s+(\d{{4}})',  # 19 février 2025
            rf'(\d{{1,2}})[/\-\.]?{month_text}[/\-\.]?(\d{{4}})',  # 19-février-2025
            rf'{month_text}\s+(\d{{1,2}}),?\s+(\d{{4}})',  # février 19, 2025
        ]
        for pattern in patterns:
            match = re.search(pattern, s_lower)
            if match:
                try:
                    groups = match.groups()
                    if 'février' in month_text or month_text in ['février', 'février']:
                        day = int(groups[0])
                        year = int(groups[1])
                    else:
                        day = int(groups[0])
                        year = int(groups[1])
                    
                    # Gérer les années courtes (YY -> YYYY)
                    if year < 100:
                        year = 2000 + year if year < 50 else 1900 + year
                    
                    return datetime(year, month_num, day).date()
                except (ValueError, IndexError):
                    continue
    
    # Si rien ne fonctionne, lever une exception
    raise ValueError(f"Format date invalide: '{s}' - aucun format reconnu")


def inserer_releve_complet(bank_info, transactions, entreprise_id, document_id=None):

    try:
        # Vérifier existence entreprise
        entreprise = Entreprises.objects.filter(id=entreprise_id).first()
        if not entreprise:
            return {"success": False, "error": "Entreprise non trouvée"}

        banque = bank_info.get("banque", "unknown")
        iban = bank_info.get("iban")
        solde_init = bank_info.get("sold_init", 0)
        solde_end = bank_info.get("sold_end", 0)
        
        # ✅ IMPORTANT: Convertir en nombre valide, JAMAIS None!
        if solde_init is None or solde_init == 'null':
            solde_init = 0
        else:
            try:
                solde_init = float(solde_init)
            except (ValueError, TypeError):
                print(f"⚠️ Impossible de convertir solde_init '{solde_init}' en float, utilisant 0")
                solde_init = 0
        
        if solde_end is None or solde_end == 'null':
            solde_end = 0
        else:
            try:
                solde_end = float(solde_end)
            except (ValueError, TypeError):
                print(f"⚠️ Impossible de convertir solde_end '{solde_end}' en float, utilisant 0")
                solde_end = 0
        
        print(f"📋 inserer_releve_complet - Données du relevé:")
        print(f"   Banque: {banque}, IBAN: {iban}")
        print(f"   Solde initial extrait: {solde_init} (type: {type(solde_init).__name__})")
        print(f"   Solde final extrait: {solde_end}")
        print(f"   Bank_info keys: {bank_info.keys()}")

        # 0. 📝 Créer/mettre à jour la Banque dans la table banks
        # ✅ Utilise la nouvelle fonction get_or_create_bank_config
        # - Si IBAN existe: retourne Bank existant
        # - Si IBAN inconnu: crée automatiquement Bank + Journal (BAN01, etc.) + Compte (514001, etc.)
        try:
            bank_config = get_or_create_bank_config(
                iban=iban,
                entreprise_id=entreprise_id,
                bank_name=banque
            )
            logger.info(
                f"✅ Bank config obtenue: {bank_config.id}\n"
                f"   - IBAN: {bank_config.iban}\n"
                f"   - Compte banque: {bank_config.compte_banque.compte_principal if bank_config.compte_banque else 'N/A'}\n"
                f"   - Journal ID: {bank_config.journal_id}"
            )
            bank_record = bank_config
        except Exception as e:
            logger.error(f"⚠️ Erreur lors de la création/récupération de la banque: {e}")
            # Continuer même si la création échoue
            bank_record = None


        # 1. Création ou récupération du compte bancaire (gestion des doublons)
        comptes = ComptesBancaires.objects.filter(iban=iban, entreprise=entreprise)
        if comptes.exists():
            compte_bancaire = comptes.first()
            created = False
            if comptes.count() > 1:
                logger.warning(f"⚠️ Plusieurs ComptesBancaires trouvés pour IBAN={iban} et entreprise={entreprise.id}. Utilisation du premier (id={compte_bancaire.id})")
        else:
            compte_bancaire = ComptesBancaires.objects.create(
                iban=iban,
                entreprise=entreprise,
                nom_banque=banque
            )
            created = True

        if not created and not compte_bancaire.iban and iban:
            compte_bancaire.iban = iban
            compte_bancaire.save(update_fields=["iban"])

        # 2. Normalisation des dates
        dates = [parse_date_str(t["date_operation"]) for t in transactions]
        date_init, date_end = min(dates), max(dates)

        # 3. Détection duplicata
        existing = Releve.objects.filter(
            date_init=date_init,
            date_end=date_end,
            compte_bancaire=compte_bancaire
        ).first()

        if existing:
            return {
                "success": False,
                "duplicate": True,
                "releve_id": existing.id,
                "message": "Relevé déjà existant",
            }

        # 4. Transaction atomique
        with transaction.atomic():

            releve = Releve.objects.create(
                date_init=date_init,
                date_end=date_end,
                solde_init=solde_init,
                solde_end=solde_end,
                document_id=document_id,
                compte_bancaire=compte_bancaire,
                created_at=timezone.now(),
            )
            
            print(f"✅ Releve créé en DB:")
            print(f"   ID: {releve.id}")
            print(f"   Date: {date_init} -> {date_end}")
            print(f"   Solde initial sauvé: {releve.solde_init}")
            print(f"   Compte bancaire: {compte_bancaire.id} ({banque})")

            mouvements_ids = []

            for t in transactions:

                date_op = parse_date_str(t.get("date_operation"))

                m = MouvementsBancaires.objects.create(
                    compte_bancaire=compte_bancaire,
                    date_operation=date_op,
                    montant=t.get("montant"),
                    libelle=t.get("libelle"),
                    sens=t.get("sens"),
                    entreprise_id=entreprise_id,
                    releve=releve,
                    created_at=timezone.now(),
                )
                mouvements_ids.append(m.id)

            # 5. Génération des écritures comptables pour TOUS les mouvements
            for mouvement_id in mouvements_ids:
                try:
                    print(f"\n📝 Traitement mouvement {mouvement_id}...")
                    ecriture_data = get_provisional_ecriture_by_id(mouvement_id)
                    print(f"   Écriture data: {ecriture_data}")
                    
                    insert_ecriture_comptable(ecriture_data)
                    print(f"✅ Écriture comptable insérée pour le mouvement ID: {mouvement_id}")

                    lignes_ecritures = generate_ecritures_for_insert_by_mouvement(mouvement_id)
                    print(f"   Lignes écritures: {lignes_ecritures}")
                    
                    insert_lignes_ecritures(lignes_ecritures)
                    print(f"✅ Lignes écritures insérées pour mouvement {mouvement_id}")
                    
                except Exception as e:
                    import traceback
                    print(f"❌ Erreur lors de l'insertion des écritures pour mouvement {mouvement_id}: {e}")
                    print(f"   Stack: {traceback.format_exc()}")
                    # IMPORTANT: lever l'exception pour que la transaction soit annulée
                    raise
        
        return {
            "success": True,
            "duplicate": False,
            "releve_id": releve.id,
            "mouvements_ids": mouvements_ids
        }

    except Exception as e:
        import traceback
        logger.error(f"❌ Erreur dans inserer_releve_complet: {e}\n{traceback.format_exc()}")
        return {"success": False, "error": str(e)}
