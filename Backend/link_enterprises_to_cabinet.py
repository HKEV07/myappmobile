#!/usr/bin/env python
"""
Script pour lier YLUNOR et TESTEVF au cabinet "Experts & Advisory Group" (ID 18)
"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Claris.settings')
django.setup()

from Entreprises.models import Entreprises
from cabinet.models import Cabinet

def main():
    print("🔄 Liaison des entreprises au cabinet...\n")
    
    # Trouver le cabinet par ID
    try:
        cabinet = Cabinet.objects.get(id=18)
        print(f"✅ Cabinet trouvé: {cabinet.nom} (ID: {cabinet.id})")
    except Cabinet.DoesNotExist:
        print("❌ Cabinet ID 18 non trouvé")
        return False
    
    # Lier YLUNOR
    try:
        ylunor = Entreprises.objects.get(raison_sociale='YLUNOR')
        ancien_cabinet = ylunor.cabinet
        ylunor.cabinet = cabinet
        ylunor.save()
        print(f"✅ YLUNOR lié au cabinet {cabinet.nom}")
        if ancien_cabinet:
            print(f"   (était auparavant lié à: {ancien_cabinet.nom})")
    except Entreprises.DoesNotExist:
        print("❌ YLUNOR non trouvée")
        return False
    
    # Lier TESTEVF
    try:
        testevf = Entreprises.objects.get(raison_sociale='TESTEVF')
        ancien_cabinet = testevf.cabinet
        testevf.cabinet = cabinet
        testevf.save()
        print(f"✅ TESTEVF lié au cabinet {cabinet.nom}")
        if ancien_cabinet:
            print(f"   (était auparavant lié à: {ancien_cabinet.nom})")
    except Entreprises.DoesNotExist:
        print("❌ TESTEVF non trouvée")
        return False
    
    print("\n✅ Liaison terminée avec succès!")
    
    # Vérifier les résultats
    print("\n📊 Vérification:")
    ylunor = Entreprises.objects.get(raison_sociale='YLUNOR')
    testevf = Entreprises.objects.get(raison_sociale='TESTEVF')
    
    print(f"   - YLUNOR.cabinet_id = {ylunor.cabinet_id}")
    print(f"   - TESTEVF.cabinet_id = {testevf.cabinet_id}")
    
    return True

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
