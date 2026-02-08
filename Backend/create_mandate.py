#!/usr/bin/env python
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Entreprises.views_comptables import MandatComptable
from Entreprises.models import Entreprises
from cabinet.models import Cabinet

try:
    # Récupérer YLUNOR et Cabinet 18
    entreprise = Entreprises.objects.get(nom='YLUNOR')
    cabinet = Cabinet.objects.get(id=18)
    
    print(f"Entreprise: {entreprise.nom}")
    print(f"Cabinet: {cabinet.nom}\n")
    
    # Supprimer les anciens mandats en attente pour ce Cabinet
    old = MandatComptable.objects.filter(
        entreprise=entreprise,
        comptable_nom__icontains='Experts'
    ).delete()
    print(f"Supprimé: {old[0]} anciens mandats")
    
    # Créer un nouveau avec le nom exact du Cabinet
    mandat = MandatComptable.objects.create(
        entreprise=entreprise,
        comptable_nom=cabinet.nom,
        comptable_google_id=f'cabinet_{cabinet.id}',
        comptable_telephone=cabinet.telephone or '',
        comptable_adresse=cabinet.adresse or '',
        comptable_email=cabinet.email or '',
        statut='en_attente'
    )
    
    print(f"\n✅ Mandat créé:")
    print(f"   ID: {mandat.id}")
    print(f"   Comptable: {mandat.comptable_nom}")
    print(f"   Statut: {mandat.statut}")
    
except Exception as e:
    print(f"❌ Erreur: {e}")
    import traceback
    traceback.print_exc()
