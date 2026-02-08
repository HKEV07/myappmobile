#!/usr/bin/env python3
"""
Diagnostic complète des données bancaires
"""
import os
import sys
import django

# Configure Django settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

django.setup()

from core.models.models_tables import ComptesBancaires, MouvementsBancaires, Entreprises
from Revision.models import RapprochementBancaire
from django.db.models import Sum, Min, Max

print("🔍 DIAGNOSTIC COMPLET...")

# Voir les comptes disponibles
print("\n📊 COMPTES BANCAIRES:")
comptes = ComptesBancaires.objects.all()
print(f"   Total: {comptes.count()}")
for compte in comptes:
    print(f"   ID={compte.id}, Banque={compte.nom_banque}, IBAN={compte.iban}, Entreprise={compte.entreprise_id}")

# Voir les mouvements
print(f"\n📋 MOUVEMENTS BANCAIRES TOTAUX: {MouvementsBancaires.objects.count()}")
if MouvementsBancaires.objects.exists():
    # Grouper par compte
    comptes_ids = MouvementsBancaires.objects.values('compte_bancaire_id').distinct()
    for compte_id_dict in comptes_ids:
        compte_id = compte_id_dict['compte_bancaire_id']
        count = MouvementsBancaires.objects.filter(compte_bancaire_id=compte_id).count()
        # Trouver les dates min/max
        dates = MouvementsBancaires.objects.filter(compte_bancaire_id=compte_id).aggregate(
            min_date=Min('date_operation'),
            max_date=Max('date_operation')
        )
        print(f"   Compte {compte_id}: {count} mouvements ({dates['min_date']} → {dates['max_date']})")

# Vérifier les entreprises
print(f"\n🏢 ENTREPRISES: {Entreprises.objects.count()}")
for entreprise in Entreprises.objects.all():
    # Essayer les deux noms possibles
    try:
        nom = entreprise.nom
    except:
        try:
            nom = entreprise.name
        except:
            nom = "?"
    try:
        id_ent = entreprise.id_entreprise
    except:
        id_ent = entreprise.id
    print(f"   ID={id_ent}, Nom={nom}")

# Vérifier les rapprochements
print(f"\n📌 RAPPROCHEMENTS: {RapprochementBancaire.objects.count()}")
for rapport in RapprochementBancaire.objects.all()[:10]:
    print(f"   ID={rapport.id}, Compte={rapport.compte_bancaire_id}, Période={rapport.date_debut}→{rapport.date_fin}, Statut={rapport.statut}")

print("\n✅ Diagnostic terminé!")
