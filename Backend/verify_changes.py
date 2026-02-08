#!/usr/bin/env python
"""
Vérifie que tous les changements ont été appliqués correctement
"""
import sys
from pathlib import Path

def verify_changes():
    """Vérifie tous les changements"""
    
    print("=" * 80)
    print("✓ VÉRIFICATION DES CHANGEMENTS")
    print("=" * 80)
    
    base_dir = Path(__file__).parent
    all_ok = True
    
    # Check 1: settings.py
    print("\n1. Vérification config/settings.py")
    settings_file = base_dir / "config" / "settings.py"
    with open(settings_file, encoding='utf-8') as f:
        settings_content = f.read()
    
    if "LOGGING = {" in settings_content:
        print("   ✅ Configuration LOGGING présente")
    else:
        print("   ❌ Configuration LOGGING MANQUANTE")
        all_ok = False
    
    if "'email_sender':" in settings_content:
        print("   ✅ Logger email_sender configuré")
    else:
        print("   ❌ Logger email_sender MANQUANT")
        all_ok = False
    
    if "'utilisateurs.views':" in settings_content:
        print("   ✅ Logger utilisateurs.views configuré")
    else:
        print("   ❌ Logger utilisateurs.views MANQUANT")
        all_ok = False
    
    # Check 2: email_sender.py
    print("\n2. Vérification Utilisateurs/utils/email_sender.py")
    email_file = base_dir / "Utilisateurs" / "utils" / "email_sender.py"
    with open(email_file, encoding='utf-8') as f:
        email_content = f.read()
    
    if "import logging" in email_content:
        print("   ✅ Import logging présent")
    else:
        print("   ❌ Import logging MANQUANT")
        all_ok = False
    
    if "logger = logging.getLogger('email_sender')" in email_content:
        print("   ✅ Logger email_sender créé")
    else:
        print("   ❌ Logger email_sender NON CRÉÉ")
        all_ok = False
    
    if "logger.info(f\"=== DÉBUT send_validation_email ===\")" in email_content:
        print("   ✅ Logs send_validation_email présents")
    else:
        print("   ❌ Logs send_validation_email MANQUANTS")
        all_ok = False
    
    if "logger.info(f\"=== DÉBUT send_welcome_email ===\")" in email_content:
        print("   ✅ Logs send_welcome_email présents")
    else:
        print("   ❌ Logs send_welcome_email MANQUANTS")
        all_ok = False
    
    # Check 3: register_view.py
    print("\n3. Vérification Utilisateurs/views/register_view.py")
    register_file = base_dir / "Utilisateurs" / "views" / "register_view.py"
    with open(register_file, encoding='utf-8') as f:
        register_content = f.read()
    
    if "import logging" in register_content:
        print("   ✅ Import logging présent")
    else:
        print("   ❌ Import logging MANQUANT")
        all_ok = False
    
    if "logger = logging.getLogger('utilisateurs.views')" in register_content:
        print("   ✅ Logger utilisateurs.views créé")
    else:
        print("   ❌ Logger utilisateurs.views NON CRÉÉ")
        all_ok = False
    
    if "logger.info(f\"=== DÉBUT ENREGISTREMENT ===\")" in register_content:
        print("   ✅ Logs début enregistrement présents")
    else:
        print("   ❌ Logs début enregistrement MANQUANTS")
        all_ok = False
    
    if "send_validation_email(data['email'], verification_code)" in register_content:
        print("   ✅ Appel send_validation_email présent")
    else:
        print("   ❌ Appel send_validation_email MANQUANT")
        all_ok = False
    
    if "send_welcome_email(data['email'], data['firstName'], data['password'])" in register_content:
        print("   ✅ Appel send_welcome_email présent")
    else:
        print("   ❌ Appel send_welcome_email MANQUANT")
        all_ok = False
    
    # Check 4: Helper scripts
    print("\n4. Vérification des scripts helper")
    scripts = {
        "diagnostic_email_config.py": "Diagnostic configuration",
        "test_registration_with_logs.py": "Test enregistrement",
        "follow_logs.py": "Suivi logs en temps réel",
        "display_logs.py": "Affichage logs",
        "LOGS_GUIDE.md": "Guide logs",
        "CHANGES_SUMMARY.md": "Résumé changements",
    }
    
    for script, desc in scripts.items():
        script_path = base_dir / script
        if script_path.exists():
            print(f"   ✅ {desc} ({script})")
        else:
            print(f"   ❌ {desc} ({script}) MANQUANT")
            all_ok = False
    
    # Summary
    print("\n" + "=" * 80)
    if all_ok:
        print("✅ TOUS LES CHANGEMENTS ONT ÉTÉ APPLIQUÉS AVEC SUCCÈS")
        print("\nVous pouvez maintenant tester avec:")
        print("  python diagnostic_email_config.py  (vérifier la config)")
        print("  python test_registration_with_logs.py  (tester l'enregistrement)")
        print("  python display_logs.py  (voir les logs)")
    else:
        print("❌ DES PROBLÈMES ONT ÉTÉ DÉTECTÉS")
        print("Voir les détails ci-dessus")
    print("=" * 80)
    
    return all_ok

if __name__ == "__main__":
    success = verify_changes()
    sys.exit(0 if success else 1)
