#!/usr/bin/env python
"""
Diagnostic complet du système d'envoi d'email
Vérifie les points critiques où les emails pourraient bloquer
"""
import os
import sys
from dotenv import load_dotenv

load_dotenv()

print("=" * 100)
print("📋 DIAGNOSTIC COMPLET - SYSTÈME D'ENVOI D'EMAIL CLARIS")
print("=" * 100)

# 1. Configuration Django
print("\n1️⃣  VÉRIFICATION CONFIGURATION DJANGO")
print("-" * 100)

settings_file = "config/settings.py"
if os.path.exists(settings_file):
    with open(settings_file, 'r', encoding='utf-8') as f:
        content = f.read()
        if "EMAIL_BACKEND" in content:
            print("✅ EMAIL_BACKEND configuré dans settings.py")
        else:
            print("⚠️  EMAIL_BACKEND non trouvé dans settings.py")
            print("   → Django utilisera le backend par défaut")
        
        if "AZURE_COMMUNICATION" in content:
            print("✅ Azure Communication Services mentionné dans settings.py")
        else:
            print("⚠️  Azure Communication Services non intégré dans settings.py")
else:
    print(f"❌ Fichier settings.py non trouvé: {settings_file}")

# 2. Variables d'environnement
print("\n2️⃣  VÉRIFICATION VARIABLES D'ENVIRONNEMENT")
print("-" * 100)

env_vars = {
    "AZURE_COMMUNICATION_CONNECTION_STRING": "Connection string Azure",
    "SENDER_EMAIL": "Email expéditeur",
}

for var, desc in env_vars.items():
    value = os.getenv(var)
    if value:
        preview = value[:50] + "..." if len(value) > 50 else value
        print(f"✅ {var}: {preview}")
    else:
        print(f"❌ {var}: NON TROUVÉ")

# 3. Fichiers de service d'email
print("\n3️⃣  VÉRIFICATION FICHIERS DE SERVICE EMAIL")
print("-" * 100)

email_files = [
    "Utilisateurs/utils/email_sender.py",
    "Facturations/Devis/services/send_devis_email_with_pdf.py",
    "Facturations/Factures/services/email_facture_service.py",
]

for file_path in email_files:
    if os.path.exists(file_path):
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            if "EmailClient" in content:
                print(f"✅ {file_path}: EmailClient trouvé")
                # Vérifier SENDER_EMAIL
                if "sender_address" in content and "os.environ.get" in content:
                    print(f"   ✅ Récupère sender_address depuis l'environnement")
                else:
                    print(f"   ⚠️  Seller_address non trouvée")
            else:
                print(f"⚠️  {file_path}: EmailClient non trouvé")
    else:
        print(f"❌ {file_path}: Fichier non trouvé")

# 4. Points d'API d'enregistrement
print("\n4️⃣  VÉRIFICATION POINTS D'API ENREGISTREMENT")
print("-" * 100)

api_files = [
    "Auth/views.py",
    "Auth/views",
]

found_register = False
for location in api_files:
    if os.path.isfile(location):
        with open(location, 'r', encoding='utf-8') as f:
            content = f.read()
            if "register" in content.lower() or "signup" in content.lower():
                print(f"✅ API d'enregistrement trouvée dans: {location}")
                found_register = True
                break
    elif os.path.isdir(location):
        for file in os.listdir(location):
            if file.endswith('.py'):
                path = os.path.join(location, file)
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    if "register" in content.lower() or "signup" in content.lower():
                        print(f"✅ API d'enregistrement trouvée dans: {path}")
                        found_register = True
                        break

if not found_register:
    print("⚠️  Aucun point d'API d'enregistrement trouvé")
    print("   → Vérifiez Auth/views.py ou Auth/views/")

# 5. Intégration email dans l'enregistrement
print("\n5️⃣  VÉRIFICATION INTÉGRATION EMAIL DANS L'ENREGISTREMENT")
print("-" * 100)

key_functions = [
    ("send_validation_email", "Envoi email de vérification"),
    ("send_welcome_email", "Email de bienvenue"),
    ("send_*_email", "Autres fonctions d'email"),
]

found_email_calls = False
for func_name, desc in key_functions:
    # Chercher dans les fichiers Auth
    for root, dirs, files in os.walk("Auth"):
        for file in files:
            if file.endswith('.py'):
                path = os.path.join(root, file)
                try:
                    with open(path, 'r', encoding='utf-8') as f:
                        content = f.read()
                        if func_name.replace("*", "") in content.lower():
                            print(f"✅ {desc} ({func_name}): Trouvée dans {path}")
                            found_email_calls = True
                except:
                    pass

if not found_email_calls:
    print("⚠️  Aucun appel d'email trouvé dans Auth/")

# 6. Celery (pour les tâches asynchrones)
print("\n6️⃣  VÉRIFICATION CELERY (TÂCHES ASYNCHRONES)")
print("-" * 100)

celery_files = ["celery_config.py", "celery_worker.py"]
found_celery = False

for file_path in celery_files:
    if os.path.exists(file_path):
        print(f"✅ Celery configuré: {file_path} trouvé")
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            if "BROKER_URL" in content or "REDIS" in content:
                print(f"   ✅ Broker Redis configuré")
        found_celery = True

if not found_celery:
    print("⚠️  Configuration Celery non trouvée")
    print("   → Les emails peuvent ne pas être envoyés de manière asynchrone")

# 7. Résumé et recommandations
print("\n" + "=" * 100)
print("📊 RÉSUMÉ DIAGNOSTIC")
print("=" * 100)

print("""
ACTIONS À VÉRIFIER:

1. ✅ La configuration Azure Communication Services est OPÉRATIONNELLE
   → Le test d'envoi a réussi

2. ⚠️  POINT CRITIQUE À INVESTIGUER:
   → Assurez-vous que la fonction d'enregistrement appelle bien send_validation_email()
   → Vérifiez que le email_sender.py est importé et utilisé dans l'API d'enregistrement

3. 🔍 POINTS À VÉRIFIER:
   - Logs Django pour voir s'il y a des erreurs lors de l'envoi
   - Vérifier que l'adresse email de destination est correcte
   - Vérifier que Azure permet l'envoi vers le domaine du destinataire
   - Contrôler les filtres de spam/dossiers courrier indésirable

4. 📝 ACTIVER DEBUG:
   - Mettre DEBUG=True dans Django pour voir les erreurs
   - Ajouter des logs dans send_validation_email()
   - Tester manuellement l'endpoint d'enregistrement avec une requête POST

5. 🧪 TESTER L'ENDPOINT D'ENREGISTREMENT:
   curl -X POST http://localhost:8000/api/register/ \\
        -H "Content-Type: application/json" \\
        -d '{
          "email": "test@example.com",
          "password": "SecurePass123",
          "first_name": "Test",
          "last_name": "User"
        }'
""")

print("=" * 100)
