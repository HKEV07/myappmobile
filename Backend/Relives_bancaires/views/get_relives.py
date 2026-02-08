from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.views.decorators.csrf import csrf_protect
from django.core.cache import cache
from azure.storage.blob import BlobServiceClient, ContentSettings
from dotenv import load_dotenv
import os
from core.models.models_tables import Releve, DocumentsImportes
from Entreprises.models import Entreprises
from Relives_bancaires.services import extract_data_releves
from utils.generate_corrected_sas_token import generate_corrected_sas_token

# 🔹 Charger les variables d'environnement
load_dotenv()

STORAGE_ACCOUNT_NAME = os.getenv("STORAGE_ACCOUNT_NAME")
CONTAINER_NAME = os.getenv("CONTAINER_NAME")
ACCOUNT_KEY = os.getenv("ACCOUNT_KEY")
CONNECTION_STRING = os.getenv("CONNECTION_STRING_B")

# 🔹 Préfixe Azure
PREFIX = f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net/{CONTAINER_NAME}/"


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_releves(request):
    """
    Récupère les relevés bancaires avec génération d'URL SAS PDF.
    Utilise le nom de l'entreprise pour construire les chemins Azure.
    """
    try:
        current_user = request.user
        entreprise_id = request.query_params.get('entreprise_id')
        
        if not entreprise_id:
            return Response({'error': 'Entreprise ID manquant.'}, status=400)

        print(f"🏢 Entreprise ID pour relevés : {entreprise_id}")

        # 1️⃣ Récupérer le nom de l'entreprise
        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
            entreprise_name = getattr(entreprise, 'denomination', None) or \
                             getattr(entreprise, 'nom', None) or \
                             getattr(entreprise, 'name', None) or \
                             f"Entreprise_{entreprise_id}"
            print(f"🏢 Nom entreprise : {entreprise_name}")
        except Entreprises.DoesNotExist:
            return Response({
                'error': f'Entreprise {entreprise_id} introuvable.'
            }, status=404)

        # 2️⃣ Récupération des relevés depuis la base de données
        releves_data = extract_data_releves(entreprise_id) or []
        print(f"📄 Nombre de relevés trouvés : {len(releves_data)}")

        if not releves_data:
            return Response({
                "user": current_user.email if hasattr(current_user, "email") else "Utilisateur inconnu",
                "releves": [],
                "urls": [],
                "status": "success",
                "count": 0
            }, status=status.HTTP_200_OK)

        # 3️⃣ Récupérer les relevés avec leurs documents depuis l'ORM
        releves_orm = Releve.objects.filter(
            compte_bancaire__entreprise_id=entreprise_id
        ).select_related('document').values('id', 'document_id', 'document__nom_fichier')
        
        # Créer un mapping id -> nom_fichier
        fichier_mapping = {}
        for r in releves_orm:
            if r.get('document__nom_fichier'):
                fichier_mapping[r['id']] = r['document__nom_fichier']
        
        print(f"📁 Fichiers trouvés : {len(fichier_mapping)}")
        if fichier_mapping:
            print(f"📋 Exemples de mapping : {dict(list(fichier_mapping.items())[:3])}")

        # 4️⃣ Génération des URLs SAS pour chaque relevé
        blob_service_client = BlobServiceClient.from_connection_string(CONNECTION_STRING)
        releves_avec_urls = []

        for releve in releves_data:
            releve_id = releve.get('id')
            releve_copy = releve.copy()
            
            # Vérifier si le relevé a un fichier
            fichier_name = fichier_mapping.get(releve_id)
            
            if not fichier_name:
                print(f"⚠️ Relevé {releve_id} : pas de fichier PDF associé")
                releve_copy["url"] = None
                releves_avec_urls.append(releve_copy)
                continue

            # ⭐ Vérifier d'abord dans le cache
            cache_key = f"releve_pdf_{fichier_name}"
            cached_url = cache.get(cache_key)
            
            if cached_url:
                print(f"✅ URL trouvée en cache pour {fichier_name}")
                releve_copy["url"] = cached_url
                releves_avec_urls.append(releve_copy)
                continue

            # ⭐ Construire le chemin Azure avec le nom de l'entreprise
            blob_path = f"{entreprise_name.strip()}/releves/{fichier_name}"
            print(f"🔍 Recherche du blob : {blob_path}")

            try:
                blob_client = blob_service_client.get_blob_client(CONTAINER_NAME, blob_path)

                # Vérifier si le blob existe
                if not blob_client.exists():
                    print(f"❌ Blob non trouvé : {blob_path}")
                    releve_copy["url"] = None
                    releves_avec_urls.append(releve_copy)
                    continue

                # Forcer le header pour PDF inline
                blob_client.set_http_headers(
                    content_settings=ContentSettings(
                        content_type="application/pdf",
                        content_disposition="inline"
                    )
                )

                # Générer l'URL SAS
                sas_url = generate_corrected_sas_token(blob_path)
                
                if sas_url:
                    # Mettre en cache pour 24h
                    cache.set(cache_key, sas_url, 82800)
                    releve_copy["url"] = sas_url
                    print(f"✅ URL SAS générée pour relevé {releve_id}")
                else:
                    print(f"⚠️ Échec génération SAS token pour {blob_path}")
                    releve_copy["url"] = None

            except Exception as blob_error:
                print(f"⚠️ Erreur Azure Blob pour {blob_path} : {blob_error}")
                releve_copy["url"] = None

            releves_avec_urls.append(releve_copy)

        # 5️⃣ Extraire uniquement les URLs non nulles pour la compatibilité
        urls_only = [r["url"] for r in releves_avec_urls if r.get("url")]

        # 6️⃣ Réponse JSON structurée
        response_data = {
            "user": current_user.email if hasattr(current_user, "email") else "Utilisateur inconnu",
            "releves": releves_avec_urls,
            "urls": urls_only,
            "status": "success",
            "count": len(releves_avec_urls)
        }

        print(f"✅ {len(releves_avec_urls)} relevés renvoyés ({len(urls_only)} avec PDF)")
        return Response(response_data, status=status.HTTP_200_OK)

    except Exception as e:
        print(f"❌ Erreur lors du traitement des relevés : {e}")
        import traceback
        traceback.print_exc()
        return Response({
            "success": False,
            "message": f"Erreur serveur : {e}",
            "status": "error",
            "releves": []
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)