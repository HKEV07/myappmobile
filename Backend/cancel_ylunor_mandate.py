#!/usr/bin/env python
"""
Script pour annuler le mandat de YLUNOR pour pouvoir tester le flux complet
"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Entreprises.models import Entreprises
from Entreprises.views_comptables import MandatComptable

# Chercher YLUNOR
ylunor = Entreprises.objects.filter(nom__icontains='YLUNOR').first()

if not ylunor:
    print("❌ YLUNOR non trouvée")
    sys.exit(1)

print(f"✅ Entreprise trouvée: {ylunor.nom} (ID: {ylunor.id})")

# Chercher le mandat accepté
mandat_accepte = MandatComptable.objects.filter(
    entreprise=ylunor,
    statut='accepte'
).first()

if not mandat_accepte:
    print("ℹ️ Aucun mandat accepté trouvé pour YLUNOR")
    
    # Afficher tous les mandats
    mandats = MandatComptable.objects.filter(entreprise=ylunor).all()
    if mandats:
        print(f"\nMandats existants:")
        for m in mandats:
            print(f"   - {m.comptable_nom}: {m.statut} (ID: {m.id})")
    else:
        print("Aucun mandat du tout pour YLUNOR")
    sys.exit(0)

print(f"\n📋 Mandat trouvé:")
print(f"   - Comptable: {mandat_accepte.comptable_nom}")
print(f"   - Statut actuel: {mandat_accepte.statut}")
print(f"   - ID: {mandat_accepte.id}")

# Annuler le mandat
mandat_accepte.statut = 'annule'
mandat_accepte.save()

print(f"\n✅ MANDAT ANNULÉ!")
print(f"   - Nouveau statut: {mandat_accepte.statut}")
print(f"   - YLUNOR peut maintenant demander un nouveau devis")
