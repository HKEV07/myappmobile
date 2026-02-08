#!/usr/bin/env python
"""Créer un mandat de test directement en base de données"""
import sqlite3

DB_PATH = '/Users/yousseflasfar/TECH/Claris_V2/Backend/db.sqlite3'

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

try:
    # 1. Supprimer les anciens
    print("Suppression des anciens mandats en attente pour YLUNOR...")
    cursor.execute("""
        DELETE FROM mandats_comptables 
        WHERE entreprise_id = (SELECT id FROM entreprises WHERE nom='YLUNOR')
          AND statut = 'en_attente'
    """)
    
    # 2. Créer le nouveau
    print("Création du nouveau mandat pour Cabinet 18...")
    cursor.execute("""
        INSERT INTO mandats_comptables (
            entreprise_id, cabinet_id, comptable_nom, comptable_google_id, 
            comptable_adresse, comptable_telephone, comptable_email, 
            statut, date_creation
        ) SELECT
            e.id, 18, c.nom, 'direct_18',
            c.adresse, c.telephone, c.email,
            'en_attente', datetime('now')
        FROM entreprises e, cabinets c
        WHERE e.nom = 'YLUNOR' AND c.id = 18
    """)
    
    conn.commit()
    
    # 3. Vérifier
    cursor.execute("""
        SELECT 
            mc.id, e.nom, c.nom, mc.comptable_nom, mc.statut
        FROM mandats_comptables mc
        LEFT JOIN entreprises e ON mc.entreprise_id = e.id
        LEFT JOIN cabinets c ON mc.cabinet_id = c.id
        WHERE e.nom = 'YLUNOR'
        ORDER BY mc.id DESC
        LIMIT 5
    """)
    
    results = cursor.fetchall()
    
    print("\n✅ RÉSULTAT:")
    for row in results:
        print(f"  ID:{row[0]} | Entreprise:{row[1]} | Cabinet:{row[2]} | Comptable:{row[3]} | Statut:{row[4]}")
        
    if len(results) > 0:
        print(f"\n✅ SUCCESS - {len(results)} mandat(s) créé(s)")
    else:
        print("\n⚠️ Aucun mandat trouvé")
    
except Exception as e:
    print(f"❌ ERREUR: {e}")
    import traceback
    traceback.print_exc()

finally:
    conn.close()
