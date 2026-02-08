#!/usr/bin/env python
"""
Suppression de l'utilisateur youssef.lasfar.pro@gmail.com
"""
import os
import sys
import django

sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Utilisateurs.models.Users import Users
from django.contrib.auth.models import User as DjangoUser

email = "youssef.lasfar.pro@gmail.com"

print("=" * 70)
print(f"🗑️ SUPPRESSION DE L'UTILISATEUR: {email}")
print("=" * 70)

# Chercher l'utilisateur
users = Users.objects.filter(email=email)

if users.exists():
    for user in users:
        print(f"\n👤 Utilisateur trouvé:")
        print(f"   Nom: {user.first_name} {user.last_name}")
        print(f"   Email: {user.email}")
        print(f"   ID: {user.id}")
        
        # Supprimer via Django ORM (supprimera aussi les références via CASCADE)
        name = f"{user.first_name} {user.last_name}"
        user_id = user.id
        user.delete()
        print(f"\n✅ Utilisateur {name} (ID={user_id}) supprimé avec succès!")
else:
    print(f"\n❌ Aucun utilisateur trouvé avec l'email: {email}")

print("\n" + "=" * 70)
