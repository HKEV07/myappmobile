#!/usr/bin/env python
"""
Script pour lier les entreprises qui ont des dossiers au cabinet
"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Claris.settings')
django.setup()

from cabinet.models import Cabinet, DossierClient
from Entreprises.models import Entreprises

cabinet_id = 18  # "Experts & Advisory Group"

try:
    cabinet = Cabinet.objects.get(id=cabinet_id)
    print(f"\n🔗 Liaison des entreprises au cabinet: {cabinet.nom}\n")
    
    # Trouver les dossiers pour ce cabinet
    dossiers = DossierClient.objects.filter(cabinet=cabinet)
    entreprises = set()
    
    for dossier in dossiers:
        if dossier.entreprise:
            entreprises.add(dossier.entreprise)
    
    print(f"📝 {len(entreprises)} entreprises trouvées")
    
    # Lier chaque entreprise
    liees = 0
    for entreprise in entreprises:
        ancien_cabinet = entreprise.cabinet
        entreprise.cabinet = cabinet
        entreprise.save()
        
        if ancien_cabinet != cabinet:
            liees += 1
            status = "✅ LIÉE" if not ancien_cabinet else "🔄 TRANSFÉRÉE"
            print(f"{status}: {entreprise.nom}")
            if ancien_cabinet:
                print(f"         (de {ancien_cabinet.nom})")
        else:
            print(f"ℹ️  EXISTANTE: {entreprise.nom}")
    
    print(f"\n✅ {liees} entreprises liées/transférées!")
    
except Cabinet.DoesNotExist:
    print(f"❌ Cabinet ID {cabinet_id} non trouvé")
