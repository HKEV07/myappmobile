#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models.models_tables import Devis
from Entreprises.views_comptables import MandatComptable
from Entreprises.models import Entreprises
from django.utils import timezone

# Récupérer le devis
devis = Devis.objects.get(id=444)

# Récupérer l'entreprise
entreprise = Entreprises.objects.get(id=334)

# Créer le mandat (sans cabinet_id car la colonne n'existe pas)
mandat = MandatComptable.objects.create(
    entreprise=entreprise,
    comptable_nom=devis.client_name,
    comptable_email='http://www.eag.ma/',  # C'est un URL pas un email, mais on le met là
    comptable_telephone=devis.client_telephone,
    comptable_adresse=devis.client_address or '',
    statut='accepte',
    comptable_google_id='',
)

print(f"✅ Mandat créé: {mandat.id}")
print(f"  - Comptable: {mandat.comptable_nom}")
print(f"  - Email: {mandat.comptable_email}")
print(f"  - Statut: {mandat.statut}")


