"""
Test du flux Devis → Mandat automatique via Signal Django
"""

from datetime import date, datetime
from decimal import Decimal
from Entreprises.models import Entreprises
from Entreprises.views_comptables import MandatComptable
from core.models.models_tables import Devis
from cabinet.models import Cabinet, DossierClient

print("\n" + "="*70)
print("🧪 TEST: Signal Devis → Mandat Automatique")
print("="*70)

# 1️⃣ Créer une entreprise de test
print("\n[1] Créer entreprise de test...")
test_entreprise, _ = Entreprises.objects.get_or_create(
    nom="TEST_SIGNAL_DEVIS",
    defaults={
        "email": "test_signal@example.com",
        "secteur": "Test"
    }
)
print(f"✅ Entreprise: {test_entreprise.nom} (ID: {test_entreprise.id})")

# 2️⃣ Nettoyer données précédentes
print("\n[2] Nettoyage...")
Devis.objects.filter(entreprise_0=test_entreprise).delete()
MandatComptable.objects.filter(entreprise=test_entreprise).delete()
DossierClient.objects.filter(entreprise=test_entreprise).delete()
print("✅ Nettoyé")

# 3️⃣ Créer un devis
print("\n[3] Création devis en 'Brouillon'...")
devis = Devis.objects.create(
    numero="DV-TEST-2026-001",
    client_name="Client Test",
    client_address="123 Test",
    client_city="Casablanca",
    date=date(2026, 1, 20),
    montant_ht=Decimal("1000.00"),
    montant_ttc=Decimal("1200.00"),
    statut="Brouillon",
    entreprise_0=test_entreprise
)
print(f"✅ Devis créé: #{devis.numero}")
print(f"   Statut: {devis.statut}")

# 4️⃣ Compter mandats avant validation
print("\n[4] Avant validation...")
mandats_avant = MandatComptable.objects.filter(entreprise=test_entreprise).count()
print(f"   Mandats: {mandats_avant}")

# 5️⃣ Valider le devis (cela doit déclencher le signal)
print("\n[5] VALIDATION du devis → changement en 'Validé'...")
devis.statut = "Validé"
devis.date_modification = datetime.now()
devis.save()
print(f"✅ Devis statut mis à jour: {devis.statut}")

# 6️⃣ Compter mandats après validation
print("\n[6] Après validation...")
mandats_apres = MandatComptable.objects.filter(entreprise=test_entreprise).count()
print(f"   Mandats: {mandats_apres}")

# 7️⃣ Vérifier le mandat créé
print("\n[7] Vérification du mandat créé...")
mandats = MandatComptable.objects.filter(
    entreprise=test_entreprise,
    statut='en_attente'
)

if mandats.exists():
    mandat = mandats.first()
    print(f"✅ ✅ ✅ MANDAT CRÉÉ PAR LE SIGNAL!")
    print(f"   - ID: {mandat.id}")
    print(f"   - Entreprise: {mandat.entreprise.nom}")
    print(f"   - Statut: {mandat.statut}")
    print(f"   - Date création: {mandat.date_creation}")
    print(f"\n" + "="*70)
    print("✅ TEST RÉUSSI - Signal fonctionne parfaitement!")
    print("="*70)
else:
    print(f"❌ ❌ ❌ ERREUR - Aucun mandat créé!")
    print(f"   Le signal ne s'est probablement pas déclenché")
    print(f"   Vérifiez que le signal est enregistré dans Facturations/apps.py")
    print(f"\n" + "="*70)
    print("❌ TEST ÉCHOUÉ")
    print("="*70)
