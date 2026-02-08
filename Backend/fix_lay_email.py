#!/usr/bin/env python
"""
Chercher et nettoyer l'email de LAY CONSULTING
"""
import os
import sys
import django

sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Entreprises.models.Entreprises import Entreprises

print("=" * 70)
print("🔍 RECHERCHE EMAIL DE LAY CONSULTING")
print("=" * 70)

# Chercher LAY CONSULTING
lay_consulting = Entreprises.objects.filter(nom__icontains='lay consulting')

if lay_consulting.exists():
    for ent in lay_consulting:
        print(f"\n📧 Entreprise: {ent.nom} (ID={ent.id})")
        print(f"   Email: {ent.email}")
        
        # Effacer l'email
        if ent.email:
            print(f"\n🗑️ Suppression de l'email...")
            ent.email = None
            ent.save()
            print(f"✅ Email supprimé!")
        else:
            print(f"   ℹ️ Pas d'email enregistré")
else:
    print("❌ LAY CONSULTING non trouvée")

print("\n" + "=" * 70)
