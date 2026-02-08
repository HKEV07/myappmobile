# myapp/services/azure_storage_service.py
 
import os
import uuid
from django.conf import settings
from azure.storage.blob import BlobServiceClient, ContentSettings
from werkzeug.utils import secure_filename
from Documents.stocke_doc import stocke_documents_importes
from dotenv import load_dotenv
import mimetypes
 
 
load_dotenv()
 
# Variables depuis settings.py (ou .env)
STORAGE_ACCOUNT_NAME =  os.getenv("STORAGE_ACCOUNT_NAME")
STORAGE_ACCOUNT_KEY =  os.getenv("STORAGE_ACCOUNT_KEY")
CONTAINER_URL =  os.getenv("CONTAINER_URL")
CONNECTION_STRING =  os.getenv("CONNECTION_STRING")
print("STORAGE_ACCOUNT_NAME =", STORAGE_ACCOUNT_NAME)
print("STORAGE_ACCOUNT_KEY =", STORAGE_ACCOUNT_KEY)
print("CONTAINER_URL =", CONTAINER_URL)
print("CONNECTION_STRING =", CONNECTION_STRING)
 
temp_storage = {}
 
 
def storage_file(filename, file_obj, operation, user, id):
    """
    Upload un fichier (PDF, image, etc.) vers Azure Blob Storage
   
    Args:
        file_obj: Fichier reçu via Flask request.files ou BytesIO avec attribut 'name'
    """
    try:
       
        # 2️⃣ Lire le contenu
        file_obj.seek(0)
        file_bytes = file_obj.read()
        if len(file_bytes) == 0:
            return {"error": "❌ Fichier vide", "success": False}, 400
        file_obj.seek(0)
 
        file_name = filename
        # 4️⃣ Déterminer le bon Content-Type selon l'extension
        content_type, _ = mimetypes.guess_type(file_name)
        if not content_type:
            content_type = "application/octet-stream"  # par défaut
        print(f"🧾 Type MIME détecté : {content_type}")
 
        # 5️⃣ Construire le chemin sur Azure
        blob_name = f"{user}/{operation}/{file_name}"
 
        # 6️⃣ Initialiser le client Azure
        blob_service_client = BlobServiceClient.from_connection_string(CONNECTION_STRING)
        container_name = CONTAINER_URL.split("/")[-1]
        container_client = blob_service_client.get_container_client(container_name)
        print("CONNECTION_STRING =", CONNECTION_STRING)
        print("CONTAINER_URL =", CONTAINER_URL)
        print("FILE_NAME =", file_name)
        print("USER =", user)
        print("OPERATION =", operation)
 
        # Créer le conteneur si besoin
        try:
            container_client.create_container()
        except Exception as e:
            if "ContainerAlreadyExists" not in str(e):
                print(f"⚠️ Erreur container: {e}")
 
        # 7️⃣ Uploader le fichier avec le bon type MIME ET content_disposition
        blob_client = container_client.get_blob_client(blob_name)
       
        # 🔥 CORRECTION PRINCIPALE : Ajouter content_disposition="inline"
        blob_client.upload_blob(
            file_bytes,
            overwrite=True,
            content_settings=ContentSettings(
                content_type=content_type,
                content_disposition="inline"  # ✅ Forcer l'affichage dans le navigateur
            )
        )
 
        # 8️⃣ Générer l'URL publique
        blob_url = f"{CONTAINER_URL}/{blob_name}"
        temp_storage["last_blob_url"] = blob_url
        print(f"✅ Fichier uploadé: {blob_name} ({content_type}, inline)")
 
        # 9️⃣ Sauvegarder l'entrée en base
        doc_id = stocke_documents_importes(file_name, blob_url, id)
        return doc_id
 
    except Exception as e:
        print(f"❌ Erreur upload Azure : {e}")
        return {"error": str(e), "success": False}, 500
