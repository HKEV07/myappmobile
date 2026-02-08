#!/usr/bin/env python
"""
Script pour mettre à jour les statuts de YLUNOR et TESTEVF à 'actif'
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Claris.settings')
django.setup()

from Entreprises.models import Entreprises

def main():
    print("🔄 Mise à jour des statuts...")
    
    # YLUNOR
    try:
        ylunor = Entreprises.objects.get(raison_sociale='YLUNOR')
        ancien_ylunor = ylunor.statut
        ylunor.statut = 'actif'
        ylunor.save()
        print(f"✅ YLUNOR: '{ancien_ylunor}' → 'actif'")
    except Entreprises.DoesNotExist:
        print("❌ YLUNOR non trouvée")
        return False
    
    # TESTEVF
    try:
        testevf = Entreprises.objects.get(raison_sociale='TESTEVF')
        ancien_testevf = testevf.statut
        testevf.statut = 'actif'
        testevf.save()
        print(f"✅ TESTEVF: '{ancien_testevf}' → 'actif'")
    except Entreprises.DoesNotExist:
        print("❌ TESTEVF non trouvée")
        return False
    
    print("\n✅ Mise à jour terminée avec succès!")
    return True

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
