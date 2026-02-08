#!/usr/bin/env python
import os
import sqlite3

# Get database path
db_path = '/Users/yousseflasfar/TECH/Claris_V2/Backend/db.sqlite3'

# Connect to DB
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Find accepted mandate for YLUNOR (entreprise_id=334)
cursor.execute("""
    SELECT id, comptable_nom, statut, date_creation
    FROM mandats_comptables
    WHERE entreprise_id = 334 AND statut IN ('accepte', 'en_attente')
""")

mandates = cursor.fetchall()
if mandates:
    print(f"✅ Mandats trouvés pour YLUNOR (ID: 334)")
    for m in mandates:
        m_id, comptable, statut, date_creation = m
        print(f"\n📋 Mandat:")
        print(f"   - ID: {m_id}")
        print(f"   - Cabinet: {comptable}")
        print(f"   - Statut: {statut}")
        print(f"   - Date: {date_creation}")
        
        # Cancel it
        cursor.execute("""
            UPDATE mandats_comptables
            SET statut = 'annule'
            WHERE id = ?
        """, (m_id,))
        conn.commit()
        
        print(f"   ✅ Mandat annulé!")
else:
    print("❌ Aucun mandat trouvé pour YLUNOR")

conn.close()
