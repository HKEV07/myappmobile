#!/usr/bin/env python
"""
Vérifier les journaux de LAY CONSULTING et les créer si manquants
"""
import os
import sys
import django

sys.path.insert(0, '/Users/yousseflasfar/TECH/Claris_V2/Backend')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Entreprises.models.Entreprises import Entreprises
from core.models.models_tables import JournauxComptables

print("=" * 70)
print("🔍 VÉRIFICATION JOURNAUX LAY CONSULTING")
print("=" * 70)

# Trouver LAY CONSULTING
try:
    ent = Entreprises.objects.get(nom__icontains='LAY CONSULTING')
    print(f"\n✓ Entreprise trouvée: {ent.nom} (ID={ent.id})")
except Entreprises.DoesNotExist:
    print("\n❌ Entreprise LAY CONSULTING non trouvée")
    sys.exit(1)

# Vérifier les journaux
journals = JournauxComptables.objects.filter(entreprise_id=ent.id)
print(f"\n📊 Journaux trouvés: {journals.count()}")

if journals.count() == 0:
    print("\n⚠️ AUCUN JOURNAL! Création des journaux par défaut...")
    
    default_journals = [
        {'code': 'VTE', 'libelle': 'Ventes', 'type_journal': 'Ventes'},
        {'code': 'ACH', 'libelle': 'Achats', 'type_journal': 'Achats'},
        {'code': 'BAN', 'libelle': 'Banque', 'type_journal': 'Banque'},
        {'code': 'OD', 'libelle': 'Opérations Divers', 'type_journal': 'Opérations Divers'},
        {'code': 'CAI', 'libelle': 'Caisses', 'type_journal': 'Caisses'},
    ]
    
    for journal_data in default_journals:
        try:
            journal = JournauxComptables.objects.create(
                code=journal_data['code'],
                libelle=journal_data['libelle'],
                type_journal=journal_data['type_journal'],
                entreprise_id=ent.id
            )
            print(f"   ✓ {journal_data['code']:5s} - {journal_data['libelle']}")
        except Exception as e:
            print(f"   ❌ {journal_data['code']} - {str(e)[:50]}")
    
    print("\n✅ Journaux créés avec succès!")
else:
    print("\nJournaux existants:")
    for j in journals.order_by('code'):
        print(f"   • {j.code:5s} - {j.libelle:30s} ({j.type_journal})")

print("\n" + "=" * 70)
