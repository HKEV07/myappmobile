#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Utilisateurs.models import Users
from django.db import connection

ids_to_delete = [396, 397, 400, 407, 409]

print('\n=== SUPPRESSION EN CASCADE ===\n')

# 1. Supprimer les données liées en SQL
print('📋 Suppression des données liées...')
cursor = connection.cursor()

# Supprimer les factures
print('   Suppression factures...')
for user_id in ids_to_delete:
    cursor.execute('DELETE FROM factures WHERE client_id = %s', [user_id])
    print('   ✅ User ' + str(user_id))


print('\n✅ Données liées supprimées')

# 2. Supprimer les utilisateurs
print('\n👤 Suppression des utilisateurs...')
for user_id in ids_to_delete:
    try:
        Users.objects.get(id=user_id).delete()
        print('   ✅ User ' + str(user_id))
    except Exception as e:
        print('   ❌ User ' + str(user_id) + ': ' + str(e)[:60])

# 3. Vérifier
remaining = Users.objects.filter(email__isnull=True).count()
print('\n✅ Comptes None restants: ' + str(remaining))
if remaining == 0:
    print('✅ NETTOYAGE COMPLET!')
