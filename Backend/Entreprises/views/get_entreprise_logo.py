from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from Entreprises.models import Entreprises
from Utilisateurs.models import Users
from Entreprises.services import generate_logo_sas_token
import os
from dotenv import load_dotenv

load_dotenv()

# Constantes Azure
STORAGE_ACCOUNT_NAME = os.getenv("STORAGE_ACCOUNT_NAME")
CONTAINER_NAME = os.getenv("CONTAINER_NAME")
ACCOUNT_KEY = os.getenv("ACCOUNT_KEY")


class GetEntrepriseLogo(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, entreprise_id):
        try:
            current_user = request.user

            # Vérifier l'accès utilisateur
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

            # Récupérer l'entreprise
            try:
                entreprise = Entreprises.objects.get(id=entreprise_id)
                print(f"🔍 Entreprise trouvée: {entreprise.nom}")
                
                logo_url = entreprise.logo
                logo_doc_id = entreprise.logo_doc_id
                
                print(f"📷 Logo URL brut: '{logo_url}'")
                print(f"📷 Type logo_url: {type(logo_url)}")
                print(f"📄 Logo Doc ID: '{logo_doc_id}'")
                print(f"📄 Type logo_doc_id: {type(logo_doc_id)}")

                # Vérifier si logo_url OU logo_doc_id existe
                if not logo_url and not logo_doc_id:
                    print("⚠️ Aucun logo configuré (logo_url et logo_doc_id vides)")
                    return Response(
                        {'success': False, 'message': 'Aucun logo configuré'},
                        status=status.HTTP_404_NOT_FOUND
                    )

                # Déterminer le chemin du blob
                blob_path = None
                prefix_azure = f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net/{CONTAINER_NAME}/"
                
                # Comme logo_doc_id est maintenant un int, on DOIT extraire le chemin depuis logo_url
                if logo_url and logo_url.startswith(prefix_azure):
                    # Extraire le chemin relatif (sans le préfixe Azure et sans le SAS)
                    blob_path = logo_url.replace(prefix_azure, "").split('?')[0]
                    print(f"🔧 Blob path extrait de logo_url: {blob_path}")
                elif logo_url:
                    # URL externe ou non-Azure
                    print(f"⚠️ URL non-Azure détectée: {logo_url}")
                    return Response(
                        {
                            'success': True,
                            'logo_url': logo_url,
                            'logo_doc_id': logo_doc_id
                        },
                        status=status.HTTP_200_OK
                    )
                else:
                    print("❌ Aucune URL de logo disponible")
                    return Response(
                        {'success': False, 'message': 'URL du logo introuvable'},
                        status=status.HTTP_404_NOT_FOUND
                    )
                
                if not blob_path:
                    print("❌ Impossible de déterminer le chemin du blob")
                    return Response(
                        {'success': False, 'message': 'Chemin du blob invalide'},
                        status=status.HTTP_500_INTERNAL_SERVER_ERROR
                    )

                # Générer le SAS token
                print(f"🔐 Génération SAS token pour: {blob_path}")
                sas_url = generate_logo_sas_token(blob_path)
                
                if sas_url:
                    print(f"✅ SAS URL générée: {sas_url[:100]}...")
                else:
                    print(f"❌ Échec génération SAS, utilisation URL directe")
                    prefix_azure = f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net/{CONTAINER_NAME}/"
                    sas_url = f"{prefix_azure}{blob_path}"

                final_url = sas_url
                print(f"🎯 URL finale retournée: {final_url[:100] if final_url else 'None'}...")

                return Response(
                    {
                        'success': True,
                        'logo_url': final_url,
                        'logo_doc_id': logo_doc_id
                    },
                    status=status.HTTP_200_OK
                )

            except Entreprises.DoesNotExist:
                return Response(
                    {'success': False, 'message': 'Entreprise non trouvée'},
                    status=status.HTTP_404_NOT_FOUND
                )

        except Exception as e:
            print(f"❌ Erreur serveur: {str(e)}")
            import traceback
            traceback.print_exc()
            return Response(
                {'success': False, 'message': f'Erreur serveur: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
