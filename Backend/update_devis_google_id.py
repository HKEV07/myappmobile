"""
Script pour mettre à jour les devis existants avec le comptable_google_id
à partir du google_id du MandatComptable lié (s'il existe)
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models.models_tables import Devis
from Entreprises.views_comptables import MandatComptable
from Entreprises.models import Entreprises

print("🔍 Recherche des devis sans comptable_google_id...")

# Trouver tous les devis en cours
all_devis = Devis.objects.filter(
    statut__in=['Brouillon', 'Réponse en attente']
)

# Filtrer ceux sans comptable_google_id
devis_without_google_id = []
for d in all_devis:
    if not d.items or not d.items.get('comptable_google_id'):
        devis_without_google_id.append(d)

print(f"✅ Trouvé {len(devis_without_google_id)} devis sans google_id\n")

updated_count = 0
for devis in devis_without_google_id:
    # Chercher un MandatComptable avec le même nom de cabinet
    mandat = MandatComptable.objects.filter(
        entreprise=devis.entreprise_0,
        comptable_nom=devis.client_name
    ).first()
    
    if mandat and mandat.comptable_google_id:
        # Mettre à jour les items
        if not devis.items:
            devis.items = {}
        
        devis.items['comptable_google_id'] = mandat.comptable_google_id
        devis.save()
        
        print(f"✅ Devis {devis.numero}: google_id ajouté ({mandat.comptable_google_id})")
        updated_count += 1
    else:
        print(f"⚠️  Devis {devis.numero}: Pas de mandat lié trouvé")

print(f"\n✅ Mise à jour complétée: {updated_count} devis modifiés")
