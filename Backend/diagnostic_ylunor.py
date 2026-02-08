#!/usr/bin/env python
"""
Diagnostic pour l'utilisateur YLUNOR
Vérifie pourquoi l'utilisateur entreprise voit le cabinet
"""

import os
import sys
import django

# Configuration Django
sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Utilisateurs.models import Users
from Utilisateurs.models import UtilisateursEntreprises
from Entreprises.models import Entreprises
from cabinet.models import Cabinet

# Rechercher les utilisateurs liés à YLUNOR
print("=" * 80)
print("DIAGNOSTIC YLUNOR")
print("=" * 80)

# Chercher YLUNOR par nom d'entreprise
entreprises = Entreprises.objects.filter(nom__icontains='YLUNOR')
print(f"\n✅ Entreprises trouvées avec 'YLUNOR': {len(entreprises)}")
for e in entreprises:
    print(f"  - ID: {e.id}, Nom: {e.nom}")
    
    # Chercher les utilisateurs assignés à cette entreprise
    assignations = UtilisateursEntreprises.objects.filter(entreprise=e)
    print(f"    Assignations: {len(assignations)}")
    for a in assignations:
        user = a.user
        print(f"\n    📋 Utilisateur: {user.email}")
        print(f"       role (global): {user.role}")
        print(f"       cabinet_id: {getattr(user, 'cabinet_id', 'NULL')}")
        print(f"       cabinet FK: {getattr(user, 'cabinet', 'NULL')}")
        print(f"       role_local: {a.role_local}")
        print(f"       entreprise_id: {e.id}")
        
        # Vérifier la réponse login
        print(f"\n       🔍 Logique ClientLayoutWrapper:")
        userRole = user.role
        cabinet_id = getattr(user, 'cabinet_id', None)
        if not cabinet_id:
            cabinet_obj = getattr(user, 'cabinet', None)
            cabinet_id = cabinet_obj.id if cabinet_obj else None
        
        isCabinetUser = (userRole == 'admin' or userRole == 'collab') and cabinet_id
        print(f"          userRole = '{userRole}'")
        print(f"          cabinet_id = {cabinet_id}")
        print(f"          isCabinetUser = {isCabinetUser}")
        
        if isCabinetUser:
            print(f"          ❌ PROBLÈME: Cet utilisateur sera vu comme CABINET!")
        else:
            print(f"          ✅ OK: Utilisateur reconnu comme ENTREPRISE")

print("\n" + "=" * 80)
