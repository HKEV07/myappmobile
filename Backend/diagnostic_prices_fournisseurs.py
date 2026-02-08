#!/usr/bin/env python
"""
Diagnostic: Vérifier la configuration des prix et fournisseurs
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models.models_tables import GsStock, Fournisseurs, GsMouvementsStock
from Facturations.Stock.services.calculate_cump import calculate_cump_for_product

# Test 1: Vérifier les produits et leurs prix
print("\n📦 === DIAGNOSTIC PRIX ET STOCK ===\n")

produits = GsStock.objects.filter(id_entreprise=1).values(
    'id_stock', 'ref', 'nom', 'prix_achat_moyen', 'prix_vente_moyen', 'stock_actuel'
)[:5]

for p in produits:
    print(f"📝 {p['nom']} ({p['ref']}):")
    print(f"   Prix achat (CUMP): {p['prix_achat_moyen']} MAD")
    print(f"   Prix vente moyen: {p['prix_vente_moyen']} MAD")
    print(f"   Stock actuel: {p['stock_actuel']} unités")
    print()

# Test 2: Vérifier les fournisseurs disponibles
print("\n👥 === FOURNISSEURS PAR ENTREPRISE ===\n")

fournisseurs_count = Fournisseurs.objects.filter(entreprise_id=1).count()
print(f"Total fournisseurs (entreprise 1): {fournisseurs_count}")

fournisseurs = Fournisseurs.objects.filter(
    entreprise_id=1
).values('id', 'nom', 'email', 'telephone', 'ville')[:3]

for f in fournisseurs:
    print(f"  • {f['nom']} - {f.get('ville', 'N/A')}")

# Test 3: Vérifier les mouvements récents avec fournisseur
print("\n📊 === MOUVEMENTS STOCK RÉCENTS ===\n")

mouvements = GsMouvementsStock.objects.filter(
    id_entreprise=1,
    type_mouvement='Entrée'
).order_by('-date_mouvement')[:3].values(
    'id_mouvement', 'type_mouvement', 'quantite', 'prix_unitaire', 'fournisseur', 'date_mouvement'
)

for m in mouvements:
    fournisseur = m['fournisseur'] or 'Non spécifié'
    print(f"  {m['type_mouvement']}: {m['quantite']} unités à {m['prix_unitaire']} MAD - Fournisseur: {fournisseur}")
    print(f"    Date: {m['date_mouvement']}")

print("\n✅ Diagnostic complet!")
