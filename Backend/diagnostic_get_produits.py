#!/usr/bin/env python
"""
Script de diagnostic: Vérifier ce que retourne get_produits
"""

import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models.models_tables import GsStock

print("=" * 80)
print("🔍 DIAGNOSTIC - get_produits output")
print("=" * 80)

# Récupérer les produits de LAY (entreprise 191)
produits = GsStock.objects.filter(id_entreprise=191)

print(f"\n📦 Total produits: {produits.count()}")

for produit in produits[:5]:
    print(f"\n📝 Produit: {produit.nom} ({produit.ref})")
    print(f"   id_stock: {produit.id_stock}")
    print(f"   prix_achat_moyen: {produit.prix_achat_moyen}")
    print(f"   prix_vente_moyen: {produit.prix_vente_moyen}")
    print(f"   tva: {produit.tva}")
    print(f"   stock_actuel: {produit.stock_actuel}")

print("\n" + "=" * 80)
