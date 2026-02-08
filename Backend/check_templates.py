#!/usr/bin/env python
"""
Script pour vérifier les templates existants et leurs couleurs
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Facturations.models.devis_facture_template import DevisFactureTemplate

print("\n" + "="*80)
print("📋 TEMPLATES EXISTANTS EN BASE DE DONNÉES")
print("="*80 + "\n")

templates = DevisFactureTemplate.objects.all()

if not templates:
    print("❌ Aucun template trouvé en base de données")
else:
    for template in templates:
        print(f"🏷️  Template ID: {template.id}")
        print(f"   Nom: {template.nom}")
        print(f"   Thème: {template.theme}")
        print(f"   Couleur primaire: {template.primary_color}")
        print(f"   Défaut: {template.is_default}")
        print(f"   Entreprise: {template.entreprise.nom if template.entreprise else 'N/A'}")
        print()

print("\n" + "="*80)
print("✅ Vérification complétée")
print("="*80 + "\n")
