from Dashboard.services.get_financial_overview import get_financial_overview
# from Banque.services.get_sold_init import get_last_solde_initial
# NOTE: get_last_solde_initial removed with Banque module

entreprise_id = 280

print('\n' + '=' * 70)
print('VÉRIFICATION DES CHIFFRES DASHBOARD')
print('=' * 70)

# Solde initial / Trésorerie
treso = get_last_solde_initial(entreprise_id)
print(f'\n🏦 TRÉSORERIE:')
print(f'   Calculée: {treso:,.2f} MAD')
print(f'   Dashboard affiche: 0 MAD')
match_treso = abs(treso) < 1
print(f'   Vérification: {match_treso and "✅ CORRECT" or "❌ INCOHÉRENT"}')

# Overview financier
print(f'\n💼 APERÇU FINANCIER (01/01/2025 à 05/01/2026):')
overview = get_financial_overview(None, entreprise_id, '2025-01-01', '2026-01-05')
if overview:
    ca = overview['chiffre_affaires']
    charges = overview['charges_exploitation']
    resultat = overview['resultat_exploitation']
    treso_api = overview['solde_tresorerie']
    
    print(f'\n   CA:')
    print(f'      Calculé: {ca:,.0f} MAD')
    print(f'      Dashboard: 115,700 MAD')
    print(f'      Vérif: {abs(ca - 115700) < 100 and "✅" or "❌"}')
    
    print(f'\n   CHARGES:')
    print(f'      Calculé: {charges:,.0f} MAD')
    print(f'      Dashboard: 129,300 MAD')
    print(f'      Vérif: {abs(charges - 129300) < 100 and "✅" or "❌"}')
    
    print(f'\n   RÉSULTAT:')
    print(f'      Calculé: {resultat:,.0f} MAD')
    print(f'      Dashboard: -13,600 MAD')
    print(f'      Vérif: {abs(resultat - (-13600)) < 100 and "✅" or "❌"}')
    
    print(f'\n   TRÉSORERIE (API):')
    print(f'      Calculé: {treso_api:,.0f} MAD')
    print(f'      Dashboard: 0 MAD')
    print(f'      Vérif: {abs(treso_api) < 1 and "✅" or "❌"}')
else:
    print('   ❌ Erreur: overview est None')

print('\n' + '=' * 70)
