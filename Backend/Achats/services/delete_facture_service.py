from urllib.parse import unquote
from azure.storage.blob import BlobServiceClient
from django.shortcuts import get_object_or_404
import os
# Import your Django models
from core.models.models_tables import (
    Factures,
    DocumentsImportes,
    EcrituresComptables,
    LignesEcritures
    
)
from Entreprises.models import Entreprises

from .get_paiement_id_by_facture_id import get_paiement_id_by_facture_id
from Achats.services.delete_link_between_invoice_and_mouvement import (
    delete_facture_from_db,
    delete_paiement_facture,
    valider_mouvement_bancaire,
    supprimer_tva_operation,
)


CONNECTION_STRING = os.getenv("CONNECTION_STRING_B")
CONTAINER_NAME = os.getenv("CONTAINER_NAME")

def delete_facture_service(file_url: str, entreprise_id: int):
    decoded_url = unquote(unquote(file_url))

    if f"{CONTAINER_NAME}/" not in decoded_url:
        raise ValueError(f"Impossible d'extraire le chemin du blob : {decoded_url}")

    blob_path = decoded_url.split(f"{CONTAINER_NAME}/", 1)[1].split("?")[0]

    # Azure blob client
    blob_service_client = BlobServiceClient.from_connection_string(CONNECTION_STRING)
    blob_client = blob_service_client.get_blob_client(container=CONTAINER_NAME, blob=blob_path)

    # Get document(s)
    url_sans_params = decoded_url.split("?")[0].split("#")[0]
    documents = DocumentsImportes.objects.filter(chemin_stockage=url_sans_params)
    if not documents.exists():
        raise ValueError(f"Aucun document trouvé pour {url_sans_params}")

    facture_id = None
    mouvement_bancaire_id = None
    deleted_factures = 0
    deleted_documents = 0

    for document in documents:
        # Get facture if exists
        facture = Factures.objects.filter(doc=document, entreprise_id=entreprise_id).first()
        if facture:
            facture_id = facture.id

            # Handle paiement
            paiement_id = get_paiement_id_by_facture_id(facture_id)
            if paiement_id:
                facture_id_deleted, mouvement_bancaire_id = delete_paiement_facture(paiement_id)
            else:
                print(f"⚠️ Aucun paiement trouvé pour la facture {facture_id}")

            # Delete related écritures and lignes
            ecritures = EcrituresComptables.objects.filter(facture_id=facture.id)
            for ecriture in ecritures:
                LignesEcritures.objects.filter(id_ecriture=ecriture.id).delete()
            ecritures.delete()

            # Delete facture
            facture.delete()
            deleted_factures += 1

        # Delete document
        document.delete()
        deleted_documents += 1

    # Validate bank movement and remove TVA if payment existed
    if facture_id and mouvement_bancaire_id:
        valider_mouvement_bancaire(mouvement_bancaire_id)
        supprimer_tva_operation(facture_id, entreprise_id)

    # Delete blob
    if blob_client.exists():
        blob_client.delete_blob()

    return {
        "message": "Facture(s), document(s) et fichiers associés supprimés avec succès",
        "deleted_factures": deleted_factures,
        "deleted_documents": deleted_documents
    }
