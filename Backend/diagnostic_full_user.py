#!/usr/bin/env python
"""
Diagnostic complet de l'utilisateur youssef.lasfar@lay-consulting.fr
"""

import os
import sys
import django

# Configuration Django
sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Utilisateurs.models import Users
from Auth.services.get_user_by_email import get_user_by_email

email = "youssef.lasfar@lay-consulting.fr"

print("=" * 80)
print(f"DIAGNOSTIC COMPLET: {email}")
print("=" * 80)

# Récupérer directement depuis la BDD
user = Users.objects.filter(email=email).first()
if user:
    print(f"\n✅ Utilisateur trouvé dans Users:")
    print(f"   - ID: {user.id}")
    print(f"   - Email: {user.email}")
    print(f"   - role: {user.role}")
    print(f"   - cabinet_id (FK): {user.cabinet_id if hasattr(user, 'cabinet_id') else 'N/A'}")
    print(f"   - cabinet (FK obj): {user.cabinet if hasattr(user, 'cabinet') else 'N/A'}")
    print(f"   - entreprise_id: {user.entreprise_id if hasattr(user, 'entreprise_id') else 'N/A'}")
else:
    print(f"\n❌ Utilisateur NON trouvé!")

# Appeler get_user_by_email
print(f"\n" + "=" * 80)
print(f"Réponse de get_user_by_email():")
print(f"=" * 80)
user_data = get_user_by_email(email)

if user_data:
    for key, value in user_data.items():
        print(f"  {key}: {value}")
    
    print(f"\n" + "=" * 80)
    print(f"Logique de redirection (depuis login_view.py):")
    print(f"=" * 80)
    
    has_cabinet_id = bool(user_data.get("cabinet_id"))
    role_is_admin_collab = user_data.get("role") in ['admin', 'collab']
    
    print(f"  cabinet_id: {user_data.get('cabinet_id')} (bool: {has_cabinet_id})")
    print(f"  role: {user_data.get('role')} (in ['admin', 'collab']: {role_is_admin_collab})")
    print(f"  Condition: (cabinet_id) AND (role in ['admin', 'collab'])")
    print(f"  = {has_cabinet_id} AND {role_is_admin_collab}")
    print(f"  = {has_cabinet_id and role_is_admin_collab}")
    
    if has_cabinet_id and role_is_admin_collab:
        print(f"\n  ❌ REDIRECTION: /cabinet/dash")
    else:
        print(f"\n  ✅ REDIRECTION: /gestion/dashboard")
else:
    print(f"\n❌ get_user_by_email retourna None!")

print("\n" + "=" * 80)
