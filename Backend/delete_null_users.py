#!/usr/bin/env python
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Utilisateurs.models import Users

# Récupérer les comptes avec email=None
null_users = list(Users.objects.filter(email__isnull=True).order_by('id'))
total = len(null_users)
print('\nComptes avec email=None trouvés: ' + str(total))
for u in null_users:
    print('  ID ' + str(u.id))

# Essayer de supprimer chacun
print('\nTentative de suppression...')
supprimés = 0
erreurs = []

for u in null_users:
    user_id = u.id
    try:
        u.delete()
        supprimés += 1
        print('✅ Supprimé ID ' + str(user_id))
    except Exception as e:
        err_msg = str(e)
        erreurs.append((user_id, err_msg[:100]))
        print('❌ ID ' + str(user_id) + ': ' + err_msg[:80])

print('\n✅ Suppressions réussies: ' + str(supprimés) + '/' + str(total))
if erreurs:
    print('❌ Erreurs: ' + str(len(erreurs)))
    for user_id, msg in erreurs:
        print('   ID ' + str(user_id) + ': ' + msg)

# Afficher le résumé final
print('\n' + '='*80)
print('État final:')
remaining_null = Users.objects.filter(email__isnull=True).count()
print('Comptes None restants: ' + str(remaining_null))
