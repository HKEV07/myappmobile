#!/usr/bin/env python
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Utilisateurs.models import Users

# Afficher les comptes None
null_users = Users.objects.filter(email__isnull=True).order_by('id')
print('\nComptes avec email=None: ' + str(null_users.count()))
for u in null_users:
    print('  ID ' + str(u.id))

# Supprimer un par un
print('\nTentative de suppression...')
supprimés = 0
for u in null_users:
    try:
        u.delete()
        supprimés += 1
        print('✅ Supprimé ID ' + str(u.id))
    except Exception as e:
        err = str(e)
        if len(err) > 80:
            err = err[:80]
        print('❌ ID ' + str(u.id) + ': ' + err)

print('\n✅ ' + str(supprimés) + ' comptes supprimés')

# Afficher les cabinets
print('\n' + '='*80)
print('Cabinet 18 - Experts & Advisory Group:')
for u in Users.objects.filter(cabinet_id=18):
    print('  ID ' + str(u.id) + ': ' + str(u.email))

print('\nCabinet 22 - Cabinet Chorfi:')
for u in Users.objects.filter(cabinet_id=22):
    print('  ID ' + str(u.id) + ': ' + str(u.email))

print('\nCabinet 23 - BE ADVISORS:')
for u in Users.objects.filter(cabinet_id=23):
    print('  ID ' + str(u.id) + ': ' + str(u.email))
