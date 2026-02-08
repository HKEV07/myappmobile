import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from Utilisateurs.models.email_verification import EmailVerificationCode

print("Deleting all old verification codes...")
deleted_count, _ = EmailVerificationCode.objects.all().delete()
print(f"Deleted {deleted_count} old records")

print("\nCreating fresh test record...")
code_obj = EmailVerificationCode.create_code("test@new.com", validity_minutes=15)
print(f"Created code: {code_obj.code} for {code_obj.email}")
print(f"Created at: {code_obj.created_at}")
print(f"Expires at: {code_obj.expires_at}")
print(f"Is expired: {code_obj.is_expired}")

print("\nVerifying code...")
result = EmailVerificationCode.verify_code("test@new.com", code_obj.code)
print(f"Verification result: {result}")

all_codes = EmailVerificationCode.objects.all()
print(f"\nRemaining codes in DB: {all_codes.count()}")
