from datetime import datetime, timedelta, timezone
import os
from azure.storage.blob import BlobServiceClient, generate_blob_sas, BlobSasPermissions
from dotenv import load_dotenv
load_dotenv()

STORAGE_ACCOUNT_NAME = os.getenv("STORAGE_ACCOUNT_NAME")
CONTAINER_NAME = os.getenv("CONTAINER_NAME")
ACCOUNT_KEY = os.getenv("ACCOUNT_KEY")
CONNECTION_STRING = os.getenv("CONNECTION_STRING_B")

def generate_devis_sas_token(blob_path):
    """
    Génère un token SAS pour les PDFs de devis avec vérification d'existence
    """
    try:
        # Nettoyer le blob path
        clean_blob_path = blob_path.strip()
        if clean_blob_path.startswith('/'):
            clean_blob_path = clean_blob_path[1:]
        
        print(f"🔍 Blob path devis nettoyé: '{clean_blob_path}'")
        
        # ⭐ VÉRIFIER SI LE BLOB EXISTE
        try:
            blob_service_client = BlobServiceClient.from_connection_string(CONNECTION_STRING)
            blob_client = blob_service_client.get_blob_client(
                container=CONTAINER_NAME, 
                blob=clean_blob_path
            )
            
            if blob_client.exists():
                print(f"✅ Blob trouvé dans Azure Storage: {clean_blob_path}")
                props = blob_client.get_blob_properties()
                print(f"📊 Propriétés blob - Taille: {props.size} bytes, Dernière modification: {props.last_modified}")
            else:
                print(f"❌ BLOB INTROUVABLE dans Azure Storage: {clean_blob_path}")
                
                # Lister les blobs disponibles pour debug
                container_client = blob_service_client.get_container_client(CONTAINER_NAME)
                parts = clean_blob_path.split('/')
                if len(parts) >= 2:
                    prefix = f"{parts[0]}/{parts[1]}/"
                    print(f"🔎 Liste des blobs avec le préfixe '{prefix}':")
                    
                    blob_list = list(container_client.list_blobs(name_starts_with=prefix))
                    if blob_list:
                        print(f"   ✅ {len(blob_list)} blob(s) trouvé(s):")
                        for blob in blob_list[:10]:
                            print(f"   📄 {blob.name}")
                    else:
                        print(f"   ⚠️ Aucun blob trouvé avec ce préfixe")
                
                return None
                
        except Exception as e:
            print(f"⚠️ Erreur lors de la vérification du blob: {str(e)}")
        
        # Vérifier la configuration
        if not all([STORAGE_ACCOUNT_NAME, CONTAINER_NAME, ACCOUNT_KEY]):
            print("❌ Configuration Azure Storage manquante")
            return None
        
        # ⭐ CORRECTION : Ajouter une marge de 5 minutes avant l'heure actuelle
        now_utc = datetime.now(timezone.utc)
        print(f"🕐 Temps UTC actuel: {now_utc.isoformat()}")
        
        # ✅ Début 5 minutes AVANT l'heure actuelle (marge de sécurité)
        start_time = now_utc - timedelta(minutes=5)
        
        # Expiration dans 24 heures
        expiry_time = now_utc + timedelta(hours=24)
        
        print(f"⏰ Plage SAS - Début: {start_time.isoformat()}, Expiration: {expiry_time.isoformat()}")
        print(f"✅ Marge de sécurité: Le token est valide 5 minutes avant maintenant")
        
        # Générer le token SAS
        sas_token = generate_blob_sas(
            account_name=STORAGE_ACCOUNT_NAME,
            container_name=CONTAINER_NAME,
            blob_name=clean_blob_path,
            account_key=ACCOUNT_KEY,
            permission=BlobSasPermissions(read=True),
            start=start_time,
            expiry=expiry_time
        )
        
        if sas_token:
            full_url = f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net/{CONTAINER_NAME}/{clean_blob_path}?{sas_token}"
            print(f"✅ SAS URL devis générée (valide 24h)")
            return full_url
        else:
            print("❌ Token SAS devis vide")
            return None
            
    except Exception as e:
        print(f"❌ Erreur génération SAS devis: {str(e)}")
        import traceback
        traceback.print_exc()
        return None
