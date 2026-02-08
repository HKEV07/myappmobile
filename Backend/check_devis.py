#!/usr/bin/env python
"""
Script pour vérifier les devis créés et leurs personnalisations
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models.models_tables import Devis

print("\n" + "="*80)
print("📋 DEVIS CRÉÉS ET LEURS PERSONNALISATIONS")
print("="*80 + "\n")

devis_list = Devis.objects.all().order_by('-id')

if not devis_list:
    print("❌ Aucun devis trouvé en base de données")
else:
    for devis in devis_list[:5]:  # Afficher les 5 derniers
        print(f"📄 Devis ID: {devis.id}")
        print(f"   Numéro: {devis.numero}")
        print(f"   Template ID: {devis.template_id}")
        print(f"   Thème: {devis.theme}")
        print(f"   Couleur primaire: {devis.primary_color}")
        print(f"   Show TVA: {devis.show_tva}")
        print(f"   Show Intitule: {devis.show_intitule}")
        print(f"   Date: {devis.date}")
        print()

print("\n" + "="*80)
print("✅ Vérification complétée")
print("="*80 + "\n")
