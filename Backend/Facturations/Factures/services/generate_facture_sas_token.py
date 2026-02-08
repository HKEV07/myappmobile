import os
from datetime import datetime, timedelta, timezone
from azure.storage.blob import BlobServiceClient, generate_blob_sas, BlobSasPermissions
from dotenv import load_dotenv

load_dotenv()

STORAGE_ACCOUNT_NAME = os.getenv("STORAGE_ACCOUNT_NAME")
CONTAINER_NAME = os.getenv("CONTAINER_NAME")
ACCOUNT_KEY = os.getenv("ACCOUNT_KEY")
CONNECTION_STRING = os.getenv("CONNECTION_STRING_B")


def generate_facture_sas_token(blob_path: str, facture_numero: str = None):
    """
    Génère un SAS token valide pour un fichier PDF de facture
    Retourne None si le blob n'existe pas
    """
    try:
        # Nettoyer le chemin
        clean_blob_path = blob_path.strip()
        if clean_blob_path.startswith('/'):
            clean_blob_path = clean_blob_path[1:]
        
        print(f"🔍 Génération SAS pour: {clean_blob_path}")
        
        # Vérifier que les clés sont disponibles
        if not all([STORAGE_ACCOUNT_NAME, CONTAINER_NAME, ACCOUNT_KEY, CONNECTION_STRING]):
            print("❌ Configuration Azure Storage manquante")
            return None

        # VÉRIFIER L'EXISTENCE DU BLOB
        blob_service_client = BlobServiceClient.from_connection_string(CONNECTION_STRING)
        blob_client = blob_service_client.get_blob_client(
            container=CONTAINER_NAME, 
            blob=clean_blob_path
        )
        
        if not blob_client.exists():
            print(f"❌ Blob non trouvé: {clean_blob_path}")
            return None
        
        print(f"✅ Blob trouvé dans Azure Storage")
        
        # Temps UTC avec timezone
        now_utc = datetime.now(timezone.utc)
        start_time = now_utc - timedelta(minutes=5)
        expiry_time = now_utc + timedelta(hours=24)

        sas_token = generate_blob_sas(
            account_name=STORAGE_ACCOUNT_NAME,
            container_name=CONTAINER_NAME,
            blob_name=clean_blob_path,
            account_key=ACCOUNT_KEY,
            permission=BlobSasPermissions(read=True),
            start=start_time,
            expiry=expiry_time,
            version="2020-08-04"
        )

        if not sas_token:
            print("❌ Token SAS vide")
            return None

        # Construire l'URL complète
        url = (
            f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net/"
            f"{CONTAINER_NAME}/{clean_blob_path}?{sas_token}"
        )

        # Ajouter le paramètre filename si fourni
        if facture_numero:
            safe_filename = f"Facture_{facture_numero.replace('/', '_')}.pdf"
            url += f"&filename={safe_filename}"

        print(f"✅ URL SAS générée (valide 24h)")
        return url

    except Exception as e:
        print(f"❌ Erreur génération SAS: {e}")
        import traceback
        traceback.print_exc()
        return None
