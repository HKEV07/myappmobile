"""
Service pour créer un devis validé à partir de la réponse d'un cabinet
Utilisé quand le client accepte une proposition de devis
"""
from django.utils import timezone
from datetime import date, timedelta
from core.models.models_tables import Devis
from Entreprises.models import Entreprises
from cabinet.models import Cabinet


def create_devis_from_cabinet_response(devis_brouillon, entreprise, cabinet, user_id=None):
    """
    Crée un nouveau devis validé à partir de la réponse du cabinet
    
    Args:
        devis_brouillon: Le devis initial en Brouillon avec la réponse du cabinet
        entreprise: L'objet Entreprises
        cabinet: L'objet Cabinet qui a répondu
        user_id: ID de l'utilisateur (optionnel)
    
    Returns:
        Devis: Le nouveau devis créé avec statut "Envoyé"
    """
    print(f"\n{'='*60}")
    print(f"📝 CRÉATION DEVIS À PARTIR DE LA RÉPONSE CABINET")
    print(f"{'='*60}")
    
    # Récupérer les items du devis brouillon
    items_dict = {}
    if isinstance(devis_brouillon.items, dict):
        items_dict = devis_brouillon.items
    elif isinstance(devis_brouillon.items, list):
        for item in devis_brouillon.items:
            if isinstance(item, dict):
                items_dict.update(item)
    
    # Récupérer la réponse du cabinet
    cabinet_reponse = items_dict.get('cabinet_reponse', {})
    cabinet_info = items_dict.get('cabinet_info', {})
    
    if not cabinet_reponse:
        print(f"❌ Pas de réponse cabinet trouvée dans le devis brouillon")
        raise ValueError("Pas de réponse cabinet dans le devis brouillon")
    
    print(f"✅ Réponse cabinet trouvée:")
    print(f"   - Prestation: {cabinet_reponse.get('prestation_proposee', '')[:50]}...")
    print(f"   - Tarif: {cabinet_reponse.get('tarif_propose', 0)} MAD")
    print(f"   - Durée: {cabinet_reponse.get('duree_mission', '')}")
    
    # Générer un nouveau numéro de devis
    last_devis = Devis.objects.filter(entreprise_0=entreprise).order_by('-id').first()
    current_year = date.today().year
    devis_count = (last_devis.id + 1) if last_devis else 1
    nouveau_numero = f"DEV{current_year}{str(entreprise.id).zfill(4)}{str(devis_count).zfill(4)}"
    
    print(f"📋 Nouveau numéro de devis: {nouveau_numero}")
    
    # Calculer la date d'échéance (selon la durée de mission)
    date_echeance = date.today()
    duree_mission = cabinet_reponse.get('duree_mission', '')
    
    # Parser la durée (ex: "3 mois", "30 jours", etc.)
    if 'mois' in duree_mission.lower():
        try:
            nb_mois = int(''.join(filter(str.isdigit, duree_mission)))
            date_echeance = date.today() + timedelta(days=nb_mois * 30)
        except:
            date_echeance = date.today() + timedelta(days=30)
    elif 'jours' in duree_mission.lower():
        try:
            nb_jours = int(''.join(filter(str.isdigit, duree_mission)))
            date_echeance = date.today() + timedelta(days=nb_jours)
        except:
            date_echeance = date.today() + timedelta(days=30)
    else:
        # Par défaut : 30 jours
        date_echeance = date.today() + timedelta(days=30)
    
    print(f"📅 Date d'échéance calculée: {date_echeance}")
    
    # Créer les items du devis (prestations proposées)
    tarif_propose = float(cabinet_reponse.get('tarif_propose', 0))
    prestation_desc = cabinet_reponse.get('prestation_proposee', '')
    details_supp = cabinet_reponse.get('details_supplementaires', '')
    
    # Construire la description complète
    description_complete = prestation_desc
    if details_supp:
        description_complete += f"\n\n{details_supp}"
    
    # Items du devis
    devis_items = [
        {
            "id": 1,
            "designation": f"Prestations comptables - {duree_mission}",
            "description": description_complete,
            "quantity": 1,
            "unit": "forfait",
            "unitPrice": tarif_propose,
            "tva": 20,  # TVA par défaut (ajustable)
            "amountHT": tarif_propose,
        }
    ]
    
    # Calculs
    montant_ht = tarif_propose
    montant_tva = montant_ht * 0.20  # TVA 20%
    montant_ttc = montant_ht + montant_tva
    
    print(f"💰 Montants calculés:")
    print(f"   - HT: {montant_ht:.2f} MAD")
    print(f"   - TVA (20%): {montant_tva:.2f} MAD")
    print(f"   - TTC: {montant_ttc:.2f} MAD")
    
    # Créer le nouveau devis
    try:
        nouveau_devis = Devis.objects.create(
            numero=nouveau_numero,
            
            # Infos client (entreprise)
            client_name=entreprise.nom,
            client_address=entreprise.adresse or "",
            client_complement="",
            client_postalcode="",  # Pas de code_postal sur Entreprises, champ laissé vide
            client_city="",  # Pas de champ ville sur Entreprises, champ laissé vide
            client_country="Maroc",
            client_ice="",
            client_telephone="",
            
            # Dates
            date=date.today(),
            
            # Détails du devis
            intitule=f"Prestations comptables - {cabinet.nom}",
            type="Devis",
            reglement=duree_mission,
            
            # Montants
            remise=0,
            sous_total_ht=montant_ht,
            remise_global=0,
            montant_ht=montant_ht,
            montant_ttc=montant_ttc,
            
            # Statut : "Envoyé" car déjà validé par le client
            statut="Envoyé",
            
            # Items
            items=devis_items,
            
            # Entreprise
            entreprise={"id": entreprise.id, "nom": entreprise.nom},
            entreprise_0=entreprise,
            
            # Logo du cabinet (si disponible)
            logo=str(cabinet.logo) if cabinet.logo else None,
            
            # Encaissement
            encaisse=0.0,
            
            # Métadonnées
            date_creation=timezone.now(),
            date_modification=timezone.now(),
            
            # Lien vers le devis brouillon original
            activation_token=f"from_brouillon_{devis_brouillon.id}",
        )
        
        print(f"✅ Nouveau devis créé:")
        print(f"   - ID: {nouveau_devis.id}")
        print(f"   - Numéro: {nouveau_devis.numero}")
        print(f"   - Statut: {nouveau_devis.statut}")
        print(f"   - Montant TTC: {nouveau_devis.montant_ttc:.2f} MAD")
        print(f"{'='*60}\n")
        
        # Marquer l'ancien devis brouillon comme "Converti"
        devis_brouillon.statut = "Converti"
        devis_brouillon.save()
        print(f"✅ Devis brouillon {devis_brouillon.numero} marqué comme 'Converti'")
        
        return nouveau_devis
        
    except Exception as e:
        print(f"❌ Erreur lors de la création du devis: {e}")
        import traceback
        traceback.print_exc()
        raise