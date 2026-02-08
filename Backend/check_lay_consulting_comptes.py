#!/usr/bin/env python
"""
Vérifier et créer un compte bancaire pour LAY CONSULTING
"""
import os
import sys
import django

sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Entreprises.models.Entreprises import Entreprises
from Relives_bancaires.models.ComptesBancaires import ComptesBancaires
from core.models.models_tables import JournauxComptables, PlanComptable

print("=" * 70)
print("🔍 VÉRIFICATION COMPTES BANCAIRES LAY CONSULTING")
print("=" * 70)

# Trouver LAY CONSULTING
try:
    ent = Entreprises.objects.get(nom__icontains='LAY CONSULTING')
    print(f"\n✓ Entreprise trouvée: {ent.nom} (ID={ent.id})")
except Entreprises.DoesNotExist:
    print("\n❌ Entreprise LAY CONSULTING non trouvée")
    sys.exit(1)

# Vérifier les comptes bancaires
comptes = ComptesBancaires.objects.filter(entreprise_id=ent.id)
print(f"\n📊 Comptes bancaires trouvés: {comptes.count()}")

if comptes.count() == 0:
    print("\n⚠️ AUCUN COMPTE! Création d'un compte bancaire par défaut...")
    
    try:
        # Créer un compte bancaire simple
        compte = ComptesBancaires.objects.create(
            entreprise_id=ent.id,
            nom_banque="Banque Chaabi",
            numero_compte="1234567890",
            type_compte="courant",
            devise="MAD"
        )
        print(f"   ✓ Compte créé: {compte.nom_banque} (ID={compte.id})")
        print(f"      - Numéro: {compte.numero_compte}")
        print(f"      - Type: {compte.type_compte}")
        
    except Exception as e:
        print(f"   ❌ Erreur création compte: {str(e)[:100]}")
        sys.exit(1)
else:
    print("\nComptes existants:")
    for c in comptes:
        print(f"   • {c.nom_banque:30s} ({c.numero_compte})")

print("\n" + "=" * 70)
