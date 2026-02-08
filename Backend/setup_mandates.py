#!/usr/bin/env python
"""
Script pour ajouter la colonne cabinet_id et un mandat de test
"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.db import connection
from Entreprises.models.Entreprises import MandatComptable
from Entreprises.models import Entreprises
from cabinet.models import Cabinet

def add_cabinet_column():
    """Ajouter la colonne cabinet_id si elle n'existe pas"""
    with connection.cursor() as cursor:
        try:
            # Vérifier si la table existe
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name='mandats_comptables'
            """)
            table_exists = cursor.fetchone() is not None
            
            if not table_exists:
                print("✅ Création de la table mandats_comptables...")
                cursor.execute("""
                    CREATE TABLE mandats_comptables (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        entreprise_id INTEGER NOT NULL REFERENCES entreprises(id),
                        cabinet_id INTEGER REFERENCES cabinets(id) ON DELETE CASCADE,
                        comptable_nom VARCHAR(255) NOT NULL,
                        comptable_google_id VARCHAR(255) NOT NULL,
                        comptable_adresse TEXT,
                        comptable_telephone VARCHAR(20),
                        comptable_email VARCHAR(254),
                        statut VARCHAR(50) DEFAULT 'en_attente',
                        date_creation DATETIME AUTO DEFAULT CURRENT_TIMESTAMP,
                        date_reponse DATETIME
                    )
                """)
                connection.commit()
                print("✅ Table créée avec succès")
            else:
                # Vérifier si la colonne exists
                cursor.execute("PRAGMA table_info(mandats_comptables)")
                columns = [row[1] for row in cursor.fetchall()]
                
                if 'cabinet_id' not in columns:
                    print("✅ Création de la colonne cabinet_id...")
                    cursor.execute("""
                        ALTER TABLE mandats_comptables 
                        ADD COLUMN cabinet_id INTEGER REFERENCES cabinets(id) ON DELETE CASCADE
                    """)
                    connection.commit()
                    print("✅ Colonne créée avec succès")
                else:
                    print("✅ Colonne cabinet_id existe déjà")
                
        except Exception as e:
            print(f"⚠️ Erreur: {e}")
            import traceback
            traceback.print_exc()
            return False
    return True

def create_test_mandate():
    """Créer un mandat de test"""
    try:
        entreprise = Entreprises.objects.get(nom='YLUNOR')
        cabinet = Cabinet.objects.get(id=18)
        
        # Supprimer les anciens
        MandatComptable.objects.filter(
            entreprise=entreprise,
            statut='en_attente'
        ).delete()
        
        # Créer le nouveau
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
        
        print(f"\n✅ Mandat créé: ID={mandat.id}")
        print(f"   Entreprise: {mandat.entreprise.nom}")
        print(f"   Cabinet: {mandat.cabinet.nom}")
        print(f"   Comptable: {mandat.comptable_nom}")
        print(f"   Statut: {mandat.statut}")
        
        # Vérifier
        found = MandatComptable.objects.filter(
            statut='en_attente',
            cabinet_id=cabinet.id
        ).count()
        print(f"\n🔍 Vérification: {found} mandat(s) trouvé(s) avec cabinet_id={cabinet.id}")
        
        return True
        
    except Exception as e:
        print(f"❌ Erreur création mandat: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("\n" + "="*70)
    print("🔧 CONFIGURATION MANDATS - CABINET")
    print("="*70 + "\n")
    
    if add_cabinet_column() and create_test_mandate():
        print("\n" + "="*70)
        print("✅ SUCCÈS - Vous pouvez maintenant tester!")
        print("="*70 + "\n")
        sys.exit(0)
    else:
        print("\n" + "="*70)
        print("❌ ERREUR - Vérifiez les logs ci-dessus")
        print("="*70 + "\n")
        sys.exit(1)
