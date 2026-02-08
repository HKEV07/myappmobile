from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.views.decorators.csrf import csrf_protect
from Utilisateurs.models import Users
from Entreprises.models import Entreprises


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def getUserEntrepriseInfo(request):
    user_id = request.query_params.get("user_id")

    if not user_id:
        return Response(
            {"error": "Utilisateur non authentifié"},
            status=status.HTTP_401_UNAUTHORIZED
        )

    try:
        # ✅ Récupérer l'utilisateur
        user = Users.objects.filter(id=user_id).first()

        if not user:
            return Response(
                {"error": "Utilisateur introuvable"},
                status=status.HTTP_404_NOT_FOUND
            )

        # ✅ Récupérer l'entreprise via entreprise_id (pas de ForeignKey)
        entreprise = None
        if user.entreprise_id:
            try:
                entreprise = Entreprises.objects.get(id=user.entreprise_id)
            except Entreprises.DoesNotExist:
                print(f"⚠️ Entreprise {user.entreprise_id} introuvable pour user {user_id}")

        # ✅ Construire la réponse
        data = {
            # User info
            "id": user.id,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "phone": user.phone if hasattr(user, 'phone') else None,
            "city": user.city if hasattr(user, 'city') else None,
            "address": user.address if hasattr(user, 'address') else None,

            # Entreprise info
            "entreprise_id": entreprise.id if entreprise else None,
            "company_name": entreprise.nom if entreprise else None,
            "rib": entreprise.rib if entreprise else None,
            "siret": entreprise.ice if entreprise else None,  # ICE → SIRET
            "rc": entreprise.rc if entreprise else None,
            "tp": entreprise.tp if entreprise else None,
            "code_swift": entreprise.code_swift if entreprise else None,
            "tva_intracom": entreprise.id_fiscale if entreprise else None,  # id_fiscale → tva_intracom
            "postal_code": entreprise.code_postal if hasattr(entreprise, 'code_postal') and entreprise else None,
            "city_entreprise": entreprise.ville if hasattr(entreprise, 'ville') and entreprise else None,
            "country": entreprise.pays if hasattr(entreprise, 'pays') and entreprise else "Maroc",
        }

        print(f"✅ getUserEntrepriseInfo - User: {user.email}, Entreprise: {entreprise.nom if entreprise else 'None'}")
        return Response(data, status=status.HTTP_200_OK)

    except Exception as e:
        print(f"❌ Erreur getUserEntrepriseInfo: {str(e)}")
        import traceback
        traceback.print_exc()
        return Response(
            {"error": f"Erreur serveur: {str(e)}"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
