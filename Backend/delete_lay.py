#!/usr/bin/env python
"""
Script de suppression complète du compte LAY (entreprise_id=191)
Supprime tous les comptes bancaires, mouvements, et rapprochements associés.
"""
import os
import sys
import django

sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db import connection
from core.models.models_tables import ComptesBancaires, MouvementsBancaires
from Revision.models import RapprochementBancaire, RapprochementMouvement

entreprise_id = 191

print("🗑️ SUPPRESSION COMPLÈTE DU COMPTE LAY (191)")
print("=" * 60)

# Étape 1: Supprimer les références dans paiements_factures
print("\n1️⃣ Suppression des références dans paiements_factures...")
mouvements_lay = MouvementsBancaires.objects.filter(entreprise_id=entreprise_id)
with connection.cursor() as cursor:
    for mouvement in mouvements_lay:
        cursor.execute(
            "DELETE FROM paiements_factures WHERE mouvement_bancaire_id = %s",
            [mouvement.id]
        )
        deleted = cursor.rowcount
        if deleted > 0:
            print(f"   ✓ Suppression de {deleted} paiement(s) lié(s) au mouvement {mouvement.id}")

# Étape 2: Supprimer les mouvements rapprochement
print("\n2️⃣ Suppression des mouvements de rapprochement...")
rapprochements_lay = RapprochementBancaire.objects.filter(entreprise_id=entreprise_id)
print(f"   {rapprochements_lay.count()} rapprochement(s) à traiter")

for rapprochement in rapprochements_lay:
    mouvements_rap = RapprochementMouvement.objects.filter(rapprochement=rapprochement)
    count = mouvements_rap.count()
    mouvements_rap.delete()
    print(f"   ✓ Suppression de {count} mouvement(s) de rapprochement")

# Étape 3: Supprimer les rapprochements
print("\n3️⃣ Suppression des rapprochements bancaires...")
count = rapprochements_lay.count()
rapprochements_lay.delete()
print(f"   ✓ Suppression de {count} rapprochement(s)")

# Étape 4: Supprimer les mouvements bancaires
print("\n4️⃣ Suppression des mouvements bancaires...")
mouvements_lay = MouvementsBancaires.objects.filter(entreprise_id=entreprise_id)
count = mouvements_lay.count()
mouvements_lay.delete()
print(f"   ✓ Suppression de {count} mouvement(s)")

# Étape 5: Supprimer les comptes bancaires
print("\n5️⃣ Suppression des comptes bancaires...")
comptes_lay = ComptesBancaires.objects.filter(entreprise_id=entreprise_id)
for compte in comptes_lay:
    print(f"   ✓ Suppression de {compte.nom_banque} ({compte.iban})")
comptes_lay.delete()

# Vérification finale
print("\n" + "=" * 60)
print("✅ SUPPRESSION COMPLÈTE TERMINÉE")
print("=" * 60)

print(f"\n📊 État final pour LAY (191):")
print(f"   Comptes bancaires: {ComptesBancaires.objects.filter(entreprise_id=entreprise_id).count()}")
print(f"   Mouvements bancaires: {MouvementsBancaires.objects.filter(entreprise_id=entreprise_id).count()}")
print(f"   Rapprochements: {RapprochementBancaire.objects.filter(entreprise_id=entreprise_id).count()}")

print("\n✅ Tu peux maintenant créer un nouveau compte!")
