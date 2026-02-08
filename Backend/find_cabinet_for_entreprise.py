#!/usr/bin/env python
"""
Trouver le cabinet assigné à l'entreprise YLUNOR (id: 334)
"""

import os
import sys
import django

sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Entreprises.models import Entreprises
from cabinet.models import DossierClient

entreprise = Entreprises.objects.filter(id=334).first()
if entreprise:
    print(f"\n✅ Entreprise: {entreprise.nom} (ID: {entreprise.id})")
    print(f"   Cabinet: {entreprise.cabinet_id if hasattr(entreprise, 'cabinet_id') else 'N/A'}")
    
    # Chercher les DossierClient assignés
    dossiers = DossierClient.objects.filter(entreprise=entreprise)
    print(f"\n📋 DossierClient assignés: {len(dossiers)}")
    for dossier in dossiers:
        print(f"   - ID: {dossier.id}")
        print(f"     Cabinet: {dossier.cabinet_id if dossier.cabinet else 'N/A'}")
        print(f"     Responsable: {dossier.responsable_id if dossier.responsable else 'N/A'}")
else:
    print("❌ Entreprise non trouvée")
