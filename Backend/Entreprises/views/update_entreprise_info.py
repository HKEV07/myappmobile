from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.views.decorators.csrf import csrf_protect
from django.db import transaction
from django.http import JsonResponse
from Entreprises.models import Entreprises
from Utilisateurs.models import Users
import json


@api_view(['PUT'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def update_entreprise_info(request, entreprise_id):
    """
    Met à jour les informations bancaires/fiscales d'une entreprise
    et les informations utilisateur (téléphone, email) via Django ORM.
    """
    try:
        data = json.loads(request.body.decode("utf-8")) if request.body else {}

        if not data:
            return JsonResponse({
                "success": False,
                "message": "Données manquantes"
            }, status=400)

        current_user = request.user
        print(f"Utilisateur connecté: {current_user.email if hasattr(current_user, 'email') else current_user}")
        print(f"Mise à jour entreprise ID: {entreprise_id}")
        print(f"Données reçues: {data}")

        # Vérifier que l'utilisateur appartient à l'entreprise
        user = Users.objects.filter(email=request.user.email).select_related("entreprise").first()
        
        # user = Users.objects.filter(id=current_user.id).select_related("entreprise").first()
        print(f"Utilisateur trouvé: {user.email if user and hasattr(user, 'email') else user}")
        if not user or not user.entreprise or user.entreprise.id != entreprise_id:
            return JsonResponse({
                "success": False,
                "message": "Accès non autorisé à cette entreprise"
            }, status=403)

        entreprise = user.entreprise
        print(f"Entreprise trouvée: {entreprise.nom if hasattr(entreprise, 'nom') else entreprise}")
        entreprise_fields = ["rib", "ice", "rc", "tp", "code_swift", "id_fiscale"]

        user_field_mapping = {
            "telephone": "phone",
            "email": "email",
        }

        modifications = False

        with transaction.atomic():
            # --- Mise à jour entreprise ---
            for field in entreprise_fields:
                if field in data:
                    setattr(entreprise, field, data[field])
                    modifications = True

            entreprise.save()
            print("Modifications entreprise enregistrées avec succès.")

            # --- Mise à jour utilisateur ---
            for frontend_field, db_field in user_field_mapping.items():
                if frontend_field in data:
                    setattr(user, db_field, data[frontend_field])
                    modifications = True

            user.save()
        print("Modifications enregistrées avec succès.")    

        if not modifications:
            return JsonResponse({
                "success": False,
                "message": "Aucun champ valide à mettre à jour"
            }, status=400)

        return JsonResponse({
            "success": True,
            "message": "Informations mises à jour avec succès"
        }, status=200)

    except Exception as e:
        print(f"Erreur: {e}")
        return JsonResponse({
            "success": False,
            "message": f"Erreur serveur: {str(e)}"
        }, status=500)