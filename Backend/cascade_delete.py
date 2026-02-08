#!/usr/bin/env python
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Utilisateurs.models import Users
from Factures.models import Factures

# IDs des comptes None
null_user_ids = [396, 397, 400, 407, 409]

print('\n=== RECHERCHE DES DONNEES LIEES ===\n')

# Compter les factures
factures_count = Factures.objects.filter(client_id__in=null_user_ids).count()
print('Factures liées au total: ' + str(factures_count))

for user_id in null_user_ids:
    factures = Factures.objects.filter(client_id=user_id)
    if factures.count() > 0:
        print('  User ' + str(user_id) + ': ' + str(factures.count()) + ' factures')

print('\n=== SUPPRESSION EN CASCADE ===\n')

# Supprimer les factures d'abord
deleted_factures = 0
for user_id in null_user_ids:
    factures = Factures.objects.filter(client_id=user_id)
    count = factures.count()
    if count > 0:
        factures.delete()
        deleted_factures += count
        print('✅ User ' + str(user_id) + ': ' + str(count) + ' factures supprimées')

print('\n✅ Total factures supprimées: ' + str(deleted_factures))

# Maintenant supprimer les utilisateurs
print('\n=== SUPPRESSION DES USERS ===\n')
supprimés = 0
for user_id in null_user_ids:
    try:
        user = Users.objects.get(id=user_id)
        user.delete()
        supprimés += 1
        print('✅ User ' + str(user_id) + ' supprimé')
    except Exception as e:
        print('❌ User ' + str(user_id) + ': ' + str(e)[:80])

print('\n✅ Users supprimés: ' + str(supprimés) + '/' + str(len(null_user_ids)))

# Vérifier le résultat
remaining = Users.objects.filter(email__isnull=True).count()
print('\n=== RESULTAT FINAL ===\n')
print('Comptes avec email=None restants: ' + str(remaining))

if remaining == 0:
    print('✅ NETTOYAGE COMPLET!')
else:
    print('⚠️ Reste ' + str(remaining) + ' comptes à traiter')
