from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from datetime import datetime
from core.models.models_tables import Devis


class UpdateDevisEncaisseAPIView(APIView):
    
    def patch(self, request, devis_id):
        encaisse = request.data.get("encaisse")

        if encaisse is None:
            return Response(
                {"success": False, "error": "Le champ 'encaisse' est requis"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            devis_id_int = int(devis_id)
            encaisse_float = float(encaisse)
            if encaisse_float < 0:
                return Response(
                    {"success": False, "error": "Le montant encaissé ne peut pas être négatif"},
                    status=status.HTTP_400_BAD_REQUEST
                )
        except ValueError:
            return Response(
                {"success": False, "error": "ID de devis ou montant invalide"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            devis = Devis.objects.filter(id=devis_id_int).first()
            if not devis:
                return Response(
                    {"success": False, "error": "Devis non trouvé"},
                    status=status.HTTP_404_NOT_FOUND
                )

            if encaisse_float > float(devis.montant_ttc):
                return Response(
                    {"success": False, 
                     "error": f"Le montant encaissé ({encaisse_float} MAD) ne peut pas dépasser le montant total ({devis.montant_ttc} MAD)"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            devis.encaisse = encaisse_float
            devis.date_modification = datetime.now()
            devis.save()

            return Response(
                {
                    "success": True,
                    "message": f"Montant encaissé mis à jour: {encaisse_float} MAD",
                    "encaisse": encaisse_float
                },
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"success": False, "error": f"Erreur lors de la mise à jour: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
