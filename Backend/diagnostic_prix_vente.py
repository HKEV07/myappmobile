#!/usr/bin/env python
"""
Script de diagnostic: Pourquoi le prix de vente est à 0 pour SOURIS?
"""

import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models.models_tables import GsStock, GsMouvementsStock
from decimal import Decimal

print("=" * 80)
print("🔍 DIAGNOSTIC - Produit SOURIS")
print("=" * 80)

# Trouver le produit SOURIS
produits = GsStock.objects.filter(nom='SOURIS')

if not produits.exists():
    print("❌ Produit SOURIS non trouvé!")
    sys.exit(1)

produit = produits.first()

print(f"\n📦 Informations Produit:")
print(f"   Référence: {produit.ref}")
print(f"   Nom: {produit.nom}")
print(f"   Stock Actuel: {produit.stock_actuel}")
print(f"   Prix Achat Moyen (CUMP): {produit.prix_achat_moyen} MAD")
print(f"   Prix Vente Moyen: {produit.prix_vente_moyen} MAD")
print(f"   Entreprise: {produit.id_entreprise}")

# Afficher tous les mouvements du produit
mouvements = GsMouvementsStock.objects.filter(id_stock=produit).order_by('date_mouvement')

print(f"\n📊 Mouvements ({mouvements.count()} total):")
if mouvements.count() == 0:
    print("   ❌ AUCUN MOUVEMENT!")
else:
    for m in mouvements:
        print(f"   {m.date_mouvement} | {m.type_mouvement:10} | Qty: {m.quantite:6} | Prix: {m.prix_unitaire:8} | Coût: {m.cout_reel}")

# Analyser les sorties
sorties = mouvements.filter(type_mouvement='Sortie')
print(f"\n📤 Sorties ({sorties.count()} total):")
if sorties.count() == 0:
    print("   ⚠️  PAS DE SORTIES - C'est pourquoi prix_vente_moyen est à 0!")
    print("   → Le produit n'a jamais été vendu")
else:
    total_qty = 0
    total_prix = Decimal(0)
    for s in sorties:
        print(f"   {s.date_mouvement} | Qty: {s.quantite:6} | Prix: {s.prix_unitaire:8}")
        total_qty += float(s.quantite or 0)
        total_prix += Decimal(str(s.prix_unitaire or 0)) * Decimal(str(s.quantite or 0))
    
    if total_qty > 0:
        prix_moyen_attendu = total_prix / Decimal(str(total_qty))
        print(f"\n   Prix moyen attendu: {prix_moyen_attendu:.2f} MAD")
        print(f"   Prix moyen stocké: {produit.prix_vente_moyen} MAD")
        if Decimal(str(produit.prix_vente_moyen or 0)) != prix_moyen_attendu:
            print(f"   ⚠️  INCOHÉRENCE DÉTECTÉE!")

# Analyser les entrées
entrees = mouvements.filter(type_mouvement='Entrée')
print(f"\n📥 Entrées ({entrees.count()} total):")
if entrees.count() > 0:
    for e in entrees:
        print(f"   {e.date_mouvement} | Qty: {e.quantite:6} | Prix: {e.prix_unitaire:8}")

print("\n" + "=" * 80)
