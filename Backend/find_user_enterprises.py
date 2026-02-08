#!/usr/bin/env python
"""
Lister les entreprises d'un utilisateur
"""
import os
import sys
import django

sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth.models import User
from Utilisateurs.models.UtilisateursEntreprises import UtilisateursEntreprises
from Utilisateurs.models.Users import Users
from Entreprises.models.Entreprises import Entreprises

email = "youssef.lasfar@lay-consulting.fr"

print("=" * 70)
print(f"🔍 Cherche l'utilisateur: {email}")
print("=" * 70)

# Chercher l'utilisateur Users (pas Django User)
users = Users.objects.filter(email=email)

if users.exists():
    for user in users:
        print(f"\n👤 Utilisateur: {user.first_name} {user.last_name}")
        print(f"   Email: {user.email}")
        print(f"   ID: {user.id}")
        
        # Chercher ses entreprises
        user_ents = UtilisateursEntreprises.objects.filter(user_id=user.id)
        print(f"\n📋 Entreprises attachées: {user_ents.count()}")
        
        if user_ents.count() > 0:
            for ue in user_ents:
                ent = Entreprises.objects.get(id=ue.entreprise_id)
                print(f"   ✓ {ent.nom} (ID={ent.id})")
        else:
            print("   ❌ Aucune entreprise attachée")
else:
    print(f"\n❌ Aucun utilisateur trouvé avec l'email: {email}")
    
    # Chercher les variantes
    print("\n🔍 Cherche les variantes...")
    users_alt = Users.objects.filter(email__icontains='youssef') | Users.objects.filter(first_name__icontains='youssef')
    
    if users_alt.exists():
        print(f"\nUtilisateurs trouvés contenant 'youssef': {users_alt.count()}\n")
        for user in users_alt:
            print(f"   👤 {user.first_name} {user.last_name} ({user.email})")
            ue_count = UtilisateursEntreprises.objects.filter(user_id=user.id).count()
            print(f"      → {ue_count} entreprise(s)")
    else:
        print("   Aucun utilisateur trouvé")
