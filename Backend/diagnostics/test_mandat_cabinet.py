#!/usr/bin/env python
import os
import sys
import django

# Configure Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Entreprises.views_comptables import MandatComptable
from Entreprises.models import Entreprises
from cabinet.models import Cabinet
from django.db import connection

print("\n" + "="*70)
print("🔧 TEST CRÉATION MANDAT AVEC CABINET")
print("="*70)

# 1. Vérifier si la colonne cabinet_id existe
with connection.cursor() as cursor:
    try:
        cursor.execute("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name='mandats_comptables' AND column_name='cabinet_id'
        """)
        result = cursor.fetchone()
        if result:
            print("\n✅ Colonne cabinet_id existe déjà")
        else:
            print("\n⚠️ Colonne cabinet_id n'existe pas, création...")
            cursor.execute("""
                ALTER TABLE mandats_comptables 
                ADD COLUMN cabinet_id INTEGER REFERENCES cabinet_cabinet(id) ON DELETE CASCADE
            """)
            print("✅ Colonne cabinet_id créée")
    except Exception as e:
        print(f"⚠️ Erreur colonne: {e}")

# 2. Récupérer l'entreprise YLUNOR et le Cabinet
try:
    entreprise = Entreprises.objects.get(nom='YLUNOR')
    cabinet = Cabinet.objects.get(id=18)
    
    print(f"\nEntreprise: {entreprise.nom}")
    print(f"Cabinet: {cabinet.nom}")
    
    # 3. Supprimer les anciens mandats en attente pour test
    old_count = MandatComptable.objects.filter(
        entreprise=entreprise,
        statut='en_attente'
    ).count()
    
    if old_count > 0:
        print(f"\nSuppression de {old_count} anciens mandats en attente...")
        MandatComptable.objects.filter(
            entreprise=entreprise,
            statut='en_attente'
        ).delete()
    
    # 4. Créer un nouveau mandat
    mandat = MandatComptable.objects.create(
        entreprise=entreprise,
        cabinet=cabinet,
        comptable_nom=cabinet.nom,
        comptable_google_id=f'direct_{cabinet.id}',
        comptable_telephone=cabinet.telephone or '',
        comptable_adresse=cabinet.adresse or '',
        comptable_email=cabinet.email or '',
        statut='en_attente'
    )
    
    print(f"\n✅ Mandat créé:")
    print(f"   ID: {mandat.id}")
    print(f"   Entreprise: {mandat.entreprise.nom}")
    print(f"   Cabinet: {mandat.cabinet.nom if mandat.cabinet else 'NULL'}")
    print(f"   Comptable: {mandat.comptable_nom}")
    print(f"   Statut: {mandat.statut}")
    
    # 5. Vérifier que list_pending_mandates le trouvera
    print(f"\n🔍 TEST RECHERCHE:")
    mandates = MandatComptable.objects.filter(
        statut='en_attente',
        cabinet_id=cabinet.id
    )
    print(f"   Trouvé: {mandates.count()} mandat(s) avec cabinet_id={cabinet.id}")
    
except Exception as e:
    print(f"\n❌ Erreur: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "="*70 + "\n")
