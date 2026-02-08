#!/usr/bin/env python
"""
Script de suppression de tous les cabinets et ses dépendances
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from cabinet.models import Cabinet
from cabinet.models_prestations import PrestationCabinet, PrestationEntreprise
from Tva_operations.models.TvaDeclarations import TvaDeclarations
from Tva_operations.models.HistoriqueDeclarations import HistoriqueDeclarations

print('\n' + '='*80)
print('🗑️  SUPPRESSION CASCADÉE DE TOUS LES CABINETS')
print('='*80)

try:
    # 1. Supprimer les prestations d'entreprise
    count1, _ = PrestationEntreprise.objects.all().delete()
    print(f'✅ Prestations entreprise supprimées: {count1}')

    # 2. Supprimer les prestations cabinet
    count2, _ = PrestationCabinet.objects.all().delete()
    print(f'✅ Prestations cabinet supprimées: {count2}')

    # 3. Supprimer les historiques de déclarations TVA
    count3, _ = HistoriqueDeclarations.objects.all().delete()
    print(f'✅ Historiques déclarations TVA supprimés: {count3}')

    # 4. Supprimer les déclarations TVA
    count4, _ = TvaDeclarations.objects.all().delete()
    print(f'✅ Déclarations TVA supprimées: {count4}')

    # 5. Supprimer les cabinets
    count5, _ = Cabinet.objects.all().delete()
    print(f'✅ Cabinets supprimés: {count5}')

    # Vérifier
    remaining = Cabinet.objects.count()
    print(f'\n✅ Suppression complète effectuée!')
    print(f'   Cabinets restants: {remaining}')
    print('='*80)

except Exception as e:
    print(f'\n❌ Erreur lors de la suppression: {str(e)}')
    print('='*80)
