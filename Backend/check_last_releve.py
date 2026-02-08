#!/usr/bin/env python3
"""
Script pour afficher les transactions OpenAI avec les montants les plus élevés
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models.models_tables import MouvementsBancaires, Releve

# Récupérer le dernier relevé
last_releve = Releve.objects.order_by('-id').first()

if last_releve:
    print(f"\n{'='*80}")
    print(f"📋 DERNIER RELEVÉ INSÉRÉ - ID: {last_releve.id}")
    print(f"{'='*80}")
    print(f"Période: {last_releve.date_init} → {last_releve.date_end}")
    print(f"Solde initial: {last_releve.solde_init} MAD")
    print(f"Solde final: {last_releve.solde_end} MAD")
    print(f"Différence: {float(last_releve.solde_end) - float(last_releve.solde_init):.2f} MAD\n")
    
    # Récupérer les mouvements
    mouvements = MouvementsBancaires.objects.filter(releve=last_releve).order_by('-montant')[:15]
    
    print(f"{'='*80}")
    print(f"💰 TOP 15 MONTANTS LES PLUS ÉLEVÉS (PAR SENS)")
    print(f"{'='*80}\n")
    
    credits = []
    debits = []
    
    for mouvement in mouvements:
        if mouvement.sens == 'CREDIT':
            credits.append(mouvement)
        else:
            debits.append(mouvement)
    
    print(f"📥 CRÉDITS ({len(credits)}):")
    for m in credits:
        print(f"  {m.date_operation} | {m.montant:>12.2f} MAD | {m.libelle[:50]}")
    
    print(f"\n📤 DÉBITS ({len(debits)}):")
    for m in debits:
        print(f"  {m.date_operation} | {m.montant:>12.2f} MAD | {m.libelle[:50]}")
    
    print(f"\n{'='*80}\n")
    
    # Calculer les totaux
    all_mouvements = MouvementsBancaires.objects.filter(releve=last_releve)
    
    total_credits = sum(float(m.montant) for m in all_mouvements if m.sens == 'CREDIT')
    total_debits = sum(float(m.montant) for m in all_mouvements if m.sens == 'DEBIT')
    total_transactions = all_mouvements.count()
    
    print(f"📊 TOTAUX POUR CE RELEVÉ:")
    print(f"{'='*80}")
    print(f"Total transactions: {total_transactions}")
    print(f"Total crédits: {total_credits:>12.2f} MAD")
    print(f"Total débits: {total_debits:>12.2f} MAD")
    print(f"Différence (C-D): {total_credits - total_debits:>12.2f} MAD")
    print(f"Attendu (solde_end - solde_init): {float(last_releve.solde_end) - float(last_releve.solde_init):>12.2f} MAD")
    print(f"Écart: {abs((total_credits - total_debits) - (float(last_releve.solde_end) - float(last_releve.solde_init))):>12.2f} MAD")
    print(f"{'='*80}\n")

else:
    print("❌ Aucun relevé trouvé")
