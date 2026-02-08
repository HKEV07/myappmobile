import os
import django
from django.utils import timezone

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Utilisateurs.models.email_verification import EmailVerificationCode

# Create a test code
test_email = "debug@test.com"
print(f"1. Creating code for {test_email}...")
code_obj = EmailVerificationCode.create_code(test_email, validity_minutes=15)
print(f"   Code: {code_obj.code}")
print(f"   Created at: {code_obj.created_at} (type: {type(code_obj.created_at)})")
print(f"   Expires at: {code_obj.expires_at} (type: {type(code_obj.expires_at)})")
print(f"   Is verified: {code_obj.is_verified}")

# Fetch from DB
print(f"\n2. Fetching from DB...")
fetched = EmailVerificationCode.objects.get(email=test_email)
print(f"   Created at: {fetched.created_at} (type: {type(fetched.created_at)})")
print(f"   Expires at: {fetched.expires_at} (type: {type(fetched.expires_at)})")
print(f"   Is expired property: {fetched.is_expired}")
print(f"   Timezone.now(): {timezone.now()}")
print(f"   expires_at > now: {fetched.expires_at > timezone.now()}")
print(f"   now > expires_at: {timezone.now() > fetched.expires_at}")

# Try to verify
print(f"\n3. Trying to verify...")
result = EmailVerificationCode.verify_code(test_email, code_obj.code)
print(f"   Result: {result}")

# Check if record still exists
print(f"\n4. Checking database...")
count = EmailVerificationCode.objects.filter(email=test_email, is_verified=False).count()
print(f"   Unverified codes for {test_email}: {count}")
if count > 0:
    record = EmailVerificationCode.objects.get(email=test_email, is_verified=False)
    print(f"   Record is_verified: {record.is_verified}")
    print(f"   Record is_expired: {record.is_expired}")
