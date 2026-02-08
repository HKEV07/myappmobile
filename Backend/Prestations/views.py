from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.core.paginator import Paginator
from core.models.models_tables import DemandePrestation, CommentairePrestation
from Entreprises.models import Entreprises
from Utilisateurs.utils.email_sender import send_new_prestation_request_notification, send_prestation_comment_notification
from django.contrib.auth.decorators import login_required
import json
from datetime import datetime
import urllib.parse

def get_entreprise_id_from_request(request):
    """Extraire l'ID entreprise depuis la requête (paramètres, POST, ou cookies)"""
    # 1. Vérifier les paramètres GET
    entreprise_id = request.GET.get('entreprise_id')
    if entreprise_id:
        return int(entreprise_id)
    
    # 2. Vérifier les paramètres POST
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            if 'entrepriseId' in data:
                return int(data['entrepriseId'])
        except:
            pass
    
    # 3. Vérifier les cookies (user_info)
    user_info_cookie = request.COOKIES.get('user_info')
    if user_info_cookie:
        try:
            # Décoder le cookie URL encodé
            user_info = json.loads(urllib.parse.unquote(user_info_cookie))
            if 'user' in user_info and 'entreprise_id' in user_info['user']:
                return int(user_info['user']['entreprise_id'])
        except:
            pass
    
    # 4. Essayer de récupérer depuis l'utilisateur authentifié
    if request.user and request.user.is_authenticated:
        user_enterprises = Entreprises.objects.filter(users=request.user)
        if user_enterprises.exists():
            return user_enterprises.first().id
    
    return None

@csrf_exempt
@require_http_methods(["GET", "POST"])
def demandes_prestations(request):
    """Récupérer ou créer une demande de prestation"""
    
    try:
        # Récupérer l'ID entreprise
        entreprise_id = get_entreprise_id_from_request(request)
        
        if not entreprise_id:
            return JsonResponse({'error': 'entreprise_id is required'}, status=400)
        
        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
        except Entreprises.DoesNotExist:
            return JsonResponse({'error': f'Entreprise {entreprise_id} not found'}, status=404)
        
        if request.method == 'GET':
            # Récupérer l'auteur_type actuel (pour exclure ses propres commentaires du décompte)
            auteur_type_actuel = request.GET.get('auteur_type', None)
            
            # Récupérer les demandes de prestations
            demandes = DemandePrestation.objects.filter(entreprise=entreprise).order_by('-date_demande')
            
            # Pagination optionnelle
            page = request.GET.get('page', 1)
            per_page = request.GET.get('per_page', 50)
            paginator = Paginator(demandes, per_page)
            demandes_page = paginator.get_page(page)
            
            # Sérialiser les données
            demandes_list = []
            for demande in demandes_page:
                # Compter les commentaires non lus d'autres personnes
                query = CommentairePrestation.objects.filter(
                    demande=demande,
                    lu=False
                )
                
                # Exclure les commentaires de l'utilisateur actuel si on le connaît
                if auteur_type_actuel:
                    query = query.exclude(auteur_type=auteur_type_actuel)
                
                commentaires_non_lus = query.count()
                
                demandes_list.append({
                    'id': demande.id,
                    'entrepriseId': demande.entreprise_id,
                    'nom': demande.entreprise.nom if demande.entreprise else f'Entreprise {demande.entreprise_id}',
                    'date': demande.date_demande.isoformat(),
                    'prestations': demande.prestations or [],
                    'montantTotal': float(demande.montant_total or 0),
                    'montantTVA': float(demande.montant_tva or 0),
                    'montantTTC': float(demande.montant_ttc or 0),
                    'statut': demande.statut,
                    'notes': demande.notes,
                    'commentairesNonLus': commentaires_non_lus,
                })
            
            return JsonResponse({
                'success': True,
                'demandes': demandes_list,
                'pagination': {
                    'current_page': page,
                    'total_pages': paginator.num_pages,
                    'total_items': paginator.count,
                }
            })
        
        elif request.method == 'POST':
            # Créer une nouvelle demande de prestation
            data = json.loads(request.body)
            
            # Extraire les données
            prestations = data.get('prestations', [])
            montant_total = data.get('montantTotal', 0)
            montant_tva = data.get('montantTVA', 0)
            montant_ttc = data.get('montantTTC', 0)
            notes = data.get('notes', '')
            
            # Créer la demande
            demande = DemandePrestation.objects.create(
                entreprise=entreprise,
                prestations=prestations,
                montant_total=montant_total,
                montant_tva=montant_tva,
                montant_ttc=montant_ttc,
                notes=notes,
                statut='à traiter'
            )
            
            # Envoyer une notification email au comptable
            try:
                comptable_email = data.get('comptable_email', 'noreply@claris.fr')
                send_new_prestation_request_notification(
                    comptable_email=comptable_email,
                    client_name=entreprise.nom if entreprise else f'Entreprise {entreprise_id}',
                    prestations_list=prestations,
                    montant_ttc=float(montant_ttc)
                )
            except Exception as e:
                # Log l'erreur mais ne pas échouer la création de la demande
                import logging
                logger = logging.getLogger('prestations')
                logger.error(f"Erreur envoi notification comptable: {str(e)}")
            
            return JsonResponse({
                'success': True,
                'message': 'Demande de prestation créée avec succès',
                'id': demande.id,
                'date': demande.date_demande.isoformat(),
                'statut': demande.statut,
            }, status=201)
    
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["GET", "PUT", "DELETE"])
def demande_prestation_detail(request, demande_id):
    """Récupérer, modifier ou supprimer une demande de prestation"""
    
    try:
        demande = DemandePrestation.objects.get(id=demande_id)
        
        if request.method == 'GET':
            # Récupérer les détails de la demande
            return JsonResponse({
                'success': True,
                'data': {
                    'id': demande.id,
                    'entrepriseId': demande.entreprise_id,
                    'nom': demande.entreprise.nom if demande.entreprise else f'Entreprise {demande.entreprise_id}',
                    'date': demande.date_demande.isoformat(),
                    'prestations': demande.prestations or [],
                    'montantTotal': float(demande.montant_total or 0),
                    'montantTVA': float(demande.montant_tva or 0),
                    'montantTTC': float(demande.montant_ttc or 0),
                    'statut': demande.statut,
                    'notes': demande.notes,
                }
            })
        
        elif request.method == 'PUT':
            # Modifier la demande
            data = json.loads(request.body)
            
            if 'statut' in data:
                demande.statut = data['statut']
            if 'notes' in data:
                demande.notes = data['notes']
            
            demande.save()
            
            return JsonResponse({
                'success': True,
                'message': 'Demande mise à jour avec succès',
                'data': {
                    'id': demande.id,
                    'statut': demande.statut,
                    'date_modification': demande.date_modification.isoformat(),
                }
            })
        
        elif request.method == 'DELETE':
            # Supprimer la demande
            demande.delete()
            return JsonResponse({'success': True, 'message': 'Demande supprimée avec succès'})
    
    except DemandePrestation.DoesNotExist:
        return JsonResponse({'error': 'Demande not found'}, status=404)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

@csrf_exempt
@require_http_methods(["GET", "POST"])
def commentaires_prestation(request, demande_id):
    """Récupérer ou créer un commentaire sur une demande de prestation"""
    
    try:
        demande = DemandePrestation.objects.get(id=demande_id)
        
        if request.method == 'GET':
            # Récupérer les commentaires
            commentaires = CommentairePrestation.objects.filter(demande=demande)
            commentaires_list = []
            
            for comment in commentaires:
                commentaires_list.append({
                    'id': comment.id,
                    'auteur_id': comment.auteur_id,
                    'auteur_nom': comment.auteur_nom,
                    'auteur_type': comment.auteur_type,
                    'contenu': comment.contenu,
                    'date_creation': comment.date_creation.isoformat(),
                    'date_modification': comment.date_modification.isoformat() if comment.date_modification else None,
                })
            
            return JsonResponse({
                'success': True,
                'commentaires': commentaires_list,
                'total': len(commentaires_list)
            })
        
        elif request.method == 'POST':
            # Créer un nouveau commentaire
            data = json.loads(request.body)
            
            auteur_id = data.get('auteur_id')
            auteur_nom = data.get('auteur_nom', 'Anonyme')
            auteur_type = data.get('auteur_type', 'comptable')  # 'comptable' ou 'client'
            contenu = data.get('contenu', '')
            
            if not contenu.strip():
                return JsonResponse({'error': 'Commentaire vide'}, status=400)
            
            # Créer le commentaire
            commentaire = CommentairePrestation.objects.create(
                demande=demande,
                auteur_id=auteur_id,
                auteur_nom=auteur_nom,
                auteur_type=auteur_type,
                contenu=contenu
            )
            
            # Envoyer une notification par email
            try:
                if auteur_type == 'comptable':
                    # Notifier le client
                    client_email = data.get('client_email', '')
                    if client_email:
                        send_prestation_comment_notification(
                            client_email=client_email,
                            client_name=demande.entreprise.nom if demande.entreprise else f'Entreprise {demande.entreprise_id}',
                            comptable_name=auteur_nom,
                            commentaire=contenu
                        )
            except Exception as e:
                # Log l'erreur mais ne pas échouer la création du commentaire
                import logging
                logger = logging.getLogger('prestations')
                logger.error(f"Erreur envoi email notification: {str(e)}")
            
            return JsonResponse({
                'success': True,
                'message': 'Commentaire créé avec succès',
                'id': commentaire.id,
                'date_creation': commentaire.date_creation.isoformat(),
            }, status=201)
    
    except DemandePrestation.DoesNotExist:
        return JsonResponse({'error': 'Demande not found'}, status=404)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Invalid JSON'}, status=400)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["DELETE"])
def delete_commentaire(request, commentaire_id):
    """Supprimer un commentaire"""
    
    try:
        commentaire = CommentairePrestation.objects.get(id=commentaire_id)
        commentaire.delete()
        
        return JsonResponse({
            'success': True,
            'message': 'Commentaire supprimé avec succès'
        })
    
    except CommentairePrestation.DoesNotExist:
        return JsonResponse({'error': 'Commentaire not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["PUT"])
def marquer_commentaires_comme_lus(request, demande_id):
    """Marquer les commentaires d'une demande comme lus (sauf ceux de l'utilisateur actuel)"""
    
    try:
        demande = DemandePrestation.objects.get(id=demande_id)
        
        # Récupérer l'auteur_type de l'utilisateur actuel depuis la requête
        data = json.loads(request.body) if request.body else {}
        auteur_type_actuel = data.get('auteur_type', 'comptable')
        
        # Marquer les commentaires comme lus, SAUF ceux écrits par l'utilisateur actuel
        CommentairePrestation.objects.filter(
            demande=demande,
            lu=False
        ).exclude(
            auteur_type=auteur_type_actuel
        ).update(lu=True)
        
        return JsonResponse({
            'success': True,
            'message': 'Commentaires marqués comme lus'
        })
    
    except DemandePrestation.DoesNotExist:
        return JsonResponse({'error': 'Demande not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(["GET"])
def count_unread_comments(request):
    """Compter les commentaires non lus pour toutes les demandes de prestations"""
    
    try:
        # Compter les commentaires non lus (lu=False)
        unread_count = CommentairePrestation.objects.filter(lu=False).count()
        
        # Récupérer aussi les demandes avec commentaires non lus
        demandes_with_unread = (
            DemandePrestation.objects
            .filter(commentaires__lu=False)
            .values('id', 'entreprise_id', 'statut')
            .distinct()
            .count()
        )
        
        return JsonResponse({
            'success': True,
            'unread_count': unread_count,
            'demandes_with_unread': demandes_with_unread
        })
    
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)


