from django.utils import timezone
from Entreprises.models import Entreprises
from core.models.models_tables import Devis

from .gerer_reservations_devis import gerer_reservations_devis


def create_devis_service(data, user_id):
    """
    Crée un devis et gère les réservations.
    :param data: dict contenant les infos du devis
    :param user_id: id de l'utilisateur qui crée le devis
    :return: Devis object
    """
    print(f"\n🚀 DÉBUT create_devis_service()")
    print(f"   user_id: {user_id}")
    print(f"   entreprise_id: {data.get('entreprise_id')}")
    print(f"   numero: {data.get('numero')}")
    print(f"   items count: {len(data.get('items', []))}")
    
    # ---------- VALIDATION ENTREPRISE ----------
    entreprise = Entreprises.objects.filter(id=data["entreprise_id"]).first()
    if not entreprise:
        print(f"❌ Entreprise invalide: {data['entreprise_id']}")
        raise ValueError("Entreprise invalide")
    
    print(f"✅ Entreprise validée: {entreprise.id}")

    # ---------- CRÉATION DU DEVIS ----------
    print(f"📝 Création du devis...")
    
    try:
        devis = Devis.objects.create(
            numero=data["numero"],
            client_name=data["client_name"],
            client_address=data.get("client_address", ""),
            client_complement=data.get("client_complement", ""),
            client_postalcode=data.get("client_postalcode", ""),
            client_city=data.get("client_city", ""),
            client_country=data.get("client_country", ""),
            client_ice=data.get("client_ice", ""),
            client_telephone=data.get("client_telephone", ""),

            date=data["date"],
            intitule=data.get("intitule", ""),
            type=data.get("type", "devis"),
            reglement=data.get("reglement", ""),

            remise=float(data.get("remise", 0)),
            sous_total_ht=float(data.get("sous_total_ht", 0)),
            remise_global=float(data.get("remise_global", 0)),

            montant_ht=float(data["montant_ht"]),
            montant_ttc=float(data["montant_ttc"]),
            statut=data.get("statut", "Brouillon"),

            items=data.get("items", []),
            entreprise={"id": entreprise.id, "nom": entreprise.nom},
            entreprise_0=entreprise,
            logo=data.get("logo", None),
            encaisse=0.0,
            
            # Template customization
            template_id=data.get("template_id"),
            theme=data.get("theme"),
            primary_color=data.get("primary_color"),
            show_tva=data.get("show_tva", True),
            show_intitule=data.get("show_intitule", True),
            show_due_date=data.get("show_due_date", True),
            show_echance=data.get("show_echance", True),

            date_creation=timezone.now(),
            date_modification=timezone.now(),
        )
        print(f"✅ Devis créé: ID={devis.id}, numero={devis.numero}")
    except Exception as e:
        print(f"❌ Erreur lors de la création du devis: {e}")
        import traceback
        traceback.print_exc()
        raise

    # ---------- GESTION DES RÉSERVATIONS ----------
    succes_reservations = gerer_reservations_devis(
        devis.id,
        data.get("items", []),
        entreprise.id,
        user_id
    )

    if not succes_reservations:
        print("⚠️ Attention : Problème lors de la gestion des réservations")

    return devis
