#!/usr/bin/env python
"""
Test simple du signal Devis → Mandat
"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')
django.setup()

from datetime import date
from decimal import Decimal
from Entreprises.models import Entreprises
from Entreprises.views_comptables import MandatComptable
from core.models.models_tables import Devis

print("\n" + "="*60)
print("TEST: Signal Devis → Mandat")
print("="*60)

# 1. Creer entreprise test
test_e, _ = Entreprises.objects.get_or_create(
    nom="TEST_SIGNAL",
    defaults={"email": "test@test.com"}
)
print(f"\n[1] Entreprise: {test_e.nom} (ID: {test_e.id})")

# 2. Nettoyer donnees
Devis.objects.filter(entreprise_0=test_e).delete()
MandatComptable.objects.filter(entreprise=test_e).delete()
print("[2] Donnees nettoyees")

# 3. Creer devis brouillon
devis = Devis.objects.create(
    numero="TEST001",
    entreprise_0=test_e,
    statut="Brouillon",
    montant_total=Decimal("1000.00"),
    description="Test"
)
print(f"[3] Devis cree: {devis.numero} ({devis.statut})")

# 4. Compter mandats avant
mandats_before = MandatComptable.objects.filter(entreprise=test_e).count()
print(f"[4] Mandats avant: {mandats_before}")

# 5. Changer statut a Valide
print("[5] Changement statut a 'Valide'...")
devis.statut = "Valide"
devis.save(update_fields=['statut'])
print(f"    Devis: {devis.numero} → {devis.statut}")

# 6. Compter mandats apres
mandats_after = MandatComptable.objects.filter(entreprise=test_e).count()
print(f"[6] Mandats apres: {mandats_after}")

# 7. Resultat
print("\n" + "="*60)
if mandats_after > mandats_before:
    mandat = MandatComptable.objects.filter(entreprise=test_e).latest('id')
    print("SUCCESS! Signal fonctionne parfaitement!")
    print(f"  - Mandat ID: {mandat.id}")
    print(f"  - Statut: {mandat.statut}")
    print(f"  - Entreprise: {mandat.entreprise.nom}")
else:
    print("FAIL! Signal n'a pas cree de mandat")
    print(f"  - Attendu: {mandats_before + 1}")
    print(f"  - Obtenu: {mandats_after}")
print("="*60 + "\n")
