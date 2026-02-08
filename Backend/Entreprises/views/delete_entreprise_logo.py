from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from Entreprises.models import Entreprises
from Utilisateurs.models import Users

class DeleteEntrepriseLogo(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, entreprise_id):
        try:
            # Get the current user
            current_user = request.user

            # Check if the user has access to the entreprise
            try:
                user = Users.objects.get(email=current_user.email)
                if user.entreprise_id != entreprise_id:
                    return Response(
                        {'success': False, 'message': 'Accès non autorisé à cette entreprise'},
                        status=status.HTTP_403_FORBIDDEN
                    )
            except Users.DoesNotExist:
                return Response(
                    {'success': False, 'message': 'Utilisateur non trouvé'},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Delete the logo (set to NULL)
            entreprise = Entreprises.objects.get(id=entreprise_id)
            entreprise.logo = None
            entreprise.logo_doc_id = None
            entreprise.save()

            return Response(
                {'success': True, 'message': 'Logo supprimé avec succès'},
                status=status.HTTP_200_OK
            )

        except Entreprises.DoesNotExist:
            return Response(
                {'success': False, 'message': 'Entreprise non trouvée'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            return Response(
                {'success': False, 'message': f'Erreur serveur: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
