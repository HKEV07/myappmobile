from django.db import models
from django.utils import timezone
from datetime import timedelta
import random
import string


class EmailVerificationCode(models.Model):
    email = models.EmailField(unique=True, db_index=True)
    code = models.CharField(max_length=6)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    is_verified = models.BooleanField(default=False)

    class Meta:
        db_table = 'email_verification_codes'

    @property
    def is_expired(self):
        current_time = timezone.now()
        expires_at = self.expires_at
        
        # If the stored datetime is naive (from old data), treat it as expired
        if expires_at.tzinfo is None:
            # Make it aware using the system timezone
            from django.utils.timezone import make_aware
            expires_at = make_aware(expires_at)
        
        return current_time > expires_at

    @classmethod
    def create_code(cls, email: str, validity_minutes: int = 15):
        code = ''.join(random.choices(string.digits, k=6))
        # Ensure timezone-aware datetime
        expires_at = timezone.now() + timedelta(minutes=validity_minutes)
        cls.objects.filter(email=email, is_verified=False).delete()
        return cls.objects.create(email=email, code=code, expires_at=expires_at)

    @classmethod
    def verify_code(cls, email: str, code: str) -> tuple[bool, str]:
        try:
            verification = cls.objects.get(email=email, is_verified=False)
        except cls.DoesNotExist:
            return False, "Code not found"

        if verification.is_expired:
            return False, "Code expired"

        if verification.code != code:
            return False, "Invalid code"

        verification.is_verified = True
        verification.save()
        return True, "Email verified"
