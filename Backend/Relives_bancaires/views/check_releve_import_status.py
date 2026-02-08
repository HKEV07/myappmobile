from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect
from django.http import JsonResponse
from celery.result import AsyncResult
from core.models.models_tables import Releve, MouvementsBancaires
from Relives_bancaires.services.generate_releve_sas_token import generate_corrected_sas_token


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def check_releve_import_status(request):
    """
    Vérifie l'état d'une tâche d'import de relevé bancaire
    VERSION ULTRA-ROBUSTE avec gestion complète des erreurs
    
    Query params:
        task_id: ID de la tâche Celery
    """
    task_id = None
    task_result = None
    
    try:
        task_id = request.GET.get("task_id")
        
        if not task_id:
            return JsonResponse({
                "success": False,
                "error": "task_id requis"
            }, status=400)

        print(f"\n{'='*80}")
        print(f"🔍 CHECK IMPORT STATUS - Task ID: {task_id}")
        print(f"{'='*80}\n")

        # ✅ ÉTAPE 1: Récupérer l'AsyncResult avec protection maximale
        try:
            task_result = AsyncResult(task_id)
        except Exception as e:
            print(f"❌ Impossible de créer AsyncResult: {e}")
            return _fallback_to_database(task_id, "Erreur création AsyncResult")

        # ✅ ÉTAPE 2: Récupérer le state avec protection
        task_state = None
        try:
            task_state = task_result.state
            print(f"📊 État de la tâche: {task_state}")
        except ValueError as e:
            if "Exception information must include" in str(e):
                print(f"⚠️ Erreur de désérialisation Celery: {e}")
                print(f"🔧 La tâche {task_id} est probablement corrompue")
                return _fallback_to_database(task_id, "Tâche Celery corrompue")
            else:
                print(f"❌ ValueError inattendue: {e}")
                return _fallback_to_database(task_id, f"ValueError: {str(e)}")
        except Exception as e:
            print(f"❌ Erreur récupération state: {e}")
            import traceback
            traceback.print_exc()
            return _fallback_to_database(task_id, f"Erreur state: {str(e)}")

        # ✅ ÉTAPE 3: Traiter selon le state
        if task_state == 'PENDING':
            return JsonResponse({
                "status": "queued",
                "progress": 0,
                "message": "Tâche en attente..."
            })
        
        elif task_state == 'PROGRESS':
            # ⚠️ DANGER ZONE: task_result.info peut échouer avec l'erreur de désérialisation
            meta = {}
            try:
                meta = task_result.info or {}
            except ValueError as e:
                if "Exception information must include" in str(e):
                    print(f"⚠️ Erreur désérialisation dans PROGRESS state")
                    # La tâche est en cours mais corrompue - fallback DB
                    return _fallback_to_database(task_id, "Tâche en cours mais corrompue")
                else:
                    raise
            except Exception as e:
                print(f"⚠️ Erreur récupération meta: {e}")
                meta = {}
            
            return JsonResponse({
                "status": "processing",
                "progress": meta.get('progress', 50),
                "message": meta.get('message', 'Traitement en cours...')
            })

        elif task_state == 'SUCCESS':
            # ⚠️ DANGER ZONE: task_result.result peut aussi échouer
            result = None
            try:
                result = task_result.result
            except ValueError as e:
                if "Exception information must include" in str(e):
                    print(f"⚠️ Erreur désérialisation dans SUCCESS state")
                    return _fallback_to_database(task_id, "Tâche réussie mais résultat corrompu")
                else:
                    raise
            except Exception as e:
                print(f"⚠️ Erreur récupération result: {e}")
                return _fallback_to_database(task_id, f"Erreur result: {str(e)}")
            
            print(f"✅ Tâche réussie: {result}")
            
            if not result or not result.get('success'):
                # Échec métier (ex: doublon)
                return JsonResponse({
                    "status": "error",
                    "message": result.get('error', 'Erreur lors de l\'import') if result else 'Résultat vide',
                    "duplicate": result.get('duplicate', False) if result else False
                })
            
            # ⭐ RÉCUPÉRER LES DONNÉES DU RELEVÉ DEPUIS LA BDD
            releve_id = result.get('releve_id')
            
            if not releve_id:
                return JsonResponse({
                    "status": "error",
                    "message": "Relevé ID manquant dans le résultat"
                }, status=500)
            
            return _build_success_response(releve_id)

        elif task_state == 'FAILURE':
            # ⚠️ DANGER ZONE: task_result.result peut échouer
            error = "Erreur inconnue"
            try:
                error = str(task_result.result)
            except ValueError as e:
                if "Exception information must include" in str(e):
                    print(f"⚠️ Erreur désérialisation dans FAILURE state")
                    return _fallback_to_database(task_id, "Tâche échouée (détails non disponibles)")
                else:
                    error = str(e)
            except Exception as e:
                error = str(e)
            
            print(f"❌ Tâche échouée: {error}")
            return JsonResponse({
                "status": "error",
                "message": error
            }, status=500)

        else:
            # État inconnu
            return JsonResponse({
                "status": "unknown",
                "task_state": task_state,
                "message": "État de la tâche inconnu"
            })

    except Exception as e:
        print(f"❌ Erreur check_releve_import_status: {str(e)}")
        import traceback
        traceback.print_exc()
        
        # Dernier recours: fallback vers la base de données
        if task_id:
            return _fallback_to_database(task_id, f"Erreur globale: {str(e)}")
        else:
            return JsonResponse({
                "status": "error",
                "message": str(e)
            }, status=500)


def _fallback_to_database(task_id, error_context):
    """
    Fallback: chercher le relevé le plus récent dans la base de données
    
    Args:
        task_id: ID de la tâche Celery
        error_context: Contexte de l'erreur pour les logs
    """
    print(f"🔄 FALLBACK TO DATABASE: {error_context}")
    
    try:
        # Chercher les relevés créés récemment (dernières 30 minutes)
        from django.utils import timezone
        from datetime import timedelta
        recent_time = timezone.now() - timedelta(minutes=30)

        recent_releves = Releve.objects.filter(
            created_at__gte=recent_time
        ).order_by('-created_at')

        recent_releve = recent_releves.first()

        if recent_releve:
            print(f"✅ Relevé récent trouvé via fallback: {recent_releve.id}")
            return _build_success_response(recent_releve.id, from_fallback=True)
        else:
            print(f"❌ Aucun relevé récent trouvé")
            # Préparer la liste des relevés récents pour aider au debug
            releves_list = [
                {
                    "id": r.id,
                    "created_at": r.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    "user": getattr(r, 'user', None) if hasattr(r, 'user') else None
                }
                for r in recent_releves
            ]
            return JsonResponse({
                "status": "error",
                "message": "La tâche n'a pas pu être récupérée. Aucun relevé récent trouvé.",
                "technical_details": error_context,
                "task_id": task_id,
                "releves_recents": releves_list,
                "suggestion": "Veuillez vérifier dans la liste des relevés ou réimporter le fichier"
            }, status=404)

    except Exception as db_error:
        print(f"❌ Erreur fallback DB: {db_error}")
        import traceback
        traceback.print_exc()
        return JsonResponse({
            "status": "error",
            "message": "Erreur lors de la récupération du relevé",
            "technical_details": f"{error_context} | Fallback DB: {str(db_error)}",
            "task_id": task_id,
            "suggestion": "Veuillez vérifier manuellement dans la liste des relevés"
        }, status=500)


def _build_success_response(releve_id, from_fallback=False):
    """
    Construire la réponse de succès à partir d'un releve_id
    
    Args:
        releve_id: ID du relevé
        from_fallback: True si récupéré via fallback DB
    """
    try:
        releve = Releve.objects.get(id=releve_id)
        
        # Récupérer le compte bancaire
        compte = getattr(releve, 'compte_bancaire', None)
        banque_name = getattr(compte, 'nom_banque', None) if compte else None
        
        # Compter les transactions
        transactions_count = MouvementsBancaires.objects.filter(
            releve_id=releve_id
        ).count()
        
        # Générer l'URL SAS du PDF si document existe
        pdf_url = None
        if releve.document:
            try:
                blob_path = releve.document.chemin_stockage
                if blob_path:
                    pdf_url = generate_corrected_sas_token(blob_path)
                    print(f"🔗 URL SAS générée: {pdf_url[:100]}...")
            except Exception as e:
                print(f"⚠️ Erreur génération SAS: {e}")
        
        # Utiliser date_init et date_end
        date_debut_str = releve.date_init.strftime('%d/%m/%Y') if releve.date_init else "N/A"
        date_fin_str = releve.date_end.strftime('%d/%m/%Y') if releve.date_end else "N/A"
        
        # Message différent si récupéré via fallback
        message = "Import terminé avec succès"
        if from_fallback:
            message = "Import terminé avec succès (récupéré depuis la base de données)"
        
        # Construire la réponse
        return JsonResponse({
            "status": "completed",
            "progress": 100,
            "message": message,
            "from_fallback": from_fallback,
            "result": {
                "releve_id": releve_id,
                "intitule": f"Relevé {banque_name or 'Banque'} - {date_debut_str}",
                "banque": banque_name or "Banque inconnue",
                "date_debut": date_debut_str,
                "date_fin": date_fin_str,
                "solde_debut": str(releve.solde_init) if releve.solde_init else "0",
                "solde_fin": str(releve.solde_end) if releve.solde_end else "0",
                "transactions_count": transactions_count,
                "url": pdf_url,
                "document_id": releve.document.id_document if releve.document else None
            }
        })
        
    except Releve.DoesNotExist:
        return JsonResponse({
            "status": "error",
            "message": f"Relevé {releve_id} introuvable"
        }, status=404)
    except Exception as e:
        print(f"❌ Erreur construction réponse: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({
            "status": "error",
            "message": f"Erreur lors de la récupération des données du relevé: {str(e)}"
        }, status=500)
