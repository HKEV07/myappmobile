from datetime import datetime
from django.contrib.auth.models import User
from core.models.models_tables import (
     ClientFournisseur,
    Exercices, Factures
)
from Utilisateurs.models import UtilisateursEntreprises
from .generate_lignes_from_facture import generate_lignes_from_facture_achat
from .insert_into_table_ligne_ecriture import insert_into_table_ligne_ecriture
from .insert_ecriture_comptable import insert_ecriture_comptable
from .prepare_data_for_ecritures_comptable_insert import prepare_data_for_ecritures_comptable_inserte

def parse_date(date_str):
    """Convertit une date string en objet date, accepte plusieurs formats"""
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Format de date invalide : {date_str}")

def achats_insert(facture_data, entreprise_id):
    """Insère ou met à jour une facture achat"""
    try:
        facture_data['date_facture'] = parse_date(facture_data['date_facture'])

        # --- Récupération entreprise ---
        # entreprise = (
        #     UtilisateursEntreprises.objects
        #     .select_related('user')
        #     .filter(user__email=email)
        #     .values_list('entreprise_id', flat=True)
        #     .first()
        # )
        # if not entreprise:
        #     return {"error": "Entreprise introuvable"}
        # entreprise_id = entreprise

        # --- Récupération fournisseur ---
        fournisseur, created = ClientFournisseur.objects.get_or_create(
            nom=facture_data['fournisseur'],
            type='fournisseur',
            entreprise_id=entreprise_id
        )
        tiers_id = fournisseur.id

        # --- Exercice actif ---
        exercice = (
            Exercices.objects
            .filter(entreprise_id=entreprise_id, statut='ouvert')
            .order_by('-annee')
            .first()
        )
        exercice_id = exercice.id if exercice else None

        # --- Vérifier si facture existe déjà ---
        facture = Factures.objects.filter(
            numero_facture=facture_data['numero_facture'],
            entreprise_id=entreprise_id,
            date_facture=facture_data['date_facture']
        ).first()

        if facture:
            # Mise à jour
            facture.categorie_id = facture_data['categorie_id']
            facture.save()

            facture_info = prepare_data_for_ecritures_comptable_inserte(facture.id, entreprise_id)
            insert_ecriture_comptable(facture_info)
            lignes_achat = generate_lignes_from_facture_achat(facture.id)
            if lignes_achat:
                insert_into_table_ligne_ecriture(lignes_achat)

            return {"status": "updated", "facture_id": facture.id}

        else:
            # Insertion
            new_facture = Factures.objects.create(
                entreprise_id=entreprise_id,
                tiers_id=tiers_id,
                exercice_id=exercice_id,
                type=facture_data['type'],
                montant_ht=facture_data['ht'],
                montant_tva=facture_data['tva'],
                montant_ttc=facture_data['ttc'],
                statut='À Payer',
                type_facture='achat',
                statut_paiement='non_paye',
                date_facture=facture_data['date_facture'],
                id_journal=facture_data['id_journal'],
                categorie_id=facture_data['categorie_id'],
                numero_facture=facture_data['numero_facture'],
                doc_id=facture_data.get('id_doc')
            )
            return {"status": "inserted", "facture_id": new_facture.id}

    except Exception as e:
        return {"error": str(e)}
