#!/usr/bin/env python
"""
Diagnostic de la configuration email - Vérifie tous les éléments
"""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load .env
load_dotenv()

def check_configuration():
    """Vérifie la configuration email complète"""
    
    print("=" * 80)
    print("🔍 DIAGNOSTIC CONFIGURATION EMAIL")
    print("=" * 80)
    
    checks = {
        "✅ PYTHON PACKAGES": check_packages,
        "✅ ENVIRONMENT VARIABLES": check_env,
        "✅ DJANGO SETTINGS": check_django_settings,
        "✅ EMAIL SENDER CODE": check_email_code,
        "✅ REGISTRATION VIEW CODE": check_registration_code,
        "✅ LOG FILES": check_log_files,
    }
    
    results = {}
    for check_name, check_func in checks.items():
        print(f"\n{check_name}")
        print("-" * 80)
        try:
            result = check_func()
            results[check_name] = result
            if result:
                print("✅ PASS")
            else:
                print("❌ FAIL")
        except Exception as e:
            print(f"❌ ERROR: {str(e)}")
            results[check_name] = False
    
    # Summary
    print("\n" + "=" * 80)
    print("📊 RÉSUMÉ")
    print("=" * 80)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    print(f"\nTests réussis: {passed}/{total}")
    
    if passed == total:
        print("\n✅ CONFIGURATION COMPLÈTE! Vous êtes prêt à tester l'enregistrement.")
        print("\nCommande recommandée:")
        print("  python test_registration_with_logs.py")
    else:
        print("\n❌ Des problèmes ont été détectés. Voir les détails ci-dessus.")
    
    return passed == total

def check_packages():
    """Vérifie que tous les packages requis sont installés"""
    packages = {
        'django': 'Django',
        'rest_framework': 'Django REST Framework',
        'azure.communication.email': 'Azure Communication Email',
        'dotenv': 'python-dotenv',
    }
    
    all_ok = True
    for package, name in packages.items():
        try:
            __import__(package)
            print(f"  ✅ {name}")
        except ImportError:
            print(f"  ❌ {name} - Installation: pip install {package}")
            all_ok = False
    
    return all_ok

def check_env():
    """Vérifie les variables d'environnement"""
    required_vars = {
        'AZURE_COMMUNICATION_CONNECTION_STRING': 'Connexion Azure',
        'SENDER_EMAIL': 'Adresse email source',
        'API_BASE_URL': 'URL API',
    }
    
    all_ok = True
    for var, description in required_vars.items():
        value = os.environ.get(var)
        if value:
            masked_value = value[:10] + "..." + value[-10:] if len(value) > 20 else "***"
            print(f"  ✅ {var} = {masked_value}")
        else:
            print(f"  ❌ {var} - Manquant dans .env")
            all_ok = False
    
    return all_ok

def check_django_settings():
    """Vérifie les settings Django"""
    settings_path = Path(__file__).parent / "config" / "settings.py"
    
    with open(settings_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    checks = {
        'LOGGING': 'Configuration de logging',
        'email_sender': 'Logger email_sender',
        'utilisateurs.views': 'Logger enregistrement',
    }
    
    all_ok = True
    for check, desc in checks.items():
        if check in content:
            print(f"  ✅ {desc}")
        else:
            print(f"  ❌ {desc} - Non trouvé dans settings.py")
            all_ok = False
    
    return all_ok

def check_email_code():
    """Vérifie le code d'envoi d'email"""
    email_path = Path(__file__).parent / "Utilisateurs" / "utils" / "email_sender.py"
    
    with open(email_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    checks = {
        'import logging': 'Import logging',
        'logger = logging.getLogger': 'Logger configuré',
        'send_validation_email': 'Fonction validation',
        'send_welcome_email': 'Fonction bienvenue',
        'logger.info': 'Logs info',
        'logger.error': 'Logs erreur',
    }
    
    all_ok = True
    for check, desc in checks.items():
        if check in content:
            print(f"  ✅ {desc}")
        else:
            print(f"  ❌ {desc} - Non trouvé")
            all_ok = False
    
    return all_ok

def check_registration_code():
    """Vérifie le code d'enregistrement"""
    register_path = Path(__file__).parent / "Utilisateurs" / "views" / "register_view.py"
    
    with open(register_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    checks = {
        'import logging': 'Import logging',
        'logger = logging.getLogger': 'Logger configuré',
        'send_validation_email': 'Appel validation',
        'send_welcome_email': 'Appel bienvenue',
        'logger.info': 'Logs info',
        'logger.error': 'Logs erreur',
    }
    
    all_ok = True
    for check, desc in checks.items():
        if check in content:
            print(f"  ✅ {desc}")
        else:
            print(f"  ❌ {desc} - Non trouvé")
            all_ok = False
    
    return all_ok

def check_log_files():
    """Vérifie les fichiers logs"""
    logs_dir = Path(__file__).parent / "logs"
    
    if not logs_dir.exists():
        print(f"  ⏳ Répertoire logs n'existe pas encore (sera créé au premier appel)")
        print(f"  📍 Chemin: {logs_dir}")
        return True
    
    log_files = ['claris.log', 'email.log', 'registration.log']
    
    all_ok = True
    for log_file in log_files:
        log_path = logs_dir / log_file
        if log_path.exists():
            size = log_path.stat().st_size
            print(f"  ✅ {log_file} ({size} bytes)")
        else:
            print(f"  ℹ️  {log_file} - N'existe pas encore")
    
    return True

if __name__ == "__main__":
    os.chdir(Path(__file__).parent)
    success = check_configuration()
    sys.exit(0 if success else 1)
