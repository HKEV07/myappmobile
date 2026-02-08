#!/usr/bin/env python
"""
Script de nettoyage agressif pour supprimer les comptes bancaires en doublon.
Supprime aussi les références dans les autres tables.
"""
import os
import sys
import django

sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db import connection
from core.models.models_tables import ComptesBancaires, MouvementsBancaires

entreprise_id = 191

print("🧹 NETTOYAGE AGRESSIF DES COMPTES BANCAIRES EN DOUBLON")
print("=" * 60)

# Identifier le bon compte
bon_compte = ComptesBancaires.objects.filter(
    entreprise_id=entreprise_id,
    nom_banque__icontains='Chaabi Banque',
    iban='0537369260'
).first()

if not bon_compte:
    print("❌ Compte Chaabi Banque 0537369260 non trouvé!")
    sys.exit(1)

print(f"\n✅ Bon compte identifié:")
print(f"   ID: {bon_compte.id}")
print(f"   Banque: {bon_compte.nom_banque}")
print(f"   IBAN: {bon_compte.iban}")

# Lister les comptes à supprimer
comptes_a_supprimer = ComptesBancaires.objects.filter(
    entreprise_id=entreprise_id
).exclude(id=bon_compte.id)

print(f"\n🗑️ Comptes à supprimer: {comptes_a_supprimer.count()}")
for compte in comptes_a_supprimer:
    print(f"   - ID {compte.id}: {compte.nom_banque} ({compte.iban})")

# Étape 1: Supprimer les références dans paiements_factures
print("\n1️⃣ Suppression des références dans paiements_factures...")
with connection.cursor() as cursor:
    for compte in comptes_a_supprimer:
        # Trouver les mouvements liés à ce compte
        mouvements = MouvementsBancaires.objects.filter(compte_bancaire_id=compte.id)
        print(f"   Compte {compte.id}: {mouvements.count()} mouvements à traiter")
        
        for mouvement in mouvements:
            # Supprimer les références dans paiements_factures
            cursor.execute(
                "DELETE FROM paiements_factures WHERE mouvement_bancaire_id = %s",
                [mouvement.id]
            )
            deleted = cursor.rowcount
            if deleted > 0:
                print(f"      Suppression de {deleted} paiement(s) lié(s) au mouvement {mouvement.id}")

# Étape 2: Supprimer les mouvements bancaires
print("\n2️⃣ Suppression des mouvements bancaires...")
for compte in comptes_a_supprimer:
    mouvements = MouvementsBancaires.objects.filter(compte_bancaire_id=compte.id)
    count = mouvements.count()
    mouvements.delete()
    print(f"   Compte {compte.id}: {count} mouvement(s) supprimé(s)")

# Étape 3: Supprimer les comptes bancaires
print("\n3️⃣ Suppression des comptes bancaires...")
for compte in comptes_a_supprimer:
    compte_name = f"{compte.nom_banque} ({compte.iban})"
    compte.delete()
    print(f"   ✓ Suppression de {compte_name}")

# Vérification finale
print("\n" + "=" * 60)
print("✅ NETTOYAGE TERMINÉ")
print("=" * 60)

comptes_finaux = ComptesBancaires.objects.filter(entreprise_id=entreprise_id)
print(f"\n📊 Comptes bancaires restants: {comptes_finaux.count()}")
for compte in comptes_finaux:
    mouvements = MouvementsBancaires.objects.filter(compte_bancaire_id=compte.id)
    print(f"   - ID {compte.id}: {compte.nom_banque} ({compte.iban}) - {mouvements.count()} mouvements")

print("\n✅ Vous pouvez maintenant rafraîchir le navigateur!")
