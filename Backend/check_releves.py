#!/usr/bin/env python
import os
import django

os.environ['DJANGO_SETTINGS_MODULE'] = 'config.settings'
django.setup()

from core.models.models_tables import Releve, ComptesBancaires

print("🔍 Vérification des soldes des comptes bancaires de LAY CONSULTING (ID=332)\n")

for compte in ComptesBancaires.objects.filter(entreprise_id=332):
    releves = Releve.objects.filter(compte_bancaire_id=compte.id).order_by('-date_end')
    
    print(f"📊 Compte {compte.id}: {compte.nom_banque}")
    print(f"   IBAN: {compte.iban}")
    print(f"   Relevés trouvés: {releves.count()}")
    
    if releves.exists():
        last_r = releves[0]
        print(f"   ✅ Dernier relevé:")
        print(f"      - ID: {last_r.id}")
        print(f"      - Date: {last_r.date_init} → {last_r.date_end}")
        print(f"      - Solde fin: {last_r.solde_end} {last_r.devise if hasattr(last_r, 'devise') else 'MAD'}")
    else:
        print(f"   ❌ Aucun relevé trouvé")
    print()
