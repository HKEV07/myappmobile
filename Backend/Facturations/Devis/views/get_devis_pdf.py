from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.shortcuts import get_object_or_404

from core.models.models_tables import Devis, DocumentsImportes
from Facturations.Devis.services.generate_devis_sas_token import generate_devis_sas_token

import os
from dotenv import load_dotenv
import traceback

from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect

load_dotenv()

STORAGE_ACCOUNT_NAME = os.getenv("STORAGE_ACCOUNT_NAME")
CONTAINER_NAME = os.getenv("CONTAINER_NAME")
ACCOUNT_KEY = os.getenv("ACCOUNT_KEY")
CONNECTION_STRING = os.getenv("CONNECTION_STRING_B")

def extract_blob_path(url: str, prefix: str) -> str | None:
    """
    Extrait le chemin du blob à partir d'une URL Azure complète OU retourne directement le chemin.
    
    Gère 2 cas :
    1. URL complète : https://account.blob.core.windows.net/container/path/file.pdf → path/file.pdf
    2. Chemin direct : path/file.pdf → path/file.pdf
    """
    if not url:
        return None

    # Cas 1 : URL complète avec préfixe Azure
    if url.startswith(prefix):
        return url[len(prefix):]
    
    # Cas 2 : URL complète avec http/https mais pas le bon préfixe
    if url.startswith("http://") or url.startswith("https://"):
        # Fallback : essayer d'extraire après /container/
        parts = url.split(f"/{CONTAINER_NAME}/")
        if len(parts) > 1:
            return parts[1]
        
        # Si ça échoue, c'est invalide
        print(f"⚠️ URL HTTP détectée mais format non reconnu: {url}")
        return None
    
    # Cas 3 : Chemin direct (pas d'URL) → on le retourne tel quel
    # Exemple : "Mohamed Lasfar/devis/file.pdf"
    print(f"ℹ️ Chemin direct détecté (pas d'URL): {url}")
    return url

@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_devis_pdf(request, devis_id):
    
    entreprise_id = request.GET.get("entreprise_id") or request.headers.get("Entreprise-ID")
    if not entreprise_id:
        return JsonResponse({
            "success": False, 
            "error": "Entreprise ID requis"
        }, status=400)

    try:
        devis_id = int(devis_id)
    except ValueError:
        return JsonResponse({
            "success": False, 
            "error": "ID devis invalide"
        }, status=400)

    try:
        devis = get_object_or_404(Devis, id=devis_id, entreprise_0_id=entreprise_id)
        prefix = f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net/{CONTAINER_NAME}/"

        # CASE 1 — pdf_url déjà existant
        if devis.pdf_url:
            print(f"📄 Devis {devis_id}: pdf_url existe = {devis.pdf_url}")
            blob_path = extract_blob_path(devis.pdf_url, prefix)

            if not blob_path:
                print(f"❌ Devis {devis_id}: Impossible d'extraire le blob path de: {devis.pdf_url}")
                return JsonResponse({
                    "success": False, 
                    "error": "Format d'URL invalide dans la base de données"
                }, status=500)

            print(f"🔍 Devis {devis_id}: blob_path extrait = '{blob_path}'")
            print(f"🔍 Devis {devis_id}: Génération SAS...")
            sas_url = generate_devis_sas_token(blob_path)

            # ⭐ VÉRIFIER SI LE SAS EST GÉNÉRÉ
            if not sas_url:
                print(f"❌ Devis {devis_id}: Échec génération SAS (blob introuvable ou erreur)")
                return JsonResponse({
                    "success": False,
                    "error": "Le fichier PDF n'existe pas dans le stockage Azure"
                }, status=404)

            print(f"✅ Devis {devis_id}: SAS généré avec succès")
            return JsonResponse({
                "success": True,
                "pdf_url": sas_url,
                "source": "devis_table"
            }, status=200)

        # CASE 2 — fallback documents_importes via id_doc
        if devis.id_doc:
            print(f"📂 Devis {devis_id}: Recherche dans documents_importes (id_doc={devis.id_doc})")
            
            try:
                doc = DocumentsImportes.objects.get(id_document=devis.id_doc)
            except DocumentsImportes.DoesNotExist:
                print(f"⚠️ Devis {devis_id}: Document {devis.id_doc} non trouvé")
                doc = None

            if doc and doc.chemin_stockage:
                print(f"📄 Document trouvé: chemin_stockage = {doc.chemin_stockage}")
                original_url = doc.chemin_stockage
                blob_path = extract_blob_path(original_url, prefix)

                if not blob_path:
                    print(f"❌ Impossible d'extraire le blob path de: {original_url}")
                    return JsonResponse({
                        "success": False, 
                        "error": "Format d'URL invalide dans documents_importes"
                    }, status=500)

                print(f"🔍 blob_path extrait = '{blob_path}'")
                print(f"🔍 Génération SAS...")
                sas_url = generate_devis_sas_token(blob_path)

                # ⭐ VÉRIFIER SI LE SAS EST GÉNÉRÉ
                if not sas_url:
                    print(f"❌ Échec génération SAS (blob introuvable ou erreur)")
                    return JsonResponse({
                        "success": False,
                        "error": "Le fichier PDF n'existe pas dans le stockage Azure"
                    }, status=404)

                # Cache la valeur dans Devis
                devis.pdf_url = original_url
                devis.save(update_fields=["pdf_url"])
                print(f"💾 pdf_url sauvegardé dans Devis pour accès futur")

                return JsonResponse({
                    "success": True,
                    "pdf_url": sas_url,
                    "source": "documents_importes"
                }, status=200)

        print(f"⚠️ Devis {devis_id}: Aucun PDF trouvé (ni pdf_url ni id_doc valide)")
        return JsonResponse({
            "success": False,
            "error": "PDF non disponible pour ce devis"
        }, status=404)

    except Exception as e:
        print(f"❌ ERREUR get_devis_pdf: {str(e)}")
        print(traceback.format_exc())
        return JsonResponse({
            "success": False, 
            "error": f"Erreur serveur: {str(e)}"
        }, status=500)
