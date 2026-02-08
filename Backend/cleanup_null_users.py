import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Utilisateurs.models import Users
from cabinet.models import Cabinet

# Supprimer les comptes None
null_users = Users.objects.filter(email__isnull=True)
print(f'\n🗑️ Suppression de {null_users.count()} comptes avec email=None...')
for u in null_users:
    print(f'   Suppression ID {u.id}')
null_users.delete()
print('✅ Supprimés!\n')

# Afficher les utilisateurs de Cabinet 18
print('='*80)
print('Cabinet 18: Experts & Advisory Group - Casablanca')
print('='*80)
users_18 = Users.objects.filter(cabinet_id=18)
print(f'Utilisateurs ({users_18.count()}):')
for u in users_18:
    print(f'  ID {u.id}: {u.email} (Role: {u.role})')

# Afficher les utilisateurs de Cabinet 22
print('\n' + '='*80)
print('Cabinet 22: Cabinet Chorfi')
print('='*80)
users_22 = Users.objects.filter(cabinet_id=22)
print(f'Utilisateurs ({users_22.count()}):')
for u in users_22:
    print(f'  ID {u.id}: {u.email} (Role: {u.role})')

# Afficher les utilisateurs de Cabinet 23
print('\n' + '='*80)
print('Cabinet 23: Casablanca - BE ADVISORS')
print('='*80)
users_23 = Users.objects.filter(cabinet_id=23)
print(f'Utilisateurs ({users_23.count()}):')
for u in users_23:
    print(f'  ID {u.id}: {u.email} (Role: {u.role})')

print('\n' + '='*80)
print('✅ Nettoyage terminé!')
print('='*80)
