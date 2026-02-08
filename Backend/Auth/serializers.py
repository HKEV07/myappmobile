# Auth/serializers.py

# serializers.py
# Auth/serializers.py

from dj_rest_auth.serializers import LoginSerializer
from django.contrib.auth.models import User
from rest_framework import serializers
import bcrypt
from Auth.services.get_user_by_email import get_user_by_email


class CustomLoginSerializer(LoginSerializer):
    workspace = serializers.CharField(required=True)

    def validate(self, data):
        print("Received login data:", data)

        email = data.get("email")
        password = data.get("password")
        workspace = data.get("workspace")

        try:
            user_data = get_user_by_email(email)
        except Exception as e:
            raise serializers.ValidationError({"non_field_errors": f"Erreur interne: {str(e)}"})

        if not user_data:
            raise serializers.ValidationError({"email": "Email invalide"})

        if user_data["denomination"].lower() != workspace.lower():
            raise serializers.ValidationError({"workspace": "Société incorrecte"})

        if not bcrypt.checkpw(password.encode(), user_data["hashed_password"].encode()):
            raise serializers.ValidationError({"password": "Mot de passe incorrect"})

        # Sync with Django User
        user, _ = User.objects.get_or_create(
            username=email,
            defaults={"email": email}
        )
        data["user"] = user
        return data
