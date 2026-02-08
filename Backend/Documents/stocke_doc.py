from datetime import date as dt
from core.models.models_tables import DocumentsImportes  # adapte le chemin à ton app

def stocke_documents_importes(file_name, blob_url, user_id, date_import=None, statut='en_attente_OCR'):
    """
    Insère un document dans la table documents_importes en utilisant l’ORM Django.

    Args:
        file_name (str): nom du fichier
        blob_url (str): chemin physique ou URL du fichier
        user_id (int): ID de l'utilisateur
        date_import (date, optionnel): date d'import, par défaut aujourd'hui
        statut (str, optionnel): statut du document, par défaut 'en_attente_OCR'

    Returns:
        int: ID du document inséré
    """
    if date_import is None:
        date_import = dt.today()

    try:
        # ✅ Création via ORM
        document = DocumentsImportes.objects.create(
            nom_fichier=file_name,
            chemin_stockage=blob_url,
            date_import=date_import,
            utilisateur_id=user_id,
            statut_traitement=statut
        )

        print("✅ Document inséré avec succès via ORM ! ID =", document.id_document)
        return document.id_document

    except Exception as e:
        print(f"❌ Erreur lors de l'insertion ORM : {e}")
        return None
