"""
Vue pour gérer les paramètres de configuration généraux
(comptes d'attente débiteur/créditeur)
"""

from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from Entreprises.models.Entreprises import Entreprises
from core.models.models_tables import PlanComptable
import json
import logging

logger = logging.getLogger(__name__)


@require_http_methods(["GET", "POST"])
@csrf_exempt
def comptes_attente(request):
    """
    Endpoint pour gérer les comptes d'attente (débiteur/créditeur)
    GET: Récupère les comptes d'attente configurés
    POST: Enregistre les comptes d'attente
    """
    try:
        logger.info(f"[comptes_attente] Requête {request.method} reçue")
        
        # Récupérer l'ID de l'entreprise
        entreprise_id = request.GET.get('entreprise_id')
        if not entreprise_id and request.method == 'POST':
            try:
                body = json.loads(request.body)
                entreprise_id = body.get('entreprise_id')
            except:
                pass
        
        logger.info(f"[comptes_attente] entreprise_id = {entreprise_id}")
        
        if not entreprise_id:
            return JsonResponse(
                {'error': 'entreprise_id est requis'},
                status=400
            )
        
        # Vérifier que l'entreprise existe
        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
            logger.info(f"[comptes_attente] Entreprise trouvée: {entreprise.nom}")
        except Entreprises.DoesNotExist:
            return JsonResponse(
                {'error': f'Entreprise {entreprise_id} non trouvée'},
                status=404
            )
        
        if request.method == 'GET':
            # Récupérer les paramètres sauvegardés
            config = {
                'compte_attente_debiteur': getattr(entreprise, 'compte_attente_debiteur', ''),
                'compte_attente_crediteur': getattr(entreprise, 'compte_attente_crediteur', ''),
            }
            logger.info(f"[comptes_attente] GET - Config retournée: {config}")
            return JsonResponse(config)
        
        elif request.method == 'POST':
            logger.info(f"[comptes_attente] POST - Body reçu: {request.body}")
            
            # Récupérer les données du corps
            data = json.loads(request.body)
            compte_debit = data.get('compte_attente_debiteur', '').strip()
            compte_credit = data.get('compte_attente_crediteur', '').strip()
            
            logger.info(f"[comptes_attente] Comptes reçus - Débiteur: {compte_debit}, Créditeur: {compte_credit}")
            
            if not compte_debit or not compte_credit:
                logger.warning(f"[comptes_attente] Comptes vides - Débiteur: '{compte_debit}', Créditeur: '{compte_credit}'")
                return JsonResponse(
                    {'error': 'Les deux comptes d\'attente sont requis'},
                    status=400
                )
            
            # Vérifier que les comptes existent et sont actifs dans le plan comptable
            logger.info(f"[comptes_attente] Vérification des comptes...")
            
            compte_debit_obj = PlanComptable.objects.filter(
                compte_principal=compte_debit,
                entreprise=entreprise
            ).first()
            
            logger.info(f"[comptes_attente] Compte débiteur trouvé: {compte_debit_obj is not None}")
            
            compte_credit_obj = PlanComptable.objects.filter(
                compte_principal=compte_credit,
                entreprise=entreprise
            ).first()
            
            logger.info(f"[comptes_attente] Compte créditeur trouvé: {compte_credit_obj is not None}")
            
            if not compte_debit_obj:
                return JsonResponse(
                    {'error': f'Compte d\'attente débiteur {compte_debit} non trouvé'},
                    status=400
                )
            
            if not compte_credit_obj:
                return JsonResponse(
                    {'error': f'Compte d\'attente créditeur {compte_credit} non trouvé'},
                    status=400
                )
            
            # Sauvegarder les paramètres dans l'entreprise
            entreprise.compte_attente_debiteur = compte_debit
            entreprise.compte_attente_crediteur = compte_credit
            entreprise.save()
            
            logger.info(
                f"[comptes_attente] Comptes d'attente configurés pour {entreprise.nom}: "
                f"Débiteur={compte_debit}, Créditeur={compte_credit}"
            )
            
            return JsonResponse({
                'success': True,
                'message': 'Paramètres généraux enregistrés avec succès',
                'compte_attente_debiteur': compte_debit,
                'compte_attente_crediteur': compte_credit,
            })
    
    except json.JSONDecodeError:
        return JsonResponse(
            {'error': 'Format JSON invalide'},
            status=400
        )
    except Exception as err:
        logger.error(f"Erreur lors de la configuration des comptes d'attente: {err}")
        return JsonResponse(
            {'error': str(err)},
            status=500
        )
