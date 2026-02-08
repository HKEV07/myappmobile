"""
Script de migration: Recalculer tous les CUMP avec la bonne formule

À exécuter via: python manage.py shell < migrate_cump.py
"""

import os
import sys
import django

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Facturations.Stock.services.calculate_cump import recalculate_all_cump
from Entreprises.models import Entreprises

print("=" * 80)
print("🔄 MIGRATION CUMP - Recalcul des Coûts Moyens Pondérés")
print("=" * 80)

# Récupérer toutes les entreprises
entreprises = Entreprises.objects.all()

total_rapport = {
    "produits_traites": 0,
    "produits_erreur": 0,
    "montant_ajuste": 0,
    "entreprises": []
}

for entreprise in entreprises:
    print(f"\n📌 Traitement entreprise: {entreprise.nom} (ID: {entreprise.id})")
    
    rapport = recalculate_all_cump(entreprise.id)
    
    total_rapport["produits_traites"] += rapport["produits_traites"]
    total_rapport["produits_erreur"] += rapport["produits_erreur"]
    total_rapport["montant_ajuste"] += float(rapport.get("montant_ajuste", 0))
    
    total_rapport["entreprises"].append({
        "id": entreprise.id,
        "nom": entreprise.nom,
        "produits": rapport["produits_traites"],
        "erreurs": rapport["produits_erreur"]
    })
    
    print(f"   ✅ {rapport['produits_traites']} produits traités")
    if rapport["produits_erreur"] > 0:
        print(f"   ❌ {rapport['produits_erreur']} erreurs")
        for err in rapport["erreurs"]:
            print(f"      - {err['nom']}: {err['erreur']}")

print("\n" + "=" * 80)
print("📊 RÉSUMÉ FINAL")
print("=" * 80)
print(f"✅ Produits traités: {total_rapport['produits_traites']}")
print(f"❌ Erreurs: {total_rapport['produits_erreur']}")
print(f"💰 Montant ajusté: {total_rapport['montant_ajuste']:.2f} MAD")
print("=" * 80)
