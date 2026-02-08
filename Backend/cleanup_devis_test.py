#!/usr/bin/env python3
"""
Nettoyer les devis et détacher YLUNOR du cabinet
"""
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models.models_tables import Devis
from Entreprises.models import Entreprises
from Entreprises.views_comptables import MandatComptable

print("\n" + "="*80)
print("🧹 NETTOYAGE: Supprimer devis 439, 440 et détacher YLUNOR du cabinet")
print("="*80 + "\n")

# Étape 1: Supprimer les devis
print("📋 ÉTAPE 1: Supprimer les devis 439 et 440")
print("-"*80)

for did in [439, 440]:
    try:
        d = Devis.objects.get(id=did)
        print(f"✅ Suppression du devis {did} (Statut: {d.statut})")
        d.delete()
        print(f"   Supprimé avec succès")
    except Devis.DoesNotExist:
        print(f"❌ Devis {did} non trouvé")
    except Exception as e:
        print(f"❌ Erreur: {e}")

# Étape 2: Trouver et détacher YLUNOR du cabinet
print("\n📋 ÉTAPE 2: Détacher YLUNOR du cabinet")
print("-"*80)

try:
    ylunor = Entreprises.objects.get(nom="YLUNOR")
    print(f"✅ Entreprise YLUNOR trouvée (ID: {ylunor.id})")
    
    # Trouver les mandats pour cette entreprise
    mandats = MandatComptable.objects.filter(entreprise=ylunor)
    
    if mandats.exists():
        count = mandats.count()
        for mandat in mandats:
            print(f"   Suppression du mandat: {mandat.comptable_nom} - Statut: {mandat.statut}")
            mandat.delete()
        print(f"✅ {count} mandat(s) supprimé(s)")
    else:
        print(f"ℹ️ Aucun mandat trouvé pour YLUNOR")
    
    # Vérifier qu'il n'y a plus de lien
    mandats_check = MandatComptable.objects.filter(entreprise=ylunor)
    if not mandats_check.exists():
        print(f"✅ YLUNOR est maintenant détaché du cabinet")
    
except Entreprises.DoesNotExist:
    print(f"❌ Entreprise YLUNOR non trouvée")

# Étape 3: Résumé
print("\n📊 RÉSUMÉ")
print("-"*80)

devis_count = Devis.objects.filter(id__in=[439, 440]).count()
print(f"Devis 439, 440 restants: {devis_count} (should be 0)")

try:
    ylunor = Entreprises.objects.get(nom="YLUNOR")
    mandats_count = MandatComptable.objects.filter(entreprise=ylunor).count()
    print(f"Mandats YLUNOR: {mandats_count} (should be 0)")
except:
    pass

print("\n✅ Nettoyage terminé!")
print("="*80 + "\n")
print("🚀 Vous pouvez maintenant faire un test end-to-end propre:")
print("   1. Client: Demander un nouveau devis")
print("   2. Cabinet: Répondre au devis")
print("   3. Client: Voir la réponse et l'accepter")
print("   4. Système: Créer automatiquement le MandatComptable")
print("\n")
