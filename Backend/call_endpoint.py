#!/usr/bin/env python
"""
Exécute directement la logique de liaison des entreprises au cabinet
Utilise Django shell pour éviter les problèmes de PYTHONPATH
"""
import os
import sys
import django

# Ajouter le répertoire courant au path
sys.path.insert(0, os.getcwd())

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Claris.settings')

try:
    django.setup()
except Exception as e:
    print(f"❌ Erreur Django setup: {e}")
    print(f"   Vérifiez que vous êtes dans le répertoire Backend")
    print(f"   Répertoire courant: {os.getcwd()}")
    sys.exit(1)

from cabinet.models import Cabinet, DossierClient

cabinet_id = 18

print("\n" + "="*60)
print(f"🔗 Liaison des entreprises au cabinet ID {cabinet_id}")
print("="*60 + "\n")

try:
    cabinet = Cabinet.objects.get(id=cabinet_id)
    print(f"✅ Cabinet trouvé: {cabinet.nom}\n")
    
    # Trouver tous les DossierClient pour ce cabinet
    dossiers = DossierClient.objects.filter(cabinet=cabinet)
    entreprises_a_lier = set()
    
    for dossier in dossiers:
        if dossier.entreprise:
            entreprises_a_lier.add(dossier.entreprise)
    
    print(f"📝 {len(entreprises_a_lier)} entreprises trouvées avec des dossiers\n")
    
    # Lier chaque entreprise au cabinet
    liees = 0
    for entreprise in entreprises_a_lier:
        ancien_cabinet = entreprise.cabinet
        entreprise.cabinet = cabinet
        entreprise.save()
        
        if ancien_cabinet != cabinet:
            liees += 1
            print(f"✅ {entreprise.nom} lié au cabinet {cabinet.nom}")
            if ancien_cabinet:
                print(f"   (était auparavant lié à: {ancien_cabinet.nom})")
        else:
            print(f"ℹ️  {entreprise.nom} était déjà lié à ce cabinet")
    
    print(f"\n" + "="*60)
    print(f"✅ Liaison terminée: {liees} entreprises liées")
    print("="*60 + "\n")
    
except Cabinet.DoesNotExist:
    print(f"❌ Cabinet ID {cabinet_id} non trouvé")
    sys.exit(1)
except Exception as e:
    print(f"❌ Erreur: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
