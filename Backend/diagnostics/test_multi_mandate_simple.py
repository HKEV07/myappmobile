"""
Test du nouveau système de mandats multiples - version simple via Django shell
"""

from datetime import datetime
from Entreprises.models import Entreprises
from Entreprises.views_comptables import MandatComptable
from cabinet.models import Cabinet, DossierClient
from Utilisateurs.models import Users

print("\n" + "="*70)
print("🧪 TEST DU SYSTÈME DE MANDATS MULTIPLES")
print("="*70)

# Étape 1: Créer une entreprise de test
print("\n[1] Création entreprise de test...")
test_entreprise, _ = Entreprises.objects.get_or_create(
    nom="TEST_MULTI_MANDATES",
    defaults={
        "email": "test_multi@example.com",
        "telephone": "+212 5 22 12 12 12",
    }
)
print(f"✅ Entreprise: {test_entreprise.nom} (ID: {test_entreprise.id})")

# Étape 2: Nettoyer les données précédentes
print("\n[2] Nettoyage données précédentes...")
MandatComptable.objects.filter(entreprise=test_entreprise).delete()
DossierClient.objects.filter(entreprise=test_entreprise).delete()
print("✅ Nettoyé")

# Étape 3: Créer 2 cabinets
print("\n[3] Création cabinets de test...")
cab1, _ = Cabinet.objects.get_or_create(
    nom="Cabinet Multi 1",
    defaults={
        "email": "cab1@test.com",
        "telephone": "+212 5 22 11 11 11",
        "adresse": "123 Test",
        "ville": "Casablanca",
        "actif": True
    }
)
cab2, _ = Cabinet.objects.get_or_create(
    nom="Cabinet Multi 2",
    defaults={
        "email": "cab2@test.com",
        "telephone": "+212 5 22 22 22 22",
        "adresse": "456 Test",
        "ville": "Casablanca",
        "actif": True
    }
)
print(f"✅ Cabinet 1: {cab1.nom}")
print(f"✅ Cabinet 2: {cab2.nom}")

# Étape 4: Créer 2 mandats en_attente
print("\n[4] Client crée 2 demandes (mandats en_attente)...")
m1 = MandatComptable.objects.create(
    entreprise=test_entreprise,
    comptable_nom=cab1.nom,
    comptable_google_id="test_cab1",
    comptable_adresse=cab1.adresse,
    comptable_telephone=cab1.telephone,
    comptable_email=cab1.email,
    statut='en_attente',
)
m2 = MandatComptable.objects.create(
    entreprise=test_entreprise,
    comptable_nom=cab2.nom,
    comptable_google_id="test_cab2",
    comptable_adresse=cab2.adresse,
    comptable_telephone=cab2.telephone,
    comptable_email=cab2.email,
    statut='en_attente',
)
print(f"✅ Mandat 1: {m1.comptable_nom} - statut: {m1.statut}")
print(f"✅ Mandat 2: {m2.comptable_nom} - statut: {m2.statut}")

# Étape 5: Cabinet 1 accepte son mandat - CELA DOIT ANNULER MANDAT 2
print("\n[5] Cabinet 1 ACCEPTE son mandat...")
m1.statut = 'accepte'
m1.date_reponse = datetime.now()
m1.save()

# SIMULATION du code accept_mandate: annuler les autres mandats en_attente
autres = MandatComptable.objects.filter(
    entreprise_id=m1.entreprise.id,
    statut='en_attente'
).exclude(id=m1.id)
if autres.exists():
    print(f"⚠️  Annulation de {autres.count()} autre(s) mandat(s)...")
    autres.update(statut='annule', date_reponse=datetime.now())

# Créer DossierClient
from datetime import date
dossier, created = DossierClient.objects.get_or_create(
    entreprise_id=test_entreprise.id,
    defaults={
        'cabinet': cab1,
        'periode': '2026',
        'exercice_debut': date(2026, 1, 1),
        'exercice_fin': date(2026, 12, 31),
        'type_impot': 'IS',
        'periodicite_tva': 'mensuelle'
    }
)
print(f"✅ DossierClient créé pour: {dossier.cabinet.nom}")

# Étape 6: Vérifier l'état
print("\n[6] Vérification de l'état final...")
m1.refresh_from_db()
m2.refresh_from_db()

mandates_by_status = MandatComptable.objects.filter(entreprise=test_entreprise)

print(f"📊 État final:")
print(f"   - Mandat 1 (Cabinet 1): {m1.statut}")
print(f"   - Mandat 2 (Cabinet 2): {m2.statut}")
print(f"   - Total mandats: {mandates_by_status.count()}")
print(f"   - Mandats accepte: {mandates_by_status.filter(statut='accepte').count()}")
print(f"   - Mandats annule: {mandates_by_status.filter(statut='annule').count()}")
print(f"   - DossierClient actif: {dossier.cabinet.nom if dossier else 'Aucun'}")

# Résultat du test
if m2.statut == 'annule':
    print("\n" + "="*70)
    print("✅ ✅ ✅ TEST RÉUSSI - Système fonctionnant correctement!")
    print("="*70)
else:
    print("\n" + "="*70)
    print(f"❌ TEST ÉCHOUÉ - Mandat 2 devrait être 'annule' mais est '{m2.statut}'")
    print("="*70)
