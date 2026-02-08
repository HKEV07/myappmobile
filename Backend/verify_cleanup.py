#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Utilisateurs.models import Users

# Vérification finale
null_count = Users.objects.filter(email__isnull=True).count()
total_count = Users.objects.all().count()
cabinet_count = Users.objects.filter(cabinet_id__isnull=False).count()

print('\n=== NETTOYAGE COMPLET ===\n')
print('État final:')
print('  Total users: ' + str(total_count))
print('  Users avec cabinet: ' + str(cabinet_count))
print('  Users None: ' + str(null_count))

if null_count == 0:
    print('\nTous les comptes None ont été supprimés!\n')

# Afficher les users par cabinet
print('Users par cabinet:')
cabinets = {18: 'Cabinet 18', 22: 'Cabinet 22', 23: 'Cabinet 23'}
for cab_id, cab_name in cabinets.items():
    users = Users.objects.filter(cabinet_id=cab_id)
    print('\n  ' + cab_name + ':')
    for u in users:
        print('    ID ' + str(u.id) + ': ' + str(u.email))
