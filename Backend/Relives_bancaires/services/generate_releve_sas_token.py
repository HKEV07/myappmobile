import os
import traceback
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from azure.storage.blob import (
    generate_blob_sas,
    BlobSasPermissions,
)

load_dotenv()

STORAGE_ACCOUNT_NAME = os.getenv("STORAGE_ACCOUNT_NAME")
CONTAINER_NAME = os.getenv("CONTAINER_NAME")
ACCOUNT_KEY = os.getenv("ACCOUNT_KEY")
prefix = f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net/{CONTAINER_NAME}/"


def generate_corrected_sas_token(blob_path: str) -> str | None:
    """Generate a SAS token for a blob with cleaned path."""
    try:
        clean_blob_path = blob_path.strip().lstrip('/')
        now_utc = datetime.now(timezone.utc)
        start_time = now_utc - timedelta(hours=2)
        expiry_time = now_utc + timedelta(hours=2)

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
            return (
                f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net/"
                f"{CONTAINER_NAME}/{clean_blob_path}?{sas_token}#toolbar=1"
            )
        return None

    except Exception as e:
        print(f"❌ Error generating SAS token: {e}")
        traceback.print_exc()
        return None