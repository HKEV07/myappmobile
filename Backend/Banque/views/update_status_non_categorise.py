from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db import transaction
from core.models.models_tables import MouvementsBancaires, EcrituresComptables, LignesEcritures, PlanComptable
from django.views.decorators.csrf import csrf_protect
from Banque.services.get_mouvement_id import get_mouvement_id
import logging

logger = logging.getLogger(__name__)

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def update_status_non_categorise(request):
    try:
        current_user = request.user
        data = request.data

        date = data.get('date')
        libelle = data.get('libelle')
        montant = data.get('montant')
        categorie = data.get('categorie', '')
        statut = data.get('statut', 'À valider')

        if not date or not libelle or montant is None:
            return Response({'success': False, 'error': 'Données manquantes'}, status=400)

        entreprise_id = request.query_params.get('entreprise_id') or getattr(current_user, 'entreprise_id', None)

        mouvement_id = get_mouvement_id(entreprise_id, date, montant, libelle)

        mouvement = MouvementsBancaires.objects.filter(id=mouvement_id).first()
        if not mouvement:
            return Response({'success': False, 'error': 'Mouvement introuvable'}, status=404)

        with transaction.atomic():
            mouvement.statut_validation = "valide"
            mouvement.statut_rapprochement = "Valide"
            mouvement.categorie = categorie
            mouvement.save()
            
            # ✅ NOUVEAU: Mettre à jour les écritures comptables associées
            # Quand on change la catégorie, on doit remplacer le compte d'attente par le compte de la catégorie
            try:
                ecriture = EcrituresComptables.objects.filter(mouvement_id=mouvement.id).first()
                if ecriture and categorie:
                    # Récupérer le compte principal de la catégorie
                    plan_cat = PlanComptable.objects.filter(
                        id_categorie=categorie
                    ).first()
                    
                    compte_definif = plan_cat.compte_principal if plan_cat else None
                    
                    if compte_definif:
                        # Trouver les lignes d'écriture avec le compte d'attente
                        lignes = LignesEcritures.objects.filter(id_ecriture=ecriture.id)
                        
                        for ligne in lignes:
                            # ✅ Remplacer UNIQUEMENT les comptes d'attente (449700 ou 349700)
                            compte_str = str(ligne.compte_comptable)
                            if compte_str in ['449700', '349700']:
                                old_compte = ligne.compte_comptable
                                ligne.compte_comptable = compte_definif
                                ligne.save(update_fields=['compte_comptable'])
                                logger.info(
                                    f"✅ Ligne écriture mise à jour lors du changement de catégorie: "
                                    f"{old_compte} → {compte_definif} "
                                    f"(mouvement={mouvement.id}, catégorie={categorie})"
                                )
                    else:
                        logger.warning(f"⚠️ Catégorie {categorie} n'a pas de compte_principal défini")
            except Exception as e:
                logger.warning(f"⚠️ Erreur lors de la mise à jour des écritures: {e}")
                # Continuer même si la mise à jour échoue

        return Response({
            'success': True,
            'message': 'Statut mis à jour avec succès',
            'data': {
                'date': date,
                'libelle': libelle,
                'statut': statut,
                'categorie': categorie
            }
        }, status=200)

    except Exception as e:
        print(f"Erreur lors de la mise à jour: {str(e)}")
        return Response({'success': False, 'error': str(e)}, status=500)
