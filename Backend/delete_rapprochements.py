#!/usr/bin/env python
"""Supprimer les rapprochements créés"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Revision.models import RapprochementBancaire

# Supprimer tous les rapprochements pour LAY CONSULTING (332) et Banque Populaire (291) en 2026
rapprochements = RapprochementBancaire.objects.filter(
    entreprise_id=332,
    compte_bancaire_id=291,
    date_debut__year=2026
)

count = rapprochements.count()
print(f"🗑️  Suppression de {count} rapprochement(s)...")

rapprochements.delete()

print(f"✅ {count} rapprochement(s) supprimé(s)")
