from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect
from django.db import transaction
from rest_framework.response import Response
from rest_framework import status
from django.core.cache import cache

from ..services.create_devis import create_devis_service
from ..services.gerer_reservations_devis import gerer_reservations_devis
from ..tasks import generate_devis_pdf_task
from Entreprises.models import Entreprises

import os
from dotenv import load_dotenv
from redis.exceptions import RedisError
from kombu.exceptions import OperationalError

load_dotenv()

STORAGE_ACCOUNT_NAME = os.getenv("STORAGE_ACCOUNT_NAME")
CONTAINER_NAME = os.getenv("CONTAINER_NAME")

prefix = f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net/{CONTAINER_NAME}/"


@api_view(["POST"])
@csrf_protect
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect  # ⭐ AJOUTÉ ICI - CRUCIAL
def create_devis(request):
    """
    Crée un devis et lance la génération du PDF de manière asynchrone
    """
    # ✅ Log de debug pour vérifier l'authentification
    print("=" * 50)
    print("📥 CRÉATION DEVIS - DEBUG")
    print("=" * 50)
    print(f"👤 User authentifié: {request.user}")
    print(f"🔐 User is_authenticated: {request.user.is_authenticated}")
    print(f"📧 User email: {getattr(request.user, 'email', 'N/A')}")
    print(f"🍪 CSRF Cookie: {request.COOKIES.get('csrftoken', 'ABSENT')}")
    print(f"📋 Headers CSRF: {request.headers.get('X-CSRFToken', 'ABSENT')}")
    print("=" * 50)
    
    data = request.data
    print("📦 Data reçue:", data)

    required_fields = [
        "numero", "client_name", "date",
        "montant_ht", "montant_ttc", "entreprise_id"
    ]
    for f in required_fields:
        if f not in data:
            return Response(
                {"success": False, "error": f"Champ manquant : {f}"},
                status=400
            )

    try:
        # ✅ Utiliser request.user au lieu de data.get("created_by")
        if not request.user.is_authenticated:
            return Response(
                {"success": False, "error": "Utilisateur non authentifié"},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        # ✅ Récupérer l'ID depuis l'utilisateur authentifié
        from Auth.services.get_user_by_email import get_user_by_email
        user_data = get_user_by_email(request.user.email)
        
        if not user_data:
            return Response(
                {"success": False, "error": "Profil utilisateur introuvable"},
                status=status.HTTP_404_NOT_FOUND
            )
        
        user_id = user_data["id"]
        print(f"✅ Utilisateur trouvé - ID: {user_id}, Email: {user_data['email']}")
        
        entreprise = Entreprises.objects.get(id=data["entreprise_id"])
        print(f"✅ Entreprise validée: {entreprise.id} - {entreprise.nom}")

        # ⭐ ATOMIC SEULEMENT POUR LE DEVIS
        with transaction.atomic():
            devis = create_devis_service(data, user_id)

        # ⭐ LANCER LA GÉNÉRATION PDF EN ARRIÈRE-PLAN
        async_mode = True
        task_id = None
        pdf_payload = None
        try:
            task = generate_devis_pdf_task.delay(
                devis.id,
                user_id,
                entreprise.id
            )
            task_id = task.id
            print(f"🚀 Tâche Celery lancée - Task ID: {task_id}")
            # Stocker le task_id dans le cache pour suivi
            cache.set(f"devis_task_{devis.id}", task_id, 3600)
        except (RedisError, OperationalError) as celery_error:
            async_mode = False
            print(f"⚠️ Celery/Redis indisponible: {celery_error}. Génération PDF en mode synchrone.")
            try:
                eager_result = generate_devis_pdf_task.apply(args=(devis.id, user_id, entreprise.id))
                pdf_payload = eager_result.get()
                task_id = getattr(eager_result, 'id', None)
            except Exception as sync_error:
                pdf_payload = {'success': False, 'error': str(sync_error)}
                print(f"❌ Échec génération PDF en mode synchrone: {sync_error}")

        # ⭐ RÉSERVATIONS STOCK (hors atomic pour éviter les crashs)
        try:
            gerer_reservations_devis(
                devis.id,
                data.get("items", []),
                entreprise.id,
                user_id
            )
        except Exception as e:
            print("⚠️ Erreur gestion réservations:", e)

        response_payload = {
            "success": True,
            "id": devis.id,
            "task_id": task_id,
        }

        if async_mode:
            response_payload.update({
                "message": "Devis créé avec succès. PDF en cours de génération.",
                "status": "processing",
            })
        else:
            if pdf_payload and pdf_payload.get('success'):
                response_payload.update({
                    "message": "Devis créé et PDF généré localement.",
                    "status": "completed",
                    "pdf_url": pdf_payload.get("pdf_url"),
                    "id_doc": pdf_payload.get("id_doc"),
                })
            else:
                response_payload.update({
                    "message": "Devis créé, mais la génération du PDF a rencontré une erreur.",
                    "status": "failed",
                    "pdf_error": pdf_payload.get("error") if pdf_payload else "Erreur inconnue",
                })

        return Response(response_payload, status=201)

    except Entreprises.DoesNotExist:
        return Response(
            {"success": False, "error": "Entreprise introuvable"},
            status=400
        )

    except Exception as e:
        print(f"❌ Erreur création devis: {str(e)}")
        import traceback
        traceback.print_exc()
        return Response(
            {"success": False, "error": str(e)},
            status=500
        )
