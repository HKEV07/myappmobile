import os
from datetime import datetime
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from Entreprises.models import Entreprises
from Utilisateurs.models import Users
from Entreprises.services import generate_logo_sas_token
from utils.azure_storage import storage_file
from dotenv import load_dotenv

load_dotenv()

# Constantes Azure
STORAGE_ACCOUNT_NAME = os.getenv("STORAGE_ACCOUNT_NAME")
CONTAINER_NAME = os.getenv("CONTAINER_NAME")
ACCOUNT_KEY = os.getenv("ACCOUNT_KEY")


class UploadEntrepriseLogo(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, entreprise_id):
        try:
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

            # Check if a file was provided
            if 'logo' not in request.FILES:
                return Response(
                    {'success': False, 'message': 'Aucun fichier fourni'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            file = request.FILES['logo']

            if file.name == '':
                return Response(
                    {'success': False, 'message': 'Nom de fichier vide'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Check file type (images only)
            allowed_extensions = {'png', 'jpg', 'jpeg', 'gif', 'svg', 'webp'}
            file_ext = file.name.rsplit('.', 1)[1].lower() if '.' in file.name else ''

            if file_ext not in allowed_extensions:
                return Response(
                    {'success': False, 'message': f'Type de fichier non autorisé. Extensions acceptées: {", ".join(allowed_extensions)}'},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Get the entreprise to access workspace
            entreprise = Entreprises.objects.get(id=entreprise_id)
            
            # Generate a unique filename for the logo
            custom_filename = f"logo_entreprise_{entreprise_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{file_ext}"

            # Call storage_file with the correct signature
            operation = "logo"
            
            # ✅ Utiliser le nom de l'entreprise au lieu de workspace_XXX
            # Nettoyer le nom pour éviter les caractères spéciaux
            entreprise_nom_clean = entreprise.nom.replace(' ', '_').replace('/', '_').replace('\\', '_')
            workspace = entreprise_nom_clean if entreprise_nom_clean else f"workspace_{entreprise_id}"
            
            print(f"🔍 Avant upload - workspace: {workspace}")
            print(f"🔍 Avant upload - filename: {custom_filename}")
            print(f"🔍 Avant upload - operation: {operation}")
            
            result = storage_file(
                custom_filename,  # filename
                file,              # file_obj
                operation,        # operation
                workspace,        # user/workspace
                user.id           # id
            )

            # Check if the upload was successful
            if isinstance(result, tuple):
                print(f"❌ Erreur storage_file: {result}")
                return Response(result[0], status=result[1])

            # result peut être soit le doc_id, soit un dict avec des infos
            logo_doc_id = result if isinstance(result, int) else result.get('id', result)
            
            # IMPORTANT: Le chemin réel créé par storage_file est workspace_345/logo/ (SINGULIER)
            # On doit utiliser le même chemin pour construire l'URL
            prefix_azure = f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net/{CONTAINER_NAME}/"
            
            # ⚠️ CORRECTION: utiliser "logo" (singulier) au lieu de "logos" (pluriel)
            logo_url = f"{prefix_azure}{workspace}/logo/{custom_filename}"
            print(f"📷 Logo URL construite: {logo_url}")
            print(f"📄 Logo Doc ID: {logo_doc_id}")
            
            # Stocker le chemin relatif (sans le préfixe Azure) dans logo_doc_id pour cohérence
            blob_path = f"{workspace}/logo/{custom_filename}"

            # Generate SAS URL
            sas_url = None
            if logo_url and logo_url.startswith(prefix_azure):
                # Utiliser le chemin relatif (sans préfixe Azure) pour générer le SAS
                sas_url = generate_logo_sas_token(blob_path)
                print(f"🔐 SAS URL générée: {sas_url[:100] if sas_url else 'None'}...")

            # Update the Entreprises model
            # ⚠️ IMPORTANT: logo_doc_id est un IntegerField, on stocke uniquement l'ID numérique
            # Le chemin complet est stocké dans logo (TextField/CharField)
            entreprise.logo = logo_url
            entreprise.logo_doc_id = logo_doc_id  # Garder l'ID numérique
            entreprise.save()
            
            print(f"✅ Entreprise mise à jour - logo: {entreprise.logo}")
            print(f"✅ Entreprise mise à jour - logo_doc_id: {entreprise.logo_doc_id}")

            return Response(
                {
                    'success': True,
                    'message': 'Logo uploadé avec succès',
                    'logo_url': sas_url or logo_url,
                    'logo_doc_id': logo_doc_id,
                    'blob_path': blob_path  # Utile pour le debug
                },
                status=status.HTTP_200_OK
            )

        except Entreprises.DoesNotExist:
            return Response(
                {'success': False, 'message': 'Entreprise non trouvée'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            print(f"❌ Erreur upload logo: {str(e)}")
            import traceback
            traceback.print_exc()
            return Response(
                {'success': False, 'message': f'Erreur serveur: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
