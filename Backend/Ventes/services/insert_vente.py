from datetime import datetime
from django.db import transaction
from django.core.exceptions import ValidationError
from Utilisateurs.models import Users, UtilisateursEntreprises
from Entreprises.models import Entreprises
from core.models.models_tables import (
    Exercices,
    Factures,
    ClientFournisseur,
    EcrituresComptables,
)
from Achats.services.prepare_data_for_ecritures_comptable_insert import prepare_data_for_ecritures_comptable_inserte
from Achats.services.insert_ecriture_comptable import insert_ecriture_comptable
from Achats.services.insert_into_table_ligne_ecriture import insert_into_table_ligne_ecriture
from .generate_lignes_from_facture import generate_lignes_from_facture_vente
from .get_tiers_id import get_tiers_id
from .parse_date import parse_date


@transaction.atomic
def ventes_insert(facture_data, entreprise_id):
    """
    Insère ou met à jour une facture de vente via ORM Django, 
    avec gestion des écritures comptables et lignes.
    
    Args:
        facture_data (dict): données de la facture
        entreprise_id (int): id de l'entreprise active
    """
    try:
        # 0. Parser la date
        if facture_data.get('date_facture'):
            facture_data['date_facture'] = parse_date(facture_data['date_facture'])
        else:
            facture_data['date_facture'] = None

        # 1. Récupération entreprise
        entreprise = Entreprises.objects.filter(id=entreprise_id).first()
        if not entreprise:
            return {"error": "Entreprise introuvable"}

        # 2. Exercice actif
        exercice = (
            Exercices.objects.filter(entreprise=entreprise, statut="ouvert")
            .order_by("-annee")
            .first()
        )
        if not exercice:
            exercice = (
                Exercices.objects.filter(entreprise=entreprise)
                .order_by("-annee")
                .first()
            )
        exercice_id = exercice.id if exercice else None
        if not exercice_id:
            return {"error": "Aucun exercice trouvé pour cette entreprise."}

        # 3. Récupération client
        client, created = Users.objects.get_or_create(
            first_name=facture_data.get("client"),
            defaults={"created_at": datetime.now()}
        )
        tiers_id = get_tiers_id(facture_data.get("client"), entreprise)

        # 4. Vérifier si facture existe déjà (sans tenir compte de la date_facture)
        facture = Factures.objects.filter(
            numero_facture=facture_data.get("numero_facture"),
            entreprise=entreprise
        ).first()

        if facture:
            # Mise à jour
            facture.categorie_id = facture_data.get("categorie_id")
            facture.save()

            if facture_data.get("categorie_id"):
                facture_info = prepare_data_for_ecritures_comptable_inserte(facture.id,entreprise_id)
                if facture_info:
                    insert_ecriture_comptable(facture_info)
                lignes_vente = generate_lignes_from_facture_vente(facture.id)
                if lignes_vente:
                    insert_into_table_ligne_ecriture(lignes_vente)
            return {"status": "updated", "facture_id": facture.id}

        else:
            # Insertion
            new_facture = Factures.objects.create(
                entreprise=entreprise,
                tiers_id=tiers_id,
                exercice=exercice,
                client=client,
                type=facture_data.get("type"),
                montant_ht=facture_data.get("ht"),
                montant_tva=facture_data.get("tva"),
                montant_ttc=facture_data.get("ttc"),
                statut="en_attente",
                type_facture="vente",
                statut_paiement="non_paye",
                date_facture=facture_data.get("date_facture"),
                id_journal=facture_data.get("id_journal"),
                categorie_id=facture_data.get("categorie_id"),
                numero_facture=facture_data.get("numero_facture"),
                doc_id=facture_data.get("id_doc"),
                date_import=datetime.now()
            )
            if facture_data.get("categorie_id"):
                facture_info = prepare_data_for_ecritures_comptable_inserte(new_facture.id,entreprise_id)
                if facture_info:
                    insert_ecriture_comptable(facture_info)
                lignes_vente = generate_lignes_from_facture_vente(new_facture.id)
                if lignes_vente:
                    insert_into_table_ligne_ecriture(lignes_vente)
            return {"status": "inserted", "facture_id": new_facture.id}
    except Exception as e:
        return {"error": str(e)}
