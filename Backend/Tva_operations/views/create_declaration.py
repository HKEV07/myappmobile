# views/declarations_views.py
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect
from django.utils import timezone
from datetime import datetime

from ..models.HistoriqueDeclarations import HistoriqueDeclarations
from ..serializers import HistoriqueDeclarationSerializer


@csrf_protect
@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def create_declaration(request):
    """
    Crée une nouvelle déclaration TVA.
    """
    try:
        data = request.data  # DRF gère JSON automatiquement
        print("Données reçues pour création de déclaration :", data)

        nom = data.get("nom")
        date_str = data.get("date")
        periode = data.get("periode")
        annee = int(data.get("annee"))
        regime = data.get("regime")
        etat = data.get("etat", "Brouillon")

        # Convertir date string en datetime naïf puis rendre "aware"
        date_obj = datetime.strptime(date_str, "%Y-%m-%d")
        print("Date avant conversion timezone-aware :", date_obj)
        date_obj = timezone.make_aware(date_obj)  # 👈 timezone-aware
        print("Date convertie :", date_obj)

        # Utilisateur courant
        current_user = request.user
        utilisateur_id = current_user.id
        email = current_user.email

        # Récupérer entreprise_id depuis le front
        entreprise_id = request.GET.get("entreprise_id")
        if not entreprise_id:
            return Response({"error": "Paramètre 'entreprise_id' manquant"}, status=400)

        # Créer l'enregistrement dans la base
        declaration = HistoriqueDeclarations.objects.create(
            societe_id=entreprise_id,
            utilisateur_id=utilisateur_id,
            nom=nom,
            date_action=date_obj,
            periode=periode,
            annee=annee,
            regime=regime,
            action="Création",
            commentaire="Déclaration consolidée"
        )
        print("Déclaration créée avec ID :", declaration.id)

        # Sérialisation
        serializer = HistoriqueDeclarationSerializer(declaration)
        print("Données sérialisées :", serializer.data)
        return Response(serializer.data, status=200)

    except Exception as e:
        return Response({"error": str(e)}, status=400)
