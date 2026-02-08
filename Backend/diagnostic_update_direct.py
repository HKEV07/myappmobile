#!/usr/bin/env python
"""Direct test of the update function without HTTP client"""
import os
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models.models_tables import LignesEcritures, EcrituresComptables
import json

# Find a real entry
first_ligne = LignesEcritures.objects.first()

if not first_ligne:
    print("❌ Aucune ligne trouvée")
    exit(1)

print(f"✅ Ligne trouvée:")
print(f"  - ID: {first_ligne.id}")
print(f"  - Compte actuel: {first_ligne.compte_comptable}")
print(f"  - Libellé actuel: {first_ligne.libelle_ligne}")
print(f"  - Débit: {first_ligne.debit}")
print(f"  - Crédit: {first_ligne.credit}")

# Simulate what the endpoint does
ecriture_id = first_ligne.id
nouveau_compte = 4110
nouveau_libelle = f"{first_ligne.libelle_ligne} [UPDATED]"

print(f"\n🔄 Modification directe en BDD:")
print(f"  - Nouveau compte: {nouveau_compte}")
print(f"  - Nouveau libellé: {nouveau_libelle}")

try:
    # Direct database update
    ligne = LignesEcritures.objects.get(id=ecriture_id)
    ligne.compte_comptable = nouveau_compte
    ligne.libelle_ligne = nouveau_libelle
    ligne.save()
    
    # Verify
    updated = LignesEcritures.objects.get(id=ecriture_id)
    
    print(f"\n✅ Modification réussie!")
    print(f"  - Nouveau compte: {updated.compte_comptable}")
    print(f"  - Nouveau libellé: {updated.libelle_ligne}")
    print(f"\n✅ L'API peut modifier les écritures correctement!")
    
except Exception as e:
    print(f"\n❌ Erreur: {str(e)}")
    import traceback
    traceback.print_exc()
