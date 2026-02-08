#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from cabinet.models import Cabinet, DossierClient
from Entreprises.models import Entreprises
from Entreprises.views_comptables import MandatComptable

# Récupérer l'entreprise et le mandat accepté
ylunor = Entreprises.objects.get(id=334)
mandat = MandatComptable.objects.filter(entreprise=ylunor, statut='accepte').first()

if mandat:
    # Trouver le cabinet
    cabinet = Cabinet.objects.filter(nom__icontains=mandat.comptable_nom).first()
    
    if cabinet:
        # Créer le DossierClient
        from datetime import date
        dossier, created = DossierClient.objects.get_or_create(
            entreprise=ylunor,
            defaults={
                'cabinet': cabinet,
                'periode': '2026-01',
                'exercice_debut': date(2026, 1, 1),
                'exercice_fin': date(2026, 12, 31),
                'type_impot': 'IS',
                'periodicite_tva': 'mensuelle'
            }
        )
        
        if created:
            print(f"✅ DossierClient créé:")
            print(f"   - Entreprise: {dossier.entreprise.nom}")
            print(f"   - Cabinet: {dossier.cabinet.nom}")
        else:
            print(f"✅ DossierClient existait déjà, mise à jour:")
            dossier.cabinet = cabinet
            dossier.save()
            print(f"   - Entreprise: {dossier.entreprise.nom}")
            print(f"   - Cabinet: {dossier.cabinet.nom}")
    else:
        print(f"❌ Cabinet non trouvé")
else:
    print(f"❌ Mandat accepté non trouvé")
