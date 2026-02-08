#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from cabinet.models import Cabinet
from Entreprises.views_comptables import MandatComptable
from Entreprises.models import Entreprises

# Chercher le mandat accepté
ylunor = Entreprises.objects.get(id=334)
mandat_accepte = MandatComptable.objects.filter(entreprise=ylunor, statut='accepte').first()

if mandat_accepte:
    print(f"📋 Mandat accepté:")
    print(f"   - Nom comptable dans mandat: '{mandat_accepte.comptable_nom}'")
    print(f"   - Longueur: {len(mandat_accepte.comptable_nom)}")
    
# Chercher les cabinets disponibles
cabinets = Cabinet.objects.all()
print(f"\n🏢 Cabinets dans la base: {cabinets.count()}")
for cab in cabinets:
    print(f"\n   - '{cab.nom}'")
    print(f"     ID: {cab.id}, Longueur: {len(cab.nom)}")
    
    # Essayer match avec icontains
    if mandat_accepte:
        if mandat_accepte.comptable_nom.lower() in cab.nom.lower():
            print(f"     ✅ Match trouvé (mandat in cabinet name)!")
        elif cab.nom.lower() in mandat_accepte.comptable_nom.lower():
            print(f"     ✅ Match trouvé (cabinet in mandat name)!")
        else:
            print(f"     ❌ Pas de match")

# Créer le DossierClient manuellement
if mandat_accepte:
    cabinet_match = Cabinet.objects.filter(nom__icontains=mandat_accepte.comptable_nom).first()
    if cabinet_match:
        print(f"\n✅ Cabinet trouvé avec icontains: {cabinet_match.nom}")
    else:
        print(f"\n❌ Aucun cabinet trouvé avec icontains pour: {mandat_accepte.comptable_nom}")
