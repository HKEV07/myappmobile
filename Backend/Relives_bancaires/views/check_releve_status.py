from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect
from django.http import JsonResponse
from django.core.cache import cache
from celery.result import AsyncResult
from core.models.models_tables import Releve
from Relives_bancaires.services import extract_data_releves


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def check_releve_pdf_status(request, pdf_filename):
    """
    Vérifie l'état d'upload du PDF d'un relevé bancaire
    
    Args:
        pdf_filename: nom du fichier PDF (avec timestamp)
    """
    try:
        # ✅ CORRECTION : Essayer plusieurs sources pour entreprise_id
        entreprise_id = (
            request.GET.get("entreprise_id") or 
            request.headers.get("Entreprise-ID") or
            request.headers.get("X-Entreprise-ID")
        )
        
        # Debug logs
        print(f"\n{'='*80}")
        print(f"🔍 CHECK STATUS APPELÉ")
        print(f"{'='*80}")
        print(f"📄 PDF Filename: {pdf_filename}")
        print(f"🏢 Entreprise ID (GET): {request.GET.get('entreprise_id')}")
        print(f"🏢 Entreprise ID (Header): {request.headers.get('Entreprise-ID')}")
        print(f"🏢 Entreprise ID (Final): {entreprise_id}")
        print(f"👤 User: {request.user.email if request.user.is_authenticated else 'Anonymous'}")
        print(f"{'='*80}\n")
        
        if not entreprise_id:
            # ⚠️ Entreprise ID manquant - LOG détaillé
            print(f"❌ ERREUR: Entreprise ID manquant")
            print(f"GET params: {dict(request.GET)}")
            print(f"Headers: {dict(request.headers)}")
            
            return JsonResponse({
                "success": False,
                "error": "Entreprise ID requis",
                "debug": {
                    "get_params": dict(request.GET),
                    "headers_keys": list(request.headers.keys())
                }
            }, status=400)

        # Vérifier si le PDF est déjà en cache
        cache_key = f"releve_pdf_{pdf_filename}"
        print(f"🔑 Clé de cache utilisée: {cache_key}")
        cached_url = cache.get(cache_key)
        
        if cached_url:
            print(f"✅ URL trouvée dans le cache: {cached_url[:100]}...")
            return JsonResponse({
                "success": True,
                "status": "completed",
                "pdf_url": cached_url,
                "pdf_filename": pdf_filename
            })
        
        print(f"ℹ️ URL non trouvée dans le cache")

        # Récupérer le task_id depuis le cache
        task_cache_key = f"releve_task_{pdf_filename}"
        task_id = cache.get(task_cache_key)
        print(f"🆔 Task ID récupéré (clé: {task_cache_key}): {task_id}")
        
        if not task_id:
            print(f"⚠️ Aucun task_id trouvé dans le cache pour clé: {task_cache_key}")

            # Tentative de fallback : le frontend peut envoyer seulement la partie
            # finale du nom de fichier (ex: 'document_0.pdf') alors que le serveur
            # a stocké le fichier avec un préfixe timestamp (ex: '169..._document_0.pdf').
            # Chercher en base un Releve dont le champ `fichier` se termine par
            # la valeur reçue et réessayer la clé de cache correspondante.
            try:
                print("🔎 Fallback: recherche d'un Releve via DocumentsImportes (nom_fichier / chemin_stockage)...")
                # Rechercher dans le modèle Releve via son ForeignKey 'document'
                match = None
                try:
                    match = Releve.objects.filter(document__nom_fichier__iendswith=pdf_filename).order_by('-id').first()
                except Exception:
                    match = None

                if not match:
                    try:
                        match = Releve.objects.filter(document__chemin_stockage__iendswith=pdf_filename).order_by('-id').first()
                    except Exception:
                        match = None

                if match and getattr(match, 'document', None):
                    doc = match.document
                    # préférer nom_fichier si présent, sinon extraire le basename de chemin_stockage
                    real_filename = getattr(doc, 'nom_fichier', None) or None
                    if not real_filename and getattr(doc, 'chemin_stockage', None):
                        # chemin_stockage peut être un chemin complet ou URL
                        real_filename = str(doc.chemin_stockage).split('/')[-1]

                    if real_filename:
                        alt_cache_key = f"releve_task_{real_filename}"
                        alt_task_id = cache.get(alt_cache_key)
                        print(f"🔎 Trouvé en base: document.nom_fichier/chemin -> {real_filename} -> clé cache alternative: {alt_cache_key} -> task_id: {alt_task_id}")
                        if alt_task_id:
                            task_id = alt_task_id
                            task_cache_key = alt_cache_key
                else:
                    # Si extract_data_releves renvoie des chemins/infos, on peut aussi tenter
                    # d'examiner ces résultats (fallback supplémentaire)
                    try:
                        data_releves = extract_data_releves(entreprise_id) or []
                        for r in data_releves:
                            f = r.get('fichier') or r.get('file') or r.get('filename')
                            if f and f.endswith(pdf_filename):
                                alt_cache_key = f"releve_task_{f}"
                                alt_task_id = cache.get(alt_cache_key)
                                print(f"🔎 extract_data_releves matched: {f} -> {alt_task_id}")
                                if alt_task_id:
                                    task_id = alt_task_id
                                    task_cache_key = alt_cache_key
                                    break
                    except Exception as e:
                        print(f"⚠️ Erreur during extract_data_releves fallback: {e}")
            except Exception as e:
                print(f"⚠️ Erreur fallback DB search: {e}")

            if not task_id:
                print(f"⚠️ Aucun task_id trouvé après fallback")
            return JsonResponse({
                "success": False,
                "status": "not_found",
                "message": "Aucun upload en cours pour ce relevé",
                "pdf_filename": pdf_filename
            }, status=404)

        # Vérifier l'état de la tâche Celery
        task_result = AsyncResult(task_id)
        task_state = task_result.state
        print(f"📊 État de la tâche Celery: {task_state}")
        
        if task_result.ready():
            if task_result.successful():
                result = task_result.result
                print(f"✅ Tâche réussie: {result}")
                
                pdf_url = result.get('pdf_url')
                
                # Mettre en cache pour les futures requêtes
                if pdf_url:
                    cache.set(cache_key, pdf_url, 86400)  # 24h
                    print(f"💾 URL mise en cache: {cache_key}")
                
                return JsonResponse({
                    "success": True,
                    "status": "completed",
                    "pdf_url": pdf_url,
                    "pdf_filename": pdf_filename,
                    "id_doc": result.get('id_doc'),
                    "blob_path": result.get('blob_path'),
                    "task_id": task_id
                })
            else:
                error_msg = str(task_result.result)
                print(f"❌ Tâche échouée: {error_msg}")
                return JsonResponse({
                    "success": False,
                    "status": "failed",
                    "error": error_msg,
                    "task_id": task_id
                }, status=500)
        else:
            print(f"⏳ Tâche en cours (état: {task_state})")
            return JsonResponse({
                "success": True,
                "status": "processing",
                "message": "Upload du PDF en cours...",
                "task_id": task_id,
                "task_state": task_state,
                "pdf_filename": pdf_filename
            })

    except Exception as e:
        print(f"❌ Erreur vérification statut PDF: {str(e)}")
        import traceback
        traceback.print_exc()
        return JsonResponse({
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }, status=500)
