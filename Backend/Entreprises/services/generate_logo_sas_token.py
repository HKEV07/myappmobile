from azure.storage.blob import generate_blob_sas, BlobSasPermissions
from datetime import datetime, timedelta, timezone
import os
from dotenv import load_dotenv
load_dotenv()

# Constantes Azure
STORAGE_ACCOUNT_NAME = os.getenv("STORAGE_ACCOUNT_NAME")
CONTAINER_NAME = os.getenv("CONTAINER_NAME")
ACCOUNT_KEY = os.getenv("ACCOUNT_KEY")

def generate_logo_sas_token(blob_path):
    """
    Génère un token SAS pour un logo d'entreprise
    Valide pendant 7 jours (les logos changent rarement)
    """
    try:
        clean_blob_path = blob_path.strip()
        if clean_blob_path.startswith('/'):
            clean_blob_path = clean_blob_path[1:]
        
        print(f"🔍 Blob path logo nettoyé: '{clean_blob_path}'")
        
        now_utc = datetime.now(timezone.utc)
        start_time = now_utc
        expiry_time = now_utc + timedelta(days=7)
        
        print(f"⏰ Plage SAS LOGO - Début: {start_time}, Expiration: {expiry_time}")
        
        if not all([STORAGE_ACCOUNT_NAME, CONTAINER_NAME, ACCOUNT_KEY]):
            print("❌ Configuration Azure Storage manquante")
            return None
        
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
        
        if sas_token:
            full_url = f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net/{CONTAINER_NAME}/{clean_blob_path}?{sas_token}"
            print(f"✅ SAS URL logo générée (valide 7 jours): {full_url}")
            return full_url
        else:
            print("❌ Token SAS logo vide")
            return None
            
    except Exception as e:
        print(f"❌ Erreur génération SAS logo: {str(e)}")
        import traceback
        traceback.print_exc()
        return None