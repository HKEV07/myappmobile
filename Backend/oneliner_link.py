#!/usr/bin/env python
"""
Solution d'urgence : lier YLUNOR et TESTEVF au cabinet via Django shell one-liner
Copie-colle ceci dans Django shell (python manage.py shell)
"""

from Entreprises.models import Entreprises
from cabinet.models import Cabinet

# Lier les entreprises
cabinet = Cabinet.objects.get(id=18)
for nom in ['YLUNOR', 'TESTEVF']:
    entreprise = Entreprises.objects.get(raison_sociale=nom)
    entreprise.cabinet = cabinet
    entreprise.save()
    print(f"✅ {nom} lié au cabinet {cabinet.nom}")

print("\n✅ Terminé!")
