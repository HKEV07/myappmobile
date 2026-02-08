"""
Script pour tester que les devis sont bien trouvés par le cabinet
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models.models_tables import Devis
from cabinet.models import Cabinet
from Utilisateurs.models import Users

print("🔍 TEST: Devis reçus par le cabinet\n")

# Chercher le cabinet "Experts & Advisory Group..."
cabinet_name = "Experts & Advisory Group"
cabinet = Cabinet.objects.filter(nom__icontains=cabinet_name).first()

if cabinet:
    print(f"✅ Cabinet trouvé: {cabinet.nom}")
    print(f"   ID: {cabinet.id}\n")
    
    # Trouver les devis pour ce cabinet
    all_devis = Devis.objects.exclude(statut__in=['Approuvé']).order_by('-date_creation')
    
    matching_devis = []
    for devis in all_devis:
        if devis.items and isinstance(devis.items, dict):
            cabinet_info = devis.items.get('cabinet_info', {})
            cabinet_nom_in_devis = cabinet_info.get('nom', '').strip()
            
            if cabinet_nom_in_devis == cabinet.nom.strip():
                matching_devis.append(devis)
                print(f"✅ Devis trouvé:")
                print(f"   - Numéro: {devis.numero}")
                print(f"   - Statut: {devis.statut}")
                print(f"   - Entreprise: {devis.entreprise_0.nom if devis.entreprise_0 else 'N/A'}")
                print(f"   - Cabinet dans items: {cabinet_nom_in_devis}")
                print(f"   - Date: {devis.date_creation or devis.date}\n")
    
    print(f"📊 Total devis pour ce cabinet: {len(matching_devis)}")
else:
    print(f"❌ Cabinet non trouvé: {cabinet_name}")
