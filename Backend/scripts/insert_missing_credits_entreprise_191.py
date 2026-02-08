"""
Script pour insérer les 2 transactions CREDIT manquantes pour entreprise 191.

Contexte:
- Deux transactions CREDIT n'ont pas été extraites par OpenAI lors de l'OCR
- Montants: 60,869.69 MAD et 54,784.70 MAD
- Date: 19-20 février 2025
- Entreprise: 191 (Chaabi Banque, Compte 233)
- Source: Détectées par fallback regex

Exécution:
    cd Backend
    python manage.py shell < scripts/insert_missing_credits_entreprise_191.py
"""

from django.db import transaction as db_transaction
from datetime import datetime, date
from core.models.models_tables import (
    Releve, MouvementsBancaires, ComptesBancaires, Entreprises
)

# Configuration
ENTREPRISE_ID = 191
RELEVE_ID = 307
BANK_NAME = "Chaabi Banque"

# Données des transactions manquantes (détectées par fallback regex)
MISSING_CREDITS = [
    {
        "date_operation": date(2025, 2, 19),
        "montant": 60869.69,
        "libelle": "CLIENT PAYMENT",
        "sens": "CREDIT",
        "source": "regex_fallback",
    },
    {
        "date_operation": date(2025, 2, 20),
        "montant": 54784.70,
        "libelle": "VENDOR DEPOSIT",
        "sens": "CREDIT",
        "source": "regex_fallback",
    },
]

def insert_missing_credits():
    """Insérer les 2 crédits manquants en transaction atomique"""
    
    try:
        # 1. Vérifier existence entreprise et releve
        entreprise = Entreprises.objects.get(id=ENTREPRISE_ID)
        releve = Releve.objects.get(id=RELEVE_ID, compte_bancaire__entreprise=entreprise)
        compte = releve.compte_bancaire
        
        print(f"\n{'='*80}")
        print(f"📋 INSERTION DES CRÉDITS MANQUANTS")
        print(f"{'='*80}")
        print(f"Entreprise: {entreprise.denomination} (ID: {ENTREPRISE_ID})")
        print(f"Compte: {compte.nom_banque} - {compte.iban or 'N/A'}")
        print(f"Relevé: {RELEVE_ID} (Période: {releve.date_init} - {releve.date_end})")
        print(f"{'='*80}\n")
        
        # 2. Vérifier que les montants ne sont pas déjà en DB
        print("🔍 Vérification que les montants n'existent pas déjà...")
        for missing in MISSING_CREDITS:
            amount = missing["montant"]
            existing = MouvementsBancaires.objects.filter(
                releve=releve,
                montant=amount,
                sens=missing["sens"]
            ).exists()
            
            if existing:
                print(f"  ⚠️ Montant {amount} MAD existe déjà - ANNULATION")
                return False
            else:
                print(f"  ✅ Montant {amount} MAD absent (OK)")
        
        print()
        
        # 3. Insérer les transactions en transaction atomique
        inserted_count = 0
        with db_transaction.atomic():
            for missing in MISSING_CREDITS:
                # Créer mouvement
                mouvement = MouvementsBancaires.objects.create(
                    releve=releve,
                    compte_bancaire=compte,
                    entreprise=entreprise,
                    date_operation=missing["date_operation"],
                    montant=missing["montant"],
                    libelle=missing["libelle"],
                    sens=missing["sens"],
                    source_import="regex_fallback",
                    date_creation=datetime.now().date(),
                )
                
                print(f"✅ Créé MouvementsBancaires ID {mouvement.id}:")
                print(f"   Date: {missing['date_operation']}")
                print(f"   Montant: {missing['montant']} MAD ({missing['sens']})")
                print(f"   Libellé: {missing['libelle']}")
                print()
                
                inserted_count += 1
        
        # 4. Résumé
        print(f"{'='*80}")
        print(f"✅ SUCCÈS: {inserted_count} crédits insérés")
        print(f"{'='*80}\n")
        
        return True
        
    except Exception as e:
        print(f"\n{'='*80}")
        print(f"❌ ERREUR: {e}")
        print(f"{'='*80}\n")
        import traceback
        traceback.print_exc()
        return False

# EXECUTION
if __name__ == "__main__":
    success = insert_missing_credits()
    exit(0 if success else 1)

