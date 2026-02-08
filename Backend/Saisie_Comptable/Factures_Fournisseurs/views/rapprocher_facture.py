# comptable/views.py
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.db import transaction
# from Banque.services.update_statut_rapprochement import update_statut_rapprochement
# from Banque.services.lier_facture_a_mouvement import lier_facture_a_mouvement
# NOTE: Services Banque removed



@api_view(["POST"])
@permission_classes([IsAuthenticated])
def rapprocher_facture(request):
    try:
        data = request.data
        print(f"📥 Données reçues pour rapprochement : {data}")

        facture_data = data.get("facture", {})
        mouvement = data.get("mouvement", {})

        id_f = facture_data.get("facture_id")
        date_paiement = mouvement.get("date")
        libelle = mouvement.get("libelle")
        montant = mouvement.get("montant")
        mouvement_id = mouvement.get("mouvement_id")

        print("📌 ID facture :", id_f)

        if not all([id_f, date_paiement, libelle, montant, mouvement_id]):
            return Response(
                {"error": "Données manquantes"},
                status=status.HTTP_400_BAD_REQUEST
            )

        user = request.user

        # Transaction = sécurité DB
        with transaction.atomic():
            update_statut_rapprochement(
                user.id,
                user.email,
                id_f,
                # date_paiement,
                # libelle,
                # montant,
                new_status="Done"
            )

            lier_facture_a_mouvement(id_f, mouvement_id)

        return Response(
            {
                "message": "Rapprochement enregistré",
                "facture_id": id_f,
                "user": user.email
            },
            status=status.HTTP_201_CREATED
        )

    except Exception as e:
        return Response(
            {"error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
