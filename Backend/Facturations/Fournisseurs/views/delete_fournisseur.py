from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from core.models.models_tables import Fournisseurs
from Entreprises.models import Entreprises

class DeleteFournisseurAPIView(APIView):

    def delete(self, request, fournisseur_id):
        entreprise_id = request.query_params.get("entreprise_id") or request.data.get("entreprise_id")
        
        if not entreprise_id:
            return Response({"success": False, "error": "Entreprise non identifiée"}, status=400)

        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
        except Entreprises.DoesNotExist:
            return Response({"success": False, "error": "Entreprise invalide"}, status=400)

        fournisseur = Fournisseurs.objects.filter(id=fournisseur_id, entreprise=entreprise).first()
        if not fournisseur:
            return Response({"success": False, "error": "Fournisseur non trouvé"}, status=404)

        try:
            fournisseur.delete()
            return Response({"success": True, "message": "Fournisseur supprimé avec succès"}, status=200)
        except Exception as e:
            print(f"Erreur lors de la suppression du fournisseur: {str(e)}")
            return Response({"success": False, "error": "Erreur lors de la suppression du fournisseur"}, status=500)
