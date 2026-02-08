"""
Endpoints pour que le client voie les devis reçus des cabinets
"""
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from core.models.models_tables import Devis
from Entreprises.models import Entreprises
from Entreprises.models.Entreprises import MandatComptable
from cabinet.models import DossierClient, Cabinet
from django.utils import timezone
from django.db import transaction
from datetime import date
import json
import traceback as tb_module  # 🔥 Import correct de traceback


def get_devis_items_as_dict(devis):
    """
    Récupère les items du devis en tant que dictionnaire.
    Gère les cas où items est None, une liste, ou un dictionnaire.
    """
    if not devis.items:
        return {}
    
    if isinstance(devis.items, dict):
        return devis.items
    
    if isinstance(devis.items, list):
        result = {}
        for item in devis.items:
            if isinstance(item, dict):
                result.update(item)
        return result
    
    return {}


@api_view(['GET'])
def get_devis_for_client(request):
    """
    Récupère les devis que le client a reçus des cabinets
    Requête: GET /api/mes-devis/
    Retourne: Liste des devis reçus (demandes + réponses)
    """
    try:
        entreprise_id = request.GET.get('entreprise_id')
        
        if not entreprise_id:
            return Response({
                "error": "entreprise_id requis",
                "devis": []
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
        except Entreprises.DoesNotExist:
            return Response({
                "error": "Entreprise non trouvée",
                "devis": []
            }, status=status.HTTP_404_NOT_FOUND)
        
        devis_list = Devis.objects.filter(
            entreprise_0=entreprise
        ).exclude(
            statut__in=['Brouillon']
        ).order_by('-date_creation')
        
        print(f"📝 [get_devis_for_client] Devis bruts trouvés: {devis_list.count()}")
        
        devis_data = []
        for devis in devis_list:
            items_dict = get_devis_items_as_dict(devis)
            
            if not items_dict.get('cabinet_reponse'):
                print(f"⏭️ [get_devis_for_client] Devis {devis.id} ignoré (pas de cabinet_reponse)")
                continue
            
            print(f"✅ [get_devis_for_client] Devis {devis.id} inclus")
            
            cabinet_info = items_dict.get('cabinet_info', {})
            cabinet_email = cabinet_info.get('email', '')
            
            devis_info = {
                "id": devis.id,
                "numero": devis.numero,
                "statut": devis.statut,
                "date_creation": devis.date_creation.isoformat() if devis.date_creation else devis.date.isoformat(),
                "cabinet": {
                    "nom": devis.client_name,
                    "telephone": devis.client_telephone,
                    "email": cabinet_email,
                    "adresse": devis.client_address or "",
                },
            }
            
            if items_dict.get('cabinet_reponse'):
                reponse = items_dict['cabinet_reponse']
                devis_info['reponse'] = {
                    'prestation_proposee': reponse.get('prestation_proposee', ''),
                    'tarif_propose': reponse.get('tarif_propose', 0),
                    'duree_mission': reponse.get('duree_mission', ''),
                    'details_supplementaires': reponse.get('details_supplementaires', ''),
                    'date_reponse': reponse.get('date_reponse', ''),
                }
            
            devis_data.append(devis_info)
        
        print(f"✅ [get_devis_for_client] Devis filtrés retournés: {len(devis_data)}/{devis_list.count()}")
        
        return Response({
            "success": True,
            "entreprise": {
                "id": entreprise.id,
                "nom": entreprise.nom,
            },
            "devis": devis_data,
            "total": len(devis_data)
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({
            "error": str(e),
            "traceback": tb_module.format_exc()[:200]
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['PUT'])
@transaction.atomic
def accepter_devis_client(request, devis_id):
    """
    Le CLIENT accepte la réponse du cabinet au devis
    Créé automatiquement un MandatComptable ET un DossierClient
    
    Requête: PUT /api/mes-devis/{devis_id}/accepter/
    Réponse: {status: ok}
    """
    try:
        print(f"\n📝 [accepter_devis_client] Début - Devis ID: {devis_id}")
        
        entreprise_id = request.GET.get('entreprise_id')
        print(f"📝 [accepter_devis_client] Entreprise ID: {entreprise_id}")
        
        if not entreprise_id:
            print(f"❌ [accepter_devis_client] Entreprise ID manquant")
            return Response({
                "error": "entreprise_id requis"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
            print(f"✅ [accepter_devis_client] Entreprise trouvée: {entreprise.nom}")
        except Entreprises.DoesNotExist:
            print(f"❌ [accepter_devis_client] Entreprise non trouvée")
            return Response({
                "error": "Entreprise non trouvée"
            }, status=status.HTTP_404_NOT_FOUND)
        
        try:
            devis = Devis.objects.get(id=devis_id, entreprise_0=entreprise)
            print(f"✅ [accepter_devis_client] Devis trouvé: {devis.numero}, statut: {devis.statut}")
        except Devis.DoesNotExist:
            print(f"❌ [accepter_devis_client] Devis non trouvé")
            return Response({
                "error": "Devis non trouvé"
            }, status=status.HTTP_404_NOT_FOUND)
        
        # Récupérer les items du devis
        print(f"📝 [accepter_devis_client] Type items: {type(devis.items)}, Value: {devis.items}")
        items_dict = get_devis_items_as_dict(devis)
        print(f"📝 [accepter_devis_client] Items dict keys: {items_dict.keys() if isinstance(items_dict, dict) else 'N/A'}")
        
        # Vérifier qu'il y a une réponse
        if not items_dict.get('cabinet_reponse'):
            print(f"❌ [accepter_devis_client] Pas de cabinet_reponse dans items")
            return Response({
                "error": "Pas de réponse pour ce devis"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        print(f"✅ [accepter_devis_client] Cabinet réponse trouvée")
        reponse = items_dict.get('cabinet_reponse', {})
        
        # Récupérer les infos du cabinet depuis le devis
        cabinet_nom = devis.client_name or ''
        print(f"📝 [accepter_devis_client] Cabinet nom: {cabinet_nom}")
        
        if not cabinet_nom:
            print(f"❌ [accepter_devis_client] Nom du cabinet manquant")
            return Response({
                "error": "Nom du cabinet manquant dans le devis"
            }, status=status.HTTP_400_BAD_REQUEST)
        
    # (removed duplicate dedented lines)
        
        # 🔥 1️⃣ CHERCHER LE CABINET
        print(f"📝 [accepter_devis_client] Recherche du cabinet...")
        try:
            cabinet_info = items_dict.get('cabinet_info', {})
            cabinet_search_name = cabinet_info.get('nom', '') or cabinet_nom.split('-')[0].strip() if cabinet_nom else ''
            print(f"📝 [accepter_devis_client] Recherche cabinet avec: '{cabinet_search_name}'")
            cabinet = None
            if cabinet_search_name:
                cabinet = Cabinet.objects.filter(
                    nom__icontains=cabinet_search_name
                ).first()
            if not cabinet:
                print(f"❌ [accepter_devis_client] Cabinet '{cabinet_search_name}' non trouvé")
                return Response({
                    "error": f"Cabinet '{cabinet_search_name}' non trouvé dans la base de données"
                }, status=status.HTTP_404_NOT_FOUND)
            print(f"✅ [accepter_devis_client] Cabinet trouvé: {cabinet.nom} (ID: {cabinet.id})")
            # Définir les infos du cabinet ici pour qu'elles soient disponibles pour MandatComptable
            cabinet_email = cabinet_info.get('email', '')
            cabinet_telephone = cabinet_info.get('telephone', '') or devis.client_telephone or ''
            cabinet_adresse = cabinet_info.get('adresse', '') or devis.client_address or ''
        except Exception as e:
            print(f"❌ [accepter_devis_client] Erreur recherche cabinet: {e}")
            print(tb_module.format_exc())
            return Response({
                "error": f"Erreur lors de la recherche du cabinet: {str(e)}"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        # 🔥 2️⃣ CRÉER LE MANDAT COMPTABLE
        try:
            mandat = MandatComptable.objects.create(
                entreprise=entreprise,
                comptable_nom=cabinet_nom,
                comptable_email=cabinet_email,
                comptable_telephone=cabinet_telephone,
                comptable_adresse=cabinet_adresse,
                statut='accepte',
                date_reponse=timezone.now(),
                comptable_google_id='',
            )
            print(f"✅ [accepter_devis_client] MandatComptable créé: {mandat.id}")
        except Exception as e:
            print(f"❌ [accepter_devis_client] Erreur création MandatComptable: {e}")
            raise
        
        # 🔥 3️⃣ LIER L'ENTREPRISE AU CABINET (table Entreprises)
        print(f"📝 [accepter_devis_client] Liaison de l'entreprise au cabinet...")
        try:
            ancien_cabinet = entreprise.cabinet
            entreprise.cabinet = cabinet
            entreprise.save()
            
            if ancien_cabinet:
                print(f"✅ [accepter_devis_client] Entreprise {entreprise.nom} liée à {cabinet.nom}")
                print(f"   (était auparavant liée à: {ancien_cabinet.nom})")
            else:
                print(f"✅ [accepter_devis_client] Entreprise {entreprise.nom} liée au cabinet {cabinet.nom}")
                
        except Exception as e:
            print(f"❌ [accepter_devis_client] Erreur liaison entreprise-cabinet: {e}")
            print(tb_module.format_exc())
            raise
        
        # 🔥 4️⃣ CRÉER LE DOSSIER CLIENT
        print(f"📝 [accepter_devis_client] Création du DossierClient...")
        try:
            # Vérifier si un DossierClient existe déjà
            dossier_exists = DossierClient.objects.filter(
                cabinet=cabinet,
                entreprise=entreprise
            ).exists()
            
            if dossier_exists:
                print(f"ℹ️  [accepter_devis_client] DossierClient existe déjà")
            else:
                # 🔥 RÉCUPÉRER L'EXERCICE ACTUEL DE L'ENTREPRISE
                from core.models.models_tables import Exercices
                
                exercice_actuel = Exercices.objects.filter(
                    entreprise=entreprise,
                    statut="actif"
                ).first()
                
                if exercice_actuel:
                    exercice_debut = exercice_actuel.date_debut
                    exercice_fin = exercice_actuel.date_fin
                    print(f"📅 [accepter_devis_client] Exercice actuel trouvé: {exercice_debut} → {exercice_fin}")
                else:
                    # Fallback: utiliser l'année en cours
                    current_year = date.today().year
                    exercice_debut = date(current_year, 1, 1)
                    exercice_fin = date(current_year, 12, 31)
                    print(f"⚠️ [accepter_devis_client] Pas d'exercice actif, utilisation année en cours: {exercice_debut} → {exercice_fin}")
                
                # 🔥 RÉCUPÉRER L'UTILISATEUR CABINET (RESPONSABLE)
                # Chercher un utilisateur admin du cabinet
                from Utilisateurs.models import Users
                
                responsable = Users.objects.filter(
                    cabinet=cabinet,
                    role__in=['admin', 'collab']
                ).first()
                
                if responsable:
                    print(f"👤 [accepter_devis_client] Responsable trouvé: {responsable.first_name} {responsable.last_name} (ID: {responsable.id})")
                else:
                    print(f"⚠️ [accepter_devis_client] Pas de responsable trouvé pour le cabinet {cabinet.nom}")
                
                # 🔥 CRÉER LE DOSSIERCLIENT AVEC TOUS LES CHAMPS OBLIGATOIRES
                dossier = DossierClient.objects.create(
                    cabinet=cabinet,
                    entreprise=entreprise,
                    responsable=responsable,  # 🔥 AJOUTÉ
                    exercice_debut=exercice_debut,
                    exercice_fin=exercice_fin,
                    periode=str(exercice_debut.year),
                    type_impot='IS',
                    periodicite_tva='mensuelle'
                )
                print(f"✅ [accepter_devis_client] DossierClient créé: {dossier.id}")
                print(f"   Cabinet: {dossier.cabinet.nom}")
                print(f"   Entreprise: {dossier.entreprise.nom}")
                print(f"   Responsable: {dossier.responsable.first_name if dossier.responsable else 'N/A'}")
                print(f"   Exercice: {dossier.exercice_debut} → {dossier.exercice_fin}")
                
        except Exception as e:
            print(f"❌ [accepter_devis_client] Erreur création DossierClient: {e}")
            print(tb_module.format_exc())
            # ⚠️ NE PAS ÉCHOUER TOUTE LA TRANSACTION
            # Le mandat est créé même si le DossierClient échoue
            pass
        
        # 🔥 5️⃣ BIS - GÉNÉRER UN NOUVEAU DEVIS VALIDÉ (avec user_id obligatoire)
        print(f"📝 [accepter_devis_client] Génération d'un nouveau devis validé")
        nouveau_devis = None
        nouveau_devis_id = None
        nouveau_devis_numero = None
        # Récupérer l'id utilisateur authentifié (comme dans la création de devis normale)
        user_id = None
        try:
            if not request.user or not request.user.is_authenticated:
                print(f"❌ [accepter_devis_client] Utilisateur non authentifié")
                return Response({"error": "Utilisateur non authentifié"}, status=status.HTTP_401_UNAUTHORIZED)
            from Auth.services.get_user_by_email import get_user_by_email
            user_data = get_user_by_email(request.user.email)
            if not user_data:
                print(f"❌ [accepter_devis_client] Profil utilisateur introuvable")
                return Response({"error": "Profil utilisateur introuvable"}, status=status.HTTP_404_NOT_FOUND)
            user_id = user_data["id"]
            print(f"✅ [accepter_devis_client] Utilisateur trouvé - ID: {user_id}, Email: {user_data['email']}")
        except Exception as e:
            print(f"❌ [accepter_devis_client] Erreur récupération user_id: {e}")
            return Response({"error": f"Erreur récupération user_id: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        try:
            from Entreprises.services.create_devis_from_cabinet_response import create_devis_from_cabinet_response
            nouveau_devis = create_devis_from_cabinet_response(devis, entreprise, cabinet, user_id=user_id)
            nouveau_devis_id = nouveau_devis.id
            nouveau_devis_numero = nouveau_devis.numero
            # Lancer la génération du PDF et stocker le task_id dans le cache (traitement identique à la création de devis normale)
            from Facturations.Devis.tasks import generate_devis_pdf_task
            from django.core.cache import cache
            try:
                task = generate_devis_pdf_task.delay(nouveau_devis.id, user_id, entreprise.id)
                task_id = task.id
                print(f"🚀 Tâche Celery PDF lancée - Task ID: {task_id}")
                cache.set(f"devis_task_{nouveau_devis.id}", task_id, 3600)
            except Exception as celery_error:
                print(f"⚠️ Erreur lancement tâche PDF: {celery_error}")
        except Exception as e:
            print(f"❌ [accepter_devis_client] Erreur lors de la génération du devis: {e}")
            print(tb_module.format_exc())
            return Response({"error": f"Erreur lors de la génération du devis: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # 🔥 5️⃣ METTRE À JOUR LE DEVIS
        print(f"📝 [accepter_devis_client] Mise à jour du devis")
        try:
            devis.statut = 'Accepté'
            if devis.items is None:
                devis.items = {}
            elif not isinstance(devis.items, dict):
                devis.items = get_devis_items_as_dict(devis)
            
            devis.items['client_decision'] = {
                'action': 'accepté',
                'date': timezone.now().isoformat(),
                'mandat_id': mandat.id
            }
            devis.save()
            print(f"✅ [accepter_devis_client] Devis sauvegardé avec succès")
        except Exception as e:
            print(f"❌ [accepter_devis_client] Erreur lors de la sauvegarde du devis: {e}")
            print(tb_module.format_exc())
            raise
        
        print(f"✅ [accepter_devis_client] Opération complétée avec succès")
        return Response({
            "status": "ok",
            "mandat_id": mandat.id,
            "cabinet_id": cabinet.id,
            "dossier_client_created": not dossier_exists,
            "message": "Devis accepté, mandat créé et dossier client configuré"
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        error_trace = tb_module.format_exc()
        print(f"❌ Erreur accepter_devis_client: {str(e)}")
        print(f"Traceback complet:\n{error_trace}")
        return Response({
            "error": str(e),
            "traceback": error_trace[:500]
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['PUT'])
@transaction.atomic
def refuser_devis_client(request, devis_id):
    """
    Le CLIENT refuse la réponse du cabinet au devis
    
    Requête: PUT /api/mes-devis/{devis_id}/refuser/
    Réponse: {status: ok}
    """
    try:
        entreprise_id = request.GET.get('entreprise_id')
        
        if not entreprise_id:
            return Response({
                "error": "entreprise_id requis"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
        except Entreprises.DoesNotExist:
            return Response({
                "error": "Entreprise non trouvée"
            }, status=status.HTTP_404_NOT_FOUND)
        
        try:
            devis = Devis.objects.get(id=devis_id, entreprise_0=entreprise)
        except Devis.DoesNotExist:
            return Response({
                "error": "Devis non trouvé"
            }, status=status.HTTP_404_NOT_FOUND)
        
        items_dict = get_devis_items_as_dict(devis)
        
        if not items_dict.get('cabinet_reponse'):
            return Response({
                "error": "Pas de réponse pour ce devis"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        devis.statut = 'Refusé'
        if devis.items is None:
            devis.items = {}
        elif not isinstance(devis.items, dict):
            devis.items = get_devis_items_as_dict(devis)
        
        devis.items['client_decision'] = {
            'action': 'refusé',
            'date': timezone.now().isoformat(),
        }
        devis.save()
        
        return Response({
            "status": "ok",
            "message": "Devis refusé"
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({
            "error": str(e),
            "traceback": tb_module.format_exc()[:200]
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
