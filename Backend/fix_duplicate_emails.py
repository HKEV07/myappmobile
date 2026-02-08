#!/usr/bin/env python
"""
Chercher et supprimer les emails en doublon
"""
import os
import sys
import django

sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.contrib.auth.models import User as DjangoUser
from Utilisateurs.models.Users import Users
from django.db import connection

emails = [
    "youssef.lasfar.pro@gmail.com",
    "youssef.lasfar@lay-consulting.fr",
    "youssef.lasfar1@gmail.com"
]

print("=" * 70)
print("🔍 RECHERCHE DES EMAILS EN DOUBLON")
print("=" * 70)

for email in emails:
    print(f"\n📧 Email: {email}")
    
    # Chercher dans Django User
    django_users = DjangoUser.objects.filter(email=email)
    if django_users.exists():
        print(f"   ✓ Trouvé dans Django User: {django_users.count()}")
        for user in django_users:
            print(f"     - {user.username} (ID={user.id})")
    
    # Chercher dans Utilisateurs.models.Users
    users = Users.objects.filter(email=email)
    if users.exists():
        print(f"   ✓ Trouvé dans Users: {users.count()}")
        for user in users:
            print(f"     - {user.first_name} {user.last_name} (ID={user.id})")
    
    if not django_users.exists() and not users.exists():
        print(f"   ❌ Non trouvé")

print("\n" + "=" * 70)
print("🗑️ SUPPRESSION DES DOUBLONS")
print("=" * 70)

for email in emails:
    print(f"\n📧 {email}")
    
    # Supprimer de Django User
    django_users = DjangoUser.objects.filter(email=email)
    if django_users.exists():
        count = django_users.count()
        django_users.delete()
        print(f"   ✓ Supprimé de Django User: {count} enregistrement(s)")
    
    # Supprimer de Users
    users = Users.objects.filter(email=email)
    if users.exists():
        count = users.count()
        users.delete()
        print(f"   ✓ Supprimé de Users: {count} enregistrement(s)")
    
    if not django_users.exists() and not users.exists():
        print(f"   ✓ Rien à supprimer")

print("\n" + "=" * 70)
print("✅ SUPPRESSION COMPLÈTE")
print("=" * 70)
