import os
from dotenv import load_dotenv
from azure.identity import ClientSecretCredential
from azure.keyvault.secrets import SecretClient
from urllib.parse import quote_plus

# Charger les variables d'environnement
load_dotenv()

AZURE_CLIENT_ID = os.getenv("AZURE_CLIENT_ID")
AZURE_TENANT_ID = os.getenv("AZURE_TENANT_ID")
AZURE_CLIENT_SECRET = os.getenv("AZURE_CLIENT_SECRET")
KEYVAULT_URI = os.getenv("KEYVAULT_URI")
DB_SECRET_NAME = os.getenv("DB_SECRET_NAME")
AZURE_REGION = os.getenv("AZURE_REGION", "francecentral")  # ✅ Défaut à France Central


def parse_libpq_to_url(libpq_str: str) -> str:
    """Convertit une chaîne libpq en URL PostgreSQL"""
    parts = dict(kv.split("=", 1) for kv in libpq_str.strip().split() if "=" in kv)

    # Encodage du mot de passe
    password = quote_plus(parts.get("password", ""))

    return (
        f"postgres://{parts.get('user')}:{password}"
        f"@{parts.get('host')}:{parts.get('port')}/{parts.get('dbname')}"
        f"?sslmode={parts.get('sslmode', 'require')}"
    )

def get_connection_string_from_keyvault():
    """Récupère la chaîne de connexion depuis Azure Key Vault"""
    
    # ✅ Vérifier les variables d'environnement
    if not all([AZURE_CLIENT_ID, AZURE_TENANT_ID, AZURE_CLIENT_SECRET, KEYVAULT_URI, DB_SECRET_NAME]):
        raise ValueError("⛔ Variables d'environnement manquantes pour la connexion Key Vault.")
    
    # print(f"🔐 Connexion à Key Vault  dans la région {AZURE_REGION}")

    credential = ClientSecretCredential(
        tenant_id=AZURE_TENANT_ID,
        client_id=AZURE_CLIENT_ID,
        client_secret=AZURE_CLIENT_SECRET
    )
    
    client = SecretClient(vault_url=KEYVAULT_URI, credential=credential)
    raw_conn = client.get_secret(DB_SECRET_NAME).value
    # print("🔍 RAW SECRET FROM KEY VAULT:", raw_conn)

    return parse_libpq_to_url(raw_conn)
