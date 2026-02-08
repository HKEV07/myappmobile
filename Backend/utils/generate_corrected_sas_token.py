import os
import traceback
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from azure.storage.blob import (
    generate_blob_sas,
    BlobSasPermissions,
)

# Permet de résoudre un id_document numérique vers son chemin
from core.models.models_tables import DocumentsImportes

load_dotenv()

STORAGE_ACCOUNT_NAME = os.getenv("STORAGE_ACCOUNT_NAME")
print("DEBUG STORAGE_ACCOUNT_NAME =", STORAGE_ACCOUNT_NAME)
CONTAINER_NAME = os.getenv("CONTAINER_NAME")
ACCOUNT_KEY = os.getenv("ACCOUNT_KEY")
prefix = f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net/{CONTAINER_NAME}/"


def generate_corrected_sas_token(blob_path: str) -> str | None:
    """Generate a SAS token for a blob with cleaned path."""
    try:
        clean_blob_path = blob_path.strip().lstrip('/')

        # Si on reçoit un identifiant numérique (ex: '2373'),
        # essayer de le résoudre via DocumentsImportes.id_document
        if clean_blob_path.isdigit():
            try:
                doc = DocumentsImportes.objects.filter(id_document=int(clean_blob_path)).first()
                if doc and doc.chemin_stockage:
                    # Extraire le chemin relatif après /container/ si présent
                    if doc.chemin_stockage.startswith(prefix):
                        clean_blob_path = doc.chemin_stockage[len(prefix):]
                        print(f"🔄 Résolu id_document {clean_blob_path} depuis DocumentsImportes -> blob_path = '{clean_blob_path}'")
                    else:
                        # Si le chemin_stockage contient aussi une URL complète incluse, essayer d'extraire après '/CONTAINER/'
                        parts = doc.chemin_stockage.split(f"/{CONTAINER_NAME}/")
                        if len(parts) > 1:
                            clean_blob_path = parts[1]
                        else:
                            clean_blob_path = doc.chemin_stockage
                        print(f"🔄 Résolu id_document {doc.id_document} -> blob_path = '{clean_blob_path}'")
                else:
                    print(f"⚠️ Aucun document trouvé pour id_document={clean_blob_path}")
            except Exception as e:
                print(f"⚠️ Erreur lors résolution id_document {clean_blob_path}: {e}")

        now_utc = datetime.now(timezone.utc)
        
        # ✅ CORRECTION: Augmenter la durée de validité à 24h
        start_time = now_utc - timedelta(minutes=5)  # 5 min de marge pour clock skew
        expiry_time = now_utc + timedelta(hours=24)  # 24h de validité
        
        print(f"🔐 Génération SAS token pour: {clean_blob_path}")
        print(f"   Start: {start_time.isoformat()}")
        print(f"   Expiry: {expiry_time.isoformat()}")

        sas_token = generate_blob_sas(
            account_name=STORAGE_ACCOUNT_NAME,
            container_name=CONTAINER_NAME,
            blob_name=clean_blob_path,
            account_key=ACCOUNT_KEY,
            permission=BlobSasPermissions(read=True),
            start=start_time,
            expiry=expiry_time,
            version="2020-04-08"
        )

        if sas_token:
            full_url = (
                f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net/"
                f"{CONTAINER_NAME}/{clean_blob_path}?{sas_token}#toolbar=1"
            )
            print(f"✅ SAS token généré avec succès")
            return full_url
        
        print(f"⚠️ Échec génération SAS token")
        return None

    except Exception as e:
        print(f"❌ Error generating SAS token: {e}")
        traceback.print_exc()
        return None