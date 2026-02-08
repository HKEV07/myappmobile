#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Utilisateurs.models import Users
from cabinet.models import Cabinet

# Récupérer tous les utilisateurs
users = Users.objects.all().order_by('id')

print("\n" + "="*130)
print("📋 LISTE COMPLÈTE DES UTILISATEURS")
print("="*130)
print(f"{'ID':<5} {'Email':<40} {'Role':<15} {'Cabinet':<5} {'Cabinet Name':<50}")
print("-"*130)

for u in users:
    cabinet_name = ''
    if u.cabinet_id:
        try:
            cabinet = Cabinet.objects.get(id=u.cabinet_id)
            cabinet_name = cabinet.nom
        except:
            cabinet_name = 'Cabinet NOT FOUND'
    
    print(f"{u.id:<5} {str(u.email):<40} {str(u.role):<15} {str(u.cabinet_id) if u.cabinet_id else 'None':<5} {cabinet_name:<50}")

print(f"\n✅ Total: {users.count()} utilisateurs\n")

# Résumé par Cabinet
print("="*130)
print("📊 RÉSUMÉ PAR CABINET")
print("="*130)
cabinets = Cabinet.objects.all().order_by('id')
for cabinet in cabinets:
    count = Users.objects.filter(cabinet_id=cabinet.id).count()
    users_in_cabinet = Users.objects.filter(cabinet_id=cabinet.id).values_list('email', flat=True)
    print(f"\nCabinet {cabinet.id}: {cabinet.nom}")
    print(f"  └─ Utilisateurs: {count}")
    for email in users_in_cabinet:
        print(f"     └─ {email}")

# Utilisateurs sans cabinet
print("\n" + "="*130)
users_no_cabinet = Users.objects.filter(cabinet_id__isnull=True)
if users_no_cabinet.count() > 0:
    print("⚠️  UTILISATEURS SANS CABINET")
    print("="*130)
    for u in users_no_cabinet:
        print(f"{u.id:<5} {u.email:<40} {str(u.role):<15}")
else:
    print("✅ Aucun utilisateur sans cabinet")
    print("="*130)
