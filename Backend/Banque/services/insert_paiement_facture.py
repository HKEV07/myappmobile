from django.contrib.auth.models import User
from core.models.models_tables import (
    Factures,
    MouvementsBancaires,
    PaiementsFactures
)
from Utilisateurs.models import UtilisateursEntreprises

def insert_paiement_facture(entreprise_id, numero_facture, date_operation, montant, libelle, date_paiement, type_facture=None):
    """
    Insère un paiement en liant Facture + Mouvement Bancaire en utilisant l'ORM Django.
    """

    print("➡️ insert_paiement_facture reçu entreprise_id :", entreprise_id)

    # 1) Récupérer la facture
    # Si type_facture est fourni, l'utiliser pour filtrer
    facture_query = Factures.objects.filter(
        numero_facture=numero_facture,
        entreprise_id=entreprise_id
    )
    
    if type_facture:
        facture_query = facture_query.filter(type_facture=type_facture)
    
    facture = facture_query.first()

    if not facture:
        raise ValueError(f"Facture {numero_facture} introuvable pour entreprise {entreprise_id}.")

    # 2) Récupérer le mouvement bancaire
    mouvement = MouvementsBancaires.objects.filter(
        date_operation=date_operation,
        montant=montant,
        libelle=libelle,
        compte_bancaire__entreprise_id=entreprise_id
    ).first()

    if not mouvement:
        raise ValueError(
            f"Mouvement bancaire introuvable : {libelle} | {montant} | {date_operation}"
        )

    # 3) Créer le paiement
    paiement = PaiementsFactures.objects.create(
        facture=facture,
        mouvement_bancaire=mouvement,
        montant_paye=montant,
        date_paiement=date_paiement
    )

    print("✅ Paiement enregistré avec succès")

    return paiement.id, facture.id, mouvement.id

