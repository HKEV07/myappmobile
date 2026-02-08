#!/usr/bin/env python
"""
Détail complet des utilisateurs Youssef et leurs entreprises
"""
import os
import sys
import django

sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Utilisateurs.models.UtilisateursEntreprises import UtilisateursEntreprises
from Utilisateurs.models.Users import Users
from Entreprises.models.Entreprises import Entreprises

print("=" * 70)
print("📋 UTILISATEURS YOUSSEF LASFAR ET LEURS ENTREPRISES")
print("=" * 70)

# Chercher tous les utilisateurs Youssef
users = Users.objects.filter(first_name__icontains='youssef', last_name__icontains='lasfar')

for user in users:
    print(f"\n👤 {user.first_name} {user.last_name}")
    print(f"   Email: {user.email}")
    print(f"   ID: {user.id}")
    print(f"   Actif: {'✓' if user.actif else '✗'}")
    
    # Récupérer ses entreprises
    user_ents = UtilisateursEntreprises.objects.filter(user_id=user.id)
    print(f"\n   📊 Entreprises: {user_ents.count()}")
    
    if user_ents.count() > 0:
        for ue in user_ents:
            try:
                ent = Entreprises.objects.get(id=ue.entreprise_id)
                print(f"      ✓ {ent.nom} (ID={ent.id})")
            except:
                print(f"      ✗ Entreprise ID {ue.entreprise_id} (non trouvée)")
    else:
        print("      Aucune entreprise")

print("\n" + "=" * 70)
