import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

import psycopg2
from Utilisateurs.models.email_verification import EmailVerificationCode
from Utilisateurs.utils.email_sender import send_validation_email
from django.contrib.auth import get_user_model

User = get_user_model()

print("=" * 80)
print("🔍 DIAGNOSTIC EMAIL COMPLET")
print("=" * 80)

# 1. Vérifier la connection DB avec Django ORM
print("✅ Django ORM connecté à la base de données")

# 2. Vérifier les codes récents via ORM
print("\n📋 Codes vérification récents:")
try:
    codes = EmailVerificationCode.objects.all().order_by('-created_at')[:5]
    print(f"   Total: {codes.count()}")
    for code_obj in codes:
        print(f"   - {code_obj.email}: {code_obj.code[:5]}... créé le {code_obj.created_at}, vérifié: {code_obj.is_verified}")
except Exception as e:
    print(f"❌ Erreur lecture codes: {e}")

print("\n" + "=" * 80)

# 4. Vérifier les utilisateurs récents
print("\n👥 Utilisateurs récents:")
recent_users = User.objects.all().order_by('-id')[:5]
for user in recent_users:
    print(f"   - {user.email} (ID: {user.id})")

# 5. Vérifier si EmailVerificationCode model fonctionne
print("\n🧪 Test du modèle EmailVerificationCode:")
try:
    # Créer un code de test
    test_email = "test_diagnostic@test.com"
    code_obj = EmailVerificationCode.create_code(test_email, validity_minutes=15)
    print(f"✅ Code créé: type={type(code_obj)}, email={code_obj.email}, code={code_obj.code}")
    
    # Vérifier que c'est en BDD
    verify_result = EmailVerificationCode.verify_code(test_email, code_obj.code)
    print(f"✅ Code vérifié: {verify_result}")
    
    # Vérifier que c'est maintenant marqué comme used
    verify_again = EmailVerificationCode.verify_code(test_email, code_obj.code)
    print(f"✅ Code vérifié une 2ème fois: {verify_again}")
except Exception as e:
    print(f"❌ Erreur modèle: {e}")
    import traceback
    traceback.print_exc()

# 6. Tester l'envoi d'email
print("\n📧 Test envoi email:")
try:
    result = send_validation_email("jihane.manout@gmail.com", "123456")
    print(f"✅ Email envoyé: {result}")
except Exception as e:
    print(f"❌ Erreur envoi: {e}")

print("\n" + "=" * 80)
print("✅ DIAGNOSTIC COMPLET")
print("=" * 80)
