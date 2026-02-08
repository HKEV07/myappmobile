#!/usr/bin/env python
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

# Simple test
try:
    from Entreprises.views_comptables import MandatComptable
    print("✅ Import réussi")
    
    from Entreprises.models import Entreprises
    from cabinet.models import Cabinet
    
    # Check if we can access the models
    entreprise = Entreprises.objects.get(nom='YLUNOR')
    cabinet = Cabinet.objects.get(id=18)
    
    print(f"✅ Entreprise trouvée: {entreprise.nom}")
    print(f"✅ Cabinet trouvé: {cabinet.nom}")
    
    # Create mandate
    MandatComptable.objects.filter(
        entreprise=entreprise,
        statut='en_attente'
    ).delete()
    
    m = MandatComptable.objects.create(
        entreprise=entreprise,
        cabinet=cabinet,
        comptable_nom=cabinet.nom,
        comptable_google_id=f'test_{cabinet.id}',
        statut='en_attente'
    )
    
    print(f"✅ Mandat créé: {m.id}")
    
except Exception as e:
    print(f"❌ {e}")
    import traceback
    traceback.print_exc()
