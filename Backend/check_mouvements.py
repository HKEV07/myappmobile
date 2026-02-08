#!/usr/bin/env python
import os
import django

os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
django.setup()

from core.models.models_tables import MouvementsBancaires, ComptesBancaires
from datetime import datetime

print("🔍 Vérification des mouvements bancaires de LAY CONSULTING (ID=332)\n")

# Comptes de LAY CONSULTING
comptes = ComptesBancaires.objects.filter(entreprise_id=332)

for compte in comptes:
    print(f"📊 Compte {compte.id}: {compte.nom_banque}")
    print(f"   IBAN: {compte.iban}")
    
    # Mouvements liés à ce compte
    mouvements = MouvementsBancaires.objects.filter(compte_bancaire_id=compte.id)
    print(f"   ✅ Mouvements trouvés: {mouvements.count()}")
    
    if mouvements.exists():
        # Afficher les dates
        dates = mouvements.values_list('date_operation', flat=True).distinct()
        min_date = min(dates) if dates else None
        max_date = max(dates) if dates else None
        print(f"   📅 Période: {min_date} → {max_date}")
        
        # Montants
        import django.db.models
        stats = mouvements.aggregate(
            total=django.db.models.Sum('montant'),
            count_credit=django.db.models.Count('id', filter=django.db.models.Q(sens='CREDIT')),
            count_debit=django.db.models.Count('id', filter=django.db.models.Q(sens='DEBIT'))
        )
        print(f"   💰 Statistiques:")
        print(f"      - Total: {stats['total']} MAD")
        print(f"      - Crédits: {stats['count_credit']}")
        print(f"      - Débits: {stats['count_debit']}")
        
        # Afficher les 3 premiers mouvements
        print(f"   📋 Premiers mouvements:")
        for m in mouvements[:3]:
            print(f"      - {m.date_operation}: {m.libelle} → {m.montant} MAD ({m.sens})")
    else:
        print(f"   ❌ Aucun mouvement")
    
    print()
