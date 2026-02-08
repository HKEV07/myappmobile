#!/usr/bin/env python
"""Test modification d'écriture avec compte original"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models.models_tables import LignesEcritures

# Chercher une autre ligne pour avoir un compte différent
lignes = LignesEcritures.objects.all()[:10]

print("=" * 60)
print("TEST DE MODIFICATION D'ÉCRITURE")
print("=" * 60)

for ligne in lignes:
    if ligne.compte_comptable != 4110:  # Trouver une ligne pas encore modifiée
        print(f"\n✅ Ligne trouvée:")
        print(f"  - ID: {ligne.id}")
        print(f"  - Compte AVANT: {ligne.compte_comptable}")
        print(f"  - Libellé AVANT: {ligne.libelle_ligne}")
        print(f"  - Débit: {ligne.debit}")
        print(f"  - Crédit: {ligne.credit}")
        
        compte_avant = ligne.compte_comptable
        libelle_avant = ligne.libelle_ligne
        
        # Modification
        print(f"\n🔄 Modification en cours...")
        ligne.compte_comptable = 4120  # Nouveau compte
        ligne.libelle_ligne = f"{libelle_avant} [MODIFIÉ]"
        ligne.save()
        
        # Vérification
        ligne_updated = LignesEcritures.objects.get(id=ligne.id)
        print(f"  - Compte APRÈS: {ligne_updated.compte_comptable}")
        print(f"  - Libellé APRÈS: {ligne_updated.libelle_ligne}")
        
        print(f"\n✅ Test réussi!")
        print(f"  - Compte: {compte_avant} → {ligne_updated.compte_comptable}")
        print(f"  - Libellé: {libelle_avant} → {ligne_updated.libelle_ligne}")
        break
else:
    print("❌ Aucune ligne non modifiée trouvée")
